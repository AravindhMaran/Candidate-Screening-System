from enum import StrEnum

from sqlalchemy import CheckConstraint, Text, exists, func, select
from sqlalchemy.orm import Mapped, column_property, mapped_column, relationship

from src.database.types import choice
from src.models.application_model import Application
from src.models.base_model import Base
from src.models.job_skill_model import JobSkill
from src.models.question_model import Question
from src.models.quiz_attempt_model import QuizAttempt


class OpeningStatus(StrEnum):
    DRAFT = "draft"
    OPEN = "open"
    CLOSED = "closed"


class JobOpening(Base):
    __tablename__ = "job_openings"
    __table_args__ = (
        CheckConstraint("min_match_percent BETWEEN 0 AND 100", name="min_match_percent"),
        CheckConstraint("pass_percent BETWEEN 0 AND 100", name="pass_percent"),
        CheckConstraint("time_limit_minutes > 0", name="time_limit_minutes"),
    )

    title: Mapped[str]
    description: Mapped[str] = mapped_column(Text)
    status: Mapped[OpeningStatus] = mapped_column(
        choice(OpeningStatus, "status"), default=OpeningStatus.DRAFT
    )
    min_match_percent: Mapped[int]
    pass_percent: Mapped[int]
    time_limit_minutes: Mapped[int]
    skills: Mapped[list[JobSkill]] = relationship(
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
        order_by=JobSkill.id,
    )

    @property
    def is_open(self) -> bool:
        return self.is_active and self.status == OpeningStatus.OPEN


# Worked out by the database whenever an opening is loaded. These are not stored columns.
JobOpening.question_count = column_property(
    select(func.count(Question.id))
    .where(Question.job_opening_id == JobOpening.id, Question.is_active)
    .correlate_except(Question)
    .scalar_subquery()
)
# Once anyone has started the quiz, changing its questions would make their score wrong.
JobOpening.questions_locked = column_property(
    exists()
    .where(
        Application.job_opening_id == JobOpening.id,
        QuizAttempt.application_id == Application.id,
    )
    .correlate_except(Application, QuizAttempt)
)
