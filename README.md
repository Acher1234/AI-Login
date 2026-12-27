# AI-Login

OAuth sign-in relay for AI agents, built with FastAPI. Google sign-in works; what comes next is in
[PLAN.md](PLAN.md).

- [docs/Human](docs/Human/01-overview.md): guide for people, read in order
- [docs/AI](docs/AI/README.md): reference for AI agents
- [AGENT.md](AGENT.md): structure and conventions

```bash
uv sync
cp .env.example .env
uv run ai-login      # http://127.0.0.1:8080, API docs on /docs
uv run pytest
```

Logs go through OpenTelemetry to the console, one JSON object per line. Set `AI_LOGIN_OTLP_ENDPOINT` to also
send logs and traces to an OTLP/HTTP collector.
