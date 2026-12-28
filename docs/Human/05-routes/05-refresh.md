# Refresh: `POST /api/v1/google/refresh`

**Status: Available**, in enterprise mode only.

Access tokens last about an hour. In enterprise mode the agent does not have the client secret, so it cannot renew them
alone: it sends its refresh token to AI-Login, which adds the secret and asks Google.

AI-Login does not keep the refresh token. The agent keeps it, and sends it each time.

In relay mode, the agent has its own client secret and renews directly with Google.

## Request

```json
{"refresh_token": "..."}
```

## Response: `200`

```json
{"token":"...","expiry":"2026-01-01T12:00:00Z","scopes":["https://www.googleapis.com/auth/calendar"]}
```

| Field | Meaning |
|---|---|
| `token` | The new access token |
| `expiry` | When it expires |
| `scopes` | What it gives access to |

The refresh token does not change: keep using the same one.

## Errors

| Code | When |
|---|---|
| `400` | The server is in relay mode |
| `422` | `refresh_token` missing or empty |
| `502` | Google refused or could not be reached. `invalid_grant` means the access was removed or has expired: sign in again |

## In the code

`api/v1/google.py` -> `service/providers/google_provider.py` (`refresh`). Tested in `tests/test_sign_in.py`.

Previous: [Google callback](04-google-callback.md) | Next: [Security](../06-security.md)
