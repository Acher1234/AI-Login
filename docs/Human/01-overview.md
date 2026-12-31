# 1. Overview

AI-Login lets an AI agent sign a user in to a service such as Google, even when the agent runs somewhere without a
browser: a server, a container, CI or a chat bot.

Normally, a desktop sign-in ends with the browser sending the result to `http://localhost`. A remote agent cannot
receive that. AI-Login receives it instead and passes the credentials to the agent:

1. The agent asks AI-Login for a sign-in link.
2. The agent sends the link to the user and waits.
3. The user opens the link in any browser and accepts.
4. AI-Login gives the credentials to the agent and forgets them.

> **Current state.** Google sign-in is available, in both modes. Other providers are not. See [PLAN.md](../../PLAN.md).

## The path to follow

| Step | Page | You will know |
|---|---|---|
| 1 | Overview (this page) | what the project is for |
| 2 | [Getting started](02-getting-started.md) | how to run it |
| 3 | [Configuration](03-configuration.md) | which settings exist |
| 4 | [Architecture](04-architecture.md) | how the code is organised |
| 5 | [Routes](05-routes/00-overview.md) | what each route does |
| 6 | [Security](06-security.md) | what is protected, and what is still missing |
| 7 | [Development](07-development.md) | how to change it |
| 8 | [Manual tests](08-manual-tests.md) | how to check it by hand, with a real Google sign-in |
| 9 | [Create an OAuth client](09-create-oauth/00-overview.md) | how to get a client ID and secret from Google |

Next: [Getting started](02-getting-started.md)
