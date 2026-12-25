# Route contracts

Prefix: `/api/v1`, set in `src/ai_login/api/v1/router.py`. Errors: `{"detail": ...}` (FastAPI default).
Built in, outside the prefix: `/docs`, `/redoc`, `/openapi.json`.

## Implemented

### `GET /api/v1/health`

- Handler `get_health` in `api/v1/health.py`; service `HealthService.get_health(settings)`; tag `health`.
- Auth: none. Input: none.
- `200` `HealthResponse`: `{"status": "ok", "service": <settings.service_name>}`.
- Used by the Dockerfile `HEALTHCHECK`: changing the path means changing the Dockerfile.
- Test: `tests/test_health.py`.

## Planned: do not call, returns 404

Behaviour below comes from the implementation in `410adba`. The `/api/v1` prefix is an assumption from the current
versioning rule, still listed as an open question in [PLAN.md](../../PLAN.md).

Auth on `POST` routes: `Authorization: Bearer <key>` if API keys are configured, else open. Failure: `401`.

### `POST /api/v1/{provider}/sessions`

- Relay body: `{"scopes": [str], "client_secret": {"client_id": str, "client_secret": str}}`. At most 50 scopes. Google
  also accepts its downloaded JSON (`{"web": {...}}`) and rejects desktop clients (`installed`).
- Enterprise body: `{}`. Sending scopes or a client: `400`.
- `200`: `id`, `provider`, `mode` (`relay` | `enterprise`), `auth_url`, `ws_url`, `ws_token`, `expires_in`.
- `400` invalid client or scope; `404` unknown provider; `503` session cap reached.

### `WS /api/v1/sessions/{id}/ws?token=<ws_token>`

- Accepts, sends exactly one JSON message, closes.
- `{"status": "done", "provider", "mode", "credentials"}`
- `{"status": "error", "error"}`; with close code `4401` for an unknown session or bad token.
- `{"status": "expired", "error"}`
- The session is dropped after delivery or expiry.

`credentials` by mode:

| Mode | Fields |
|---|---|
| relay, Google | `type: "authorized_user"`, `client_id`, `client_secret` + common |
| relay, other | `type: "oauth2"`, `provider`, `client_id`, `client_secret` + common |
| enterprise | `type: "ai_login"`, `provider`, `server`, `client_id` + common, no client secret |

Common: `refresh_token`, `token`, `expiry` (ISO 8601 UTC), `scopes` (list), `token_uri`.

### `GET /api/v1/{provider}/callback?state=&code=&error=`

- Called by the user's browser. Returns HTML, never credentials.
- Unknown, expired or other-provider `state`: "Link expired" page, no session changed.
- Already completed: "Already done" page.
- `error` or no `code`: session finishes with `error`.
- Otherwise exchanges the code with the PKCE verifier; session finishes with `done`, or `error` if the exchange fails.

### `POST /api/v1/{provider}/refresh`

- Enterprise only; relay: `404`.
- Body: `{"refresh_token": str}`, 1 to 4096 characters.
- `200`: `access_token`, `expires_in`, `expiry`, `scope`. `502` if the provider's token endpoint fails.
