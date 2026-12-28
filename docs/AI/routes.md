# Route contracts

Prefix: `/api/v1`, set in `src/ai_login/api/v1/router.py`; `/api/google` (unversioned) in
`src/ai_login/api/const/google.py`. Errors: `{"detail": ...}` (FastAPI default).
Built in, outside the prefix: `/docs`, `/redoc`, `/openapi.json`.

## Implemented

### `GET /api/v1/health`

- Handler `get_health` in `api/v1/health.py`; service `HealthService.get_health()`; tag `health`.
- Auth: none. Input: none.
- `200` `HealthResponse`: `{"status": "ok", "service": <settings.service_name>}`.
- Used by the Dockerfile `HEALTHCHECK`: changing the path means changing the Dockerfile.
- Test: `tests/test_health.py`.

### `GET /api/google/get_google_callback`

- Handler in `api/const/google.py`. Auth: none. `200` `GoogleCallbackResponse`: `{"callback_url": <Settings.google_callback_url>}`.

### `WS /api/v1/google/create_new_connection`

- Handler in `api/v1/google.py`. Not in OpenAPI. Auth: none.
- Server messages (`models/responses/google_connection.py`, `None` fields omitted): `connected` (`id`, `mode`),
  `auth_url` (`id`, `auth_url`), `done` (`id`, `provider`, `mode`, `credentials`), `error` (`id`, `error`).
- Relay: the agent must send one `GoogleSignInRequest` (`client_id`, `client_secret`, `scopes`: 1 to 50) within
  `Settings.request_timeout` (30 s). `AgentSocket.receive` returns it as a model, `GoogleProvider.keep_connection`
  checks the client and the scopes.
- Enterprise: any message from the agent is an error, even after `auth_url`.
- `credentials`: `type` (`authorized_user` in relay, `ai_login` in enterprise), `client_id`, `client_secret` (relay only),
  `refresh_token`, `token`, `expiry` (ISO 8601 UTC), `scopes` (granted, not requested), `token_uri`.
- Close code: `1000`, or `4000 + AppError.status_code`: `4400`, `4502`.
- Socket closed by the agent: the sign-in is dropped. There is no reconnection.

### `GET /api/google/callback?state=&code=&error=`

- Handler in `api/const/google.py`. Called by the user's browser. HTML page: `200` signed in, `400` failed or link expired.
- `state` is the connection `id`. It is claimed before the code exchange, so a second call never reaches Google.
- `error` is only repeated to the agent if it looks like an OAuth code (`[a-z_]`): anyone can write that parameter.

### `POST /api/v1/google/refresh`

- Handler in `api/v1/google.py`; `GoogleProvider.refresh`. Enterprise only; relay: `400`. Auth: none.
- Body `GoogleRefreshRequest`: `{"refresh_token": str}`, not empty. Never stored: the agent sends it each time.
- `200` `GoogleRefreshResponse`: `token`, `expiry`, `scopes`. `422` invalid body. `502` Google refused or is unreachable.

Tests: `tests/test_sign_in.py`.
