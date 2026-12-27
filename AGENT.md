# AI-Login: agent guide

FastAPI application, Python 3.12+, managed with `uv`.

Current state, route contracts and pitfalls: [docs/AI/README.md](docs/AI/README.md). Goal and milestones: [PLAN.md](PLAN.md).

## Structure

```
src/ai_login/
  main.py        app factory and `ai-login` entry point
  config.py      Settings (pydantic-settings)
  api/           HTTP routes, one folder per version
    google.py    Google routes, not versioned: the callback URL is registered with Google
    pages.py     HTML page shown to the user after sign-in
    dependencies.py  gives the services to the routes
    v1/
      router.py  groups the v1 routes under /api/v1
      health.py
      connection.py  sign-in WebSocket
  service/       business logic
    sign_in.py   sign-in rules, for both modes
    errors.py    AppError and its subclasses
    providers/   one module per OAuth provider
  dal/           data access: pending sign-ins, in memory
  models/
    domain/      data shared by the layers
    requests/    request bodies
    responses/   response bodies
  telemetry/     all OpenTelemetry / OTLP code
    setup.py     Telemetry class used by main.py
    bodies.py    masked body logs, on by default (LOGS_BODY)
    logger.py    Log class: get_logger() for the app, log provider and exporters
    redaction.py UrlRedactor: removes query strings from logs and spans
    traces.py    Trace class: trace provider and exporter
tests/
  conftest.py    shared fixtures: `client`, default settings
```

## Rules

- Calls go one way: `api` -> `service` -> `dal`.
  - `api`: parse the request, call a service, return a response model. No business logic, no database access.
  - `service`: all the logic. No FastAPI imports (`Request`, `HTTPException`, ...).
  - `dal`: the only layer that talks to the database.
- Split the code into classes: one class per responsibility, with static methods when there is no state
  (`HealthService`, `Log`, `Trace`). Module-level functions are only for routes, `get_settings` and the app entry
  points in `main.py`.
- Every model is a Pydantic `BaseModel`. No dataclasses, and no raw dicts between layers.
- Never create `__init__.py` files: the packages are namespace packages. Import from the full module path,
  e.g. `from ai_login.models.responses.health import HealthResponse`.
- Read environment variables only through `Settings` in `config.py`, never `os.environ`. Variables are prefixed
  with `AI_LOGIN_` (only exception: `LOGS_BODY`); add each new one to `.env.example`.
- Log only through `log = Log.get_logger(__name__)` (`from ai_login.telemetry.logger import Log`). Never import
  `logging` outside `telemetry/`. No `print`. Import `opentelemetry` only inside `telemetry/`. Never log secrets or tokens.
- New route: create `api/v1/<name>.py` with a `router`, then include it in `api/v1/router.py`. Add a test
  and its docs (`docs/Human/05-routes/`, `docs/AI/routes.md`).
- New API version: create `api/v2/` with its own `router.py` (prefix `/api/v2`), then include it in `main.py`.
  Breaking changes go in a new version, never in an existing one.
- Tests: group them in classes (`TestHealth`) and use the `client` fixture. Shared fixtures go in
  `tests/conftest.py`. Tests never depend on the local `.env`.
- Code and docs in English. Conventional Commits.

## Commands

```bash
uv sync
uv run ai-login
uv run pytest
uv run pre-commit run --all-files   # ruff, ty, pytest, gitleaks
```
