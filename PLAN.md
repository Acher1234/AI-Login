# Plan: AI-Login

## Goal

Let an AI agent sign a user in to an OAuth provider from any machine: server, container, CI or chat bot. These agents
cannot receive the `http://localhost` redirect that desktop OAuth flows need. AI-Login receives it instead and hands
the credentials back to the agent.

One server, many providers. The agent asks for a sign-in link, sends it to the user, and waits. The user signs in from
any browser and the agent gets the credentials. No secret is ever pasted into a chat.

## Success criteria

- An agent signs a user in with one WebSocket and no browser on its side.
- A company can run it with its own OAuth clients and scopes. Agents never see the client secret.
- Adding a provider takes a class that inherits `BaseOAuthProvider`, its settings and its routes, with no change to the base.
- Nothing sensitive is persisted or logged by default.

## Non-goals

- Being an identity provider, an SSO portal or a user database.
- Storing tokens for agents long-term. The agent keeps its own credentials.
- Proxying provider API calls.

## Where we are

Google sign-in works in relay and enterprise modes, on the layered base. Agents use one WebSocket,
`/api/v1/google/create_new_connection`. Missing for milestone 1: the refresh route, without which an enterprise agent loses
access when its token expires, and a test with a real Google client.

## Milestones

| # | Milestone | Content | Status |
|---|---|---|---|
| 0 | Base | Layered app (`api` -> `service` -> `dal`), settings, OpenTelemetry, Dockerfile, pre-commit, docs | in progress |
| 1 | Google | Relay and enterprise modes, PKCE, WebSocket delivery, refresh endpoint, tests | in progress |
| 2 | More providers | Microsoft (Entra ID / Graph), GitHub, Slack, Notion: one module each, with its credential shape | todo |
| 3 | Clients | Client snippets (Python, shell), integration with the `meta-google` skill and other Meta-Skills | todo |
| 4 | Production | Optional shared store (Redis) for several workers, rate limiting, metrics | todo |
| 5 | Deployment | Published image, example HTTPS reverse-proxy config, hosted default instance | todo |

### Milestone 1, step by step

1. Done: query strings are removed from logs and traces, with a test that proves it.
2. Done: masked body logs (`LOGS_BODY`, on by default), with a setting to choose the visible fields.
3. Done: settings. Mode, public URL, Google client and scopes. An invalid
   combination fails at startup.
4. Done: `BaseOAuthProvider`, with what providers share, and `GoogleProvider`.
5. Done: pending connections in memory, single use.
6. Done: sign-in flow in `GoogleProvider`. Start, callback, credentials sent on the socket.
7. Done: routes. `create_new_connection`, `get_google_callback` and the Google callback, with their tests and pages.
8. Refresh route for enterprise mode.
9. Try both modes with a real Google client.

The design is in [docs/AI/sign-in-design.md](docs/AI/sign-in-design.md).

## Open questions

- Hosted default instance: who runs it, and under which domain?
- Provider credential formats: return each provider's native format, or one common shape?
- Persistence for multi-worker deployments: Redis only, or a pluggable store?
