# 4. Architecture

The code is split into layers. A request goes through them in one direction only:

```
request -> api -> service -> dal
```

| Folder in `src/ai_login/` | Role |
|---|---|
| `api/` | HTTP and WebSocket: reads the request, calls a service, returns a response |
| `service/` | The logic. Knows nothing about HTTP |
| `dal/` | Data access. Empty for now |
| `models/` | The shape of requests, responses, and the data shared by the layers |
| `const/` | Fixed values, one file per subject |
| `ui/` | The HTML pages shown to the user |
| `telemetry/` | Logs and traces |
| `config.py` | Settings |
| `main.py` | Builds the application and starts the server |

This separation lets us test the logic without HTTP, and change the storage without touching the routes.

## Example: the health check

1. `api/v1/health.py` receives `GET /api/v1/health` and gets the settings.
2. `service/health.py` builds the answer.
3. `models/responses/health.py` defines its fields.

## A sign-in

```
agent                       AI-Login                    Google               user
  | 1. open a WebSocket ----->|                           |                   |
  |<-- id ---------------------|                           |                   |
  | 2. client + scopes ------->|  (relay mode only)        |                   |
  |<-- 3. link ----------------|                           |                   |
  | 4. send the link --------------------------------------------------------->|
  |                            |                           |<-- 5. accepts ----|
  |                            |<-- 6. redirect with code ---------------------|
  |                            |--- 7. exchange the code ->|                   |
  |                            |<-- tokens ----------------|                   |
  |<-- 8. credentials ---------|                           |                   |
```

There are two modes, chosen for the whole server with `AI_LOGIN_MODE`:

| | Relay | Enterprise |
|---|---|---|
| Who owns the OAuth client | the agent | the company running the server |
| Who chooses the scopes | the agent | the company |
| The agent receives | full credentials | tokens, never the client secret |
| Renewing access | directly with Google | through AI-Login (planned) |

Previous: [Configuration](03-configuration.md) | Next: [Routes](05-routes/00-overview.md)
