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
| `LOGS_BODY` | `true` | Log request and response bodies, with values masked. No `AI_LOGIN_` prefix |
| `AI_LOGIN_LOG_BODY_FIELDS` | empty | Fields whose value is shown in these logs, separated by commas |
| `AI_LOGIN_MODE` | `relay` | `relay`: each agent sends its own OAuth client. `enterprise`: the server holds the company's client |
| `AI_LOGIN_PUBLIC_URL` | `http://localhost:8080` | Address of this server as seen from outside. HTTPS is required, except on localhost |
| `AI_LOGIN_API_KEYS` | empty | Keys accepted from agents, separated by commas. Empty: no key needed |
| `AI_LOGIN_SESSION_TTL` | `600` | How long a sign-in stays valid, in seconds |
| `AI_LOGIN_MAX_SESSIONS` | `1000` | How many sign-ins can be pending at once |

An invalid value, such as an unknown log level, stops the server at startup with a message naming the setting. An unknown
`AI_LOGIN_` variable is ignored, so check the spelling if a setting seems to have no effect.

Sign-in itself does not exist yet: the last five settings, and the Google ones below, are checked at startup but no route
uses them.

## Google, in enterprise mode

| Variable | Purpose |
|---|---|
| `AI_LOGIN_GOOGLE_CLIENT_ID` | The company's OAuth client, of type "Web application" |
| `AI_LOGIN_GOOGLE_CLIENT_SECRET` | Its secret |
| `AI_LOGIN_GOOGLE_SCOPES` | What agents may access, separated by commas: `gmail,calendar` or full scopes |
| `AI_LOGIN_GOOGLE_REDIRECT_URL` | Optional: the callback address, only if a proxy changes its path |

With `AI_LOGIN_MODE=enterprise`, the first three are required. In `relay` mode, the server refuses to start if one is set.

In the Google Cloud console, add this redirect URI to the client: `<AI_LOGIN_PUBLIC_URL>/api/google/callback`.

## Logs and traces

Logs always go to the console. When `AI_LOGIN_OTLP_ENDPOINT` is set, logs are also sent to `<endpoint>/v1/logs` and traces
to `<endpoint>/v1/traces`. Without it, traces are not sent anywhere.

## See request and response bodies

Body logs are on by default, with values masked. Choose the fields to show, or set `LOGS_BODY=false` to turn them off:

```bash
AI_LOGIN_LOG_BODY_FIELDS=scopes,client_secret.client_id uv run ai-login
```

Every field name is logged, but a value is replaced by its type, and its length for text, unless you listed the field:

```
POST /example request body: {"scopes": ["gmail"], "client_secret": {"client_id": "my-app", "client_secret": "<str:6>"}}
```

- Start with an empty list, look at the names, then add the ones you need. Use dots for a nested field.
- The same list applies to requests, responses and WebSocket messages.
- Secrets such as `client_secret`, `code`, `token` or `refresh_token` can never be shown: the server refuses to start.
- Bodies are never exported: they are off when `AI_LOGIN_OTLP_ENDPOINT` is set. If you also set `LOGS_BODY=true`, the
  server refuses to start.
- Bodies are logged at the `INFO` level. A body that is not JSON, or is over 64 KB, is not shown.

Previous: [Getting started](02-getting-started.md) | Next: [Architecture](04-architecture.md)
