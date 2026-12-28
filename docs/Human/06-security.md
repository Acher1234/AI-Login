# 6. Security

## Today

- Agents are not authenticated: anyone who reaches the server can start a sign-in. In enterprise mode, that means with the
  company's OAuth client. By default the server only listens on your own machine.
- There is no HTTPS in the server itself.
- `/docs`, `/redoc` and `/openapi.json` are public.
- Logs and traces never record what follows the `?` in a URL, because Google sends secret codes there.
- Headers are never recorded. [Body logs](03-configuration.md#see-request-and-response-bodies) are on by default: they
  show field names on the console, but values are masked, except the fields you choose. Known secrets cannot be chosen,
  and bodies are never sent to a collector. Set `LOGS_BODY=false` to turn them off.
- `.env` is ignored by Git, and a pre-commit check (gitleaks) looks for secrets.

## Sign-in

- **PKCE** on every sign-in: a stolen code is useless without a second secret that stays on the server.
- **A link works once**, and only while the agent stays connected.
- **Credentials only go to the socket that asked for them.** Seeing the sign-in link does not give access to them.
- **The refresh token is not kept.** The agent holds it and sends it to renew its access. In enterprise mode, a stolen one
  can be used by anyone who reaches the server.
- **Nothing on disk**: sign-ins stay in memory and are deleted once delivered or cancelled.

## Up to you

- **HTTPS is required** in front of the server, through a reverse proxy: credentials travel on the WebSocket.
- **Limit who can reach the server**, above all in enterprise mode.
- **One worker only**, because sign-ins are in memory.

Previous: [Routes](05-routes/00-overview.md) | Next: [Development](07-development.md)
