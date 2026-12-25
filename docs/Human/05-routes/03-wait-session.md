# Wait for the result: `WS /api/v1/sessions/{id}/ws?token=...`

**Status: Planned.** Not available yet; details may change.

A WebSocket, which is a connection that stays open. The agent connects with the `ws_url` and `ws_token` from
[Create a session](02-create-session.md), then waits while the user signs in.

The server sends **one** message, then closes the connection.

| `status` | Meaning | Also contains |
|---|---|---|
| `done` | The user signed in | `provider`, `mode`, `credentials` |
| `error` | The user refused, the provider failed, or the session or token is wrong | `error` |
| `expired` | The user did not finish in time | `error` |

```json
{"status": "done", "provider": "google", "mode": "relay", "credentials": {"...": "..."}}
```

The session is deleted once its result is delivered or it expires. The result cannot be read twice: the agent must keep
the credentials safe. To try again, create a new session.

Previous: [Create a session](02-create-session.md) | Next: [Callback](04-callback.md)
