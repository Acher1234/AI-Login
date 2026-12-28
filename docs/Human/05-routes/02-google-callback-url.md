# Google callback address: `GET /api/google/get_google_callback`

**Status: Available**

Returns the address to register in the Google Cloud console, as an "Authorized redirect URI" of the OAuth client. Google
refuses a sign-in whose address is not registered. No authentication and no parameters.

## Try it

```bash
curl http://127.0.0.1:8080/api/google/get_google_callback
```

## Response: `200`

```json
{"callback_url":"http://localhost:8080/api/google/callback"}
```

It is `AI_LOGIN_PUBLIC_URL` followed by `/api/google/callback`.

## In the code

`api/const/google.py` -> `config.py` (`google_callback_url`) -> `models/responses/google.py`, tested in `tests/test_sign_in.py`.

Previous: [Health](01-health.md) | Next: [Create a Google connection](03-google-connection.md)
