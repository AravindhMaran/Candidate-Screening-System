from src.models import JobOpening, OpeningStatus
from src.repositories.base_repository import BaseRepository


class OpeningRepository(BaseRepository[JobOpening]):
    model = JobOpening

    def list_newest_first(self) -> list[JobOpening]:
        """Every opening, including deleted ones."""
        statement = self.query(include_inactive=True).order_by(JobOpening.id.desc())
        return list(self.session.scalars(statement))

    def list_open(self) -> list[JobOpening]:
        statement = self.query().where(JobOpening.status == OpeningStatus.OPEN)
        return list(self.session.scalars(statement.order_by(JobOpening.id.desc())))

    def get_open(self, opening_id: int) -> JobOpening | None:
        statement = self.query().where(
            JobOpening.id == opening_id, JobOpening.status == OpeningStatus.OPEN
        )
        return self.session.scalar(statement)
