# 6. Security

## Today

- Agents need an API key only if `AI_LOGIN_API_KEYS` is set. There is no HTTPS in the server itself. By default the server only listens on your own machine.
- `/docs`, `/redoc` and `/openapi.json` are public.
- Logs and traces never record what follows the `?` in a URL, because Google sends secret codes there.
- Headers are never recorded. [Body logs](03-configuration.md#see-request-and-response-bodies) are on by default: they
  show field names on the console, but values are masked, except the fields you choose. Known secrets cannot be chosen,
  and bodies are never sent to a collector. Set `LOGS_BODY=false` to turn them off.
- `.env` is ignored by Git, and a pre-commit check (gitleaks) looks for secrets.

## Sign-in

- **PKCE** on every sign-in: a stolen code is useless without a second secret that stays on the server.
- **A link works once**, for a short time, and only while the agent stays connected.
- **Credentials only go to the socket that asked for them.** Seeing the sign-in link does not give access to them.
- **Nothing on disk**: sign-ins stay in memory and are deleted once delivered, cancelled or expired.
- **API keys** for agents, strongly advised in enterprise mode. Without one, anyone who reaches the server could use the
  company's OAuth client.

## Up to you

- **HTTPS is required** in front of the server, through a reverse proxy: credentials travel on the WebSocket.
- **One worker only**, because sign-ins are in memory.

Previous: [Routes](05-routes/00-overview.md) | Next: [Development](07-development.md)
