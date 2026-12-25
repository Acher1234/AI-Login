# 3. Configuration

Settings come from environment variables, or from a `.env` file in the folder where you start the server. An environment
variable wins over `.env`. Restart the server after a change.

| Variable | Default | Purpose |
|---|---|---|
| `AI_LOGIN_SERVICE_NAME` | `ai-login` | Name shown in the health check, the API docs, logs and traces |
| `AI_LOGIN_HOST` | `127.0.0.1` (`0.0.0.0` in Docker) | Address to listen on |
| `AI_LOGIN_PORT` | `8080` | Port to listen on |
| `AI_LOGIN_LOG_LEVEL` | `INFO` | `DEBUG`, `INFO`, `WARNING`, `ERROR` or `CRITICAL`, in capitals |
| `AI_LOGIN_OTLP_ENDPOINT` | not set | Base URL of an OpenTelemetry collector, e.g. `http://localhost:4318` |

An invalid value, such as an unknown log level, stops the server at startup with a message naming the setting. An unknown
`AI_LOGIN_` variable is ignored, so check the spelling if a setting seems to have no effect.

## Logs and traces

Logs always go to the console. When `AI_LOGIN_OTLP_ENDPOINT` is set, logs are also sent to `<endpoint>/v1/logs` and traces
to `<endpoint>/v1/traces`. Without it, traces are not sent anywhere.

## Planned

Sign-in will add settings for the public URL, providers, API keys and OAuth clients. They do not exist yet.

Previous: [Getting started](02-getting-started.md) | Next: [Architecture](04-architecture.md)
