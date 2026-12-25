# 6. Security

## Today

- The server handles no credentials: the only API route is the health check.
- There is no authentication and no HTTPS. By default the server only listens on your own machine.
- `/docs`, `/redoc` and `/openapi.json` are public.
- `.env` is ignored by Git, and a pre-commit check (gitleaks) looks for secrets.

> **To fix before sign-in ships.** Logs and traces record full URLs, including what follows the `?`. This is harmless for
> the health check, but a sign-in callback carries a secret code there. Until it is fixed, never put a secret in a URL.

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
