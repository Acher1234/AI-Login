# Health: `GET /api/v1/health`

**Status: Available**

Tells you that the server is running. Used by monitoring and by the Docker health check. No authentication and no
parameters.

## Try it

```bash
curl http://127.0.0.1:8080/api/v1/health
```

## Response: `200`

```json
{"status":"ok","service":"ai-login"}
```

| Field | Meaning |
|---|---|
| `status` | Always `ok` |
| `service` | The value of `AI_LOGIN_SERVICE_NAME` |

It only shows that the server answers. It does not check any other system, such as the OpenTelemetry collector.

## In the code

`api/v1/health.py` -> `service/health.py` -> `models/responses/health.py`, tested in `tests/test_health.py`.

Previous: [Routes](00-overview.md) | Next: [Google callback address](02-google-callback-url.md)
