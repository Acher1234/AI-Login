# AI-Login

FastAPI application. Structure and conventions are in [AGENT.md](AGENT.md).

```bash
uv sync
cp .env.example .env
uv run ai-login      # http://127.0.0.1:8080, API docs on /docs
uv run pytest
```

Logs go through OpenTelemetry to the console, one JSON object per line. Set `AI_LOGIN_OTLP_ENDPOINT` to also
send logs and traces to an OTLP/HTTP collector.
