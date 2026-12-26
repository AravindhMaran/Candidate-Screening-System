from src.models import User
from src.repositories.base_repository import BaseRepository


class UserRepository(BaseRepository[User]):
    model = User

    def get_by_email(self, email: str, *, include_inactive: bool = False) -> User | None:
        statement = self.query(include_inactive=include_inactive)
        return self.session.scalar(statement.where(User.email == email.strip().lower()))

    def get_by_google_id(self, google_id: str, *, include_inactive: bool = False) -> User | None:
        statement = self.query(include_inactive=include_inactive)
        return self.session.scalar(statement.where(User.google_id == google_id))

    def create(self, user: User) -> User:
        """Add a user who is recorded as having created their own account."""
        self.add(user)
        acting_user_id = self.session.info.get("user_id")
        self.session.info["user_id"] = user.id
        try:
            user.created_by = user.id
            self.session.flush()
        finally:
            self.session.info["user_id"] = acting_user_id
        return user
