"""Minimal pages shown to the user after the provider redirect."""

from __future__ import annotations

import html

from fastapi.responses import HTMLResponse


def page(title: str, message: str, *, ok: bool) -> HTMLResponse:
    color = "#1a7f37" if ok else "#cf222e"
    body = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title></head>
<body style="font-family:system-ui,sans-serif;max-width:32rem;margin:15vh auto;padding:0 16px">
<h1 style="color:{color};font-size:1.4rem">{html.escape(title)}</h1><p>{html.escape(message)}</p>
</body></html>"""
    return HTMLResponse(body, status_code=200 if ok else 400)
