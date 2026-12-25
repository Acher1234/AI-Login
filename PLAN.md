# Plan: AI-Login

## Goal

Let an AI agent sign a user in to an OAuth provider from any machine: server, container, CI or chat bot. These agents
cannot receive the `http://localhost` redirect that desktop OAuth flows need. AI-Login receives it instead and hands
the credentials back to the agent.

One server, many providers. The agent asks for a sign-in link, sends it to the user, and waits. The user signs in from
any browser and the agent gets the credentials. No secret is ever pasted into a chat.

## Success criteria

- An agent signs a user in with one HTTP call, one WebSocket wait and no browser on its side.
- A company can run it with its own OAuth clients and scopes. Agents never see the client secret.
- Adding a provider takes one module and one registry line, with no change to the core.
- Nothing sensitive is persisted or logged by default.

## Non-goals

- Being an identity provider, an SSO portal or a user database.
- Storing tokens for agents long-term. The agent keeps its own credentials.
- Proxying provider API calls.

## Where we are

A first version of the relay (Google, relay and enterprise modes) was built in commit `410adba`. Commit `6feb556`
replaced it with a layered FastAPI base, so **sign-in does not work today**: the only API route is
`GET /api/v1/health`. The next step is to bring the relay back on top of the new layers.

## Milestones

| # | Milestone | Content | Status |
|---|---|---|---|
| 0 | Base | Layered app (`api` -> `service` -> `dal`), settings, OpenTelemetry, Dockerfile, pre-commit, docs | in progress |
| 1 | Google | Relay and enterprise modes, PKCE, WebSocket delivery, refresh endpoint, tests | to port from `410adba` |
| 2 | More providers | Microsoft (Entra ID / Graph), GitHub, Slack, Notion: one module each, with its credential shape | todo |
| 3 | Clients | Client snippets (Python, shell), integration with the `meta-google` skill and other Meta-Skills | todo |
| 4 | Production | Optional shared store (Redis) for several workers, rate limiting, metrics | todo |
| 5 | Deployment | Published image, example HTTPS reverse-proxy config, hosted default instance | todo |

### Milestone 1, step by step

1. **Stop URLs from reaching logs and traces.** Today uvicorn's access log and the FastAPI trace spans both record the
   full query string. On the callback and the WebSocket, that is the OAuth code and the session token. Do this first,
   with a test that proves it.
2. Settings: public URL, enabled providers, API keys, session lifetime and cap, provider client and scopes.
   Fail at startup on an invalid combination.
3. Provider contract, registry and the Google provider.
4. In-memory session store: single use, expiry, cap.
5. Sign-in service: create, complete, wait, refresh. Domain errors only, no FastAPI imports.
6. Routes, then their pages in [docs/Human/05-routes](docs/Human/05-routes/00-overview.md) move from planned to
   available.
7. Port the tests from `410adba:tests/test_app.py`.

The target design is in [docs/AI/sign-in-design.md](docs/AI/sign-in-design.md).

## Open questions

- Sign-in paths: the original design has no version prefix (`/{provider}/sessions`), the new base puts every route under
  `/api/v1`. These docs assume `/api/v1`. The callback URL is registered with each provider, so settle this before
  milestone 1 ships.
- Hosted default instance: who runs it, and under which domain?
- Provider credential formats: return each provider's native format, or one common shape?
- Persistence for multi-worker deployments: Redis only, or a pluggable store?
