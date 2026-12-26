from sqlalchemy import exists, select

from src.models import Application, Resume, ResumeStatus
from src.repositories.base_repository import BaseRepository


class ResumeRepository(BaseRepository[Resume]):
    model = Resume

    def list_accepted(self, user_id: int) -> list[Resume]:
        statement = self.query().where(
            Resume.user_id == user_id, Resume.status == ResumeStatus.PARSED
        )
        return list(self.session.scalars(statement.order_by(Resume.id.desc())))

    def get_accepted(self, resume_id: int, user_id: int) -> Resume | None:
        """Only if it belongs to this user."""
        statement = self.query().where(
            Resume.id == resume_id,
            Resume.user_id == user_id,
            Resume.status == ResumeStatus.PARSED,
        )
        return self.session.scalar(statement)

    def is_used(self, resume_id: int) -> bool:
        """Whether any application uses it, including deleted ones, which can be restored."""
        statement = select(exists().where(Application.resume_id == resume_id))
        return bool(self.session.scalar(statement))

    def stored_paths(self, user_id: int) -> list[str]:
        statement = select(Resume.stored_path).where(
            Resume.user_id == user_id, Resume.stored_path.is_not(None)
        )
        return list(self.session.scalars(statement))
