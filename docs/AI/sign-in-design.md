# Sign-in: design

Implemented for Google. HTTP and WebSocket contracts are in [routes.md](routes.md).

## Flow

1. Agent opens the WebSocket and gets a connection `id`. In relay mode it sends its client and scopes.
2. `GoogleProvider.keep_connection` stores an `OAuthConnection` (`state` = connection `id`, socket, client, scopes, PKCE verifier).
   `GoogleProvider.get_url` returns the message with the link.
3. The route listens until the socket is closed. A message from the agent cancels the sign-in.
4. Google redirects the browser to the callback. The callback takes the connection out, `GoogleProvider.complete` exchanges
   the code, and the callback sends the credentials on the connection's socket, then closes it.

Whoever removes the connection from the provider (`take` in the callback, `remove_connection` in the socket route) is the one that
answers the agent, so two answers can never be sent.

## Modes, one per server (`AI_LOGIN_MODE`)

| Mode | Agent sends | Agent receives | Refresh |
|---|---|---|---|
| `relay` (default) | its OAuth client + scopes | credentials with its client secret | agent to Google |
| `enterprise` | nothing | tokens, no client secret | through AI-Login: `GoogleProvider.refresh` |

## Invariants

- Tokens are never stored, refresh token included. The agent keeps them and sends its refresh token to renew.
- PKCE S256 on every flow.
- `state` is random and single-use. The user sees it, so it never gives access to the result: only the socket that created
  the connection receives it.
- `take` removes the connection, with its client secret and verifier, from memory before the exchange: a callback works
  once.
- A connection lives as long as its socket: no expiry and no cap. uvicorn pings the socket, so a dead agent is noticed.
- Connections are never persisted.
- `AppError.detail` is shown to agents and users: no code, token or client secret in it.
- `include_granted_scopes` is not sent: Google would return scopes granted earlier, beyond the ones requested.
- In-memory state means one uvicorn worker. For several workers, see
  [load-balancing-design.md](load-balancing-design.md) (planned).

## Where

| Responsibility | Place |
|---|---|
| WebSocket / Google routes / result page | `api/v1/google.py` / `api/const/google.py` / `ui/` |
| Waiting agents: take (single use), remove | `BaseOAuthProvider` in `service/providers/base_oauth_provider.py` |
| Mode rules, keep the connection, auth link, complete, code exchange / Google URLs and scopes | `GoogleProvider` in `service/providers/google_provider.py` / `const/google.py` |
| Messages on the agent's socket | `api/utils/agent_socket.py` |
| Domain errors with a status code | `models/errors/` |
| Pending connections | `BaseOAuthProvider`, in memory |
| Data shared by the layers | `models/domain/sign_in.py`, `models/domain/mode.py` |

An invalid company client or scope stops the server at startup, in `GoogleProvider.__init__`.

## Add a provider

1. Create its request model, which inherits `SignInRequest`, in `models/domain/<provider>_sign_in.py`.
   Then inherit `BaseOAuthProvider[<its request>]` and implement `keep_connection`, `get_url` and `complete`. Call `_check_callback` of the base in
   `complete`: it cleans the `error` parameter.
2. Create it in `main.py`, and store it in `app.state.<provider>`.
3. Add its callback in `api/const/`, and its socket at `/api/v1/<provider>/create_new_connection`.
4. Add its settings, required in enterprise mode only, and its constants in `const/<provider>.py`.

Google: web clients only, id ending in `.apps.googleusercontent.com`; `access_type=offline` and `prompt=consent`, to
always get a refresh token.
