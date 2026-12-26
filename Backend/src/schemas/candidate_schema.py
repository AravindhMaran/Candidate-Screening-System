"""Only for admins. None of this may ever be sent to a candidate."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from src.models import OpeningStatus, QuizEventType, QuizStatus
from src.schemas.resume_schema import ResumeResponse


class CandidateSummary(BaseModel):
    id: int
    # The name in the resume, and the email they signed in with.
    full_name: str
    email: str
    applied_at: datetime
    match_percent: int
    is_matched: bool
    # Matched, or allowed by an admin.
    can_take_quiz: bool
    # Empty until they start.
    quiz_status: QuizStatus | None
    # Empty until the quiz ends.
    score: int | None
    total_questions: int | None
    has_passed: bool | None
    is_active: bool


class SkillCheck(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    skill_name: str
    is_required: bool
    is_found: bool


class AnswerOption(BaseModel):
    option_text: str
    is_correct: bool
    is_selected: bool


class AnswerReview(BaseModel):
    question_text: str
    options: list[AnswerOption]


class RuleBreak(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    event_type: QuizEventType
    created_at: datetime


class QuizReview(BaseModel):
    started_at: datetime
    ended_at: datetime | None
    # In the order the candidate saw them.
    answers: list[AnswerReview]
    rule_breaks: list[RuleBreak]


class CandidateDetails(CandidateSummary):
    opening_id: int
    opening_title: str
    min_match_percent: int
    pass_percent: int
    skills: list[SkillCheck]
    allowed_by: str | None
    allowed_at: datetime | None
    quiz: QuizReview | None
    resume: ResumeResponse


class OpeningTotals(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    status: OpeningStatus
    applications: int
    matched: int
    finished: int
    passed: int
    blocked: int


class StatsResponse(BaseModel):
    open_openings: int
    applications: int
    matched: int
    finished: int
    passed: int
    blocked: int
    openings: list[OpeningTotals]
