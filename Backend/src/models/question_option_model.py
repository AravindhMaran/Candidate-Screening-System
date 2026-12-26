from sqlalchemy import CheckConstraint, ForeignKey, Index, Text, UniqueConstraint, text
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base_model import Base


class QuestionOption(Base):
    __tablename__ = "question_options"
    __table_args__ = (
        UniqueConstraint("question_id", "label"),
        CheckConstraint("label IN ('A', 'B', 'C', 'D')", name="label"),
        Index(
            "uq_question_options_one_correct",
            "question_id",
            unique=True,
            sqlite_where=text("is_correct = 1"),
        ),
    )

    question_id: Mapped[int] = mapped_column(ForeignKey("questions.id", ondelete="CASCADE"))
    label: Mapped[str]
    option_text: Mapped[str] = mapped_column(Text)
    is_correct: Mapped[bool]
