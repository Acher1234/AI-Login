# 5. Routes

API routes start with `/api/v1`. Each has its own page.

| # | Route | Used by | Purpose | Status |
|---|---|---|---|---|
| 1 | [`GET /api/v1/health`](01-health.md) | monitoring | Check that the server is up | Available |
| 2 | [`POST /api/v1/{provider}/sessions`](02-create-session.md) | agent | Start a sign-in | Planned |
| 3 | [`WS /api/v1/sessions/{id}/ws`](03-wait-session.md) | agent | Wait for the credentials | Planned |
| 4 | [`GET /api/v1/{provider}/callback`](04-callback.md) | user's browser | Receive the provider's answer | Planned |
| 5 | [`POST /api/v1/{provider}/refresh`](05-refresh.md) | agent | Renew access (enterprise only) | Planned |

Routes 2 to 5 follow the order of a sign-in. **A planned route returns `404` today**, and its details may change.

FastAPI also serves `/docs` and `/redoc` (interactive API docs) and `/openapi.json` (the API description).

## Errors

Errors are JSON with a `detail` field:

```json
{"detail":"Not Found"}
```

An unknown path returns `404`. A known path with the wrong method returns `405`.

Previous: [Architecture](../04-architecture.md) | Next: [Health](01-health.md)
