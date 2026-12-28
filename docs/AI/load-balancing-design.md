# Load balancing: design

**Planned, nothing here is implemented.** Today the server must run with one worker (milestone 4 in
[PLAN.md](../../PLAN.md)). Current sign-in design: [sign-in-design.md](sign-in-design.md).

## Problem

Pending connections are in the memory of one process (`BaseOAuthProvider._connections`). With several workers, Google's
callback can reach a worker that does not know the connection, and the user sees "Link expired".

## Decision

Workers share no OAuth data. A socket cannot leave the worker that opened it, and that worker already has the client
secret and the PKCE verifier. So the callback is forwarded to it, through Redis pub/sub.

```
agent ---ws---> worker A   keeps the socket and the OAuthConnection, listens on "callback:{state}"
Google -------> worker B   receives the callback, publishes {code, error, reply channel} on "callback:{state}"
                worker A   takes the connection, exchanges the code, sends the credentials on the socket,
                           publishes the outcome on the reply channel
                worker B   shows the page to the user
```

| Case | Result |
|---|---|
| Worker B is worker A | Handled locally, without Redis, as today |
| No subscriber on `callback:{state}` | "Link expired" page |
| No reply in time | Error page. The agent must open a new connection |

## Invariants

- Only the `code`, the `error` parameter and the outcome (success or an `AppError.detail`) go through Redis. Never a client
  secret, a PKCE verifier or a token. The code is useless without the first two.
- Nothing is stored in Redis: pub/sub only, no key.
- A link works once: worker A takes the connection out of its own memory before the exchange.
- Worker B subscribes to the reply channel before it publishes, or it can miss the answer.
- Worker A subscribes to `callback:{state}` before it sends the link, and unsubscribes when the socket closes.
- The reply timeout is longer than `HTTP_TIMEOUT` (`const/google.py`), the limit of the exchange with Google.
- Without `AI_LOGIN_REDIS_URL`, the behaviour is the one of today: memory only, one worker.

## Rejected

| Option | Why |
|---|---|
| Socket.IO with its Redis manager | Every agent would need a Socket.IO client. The callback's worker would still miss the OAuth data |
| `OAuthConnection` stored in Redis | Agents' client secrets would be stored there, and tokens would go through it to reach the socket |
| Sticky sessions | The callback comes from the user's browser, not from the agent: the proxy cannot know the right worker |

## Steps

1. Do the [manual tests](../Human/08-manual-tests.md) with a real Google client, before changing the flow.
2. `ConnectionManager`: move the dictionary of `BaseOAuthProvider` into it (add, take once, cancel). No Redis, no visible
   change.
3. Put the end of a sign-in (exchange, send to the agent, close) in one method, called by the callback route or by a
   Redis message. Today it is in `api/const/google.py`.
4. Setting `AI_LOGIN_REDIS_URL`, optional. Reply timeout: a setting too.
5. Redis relay in `dal/`: publish a callback, listen to a channel, send back the outcome.
6. Callback route: look in local memory first, then use the relay.
7. Failures: Redis down, worker stopped, agent gone during the exchange. Each one gives a clear page.
8. Tests with two workers and a real Redis: socket on one, callback on the other. Check that no secret goes through Redis.
9. Deployment example: `docker-compose` with Redis, two servers and nginx (HTTPS, WebSocket upgrade, long timeouts).
10. Docs: architecture, configuration, security, manual tests, `AGENT.md`.

## Operations

- The proxy needs no sticky session: an open WebSocket stays on its worker, and `/api/v1/google/refresh` works on any.
- A worker that restarts disconnects its agents. They must open a new connection and send a new link to the user.
- Every worker needs the same settings.
- Redis must be private, with a password and TLS: whoever can publish on it can answer in place of a worker.
