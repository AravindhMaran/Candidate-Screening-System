from sqlalchemy import ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base_model import Base
from src.models.question_option_model import QuestionOption


class Question(Base):
    __tablename__ = "questions"

    job_opening_id: Mapped[int] = mapped_column(
        ForeignKey("job_openings.id", ondelete="CASCADE"), index=True
    )
    question_text: Mapped[str] = mapped_column(Text)
    position: Mapped[int]
    options: Mapped[list[QuestionOption]] = relationship(
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
        order_by=QuestionOption.label,
    )
