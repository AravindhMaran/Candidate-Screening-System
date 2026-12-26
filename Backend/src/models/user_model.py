from datetime import datetime
from enum import StrEnum

from sqlalchemy.orm import Mapped, mapped_column, validates

from src.database.types import UTCDateTime, choice
from src.models.base_model import Base


class UserRole(StrEnum):
    USER = "user"
    ADMIN = "admin"


class User(Base):
    __tablename__ = "users"
    # Never reuse the id of a deleted user, or an old login could open someone else's account.
    __table_args__ = {"sqlite_autoincrement": True}

    email: Mapped[str] = mapped_column(unique=True)
    google_id: Mapped[str | None] = mapped_column(unique=True)
    full_name: Mapped[str]
    role: Mapped[UserRole] = mapped_column(choice(UserRole, "role"), default=UserRole.USER)
    last_login_at: Mapped[datetime | None] = mapped_column(UTCDateTime)

    @validates("email")
    def normalise_email(self, key: str, value: str) -> str:
        return value.strip().lower()
