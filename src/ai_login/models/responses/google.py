from pydantic import BaseModel


class GoogleCallbackResponse(BaseModel):
    callback_url: str
