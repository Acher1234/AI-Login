# 5. Routes

API routes start with `/api/v1`, except the Google ones: their address is registered with Google, so it must not change
with the version. Each route has its own page.

| # | Route | Used by | Purpose | Status |
|---|---|---|---|---|
| 1 | [`GET /api/v1/health`](01-health.md) | monitoring | Check that the server is up | Available |
| 2 | [`GET /api/google/get_google_callback`](02-google-callback-url.md) | administrator | Get the address to register with Google | Available |
| 3 | [`WS /api/v1/google/create_new_connection`](03-google-connection.md) | agent | Start a sign-in and receive the credentials | Available |
| 4 | [`GET /api/google/callback`](04-google-callback.md) | user's browser | Receive Google's answer | Available |
| 5 | [`POST /api/v1/{provider}/refresh`](05-refresh.md) | agent | Renew access (enterprise only) | Planned |

**A planned route returns `404` today**, and its details may change.

FastAPI also serves `/docs` and `/redoc` (interactive API docs) and `/openapi.json` (the API description).

## Errors

Errors are JSON with a `detail` field:

```json
{"detail":"Not Found"}
```

An unknown path returns `404`. A known path with the wrong method returns `405`.

Previous: [Architecture](../04-architecture.md) | Next: [Health](01-health.md)
