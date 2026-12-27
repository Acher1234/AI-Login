# Sign-in: target design

**Planned, nothing here is implemented.** HTTP contracts are in [routes.md](routes.md).

## Flow

1. Agent `POST`s a session. Server creates it (`state` = session id, PKCE verifier, `ws_token`) and returns `auth_url`.
2. Agent opens the WebSocket and waits; it sends `auth_url` to the user.
3. User consents; the provider redirects the browser to the callback with `code` and `state`.
4. Server exchanges `code` + verifier for tokens, builds the credentials and wakes the WebSocket.
5. Server sends one message and deletes the session.

## Modes, one per server (`AI_LOGIN_MODE`)

| Mode | Enabled when | Agent sends | Agent receives | Refresh |
|---|---|---|---|---|
| relay | `relay` (default) | its OAuth client + scopes | credentials with its client secret | agent to provider |
| enterprise | `enterprise`, with the company's client in the settings | API key only | refresh token, no client secret | through AI-Login |

## Invariants

- PKCE S256 on every flow.
- `state` is random and single-use. It is visible to the user, so it never grants access to the result: `ws_token` does.
- Compare `ws_token` and API keys in constant time (`secrets.compare_digest`).
- Drop a relay client secret right after the code exchange, whether it succeeds or not.
- Sessions expire (was 600 s), are capped (was 1000) and are never persisted.
- No code, token or client secret in logs, traces or error messages.
- In-memory state means one uvicorn worker. Several workers need a shared store (milestone 4).

## Proposed mapping to the layers

File names are a proposal; the layer rules in [AGENT.md](../../AGENT.md) are not.

| Responsibility | Place | Source in `410adba` |
|---|---|---|
| Routes, WebSocket, HTML pages | `api/v1/` | `app.py`, `pages.py` |
| Create, complete, wait, refresh; PKCE; mode rules | `service/sign_in.py` | `app.py`, `sessions.py` |
| Provider contract, registry, Google | `service/providers/` | `providers/` |
| Domain errors with a status code | `service/errors.py` | `ProviderError` |
| In-memory session store | `dal/sessions.py` | `sessions.py` |
| Request and response bodies | `models/requests/`, `models/responses/` | `app.py` |
| Settings | `config.py` | `config.py` |

Changes needed while porting: dataclasses become Pydantic models, raw dicts between layers become models, `HTTPException`
in logic becomes domain errors, and secrets are typed `SecretStr`.

## Settings

Implemented in `config.py`, listed in [README.md](README.md#runtime-facts). The mode is one enum for the whole server, and
`AI_LOGIN_GOOGLE_*` exists only in enterprise mode. A setting to enable providers comes with the second provider.

## Provider contract

A provider declares its name, authorize and token URLs, allowed scopes, short service names (`gmail` -> full scopes) and
extra authorize parameters. It overrides client parsing and credential shape only when they differ. Adding one = one
module + one registry line + tests.

Google: web clients only, id ending in `.apps.googleusercontent.com`; `access_type=offline` and `prompt=consent`, to always
get a refresh token.

## Tests to port

`git show 410adba:tests/test_app.py`. Provider token endpoints are faked with an injected `httpx` transport. Add one test
that no secret from a callback or WebSocket URL reaches the logs or spans.
