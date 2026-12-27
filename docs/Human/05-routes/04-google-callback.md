# Google callback: `GET /api/google/callback`

**Status: Available**

Google sends the user's browser here after sign-in. Agents never call it. Its public address must be registered with
Google: see [Google callback address](02-google-callback-url.md).

## Parameters, set by Google

| Name | Meaning |
|---|---|
| `state` | The connection this answer belongs to |
| `code` | One-time code that AI-Login exchanges for tokens |
| `error` | Set instead of `code` when the sign-in was refused |

## Response: a small page for the user

| Page | Code | Meaning |
|---|---|---|
| Signed in | `200` | Done, the tab can be closed |
| Sign-in failed | `400` | The user refused, or Google did not accept the code |
| Link expired | `400` | The link was already used, is too old, or the agent left: ask for a new one |

Credentials are never shown on the page. They only go to the waiting agent.

## In the code

`api/google.py` -> `service/sign_in.py` -> `service/providers/google.py`. The page is in `api/pages.py`. Tested in
`tests/test_sign_in.py`.

Previous: [Create a connection](03-create-connection.md) | Next: [Refresh](05-refresh.md)
