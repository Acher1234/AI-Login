# 9. Create an OAuth client

An OAuth client is the identity of your application at the provider. It has two parts: a **client ID**, which is public,
and a **client secret**, which is not. AI-Login needs one to create sign-in links.

| # | Provider | Page |
|---|---|---|
| 1 | Google, for Gmail | [Create a Gmail client](01-gmail.md) |

Who creates it depends on the [mode](../03-configuration.md):

- **Relay**: each agent has its own client, and sends it on the WebSocket.
- **Enterprise**: the company creates one client, and the server holds it.

Previous: [Manual tests](../08-manual-tests.md) | Next: [Create a Gmail client](01-gmail.md)
