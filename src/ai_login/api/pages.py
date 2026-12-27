import html

from fastapi.responses import HTMLResponse


class ResultPage:
    """The page the user sees when the provider sends them back."""

    _TEMPLATE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title}</title>
</head>
<body style="font-family:system-ui,sans-serif;max-width:32rem;margin:15vh auto;padding:0 16px">
<h1 style="font-size:1.4rem">{title}</h1><p>{message}</p>
</body>
</html>"""

    @classmethod
    def render(cls, title: str, message: str, status_code: int = 200) -> HTMLResponse:
        return HTMLResponse(
            cls._TEMPLATE.format(title=html.escape(title), message=html.escape(message)),
            status_code=status_code,
            # The address of this page contains the OAuth code.
            headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"},
        )
