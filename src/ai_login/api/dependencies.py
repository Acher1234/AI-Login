from typing import Annotated

from fastapi import Depends
from starlette.requests import HTTPConnection

from ai_login.service.sign_in import SignInService


def get_sign_in_service(connection: HTTPConnection) -> SignInService:
    """Works for HTTP routes and WebSockets."""
    return connection.app.state.sign_in


SignInServiceDep = Annotated[SignInService, Depends(get_sign_in_service)]
