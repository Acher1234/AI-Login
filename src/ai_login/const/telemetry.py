import re

# Values that are never logged, whatever the settings say. Compared without case, `_` and `-`.
SECRET_FIELDS = frozenset(
    {
        "accesstoken",
        "apikey",
        "authorization",
        "clientsecret",
        "code",
        "codeverifier",
        "idtoken",
        "password",
        "refreshtoken",
        "token",
        "wstoken",
    }
)

# Larger bodies are not logged.
MAX_BODY_BYTES = 64 * 1024

# At DEBUG these libraries log raw traffic: headers and WebSocket messages.
WIRE_LOGGERS = ("uvicorn.error", "websockets", "httpcore", "urllib3")

# Where a URL can carry a secret in its query string.
URL_QUERY_PATTERN = re.compile(r"""((?:[a-z][a-z0-9+.-]*:/)?/[^\s"'?]*)\?[^\s"']*""", re.IGNORECASE)
URL_ATTRIBUTES = ("http.url", "http.target", "url.full", "url.query")
