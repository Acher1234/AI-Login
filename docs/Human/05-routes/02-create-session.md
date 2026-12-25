# Create a session: `POST /api/v1/{provider}/sessions`

**Status: Planned.** Not available yet; details may change.

The agent calls this to start a sign-in. `{provider}` is the service to sign in to, for example `google`. If the server has
API keys, the agent sends one as `Authorization: Bearer <key>`.

## Request

In relay mode, the agent sends its own OAuth client and the scopes it needs:

```json
{
  "scopes": ["gmail", "calendar"],
  "client_secret": {"client_id": "...", "client_secret": "..."}
}
```

In enterprise mode, the body is `{}`: the server already has both.

## Response

| Field | Meaning |
|---|---|
| `id` | The session |
| `provider`, `mode` | The provider, and `relay` or `enterprise` |
| `auth_url` | The link to send to the user |
| `ws_url` | Where the agent waits for the result |
| `ws_token` | Secret needed to read the result. Never send it to the user |
| `expires_in` | Seconds before the link stops working |

## Errors

| Code | When |
|---|---|
| `400` | Missing or refused scopes or client; or scopes or a client sent in enterprise mode |
| `401` | Missing or wrong API key |
| `404` | Unknown provider |
| `503` | Too many sign-ins in progress: try again later |

Previous: [Health](01-health.md) | Next: [Wait for the result](03-wait-session.md)
