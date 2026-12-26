from fastapi import APIRouter, Depends, FastAPI
from starlette.middleware.sessions import SessionMiddleware

from src.config.settings import get_settings
from src.dependencies.role_dependencies import require_admin
from src.routers import (
    application_router,
    auth_router,
    candidate_router,
    health_router,
    opening_router,
    question_router,
    quiz_router,
    resume_router,
    skill_router,
    user_router,
)
from src.utils.exceptions.exception_handlers import register_exception_handlers
from src.utils.logger.logger import setup_logging
from src.utils.request_context import RequestContextMiddleware

API_PREFIX = "/api/v1"
SESSION_SECONDS = 8 * 60 * 60  # Counted from the last request, not from signing in.


def create_app() -> FastAPI:
    settings = get_settings()
    setup_logging(settings.log_level)

    # The interactive docs are only for development.
    docs = {} if settings.app_env == "development" else {"openapi_url": None}
    app = FastAPI(title="Candidate Screening API", **docs)
    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.session_secret.get_secret_value(),
        max_age=SESSION_SECONDS,
        same_site="lax",
        https_only=settings.app_env == "production",
    )
    # Added last so that it runs first and covers everything else.
    app.add_middleware(RequestContextMiddleware)
    register_exception_handlers(app)

    api_router = APIRouter(prefix=API_PREFIX)
    api_router.include_router(health_router.router)
    api_router.include_router(auth_router.router)
    api_router.include_router(opening_router.router)
    api_router.include_router(application_router.router)
    api_router.include_router(quiz_router.router)
    api_router.include_router(resume_router.router)

    # Every admin URL goes in here, so none can miss the admin check.
    admin_router = APIRouter(prefix="/admin", dependencies=[Depends(require_admin)])
    admin_router.include_router(user_router.router)
    admin_router.include_router(skill_router.router)
    admin_router.include_router(opening_router.admin_router)
    admin_router.include_router(question_router.router)
    admin_router.include_router(candidate_router.router)
    admin_router.include_router(resume_router.admin_router)
    api_router.include_router(admin_router)
    app.include_router(api_router)
    return app


app = create_app()
