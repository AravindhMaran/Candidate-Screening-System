from enum import StrEnum

from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from src.database.types import choice
from src.models.base_model import Base


class QuizEventType(StrEnum):
    LEFT_PAGE = "left_page"
    RIGHT_CLICK = "right_click"
    COPY_PASTE = "copy_paste"


class QuizEvent(Base):
    """A rule break. The first gives a warning and the second blocks the quiz."""

    __tablename__ = "quiz_events"

    quiz_attempt_id: Mapped[int] = mapped_column(
        ForeignKey("quiz_attempts.id", ondelete="CASCADE"), index=True
    )
    event_type: Mapped[QuizEventType] = mapped_column(choice(QuizEventType, "event_type"))
