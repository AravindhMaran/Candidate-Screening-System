from functools import lru_cache

from authlib.integrations.starlette_client import OAuth, StarletteOAuth2App

from src.config.settings import get_settings

GOOGLE_METADATA_URL = "https://accounts.google.com/.well-known/openid-configuration"


@lru_cache
def get_google_client() -> StarletteOAuth2App:
    """Authlib checks the state, nonce, signature, issuer and audience for us."""
    settings = get_settings()
    return OAuth().register(
        name="google",
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret.get_secret_value(),
        server_metadata_url=GOOGLE_METADATA_URL,
        client_kwargs={"scope": "openid email profile", "code_challenge_method": "S256"},
    )
