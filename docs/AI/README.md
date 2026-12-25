# AI-Login: context for agents

Read this first. Code is the source of truth; if a page disagrees with it, trust the code and fix the page.

## State

- Purpose: OAuth sign-in relay for agents that cannot receive a localhost redirect.
- Implemented: layered FastAPI base, settings, OpenTelemetry, one route (`GET /api/v1/health`).
- **Not implemented: everything about sign-in** (providers, sessions, callback, WebSocket, refresh, API keys).
- An earlier flat implementation exists only in Git: `git show 410adba:src/ai_login/app.py`. Removed in `6feb556`.
  Reuse its behaviour, not its structure: it uses dataclasses, `__init__.py`, `os.environ` and `HTTPException` in logic,
  all forbidden by [AGENT.md](../../AGENT.md).

## Where to look

| Need | File |
|---|---|
| Coding rules, layout, commands (mandatory) | [AGENT.md](../../AGENT.md) |
| Route contracts, implemented and planned | [routes.md](routes.md) |
| Sign-in target design and how it maps to the layers | [sign-in-design.md](sign-in-design.md) |
| Goal, milestones, open questions | [PLAN.md](../../PLAN.md) |
| FastAPI patterns | `.claude/skills/fastapi-app/SKILL.md` |
| How to maintain these docs | `.claude/skills/project-docs/SKILL.md` |
| Pages for people | [docs/Human](../Human/01-overview.md) |

## Runtime facts

- Entry point: `ai-login` -> `ai_login.main:run` -> uvicorn with the factory `ai_login.main:create_app`. There is no
  module-level `app`.
- `create_app()` takes no argument and reads `get_settings()`, which is cached (`lru_cache`). Tests that change the
  environment must call `get_settings.cache_clear()` before `create_app()`; `tests/conftest.py` clears it around each test.
- Lifespan: `telemetry.start()` attaches the root log handler, `telemetry.shutdown()` removes it and flushes. Use
  `with TestClient(app)` or the `client` fixture, otherwise the lifespan does not run.
- `Settings` is frozen, has the prefix `AI_LOGIN_`, reads `.env` from the working directory and ignores unknown names.

| Setting | Type | Default |
|---|---|---|
| `service_name` | `str` | `ai-login` |
| `host` | `str` | `127.0.0.1` (Dockerfile sets `0.0.0.0`) |
| `port` | `int` | `8080` |
| `log_level` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` | `INFO` |
| `otlp_endpoint` | `str` or `None` | `None` (console logs only, traces not exported) |

## Pitfalls

- **Query strings leak into telemetry.** uvicorn's access log is on and goes through the root logger; FastAPI
  instrumentation puts the full URL in the span attribute `http.url`. Any route with a secret in its query (OAuth
  `code`, WebSocket `token`) leaks it to the console and to OTLP. Fix both before adding such a route, and test it.
- At `INFO`, `httpx` logs the URL of each outgoing request. Send secrets in the body, never in the URL.
- No `AppError` type or handler exists yet. The first service that can fail must add them; services cannot raise
  `HTTPException`.
- `httpx` is a dev dependency only. Move it to the runtime dependencies before using it in `src/`.
- `dal/` and `models/requests/` contain only `.gitkeep`. Remove it when adding the first file.
