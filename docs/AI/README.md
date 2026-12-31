# AI-Login: context for agents

Read this first. Code is the source of truth; if a page disagrees with it, trust the code and fix the page.

## State

- Purpose: OAuth sign-in relay for agents that cannot receive a localhost redirect.
- Implemented: layered FastAPI base, settings, OpenTelemetry, health check, Google sign-in in relay and enterprise
  modes (WebSocket + callback).
- **Not implemented:** other providers, several workers ([design](load-balancing-design.md)).
- An earlier flat implementation exists only in Git: `git show 410adba:src/ai_login/app.py`. Removed in `6feb556`.
  Reuse its behaviour, not its structure: it uses dataclasses, `__init__.py`, `os.environ` and `HTTPException` in logic,
  all forbidden by [AGENT.md](../../AGENT.md).

## Where to look

| Need | File |
|---|---|
| Coding rules, layout, commands (mandatory) | [AGENT.md](../../AGENT.md) |
| Route contracts | [routes.md](routes.md) |
| Sign-in design, invariants, where each part lives | [sign-in-design.md](sign-in-design.md) |
| Planned: several workers behind a load balancer | [load-balancing-design.md](load-balancing-design.md) |
| Goal, milestones, open questions | [PLAN.md](../../PLAN.md) |
| Tests done by hand, with a real Google client | [08-manual-tests.md](../Human/08-manual-tests.md) |
| Create a Google OAuth client (Gmail) | [01-gmail.md](../Human/09-create-oauth/01-gmail.md) |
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
- `Settings` is frozen, has the prefix `AI_LOGIN_` (except `LOGS_BODY`), reads `.env` from the working directory and ignores unknown names.

| Setting | Type | Default |
|---|---|---|
| `service_name` | `str` | `ai-login` |
| `host` | `str` | `127.0.0.1` (Dockerfile sets `0.0.0.0`) |
| `port` | `int` | `8080` |
| `log_level` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` | `INFO` |
| `otlp_endpoint` | `str` or `None` | `None` (console logs only, traces not exported) |
| `logs_body` | `bool`, read from `LOGS_BODY` (no prefix) | `True`, but off when `otlp_endpoint` is set. Explicit `true` with `otlp_endpoint`: startup error |
| `log_body_fields` | `frozenset[str]`, comma-separated in the environment | empty. A secret name (`SECRET_FIELDS` in `const/telemetry.py`): startup error |
| `mode` | `Mode` enum (`models/domain/mode.py`): `relay`, `enterprise` | `relay`. One mode for the whole server |
| `public_url` | `str`, https or http on localhost, no trailing slash | `http://localhost:8080` |
| `request_timeout` | `float` > 0, seconds | `30`. Relay mode: wait for the agent's client |
| `google` | `GoogleSettings` (`client_id`, `client_secret: SecretStr`, `scopes`) or `None`, from `AI_LOGIN_GOOGLE_*` | `None`. Required in enterprise mode, startup error in relay mode |

## Pitfalls

- `dal/` contains only `.gitkeep`. Remove it when adding the first file.
- Query strings are removed from every log message and from the URL attributes of request spans by
  `telemetry/redaction.py`; `tests/test_telemetry.py` proves it on a real server, HTTP and WebSocket. Not covered: log
  `extra` attributes, exception tracebacks, and secrets in the path. Never put a secret there.
- Headers are never recorded, and bodies only by the masked body logs below: `telemetry/setup.py` drops the ASGI `receive`/`send` spans and keeps the
  `uvicorn.error`, `websockets`, `httpcore` and `urllib3` loggers at `INFO` or above, even with
  `AI_LOGIN_LOG_LEVEL=DEBUG` (at `DEBUG` they log raw traffic). Do not log a body or a header from app code.
- `Settings.body_logs_enabled` (on by default) adds `BodyLogMiddleware` (`telemetry/bodies.py`): HTTP bodies and WebSocket messages at `INFO`, values
  masked unless their exact dotted path is in `log_body_fields`. List items use the path of the list. Field names are
  always visible. Outgoing calls to providers are not covered. New secret field: add its name to `SECRET_FIELDS`.
- At `INFO`, `httpx` logs the URL of each outgoing request, without its query. Still send secrets in the body, never in the URL.
- Services raise `AppError` subclasses (`models/errors/`), never `HTTPException`. The WebSocket and the callback catch
  them; for JSON routes, `handle_app_error` in `main.py` returns `{"detail": ...}`.
- `create_app(transport=...)` replaces the calls to Google in tests, see `tests/test_sign_in.py`.
