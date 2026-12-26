from typing import Annotated

from fastapi import Depends, Request, status

from src.dependencies.database_dependencies import DbSession
from src.models import User
from src.repositories.user_repository import UserRepository
from src.utils.exceptions.custom_app_exception import CustomAppException
from src.utils.exceptions.error_codes import ErrorCode

SESSION_USER_ID = "user_id"


def get_current_user(request: Request, db: DbSession) -> User:
    """Load the user on every request, so deactivating someone works immediately."""
    user_id = request.session.get(SESSION_USER_ID)
    user = UserRepository(db).get(user_id, include_inactive=True) if user_id else None
    if user is None:
        request.session.clear()
        raise CustomAppException(
            status.HTTP_401_UNAUTHORIZED, ErrorCode.NOT_LOGGED_IN, "Please sign in."
        )
    if not user.is_active:
        request.session.clear()
        raise CustomAppException(
            status.HTTP_401_UNAUTHORIZED,
            ErrorCode.ACCOUNT_DEACTIVATED,
            "This account has been deactivated.",
        )
    # The audit columns record this user for anything saved during the request.
    db.info["user_id"] = user.id
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]
