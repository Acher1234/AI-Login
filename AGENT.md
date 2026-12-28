# AI-Login: agent guide

FastAPI application, Python 3.12+, managed with `uv`.

Current state, route contracts and pitfalls: [docs/AI/README.md](docs/AI/README.md). Goal and milestones: [PLAN.md](PLAN.md).

## Structure

```
src/ai_login/
  main.py        app factory and `ai-login` entry point
  config.py      Settings (pydantic-settings)
  api/           HTTP routes, one folder per version
    const/       routes whose address never changes, not versioned
      google.py  Google callback: its URL is registered with Google
    utils/       helpers shared by the routes
      agent_socket.py  AgentSocket: send, receive and refuse on the agent's WebSocket
    v1/
      router.py  groups the v1 routes under /api/v1
      health.py
      google.py  Google sign-in WebSocket, and refresh (enterprise mode only)
  const/         constants, one file per subject (google, oauth, telemetry, ui)
  service/       business logic
    providers/
      base_oauth_provider.py    BaseOAuthProvider: the waiting agents; `keep_connection`, `get_url`, `complete` are abstract
      google_provider.py  GoogleProvider(BaseOAuthProvider): Google sign-in, for both modes
  dal/           database access, empty for now
  models/
    domain/      data shared by the layers
    errors/      one file per error, based on AppError (base.py)
    requests/    request bodies
    responses/   response bodies
  ui/            one HTML file per page, rendered by Page (page.py)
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
  - A WebSocket route reads messages with `AgentSocket.receive(socket, Model, timeout)`, which returns the Pydantic model.
  - `service`: all the logic. No FastAPI imports (`Request`, `HTTPException`, ...). Only exception: a provider keeps the agent's
    `WebSocket` in its `OAuthConnection`, but never sends on it: the routes do.
  - `dal`: the only layer that talks to the database.
- Split the code into classes: one class per responsibility, with static methods when there is no state
  (`HealthService`, `Log`, `Trace`). Module-level functions are only for routes, `get_settings` and the app entry
  points in `main.py`.
- Errors: one file per error in `models/errors/`, each a subclass of `AppError`. Never one big errors file.
  The error body a provider returns goes there too (`google_error.py`).
- No dependency injection for settings or services. Call `get_settings()` directly, never
  pass a setting as a parameter, and read the provider from
  `app.state` (`request.app.state.google`).
- Never define a constant in the middle of a file, nor in a class. A value someone may want to change is a setting in
  `config.py`; a fixed value goes in `const/`, in the file of its subject.
- HTML shown to a user: one `.html` file per page in `ui/`, rendered with `Page.render("<name>")`. No HTML in Python.
- Never store a token, refresh token included: the agent keeps it and sends it when needed.
- New OAuth provider: a class that inherits `BaseOAuthProvider` in `service/providers/`, created in `main.py`. Its routes call it
  directly, with no service in between. It implements `keep_connection`, `get_url` and `complete`, and has its own request model that inherits
  `SignInRequest` (`GoogleSignInRequest`). What every provider shares goes in `BaseOAuthProvider`.
- Every model is a Pydantic `BaseModel`, in `models/`: never define one in a service or route file. No `model_config` in
  the models. No dataclasses, and no raw dicts between layers.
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
