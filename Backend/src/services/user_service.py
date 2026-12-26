from fastapi import status
from sqlalchemy.orm import Session

from src.models import User
from src.repositories.resume_repository import ResumeRepository
from src.repositories.user_repository import UserRepository
from src.schemas.user_schema import UserUpdate
from src.services.storage_service import delete_pdf
from src.utils.exceptions.custom_app_exception import CustomAppException
from src.utils.exceptions.error_codes import ErrorCode


class UserService:
    """User management for admins."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.users = UserRepository(session)

    def list_users(self) -> list[User]:
        return self.users.list_all(include_inactive=True)

    def get_user(self, user_id: int) -> User:
        user = self.users.get(user_id, include_inactive=True)
        if user is None:
            raise CustomAppException(
                status.HTTP_404_NOT_FOUND, ErrorCode.USER_NOT_FOUND, "User not found."
            )
        return user

    def update_user(self, user_id: int, changes: UserUpdate, admin: User) -> User:
        user = self._get_other_user(user_id, admin)
        if changes.role is not None:
            user.role = changes.role
        if changes.is_active is not None:
            user.is_active = changes.is_active
        self.session.commit()
        return user

    def delete_user(self, user_id: int, admin: User, *, permanent: bool) -> None:
        user = self._get_other_user(user_id, admin)
        if not permanent:
            self.users.soft_delete(user)
            self.session.commit()
            return
        pdfs = ResumeRepository(self.session).stored_paths(user.id)
        self.users.hard_delete(user)
        self.session.commit()
        # Only once the database change is saved, so a failure cannot lose files still in use.
        for stored_path in pdfs:
            delete_pdf(stored_path)

    def _get_other_user(self, user_id: int, admin: User) -> User:
        user = self.get_user(user_id)
        if user.id == admin.id:
            # This also means there is always at least one admin left.
            raise CustomAppException(
                status.HTTP_409_CONFLICT,
                ErrorCode.CANNOT_CHANGE_SELF,
                "You cannot change or delete your own account.",
            )
        return user
