# 6. Security

## Today

- The server handles no credentials: the only API route is the health check.
- There is no authentication and no HTTPS. By default the server only listens on your own machine.
- `/docs`, `/redoc` and `/openapi.json` are public.
- Logs and traces never record what follows the `?` in a URL, because sign-in will carry secret codes there.
- Headers are never recorded. [Body logs](03-configuration.md#see-request-and-response-bodies) are on by default: they
  show field names on the console, but values are masked, except the fields you choose. Known secrets cannot be chosen,
  and bodies are never sent to a collector. Set `LOGS_BODY=false` to turn them off.
- `.env` is ignored by Git, and a pre-commit check (gitleaks) looks for secrets.

## Planned for sign-in

- **PKCE** on every sign-in: a stolen code is useless without a second secret that stays on the server.
- **Single-use sessions** with a random id and a short lifetime.
- **A separate token to read the result**, so seeing the sign-in link is not enough to get the credentials.
- **Nothing on disk**: sessions stay in memory and are deleted once delivered or expired.
- **API keys** for agents, strongly advised in enterprise mode. Without one, anyone who reaches the server could use the
  company's OAuth client.
- **HTTPS is required** in front of the server, through a reverse proxy.
- **One worker only**, because sessions are in memory.

Previous: [Routes](05-routes/00-overview.md) | Next: [Development](07-development.md)
