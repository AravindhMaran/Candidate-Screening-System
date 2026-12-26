from typing import Annotated
from urllib.parse import urlencode

import httpx
from authlib.integrations.starlette_client import OAuthError, StarletteOAuth2App
from fastapi import APIRouter, Depends, Request
from fastapi.responses import RedirectResponse
from joserfc.errors import JoseError

from src.config.settings import get_settings
from src.dependencies.auth_dependencies import SESSION_USER_ID, CurrentUser
from src.dependencies.database_dependencies import DbSession
from src.schemas.response_schema import ApiResponse
from src.schemas.user_schema import CurrentUserResponse
from src.services.auth_service import AuthService
from src.services.google_service import get_google_client
from src.utils.exceptions.custom_app_exception import CustomAppException
from src.utils.exceptions.error_codes import ErrorCode
from src.utils.logger.logger import get_logger

logger = get_logger("auth")
router = APIRouter(prefix="/auth", tags=["Login"])

GoogleClient = Annotated[StarletteOAuth2App, Depends(get_google_client)]


def login_error(error_code: ErrorCode) -> RedirectResponse:
    """The browser is between pages here, so show the error on the login page, not as JSON."""
    query = urlencode({"error": error_code})
    return RedirectResponse(f"{get_settings().frontend_url}/login?{query}", status_code=303)


@router.get("/google/login")
async def google_login(request: Request, google: GoogleClient) -> RedirectResponse:
    try:
        return await google.authorize_redirect(
            request, get_settings().google_redirect_uri, prompt="select_account"
        )
    except httpx.HTTPError as error:
        logger.error("Could not reach Google: %s", type(error).__name__)
        return login_error(ErrorCode.LOGIN_FAILED)


@router.get("/google/callback")
async def google_callback(
    request: Request, google: GoogleClient, db: DbSession
) -> RedirectResponse:
    try:
        token = await google.authorize_access_token(request)
        user = AuthService(db).sign_in(token["userinfo"])
    except CustomAppException as error:
        logger.warning("Login refused: %s", error.error_code)
        return login_error(error.error_code)
    except (OAuthError, JoseError, httpx.HTTPError) as error:
        # Includes pressing Cancel. The type is enough; details could hold login data.
        logger.warning("Google login failed: %s", type(error).__name__)
        return login_error(ErrorCode.LOGIN_FAILED)
    request.session.clear()
    request.session[SESSION_USER_ID] = user.id
    return RedirectResponse(get_settings().frontend_url, status_code=303)


@router.get("/me")
def me(user: CurrentUser) -> ApiResponse[CurrentUserResponse]:
    return ApiResponse(message="Signed in.", data=CurrentUserResponse.model_validate(user))


@router.post("/logout")
def logout(request: Request, user: CurrentUser) -> ApiResponse[None]:
    request.session.clear()
    return ApiResponse(message="Signed out.")
