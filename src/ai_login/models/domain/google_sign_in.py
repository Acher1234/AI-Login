from ai_login.models.domain.sign_in import OAuthClient, SignInRequest


class GoogleSignInRequest(SignInRequest):
    client: OAuthClient
    scopes: tuple[str, ...]
