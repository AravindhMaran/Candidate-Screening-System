from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel


class NextStep(StrEnum):
    """All a candidate is told. "received" covers both not matched and quiz finished."""

    QUIZ = "quiz"
    RECEIVED = "received"


class ApplicationResponse(BaseModel):
    """What candidates see. Never add the match result, the score or why a quiz is not offered."""

    id: int
    opening_id: int
    opening_title: str
    resume_id: int
    applied_at: datetime
    next: NextStep
