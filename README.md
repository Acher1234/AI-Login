# AI-Login

OAuth sign-in relay for AI agents. A bot running on a server, in a container or in CI cannot receive
the `http://localhost` redirect that OAuth desktop flows need. AI-Login receives it instead: the bot
asks for a sign-in link, the user opens it in any browser, and the credentials come back to the
bot over a WebSocket.

Multi-provider: each provider (Google first) is a small module in `src/ai_login/providers/`.

```
bot ──POST /{provider}/sessions──▶ AI-Login            returns {id, auth_url, ws_url, ws_token}
bot ──WS   /sessions/{id}/ws ────▶ AI-Login            waits
user ──opens auth_url──▶ provider ──redirect──▶ /{provider}/callback
AI-Login ──credentials──▶ bot (WebSocket) → session deleted
```

## Modes (per provider)

| Mode | When | Bot sends | Bot receives |
|------|------|-----------|--------------|
| **relay** | `<PROVIDER>_CLIENT_ID/SECRET` unset | its own OAuth client + scopes | full credentials (incl. its client secret) |
| **enterprise** | both set | nothing (API key only) | refresh token without the client secret; refreshes via `POST /{provider}/refresh` |

In enterprise mode the company sets the scopes (`<PROVIDER>_SCOPES`); a bot that sends scopes or a
client gets `400`.

## Run

```bash
uv sync
cp .env.example .env        # fill AI_LOGIN_PUBLIC_URL, provider settings
set -a; . ./.env; set +a
uv run ai-login             # 0.0.0.0:8080, one worker
```

Docker:

```bash
docker build -t ai-login .
docker run --env-file .env -p 8080:8080 ai-login
```

Run it behind HTTPS (reverse proxy), **one worker only** (sessions live in memory). Access logs are
off because URLs carry OAuth codes and WebSocket tokens.

## Configuration

| Variable | Default | Purpose |
|----------|---------|---------|
| `AI_LOGIN_PUBLIC_URL` | — (required) | Public base URL; callback is `<URL>/<provider>/callback` |
| `AI_LOGIN_PROVIDERS` | all known | Comma-separated providers to enable |
| `AI_LOGIN_API_KEYS` | empty (open) | Keys bots send as `Authorization: Bearer <key>` |
| `AI_LOGIN_SESSION_TTL` | `600` | Seconds a sign-in link stays valid |
| `AI_LOGIN_MAX_SESSIONS` | `1000` | Pending sessions cap |
| `AI_LOGIN_HOST` / `AI_LOGIN_PORT` | `0.0.0.0` / `8080` | Bind address |
| `<PROVIDER>_CLIENT_ID` / `_SECRET` | empty | Both set → enterprise mode |
| `<PROVIDER>_SCOPES` | — | Enterprise only: service names (`gmail,drive`) or full scopes |

The server refuses to start on a missing URL, a half-set client, missing or unknown enterprise
scopes, or an unknown provider.

### Google

Create an OAuth client of type **Web application** in Google Cloud Console → APIs & Services →
Credentials, with the authorized redirect URI `https://<your host>/google/callback`. Enable the
APIs you need. Desktop clients are rejected (Google only lets them redirect to localhost).
Service names accepted in `GOOGLE_SCOPES` or in relay requests: `gmail`, `calendar`, `drive`,
`sheets`, `docs`, `slides`, `tasks`, `people`, `chat`, `forms`, `keep`, `meet`, `classroom`,
`script`, `events`, `admin-reports`, `modelarmor`, `workflow`; any
`https://www.googleapis.com/auth/…` scope also works. Relay credentials use the `authorized_user`
format that Google libraries and `gws` read directly.

## API

| Endpoint | Description |
|----------|-------------|
| `GET /health` | Providers, their mode, redirect URI, and enterprise scopes |
| `POST /{provider}/sessions` | Relay: `{"scopes": [...], "client_secret": {...}}`. Enterprise: `{}` |
| `WS /sessions/{id}/ws?token=<ws_token>` | Sends one JSON message: `done` (with `credentials`), `error` or `expired` |
| `GET /{provider}/callback` | Provider redirect target (users only) |
| `POST /{provider}/refresh` | Enterprise only: `{"refresh_token": "…"}` → new access token |

## Add a provider

1. Create `src/ai_login/providers/<name>.py` with an `OAuthProvider` (authorize/token URLs, allowed
   scope prefixes, optional short service names). Subclass it to change client parsing or the
   credentials shape.
2. Register it in `src/ai_login/providers/__init__.py`.
3. Add tests in `tests/`.

## Security

- PKCE (S256) on every flow; `state` is the single-use session id; a separate random WebSocket token
  is required to read the result.
- Nothing is persisted: sessions are in memory, deleted once delivered or expired; relay client
  secrets are dropped right after the code exchange.
- Enterprise bots never see the client secret; protect the server with `AI_LOGIN_API_KEYS`.

## Development

```bash
uv sync
uv run pre-commit install
uv run pytest
uv run pre-commit run --all-files
```

Pre-commit runs `ruff` (lint + format), `ty` (type check), `gitleaks` (secrets) and basic file
checks. Conventional Commits, English code and docs.
