# Route contracts

Prefix: `/api/v1`, set in `src/ai_login/api/v1/router.py`; `/api/google` (unversioned) in `src/ai_login/api/google.py`. Errors: `{"detail": ...}` (FastAPI default).
Built in, outside the prefix: `/docs`, `/redoc`, `/openapi.json`.

## Implemented

### `GET /api/v1/health`

- Handler `get_health` in `api/v1/health.py`; service `HealthService.get_health(settings)`; tag `health`.
- Auth: none. Input: none.
- `200` `HealthResponse`: `{"status": "ok", "service": <settings.service_name>}`.
- Used by the Dockerfile `HEALTHCHECK`: changing the path means changing the Dockerfile.
- Test: `tests/test_health.py`.

### `GET /api/google/get_google_callback`

- Handler in `api/google.py`. Auth: none. `200` `GoogleCallbackResponse`: `{"callback_url": <Settings.google_callback_url>}`.

### `WS /api/v1/create_new_connection`

- Handler in `api/v1/connection.py`. Not in OpenAPI. Auth: `Authorization: Bearer <key>` on the handshake if `api_keys` is
  set. The socket is always accepted first; errors are messages.
- Server messages (`models/responses/connection.py`, `None` fields omitted): `connected` (`id`, `mode`), `auth_url` (`id`,
  `auth_url`, `expires_in`), `done` (`id`, `provider`, `mode`, `credentials`), `error` (`id`, `error`).
- Relay: the agent must send one `ConnectionRequest` (`client_id`, `client_secret`, `scopes`: 1 to 50; extra fields
  refused) within `REQUEST_TIMEOUT` (30 s). Enterprise: any message from the agent is an error, even after `auth_url`.
- `credentials`: `type` (`authorized_user` in relay, `ai_login` in enterprise), `client_id`, `client_secret` (relay only),
  `refresh_token`, `token`, `expiry` (ISO 8601 UTC), `scopes` (granted, not requested), `token_uri`.
- Close code: `1000`, or `4000 + AppError.status_code`: `4400`, `4401`, `4408`, `4502`, `4503`.
- Socket closed by the agent: the sign-in is dropped. There is no reconnection.

### `GET /api/google/callback?state=&code=&error=`

- Handler in `api/google.py`. Called by the user's browser. HTML page: `200` signed in, `400` failed or link expired.
- `state` is the connection `id`. It is claimed before the code exchange, so a second call never reaches Google.
- `error` is only repeated to the agent if it looks like an OAuth code (`[a-z_]`): anyone can write that parameter.

Tests: `tests/test_sign_in.py`.

## Planned: do not call, returns 404

Behaviour below comes from the implementation in `410adba`.

### `POST /api/v1/{provider}/refresh`

- Enterprise only; relay: `404`.
- Body: `{"refresh_token": str}`, 1 to 4096 characters.
- `200`: `access_token`, `expires_in`, `expiry`, `scope`. `502` if the provider's token endpoint fails.
