from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints

from src.models import OpeningStatus


class OpeningSkillInput(BaseModel):
    model_config = ConfigDict(extra="forbid")

    skill_id: int
    is_required: bool


def check_no_repeats(skills: list[OpeningSkillInput]) -> list[OpeningSkillInput]:
    if len({skill.skill_id for skill in skills}) != len(skills):
        raise ValueError("The same skill is listed twice.")
    return skills


Title = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=200)]
Description = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10_000)
]
Percent = Annotated[int, Field(ge=0, le=100)]
Minutes = Annotated[int, Field(ge=1, le=300)]
Skills = Annotated[list[OpeningSkillInput], Field(max_length=100), AfterValidator(check_no_repeats)]


class OpeningCreate(BaseModel):
    """A new opening is always a draft, because it has no questions yet."""

    model_config = ConfigDict(extra="forbid")

    title: Title
    description: Description
    min_match_percent: Percent
    pass_percent: Percent
    time_limit_minutes: Minutes
    skills: Skills = []


class OpeningUpdate(BaseModel):
    """Only what is sent changes. `skills` replaces the whole list."""

    model_config = ConfigDict(extra="forbid")

    title: Title | None = None
    description: Description | None = None
    min_match_percent: Percent | None = None
    pass_percent: Percent | None = None
    time_limit_minutes: Minutes | None = None
    skills: Skills | None = None
    status: OpeningStatus | None = None
    is_active: bool | None = None


class OpeningSkillResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    skill_id: int
    name: str
    is_required: bool


class OpeningResponse(BaseModel):
    """What candidates see. Never add the pass mark, the minimum match or quiz details here:
    knowing about the quiz would tell unmatched candidates that they were not matched."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    description: str
    skills: list[OpeningSkillResponse]


class AdminOpeningResponse(OpeningResponse):
    """What admins see."""

    status: OpeningStatus
    min_match_percent: int
    pass_percent: int
    time_limit_minutes: int
    question_count: int
    questions_locked: bool
    is_active: bool
    created_at: datetime
