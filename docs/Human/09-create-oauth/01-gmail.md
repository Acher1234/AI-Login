# Create a Gmail client

This page creates a Google OAuth client in Google Cloud (GCP) that gives access to Gmail. You do it once. You need a
Google account.

Google sometimes renames its menus: if a label is different, look for the closest one.

## 1. Create a project

1. Open the [Google Cloud console](https://console.cloud.google.com/).
2. In the project list at the top, create a project, or choose an existing one.
3. Check that this project is selected before each of the next steps.

## 2. Enable the Gmail API

Open the [Gmail API page](https://console.cloud.google.com/apis/library/gmail.googleapis.com) and click **Enable**.

Without this step, the sign-in works but every call to Gmail fails with a `403` error.

## 3. Set up the consent screen

This is the page where Google asks the user to accept. Open
[Google Auth Platform](https://console.cloud.google.com/auth/overview) and click **Get started**:

1. **App name** and **User support email**: the user sees them.
2. **Audience**: choose who can sign in.

   | Choice | Who can sign in | Google's review |
   |---|---|---|
   | **Internal** | Only your Google Workspace organization | Not needed |
   | **External** | Any Google account. In "Testing", only the test users you add | Needed to open it to everyone |

   With a personal `@gmail.com` account, choose **External**.
3. **Contact information**: your email address.
4. Accept Google's policy, then click **Create**.

## 4. Add test users (External only)

In **Audience** > **Test users**, click **Add users**, enter the Gmail addresses that will sign in, yours included, and
save. Any other account is refused. The limit is 100 users.

## 5. Declare the scopes

A scope is a permission. In **Data Access**, click **Add or remove scopes**, add these two, then save:

```
https://www.googleapis.com/auth/gmail.modify
https://www.googleapis.com/auth/gmail.settings.basic
```

| Scope | Gives access to |
|---|---|
| `gmail.modify` | Read, write and send emails |
| `gmail.settings.basic` | Change settings and filters |

They are the two scopes behind the short name `gmail` in AI-Login. Google classes both as **restricted**, its strictest
level.

## 6. Create the client

1. In **Clients**, click **Create client**.
2. Application type: **Web application**. A "Desktop" client does not work.
3. Give it a name.
4. In **Authorized redirect URIs**, add the address of your server:

   | Server | Redirect URI |
   |---|---|
   | On your machine | `http://localhost:8080/api/google/callback` |
   | Public | `https://<your domain>/api/google/callback` |

   A running server gives the exact value: `curl http://localhost:8080/api/google/get_google_callback`.
5. Click **Create**.
6. **Copy the client secret now**: Google shows it in full only once. Keep it out of Git, chats and screenshots.

## 7. Use it

**Enterprise mode**: put it in `docker-compose.yml`, which Git ignores, or in `.env`:

```yaml
AI_LOGIN_GOOGLE_CLIENT_ID: YOUR_ID.apps.googleusercontent.com
AI_LOGIN_GOOGLE_CLIENT_SECRET: YOUR_SECRET
AI_LOGIN_GOOGLE_SCOPES: gmail
```

**Relay mode**: the agent sends it on the WebSocket, on one line:

```json
{"client_id": "YOUR_ID.apps.googleusercontent.com", "client_secret": "YOUR_SECRET", "scopes": ["gmail"]}
```

Then try a sign-in: tests B1 and B8 of the [manual tests](../08-manual-tests.md). To check that the token opens Gmail,
paste the `token` after `read -rs`:

```bash
read -rs TOKEN
curl -H "Authorization: Bearer $TOKEN" https://gmail.googleapis.com/gmail/v1/users/me/profile
```

## If it does not work

| Problem | Cause |
|---|---|
| `redirect_uri_mismatch` | The redirect URI is not identical: check `http`/`https`, `localhost` (not `127.0.0.1`), the port, and no `/` at the end. A change can take from 5 minutes to a few hours |
| `access_denied` before the consent page | The account is not in the test users |
| `org_internal` | The app is Internal, and the account is outside the organization |
| `Invalid prompt: consent"}` | The `"}` at the end of the message was copied with the link |
| `403` from Gmail | The Gmail API is not enabled in this project |
| `invalid_grant` on refresh, after a week | In "Testing", Google ends the access after 7 days: sign in again |
| The secret is lost | Open the client, click **Add secret**, use the new one, then disable and delete the old one |

## Before opening it to everyone

An External app must leave "Testing" with **Publish app**, in **Audience**. As the Gmail scopes are restricted, Google
must then verify the app, and may ask for a security assessment. Until it is verified, users see a warning, and the app
is limited to 100 new users. An Internal app needs none of this.

Previous: [Create an OAuth client](00-overview.md) | Back to: [Overview](../01-overview.md)
