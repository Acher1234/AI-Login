# 8. Manual tests

The automated tests use a fake Google. These tests are done by hand, to check the server and a real Google sign-in. Do them
before a release, or after a change to sign-in.

- **Part A** needs no Google account: about the server itself.
- **Part B** needs a Google OAuth client: real sign-ins.
- **Part C** is about secrets in the logs, and **Part D** about Docker.

Tick each box when the result is the expected one.

## Before you start

Use two terminals, both in the project folder: **terminal 1** runs the server, **terminal 2** plays the agent.

```bash
uv sync
```

Stop the server with `Ctrl+C` between two tests that start it with other settings. The commands below set variables for one
run only. They win over `.env`, but a variable that is only in `.env` still applies: for Part A, comment out the
`AI_LOGIN_GOOGLE_*` lines of `.env` if you have some.

To play the agent, this command opens the WebSocket. Lines starting with `<` come from the server. Type or paste a message,
then `Enter`, to send it. `Ctrl+D` closes the socket.

```bash
uv run python -m websockets ws://localhost:8080/api/v1/google/create_new_connection
```

### With Docker Compose

The simplest way to run the server for Part B, in either mode. Create your own file once:

```bash
cp docker-compose.example.yml docker-compose.yml
```

Git ignores `docker-compose.yml`, so it can hold your Google client. Never put a secret in `docker-compose.example.yml`.
For enterprise mode, edit these values of the `enterprise` service:

| Variable | Value |
|---|---|
| `AI_LOGIN_GOOGLE_CLIENT_ID` | Your client ID, from B0 |
| `AI_LOGIN_GOOGLE_CLIENT_SECRET` | Your client secret, from B0 |
| `AI_LOGIN_GOOGLE_SCOPES` | `calendar`, enough for these tests |

Relay mode needs no change: the agent sends its client on the WebSocket. Then, in terminal 1, start one mode:

```bash
docker compose up --build relay
docker compose up --build enterprise
```

Run one at a time: both use port 8080, the one in the redirect URI registered with Google. Stop with `Ctrl+C`.
Parts A and C change settings for one run, so they use `uv run ai-login`.

## Part A: without Google

### A1. The server starts

Terminal 1: `uv run ai-login`. Terminal 2:

```bash
curl http://localhost:8080/api/v1/health
curl http://localhost:8080/api/google/get_google_callback
```

- [ ] The first returns `{"status":"ok","service":"ai-login"}`
- [ ] The second returns `{"callback_url":"http://localhost:8080/api/google/callback"}`
- [ ] Terminal 1 shows `ai-login started in relay mode`

### A2. Wrong settings stop the server

Run each command in terminal 1. The server must stop at once, with the message shown.

| Command | Message contains |
|---|---|
| `AI_LOGIN_MODE=enterprise uv run ai-login` | `enterprise mode needs AI_LOGIN_GOOGLE_CLIENT_ID` |
| `AI_LOGIN_GOOGLE_CLIENT_ID=x uv run ai-login` | `google.client_secret` and `Field required` |
| `AI_LOGIN_PUBLIC_URL=http://login.example.com uv run ai-login` | `must be an https:// URL` |
| `AI_LOGIN_LOG_BODY_FIELDS=client_secret uv run ai-login` | `is a secret and cannot be logged` |

- [ ] All four stop with the right message

### A3. Relay mode: the agent sends nothing

Terminal 1: `AI_LOGIN_REQUEST_TIMEOUT=5 uv run ai-login`. Terminal 2: open the WebSocket, and send nothing.

- [ ] A `connected` message arrives at once, with an `id` and `"mode":"relay"`
- [ ] After 5 seconds: `Relay mode: send client_id, client_secret and scopes`
- [ ] The socket closes with code `4400`

### A4. Relay mode: the agent sends a wrong message

Terminal 1: `uv run ai-login`. Open a new WebSocket for each message, and send it.

| Message | Error contains |
|---|---|
| `{"client_id": "x"}` | `check: client_secret, scopes` |
| `{"client_id": "x", "client_secret": "y", "scopes": ["drive"]}` | `not a Google OAuth client id` |
| `{"client_id": "x.apps.googleusercontent.com", "client_secret": "y", "scopes": ["nope"]}` | `Unsupported Google scope: nope` |

- [ ] Each one gets its error, then the socket closes with code `4400`

### A5. Enterprise mode: the agent sends something

Terminal 1, with a made-up client:

```bash
AI_LOGIN_MODE=enterprise AI_LOGIN_GOOGLE_CLIENT_ID=fake.apps.googleusercontent.com \
AI_LOGIN_GOOGLE_CLIENT_SECRET=fake AI_LOGIN_GOOGLE_SCOPES=calendar uv run ai-login
```

Terminal 2: open the WebSocket, wait for the link, then send `hello`.

- [ ] The `auth_url` message arrives without sending anything
- [ ] After `hello`: `Enterprise mode: the server holds the OAuth client, send nothing`, and code `4400`

### A6. A link that does not exist

With the server running in any mode, open <http://localhost:8080/api/google/callback?state=unknown&code=x> in a browser.

- [ ] The page says "Link expired"

### A7. Refresh is refused in relay mode

Terminal 1: `uv run ai-login`. Terminal 2:

```bash
curl -X POST http://localhost:8080/api/v1/google/refresh \
  -H 'Content-Type: application/json' -d '{"refresh_token": "x"}'
```

- [ ] The answer is `{"detail":"Relay mode: renew the token directly with Google, with your own OAuth client"}`

## Part B: with a real Google client

### B0. Prepare Google, once

For Gmail, follow [Create a Gmail client](09-create-oauth/01-gmail.md) step by step. In short, for Calendar:

In the [Google Cloud console](https://console.cloud.google.com/):

1. Create or choose a project, and enable the **Google Calendar API**.
2. Set up the OAuth consent screen. If the app is in "Testing", add your own Google account as a test user.
3. Create an OAuth client of type **Web application**. A "Desktop" client does not work.
4. Add the authorized redirect URI given by test A1: `http://localhost:8080/api/google/callback`. It must be identical:
   `127.0.0.1` instead of `localhost` is refused.
5. Keep the client ID and the client secret. Never put them in Git, in a chat or in a screenshot.

### B1. Relay mode: a full sign-in

Terminal 1: `docker compose up --build relay`, or `uv run ai-login`. Terminal 2: open the WebSocket and send this on one
line, with your values:

```json
{"client_id": "YOUR_ID.apps.googleusercontent.com", "client_secret": "YOUR_SECRET", "scopes": ["calendar"]}
```

Copy the `auth_url` into a browser, sign in and accept.

- [ ] Google shows your app and asks for access to Calendar
- [ ] The browser ends on the "Signed in" page, which shows no token
- [ ] Terminal 2 receives `"status":"done"` with `token`, `refresh_token`, `client_secret` and `"type":"authorized_user"`
- [ ] The `id` is the same in the three messages
- [ ] The socket closes with code `1000`

Keep the `token` and the `refresh_token` for B2 and B3.

### B2. The token works

`read -rs` asks for a value without showing it, and keeps it out of the shell history. Paste the `token`, then `Enter`.

```bash
read -rs TOKEN
curl -H "Authorization: Bearer $TOKEN" 'https://www.googleapis.com/calendar/v3/users/me/calendarList?maxResults=1'
```

- [ ] Google returns a calendar, not an error

### B3. Relay mode: the agent renews alone

```bash
read -r CLIENT_ID
read -rs CLIENT_SECRET
read -rs REFRESH_TOKEN
curl https://oauth2.googleapis.com/token -d grant_type=refresh_token \
  --data-urlencode "client_id=$CLIENT_ID" --data-urlencode "client_secret=$CLIENT_SECRET" \
  --data-urlencode "refresh_token=$REFRESH_TOKEN"
```

- [ ] Google returns a new `access_token`

### B4. A link works once

After B1, open the same `auth_url` again and accept.

- [ ] The page says "Link expired"

### B5. The user refuses

Start again as in B1, but click **Cancel** on Google's page.

- [ ] The page says "Sign-in failed"
- [ ] Terminal 2 receives an error with `access_denied`, and the socket closes with code `4502`

### B6. The agent leaves

Start again as in B1. When the link arrives, close the socket with `Ctrl+D`, then open the link and accept.

- [ ] The page says "Link expired"

### B7. Two agents at the same time

Open two WebSockets in two terminals, and send your client in both. Sign in with the link of the **second** one only.

- [ ] Only the second one receives the credentials
- [ ] The first one is still waiting, and its own link still works

### B8. Enterprise mode: a full sign-in

With Docker Compose, put your client in `docker-compose.yml`. Without it, put it in `.env`, which Git also ignores:

```bash
AI_LOGIN_MODE=enterprise
AI_LOGIN_GOOGLE_CLIENT_ID=YOUR_ID.apps.googleusercontent.com
AI_LOGIN_GOOGLE_CLIENT_SECRET=YOUR_SECRET
AI_LOGIN_GOOGLE_SCOPES=calendar
```

Terminal 1: `docker compose up --build enterprise`, or `uv run ai-login`. Terminal 2: open the WebSocket, send nothing, then
sign in with the link.

- [ ] `"status":"done"` arrives with `token`, `refresh_token` and `"type":"ai_login"`
- [ ] There is **no** `client_secret` in the message

### B9. Enterprise mode: refresh

Same server as B8. Paste the `refresh_token` of B8:

```bash
read -rs REFRESH_TOKEN
curl -X POST http://localhost:8080/api/v1/google/refresh \
  -H 'Content-Type: application/json' -d "{\"refresh_token\": \"$REFRESH_TOKEN\"}"
```

Or, without `read`, replace `{REFRESH_TOKEN}` by hand, braces included. The token then stays in the shell history:

```bash
curl -X POST http://localhost:8080/api/v1/google/refresh \
  -H 'Content-Type: application/json' -d "{\"refresh_token\": \"{REFRESH_TOKEN}\"}"
```

- [ ] The answer has a new `token`, an `expiry` about one hour later, and `scopes`
- [ ] The new `token` passes test B2
- [ ] After a restart of the server, the same command still works: the server had kept nothing

### B10. The user removes the access

Remove your app on <https://myaccount.google.com/connections>, wait a minute, then run the command of B9 again.

- [ ] The answer contains `Google refused the request: invalid_grant`

## Part C: secrets in the logs

Terminal 1, with the logs also written to a file:

```bash
AI_LOGIN_LOG_LEVEL=DEBUG AI_LOGIN_LOG_BODY_FIELDS=status,scopes uv run ai-login | tee /tmp/ai-login.log
```

Do B1 (or B8) again, then search for each secret: the client secret, the `token` and the `refresh_token`. Run this once for
each:

```bash
read -rs SECRET
grep -cF -- "$SECRET" /tmp/ai-login.log
```

- [ ] Each search returns `0`
- [ ] `grep 'google/callback' /tmp/ai-login.log` shows the callback without `?`, `code` or `state`
- [ ] `grep 'sent body' /tmp/ai-login.log` shows the value of `status`, but `<str:...>` for `token`

Delete the file at the end: `rm /tmp/ai-login.log`.

## Part D: Docker

```bash
docker build -t ai-login .
docker run --rm -p 8080:8080 ai-login
```

- [ ] The image builds, and test A1 passes
- [ ] Test A6 passes: the HTML pages are in the image
- [ ] After 30 seconds, `docker ps` shows `healthy`

## After the tests

- Remove your client from `docker-compose.yml` and `.env` if you no longer need it.
- Remove the containers: `docker compose --profile '*' down`.
- Close the terminals: they still show tokens.
- If a secret was shared by mistake, reset it in the Google Cloud console.

Previous: [Development](07-development.md) | Next: [Create an OAuth client](09-create-oauth/00-overview.md)
