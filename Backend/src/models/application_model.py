from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database.types import UTCDateTime
from src.models.application_skill_model import ApplicationSkill
from src.models.base_model import Base


class Application(Base):
    __tablename__ = "applications"
    __table_args__ = (
        UniqueConstraint("user_id", "job_opening_id"),
        CheckConstraint("match_percent BETWEEN 0 AND 100", name="match_percent"),
    )

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    job_opening_id: Mapped[int] = mapped_column(
        ForeignKey("job_openings.id", ondelete="CASCADE"), index=True
    )
    resume_id: Mapped[int] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"), index=True)
    match_percent: Mapped[int]
    is_matched: Mapped[bool]
    # The admin who let an unmatched candidate take the quiz.
    override_by: Mapped[int | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    override_at: Mapped[datetime | None] = mapped_column(UTCDateTime)

    skills: Mapped[list[ApplicationSkill]] = relationship(
        cascade="all, delete-orphan", passive_deletes=True, order_by=ApplicationSkill.id
    )

    @property
    def can_take_quiz(self) -> bool:
        return self.is_matched or self.override_at is not None
