"""Redis backed sliding-window rate limiter shared by workers and instances."""
import time

import redis
from fastapi import HTTPException

from app.config import settings
from app.redis_client import r


def check_rate_limit(key: str) -> None:
    now = time.time()
    window_start = now - 60
    redis_key = f"rate:{key}"
    # Keep the remove/count/add sequence atomic when several workers receive requests together.
    script = r.register_script(
        "local k=KEYS[1]; local now=tonumber(ARGV[1]); local start=tonumber(ARGV[2]); "
        "local limit=tonumber(ARGV[3]); redis.call('ZREMRANGEBYSCORE',k,'-inf',start); "
        "local count=redis.call('ZCARD',k); if count >= limit then return 0 end; "
        "redis.call('ZADD',k,now,ARGV[4]); redis.call('EXPIRE',k,61); return 1"
    )
    try:
        allowed = script(keys=[redis_key], args=[now, window_start,
                            settings.rate_limit_per_minute, f"{now}:{time.time_ns()}"])
    except redis.RedisError as exc:
        raise HTTPException(status_code=503, detail="Rate limiter unavailable") from exc
    if not allowed:
        raise HTTPException(status_code=429, detail="Rate limit exceeded", headers={"Retry-After": "60"})
