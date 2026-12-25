# 4. Architecture

The code is split into layers. A request goes through them in one direction only:

```
request -> api -> service -> dal
```

| Folder in `src/ai_login/` | Role |
|---|---|
| `api/v1/` | HTTP: reads the request, calls a service, returns a response |
| `service/` | The logic. Knows nothing about HTTP |
| `dal/` | Data access. Empty for now |
| `models/` | The shape of requests and responses |
| `telemetry/` | Logs and traces |
| `config.py` | Settings |
| `main.py` | Builds the application and starts the server |

This separation lets us test the logic without HTTP, and change the storage without touching the routes.

## Example: the health check

1. `api/v1/health.py` receives `GET /api/v1/health` and gets the settings.
2. `service/health.py` builds the answer.
3. `models/responses/health.py` defines its fields.

## Planned: a sign-in

```
agent                       AI-Login                    provider             user
  | 1. create a session ------>|                           |                   |
  |<-- link + wait token ------|                           |                   |
  | 2. wait (WebSocket) ------>|                           |                   |
  | 3. send the link --------------------------------------------------------->|
  |                            |                           |<-- 4. accepts ----|
  |                            |<-- 5. redirect with code ---------------------|
  |                            |--- 6. exchange the code ->|                   |
  |                            |<-- tokens ----------------|                   |
  |<-- 7. credentials ---------|                           |                   |
```

There will be two modes, chosen for each provider:

| | Relay | Enterprise |
|---|---|---|
| Who owns the OAuth client | the agent | the company running the server |
| Who chooses the scopes | the agent | the company |
| The agent receives | full credentials | a refresh token, never the client secret |
| Renewing access | directly with the provider | through AI-Login |

Previous: [Configuration](03-configuration.md) | Next: [Routes](05-routes/00-overview.md)
