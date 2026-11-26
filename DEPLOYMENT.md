# Deployment Information

## Public URL

https://phamlechuan-2a202603784-production.up.railway.app

## Platform

Railway (URL và `/health` HTTP 200 đã được xác nhận trong lần kiểm tra trước.)

## Test commands

Thay `<PUBLIC_URL>` bằng URL ở trên. Không ghi API key thật vào file hoặc commit history.

### Health

```bash
curl -i https://phamlechuan-2a202603784-production.up.railway.app/health
```

Expected: HTTP 200.

### Readiness

```bash
curl -i https://phamlechuan-2a202603784-production.up.railway.app/ready
```

Expected: HTTP 200 khi Redis sẵn sàng.

### API key required

```bash
curl -i -X POST https://phamlechuan-2a202603784-production.up.railway.app/ask \
  -H 'Content-Type: application/json' \
  -d '{"question":"Hello"}'
```

Expected: HTTP 401 without `X-API-Key`.

### Authenticated API request

```bash
curl -i -X POST https://phamlechuan-2a202603784-production.up.railway.app/ask \
  -H 'X-API-Key: <YOUR_API_KEY>' \
  -H 'Content-Type: application/json' \
  -d '{"user_id":"submission-test","question":"Hello"}'
```

Expected: HTTP 200 with a valid key and available budget. Set the key in Railway variables; do not put its value in this document.

## Environment variables

Configured in the deployment platform (values are secret and intentionally omitted): `PORT`, `REDIS_URL`, `AGENT_API_KEY`, `RATE_LIMIT_PER_MINUTE`, `DAILY_BUDGET_USD`, and `ENVIRONMENT`.

## Screenshots

Screenshots currently included in the repository:

- `screenshots/dashboard.png` — Railway deployment dashboard
- `screenshots/running.png` — service status showing the deployment is running
- `screenshots/test.png` — `/health` and `/ready` return 200; authenticated `/ask` returns a UTF-8 JSON response. Capture an additional 401 case (without key) and add it to this evidence before submission; never show the actual API key.
