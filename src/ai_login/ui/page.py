import html
from string import Template

from fastapi.responses import HTMLResponse

from ai_login.const.ui import PAGES_FOLDER


class Page:
    """Render a page of this folder: `<name>.html`, where `$message` is replaced."""

    @staticmethod
    def render(name: str, message: str = "", status_code: int = 200) -> HTMLResponse:
        template = Template((PAGES_FOLDER / f"{name}.html").read_text(encoding="utf-8"))
        return HTMLResponse(
            template.substitute(message=html.escape(message)),
            status_code=status_code,
            # The address of these pages contains the OAuth code.
            headers={"Cache-Control": "no-store", "Referrer-Policy": "no-referrer"},
        )
