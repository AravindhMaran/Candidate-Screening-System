from sqlalchemy import JSON, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base_model import Base


class QuizAnswer(Base):
    """One row per question, created with the shuffled order when the quiz starts."""

    __tablename__ = "quiz_answers"
    __table_args__ = (UniqueConstraint("quiz_attempt_id", "question_id"),)

    quiz_attempt_id: Mapped[int] = mapped_column(ForeignKey("quiz_attempts.id", ondelete="CASCADE"))
    # No cascade: a question or option used in a quiz cannot be permanently deleted on its own.
    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id"), index=True)
    option_id: Mapped[int | None] = mapped_column(ForeignKey("question_options.id"), index=True)
    position: Mapped[int]
    option_order: Mapped[list[int]] = mapped_column(JSON)
