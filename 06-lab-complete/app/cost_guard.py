"""Daily LLM spending guard backed by Redis."""
from datetime import datetime, timezone

import redis
from fastapi import HTTPException

from app.config import settings
from app.redis_client import r

DAILY_BUDGET_KEY = "cost:daily:"
PRICE_INPUT_PER_1K = 0.00015
PRICE_OUTPUT_PER_1K = 0.0006


def _key() -> str:
    return DAILY_BUDGET_KEY + datetime.now(timezone.utc).strftime("%Y-%m-%d")


def check_budget() -> None:
    try:
        spent = float(r.get(_key()) or 0)
    except redis.RedisError as exc:
        raise HTTPException(status_code=503, detail="Cost guard unavailable") from exc
    if spent >= settings.daily_budget_usd:
        raise HTTPException(status_code=402, detail="Daily budget exceeded")


def record_cost(input_tokens: int, output_tokens: int) -> float:
    cost = (max(input_tokens, 0) / 1000 * PRICE_INPUT_PER_1K +
            max(output_tokens, 0) / 1000 * PRICE_OUTPUT_PER_1K)
    try:
        key = _key()
        r.incrbyfloat(key, cost)
        r.expire(key, 2 * 24 * 60 * 60)
    except redis.RedisError as exc:
        raise HTTPException(status_code=503, detail="Cost guard unavailable") from exc
    return cost
