# Refresh: `POST /api/v1/{provider}/refresh`

**Status: Planned.** Not available yet; details may change.

Access tokens are short-lived. In enterprise mode the agent does not have the client secret, so it cannot renew them
alone: it asks AI-Login. In relay mode, the agent renews directly with the provider and this route returns `404`.

If the server has API keys, the agent sends one as `Authorization: Bearer <key>`.

## Request

```json
{"refresh_token": "..."}
```

## Response

| Field | Meaning |
|---|---|
| `access_token` | The new token |
| `expires_in` | Its lifetime in seconds |
| `expiry` | The date and time it expires |
| `scope` | What it gives access to |

## Errors

| Code | When |
|---|---|
| `401` | Missing or wrong API key |
| `404` | Unknown provider, or provider in relay mode |
| `422` | `refresh_token` missing or empty |
| `502` | The provider refused, for example because the user removed the access |

Previous: [Google callback](04-google-callback.md) | Next: [Security](../06-security.md)
