# 2. Getting started

You need [uv](https://docs.astral.sh/uv/) and Python 3.12 or later.

```bash
uv sync
cp .env.example .env
uv run ai-login
```

In another terminal, check that it answers:

```bash
curl http://127.0.0.1:8080/api/v1/health
```

```json
{"status":"ok","service":"ai-login"}
```

Interactive API docs are on <http://127.0.0.1:8080/docs>.

The terminal shows one JSON object per line: these are the logs.

## With Docker

```bash
docker build -t ai-login .
docker run --rm -p 8080:8080 ai-login
```

In the image the server listens on `0.0.0.0`, so it is reachable from outside the container. To pass settings, add
`-e AI_LOGIN_LOG_LEVEL=DEBUG`. If you use `--env-file .env` instead, remove `AI_LOGIN_HOST=127.0.0.1` from that file:
it would make the server unreachable from your machine.

Previous: [Overview](01-overview.md) | Next: [Configuration](03-configuration.md)
