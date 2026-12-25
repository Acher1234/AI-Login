# Callback: `GET /api/v1/{provider}/callback`

**Status: Planned.** Not available yet; details may change.

The provider sends the user's browser here after sign-in. Agents never call it.

Its full public address must be registered in the provider's settings as an authorized redirect URI, for example
`https://login.example.com/api/v1/google/callback`.

## Parameters, set by the provider

| Name | Meaning |
|---|---|
| `state` | The session this answer belongs to |
| `code` | One-time code that AI-Login exchanges for tokens |
| `error` | Set instead of `code` when the sign-in failed or was refused |

## What the user sees

A small page with one of these results:

| Page | Meaning |
|---|---|
| Signed in | Done, the tab can be closed |
| Sign-in cancelled | The user refused, or the provider returned an error |
| Sign-in failed | The code could not be exchanged for tokens |
| Link expired | The session no longer exists: ask the agent for a new link |
| Already done | This link was already used |

Credentials are never shown on the page. They only go to the waiting agent.

Previous: [Wait for the result](03-wait-session.md) | Next: [Refresh](05-refresh.md)
