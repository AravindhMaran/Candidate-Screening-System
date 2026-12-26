from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict

from src.models import QuizEventType, QuizStatus


class QuizOption(BaseModel):
    """Never add whether it is correct, or its letter in the Excel file."""

    id: int
    option_text: str


class QuizQuestion(BaseModel):
    id: int
    question_text: str
    options: list[QuizOption]
    selected_option_id: int | None


class QuizResponse(BaseModel):
    """What candidates see. Never add the score, the pass mark or correct answers."""

    status: Literal["not_started"] | QuizStatus
    opening_title: str
    question_count: int
    # Only before starting.
    time_limit_minutes: int | None = None
    # Only while the quiz is running.
    seconds_left: int | None = None
    warning_used: bool = False
    questions: list[QuizQuestion] = []


class AnswerInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    option_id: int


class EventInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event_type: QuizEventType


class EventResult(StrEnum):
    WARNING = "warning"
    BLOCKED = "blocked"
    IGNORED = "ignored"


class EventResponse(BaseModel):
    result: EventResult
