# Sign-in: design

Implemented for Google, except refresh. HTTP and WebSocket contracts are in [routes.md](routes.md).

## Flow

1. Agent opens the WebSocket and gets a connection `id`. In relay mode it sends its client and scopes.
2. `SignInService.start` stores a `SignInSession` (`id` = OAuth `state`, client, scopes, PKCE verifier) and returns the link.
3. The route waits for the result and watches the socket at the same time.
4. Google redirects the browser to the callback. `SignInService.complete` claims the session, exchanges the code and
   finishes the session, which wakes the socket.
5. The route sends the credentials. Whatever happened, it drops the session.

## Modes, one per server (`AI_LOGIN_MODE`)

| Mode | Agent sends | Agent receives | Refresh |
|---|---|---|---|
| `relay` (default) | its OAuth client + scopes | credentials with its client secret | agent to Google |
| `enterprise` | nothing | tokens, no client secret | through AI-Login: **not implemented** |

## Invariants

- PKCE S256 on every flow.
- `state` is random and single-use. The user sees it, so it never gives access to the result: only the socket that created
  the connection receives it.
- `SessionDal.claim` removes the client secret and the verifier from the store: they are gone whether the exchange
  succeeds or not.
- API keys are compared in constant time.
- Sessions expire through an event loop timer (`session_ttl`), are capped (`max_sessions`) and are never persisted.
- `AppError.detail` is shown to agents and users: no code, token or client secret in it.
- `include_granted_scopes` is not sent: Google would return scopes granted earlier, beyond the ones requested.
- In-memory state means one uvicorn worker. Several workers need a shared store (milestone 4).

## Where

| Responsibility | Place |
|---|---|
| WebSocket / Google routes / result page | `api/v1/connection.py` / `api/google.py` / `api/pages.py` |
| Mode rules, create, complete, wait | `service/sign_in.py` |
| Google URLs, scopes, code exchange | `service/providers/google.py` |
| Domain errors with a status code | `service/errors.py` |
| Pending sessions | `dal/sessions.py` |
| Data shared by the layers | `models/domain/sign_in.py`, `models/domain/mode.py` |

An invalid company client or scope stops the server at startup, in `SignInService.__init__`.

## Second provider

`SignInService` uses `GoogleProvider` directly: there is no provider contract or registry yet. Extract them when adding
the second provider, when what differs is known. `create_new_connection` will then need to say which provider it is for.

Google: web clients only, id ending in `.apps.googleusercontent.com`; `access_type=offline` and `prompt=consent`, to
always get a refresh token.
