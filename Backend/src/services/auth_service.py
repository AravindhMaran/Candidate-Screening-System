from collections.abc import Mapping
from datetime import UTC, datetime
from typing import Any

from fastapi import status
from sqlalchemy.orm import Session

from src.models import User
from src.repositories.user_repository import UserRepository
from src.utils.exceptions.custom_app_exception import CustomAppException
from src.utils.exceptions.error_codes import ErrorCode


class AuthService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.users = UserRepository(session)

    def sign_in(self, google_user: Mapping[str, Any]) -> User:
        """Find or create the user Google has identified."""
        if google_user.get("email_verified") is not True:
            raise CustomAppException(
                status.HTTP_403_FORBIDDEN,
                ErrorCode.EMAIL_NOT_VERIFIED,
                "Your Google email address is not verified.",
            )
        google_id, email = google_user["sub"], google_user["email"]
        user = self.users.get_by_google_id(google_id, include_inactive=True)
        if user is None:
            user = self.users.get_by_email(email, include_inactive=True)
            if user and user.google_id:
                # The address now belongs to a different Google account.
                raise CustomAppException(
                    status.HTTP_403_FORBIDDEN,
                    ErrorCode.LOGIN_FAILED,
                    "This email address is linked to another Google account.",
                )
        if user and not user.is_active:
            raise CustomAppException(
                status.HTTP_403_FORBIDDEN,
                ErrorCode.ACCOUNT_DEACTIVATED,
                "This account has been deactivated.",
            )
        if user is None:
            user = self.users.create(User(email=email, full_name=google_user.get("name") or email))
        self.session.info["user_id"] = user.id
        user.google_id = google_id
        user.last_login_at = datetime.now(UTC)
        self.session.commit()
        return user
