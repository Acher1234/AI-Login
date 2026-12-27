# Create a connection: `WS /api/v1/create_new_connection`

**Status: Available**

A WebSocket, which is a connection that stays open. The agent opens one for each sign-in and keeps it open until it
receives the credentials. If the server has API keys, the agent sends one in the header `Authorization: Bearer <key>`.

## The exchange

| # | Who | Message |
|---|---|---|
| 1 | server | `{"status": "connected", "id": "...", "mode": "relay"}` |
| 2 | agent, **relay mode only**, within 30 seconds | `{"client_id": "...", "client_secret": "...", "scopes": ["gmail"]}` |
| 3 | server | `{"status": "auth_url", "id": "...", "auth_url": "https://accounts.google.com/...", "expires_in": 600}` |
| 4 | server, once the user has signed in | `{"status": "done", "id": "...", "provider": "google", "mode": "relay", "credentials": {...}}` |

The agent sends `auth_url` to the user at step 3. The server closes the socket after step 4.

In **enterprise mode** the agent sends nothing: the server already has the client and the scopes, and sends the link
right away.

`scopes` accepts short names (`gmail`, `calendar`, `drive`, `docs`, `sheets`...) or full Google scopes, 50 at most.

## Credentials

| Field | Meaning |
|---|---|
| `type` | `authorized_user` in relay mode (the format Google's libraries read), `ai_login` in enterprise mode |
| `client_id`, `client_secret` | The OAuth client. No `client_secret` in enterprise mode |
| `token`, `expiry` | The access token, and when it expires |
| `refresh_token` | Used to get a new access token |
| `scopes` | What the user really granted: it can be less than requested |
| `token_uri` | Google's address to renew the token |

They are sent once and then forgotten: the agent must keep them safe.

## Errors

The server sends `{"status": "error", "id": "...", "error": "..."}`, then closes the socket with a code:

| Close code | When |
|---|---|
| `4400` | Relay mode: nothing sent, or a wrong client or scope. Enterprise mode: the agent sent something |
| `4401` | Missing or wrong API key |
| `4408` | The user did not finish in time |
| `4502` | The user refused, or Google returned an error |
| `4503` | Too many sign-ins in progress: try again later |

Closing the socket cancels the sign-in, and its link stops working. To try again, open a new connection.

## In the code

`api/v1/connection.py` -> `service/sign_in.py` -> `service/providers/google.py` and `dal/sessions.py`. Messages are in
`models/requests/connection.py` and `models/responses/connection.py`. Tested in `tests/test_sign_in.py`.

Previous: [Google callback address](02-google-callback-url.md) | Next: [Google callback](04-google-callback.md)
