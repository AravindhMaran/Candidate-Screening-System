from fastapi import status

from src.dependencies.auth_dependencies import CurrentUser
from src.models import User, UserRole
from src.utils.exceptions.custom_app_exception import CustomAppException
from src.utils.exceptions.error_codes import ErrorCode


def require_admin(user: CurrentUser) -> User:
    if user.role != UserRole.ADMIN:
        raise CustomAppException(
            status.HTTP_403_FORBIDDEN, ErrorCode.ADMINS_ONLY, "Only admins can do this."
        )
    return user
