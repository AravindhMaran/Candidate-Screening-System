from datetime import date, datetime
from typing import Annotated, Self

from pydantic import (
    BaseModel,
    BeforeValidator,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

from src.models import Achievement, ResumeSkill


class PersonalInfoData(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    full_name: str
    email: str
    phone: str
    linkedin_url: str | None = None


class WorkExperienceData(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    job_title: str
    company: str | None = None
    start_date: date | None = None
    end_date: date | None = None
    is_current: bool = False
    description: str | None = None


class EducationData(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    degree: str
    institution: str | None = None
    start_year: int | None = None
    end_year: int | None = None
    grade: str | None = None


class CertificateData(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    name: str
    issuer: str | None = None
    year: int | None = None


class ParsedResume(BaseModel):
    """Everything read from a resume in our format."""

    personal_info: PersonalInfoData
    work_experiences: list[WorkExperienceData]
    educations: list[EducationData]
    skills: list[str]
    certificates: list[CertificateData]
    achievements: list[str]


class ResumeSummary(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    original_filename: str
    created_at: datetime


class ResumeResponse(ResumeSummary):
    """What candidates see of their own resume."""

    personal_info: PersonalInfoData
    work_experiences: list[WorkExperienceData]
    educations: list[EducationData]
    skills: list[str]
    certificates: list[CertificateData]
    achievements: list[str]

    @field_validator("skills", "achievements", mode="before")
    @classmethod
    def only_the_text(cls, rows: list) -> list[str]:
        names = {ResumeSkill: "name", Achievement: "description"}
        return [getattr(row, names[type(row)]) if type(row) in names else row for row in rows]


# --- Corrections made by an admin ---


def blank_to_none(value: object) -> object:
    return None if isinstance(value, str) and not value.strip() else value


Line = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]
OptionalLine = Annotated[Line | None, BeforeValidator(blank_to_none)]
OptionalText = Annotated[
    Annotated[str, StringConstraints(strip_whitespace=True, max_length=10_000)] | None,
    BeforeValidator(blank_to_none),
]
Email = Annotated[Line, StringConstraints(pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")]
# Shown as a link, so nothing but a web address is allowed.
WebAddress = Annotated[
    Annotated[Line, StringConstraints(pattern=r"^https?://\S+$")] | None,
    BeforeValidator(blank_to_none),
]
Year = Annotated[int, Field(ge=1900, le=2100)]


class Correction(BaseModel):
    model_config = ConfigDict(extra="forbid")


class PersonalInfoInput(Correction):
    full_name: Line
    email: Email
    phone: Line
    linkedin_url: WebAddress = None


class WorkExperienceInput(Correction):
    job_title: Line
    company: OptionalLine = None
    start_date: date | None = None
    end_date: date | None = None
    is_current: bool = False
    description: OptionalText = None

    @model_validator(mode="after")
    def check_dates(self) -> Self:
        if self.is_current and self.end_date:
            raise ValueError("A current job cannot have an end date.")
        if self.start_date and self.end_date and self.end_date < self.start_date:
            raise ValueError("A job cannot end before it starts.")
        return self


class EducationInput(Correction):
    degree: Line
    institution: OptionalLine = None
    start_year: Year | None = None
    end_year: Year | None = None
    grade: OptionalLine = None

    @model_validator(mode="after")
    def check_years(self) -> Self:
        if self.start_year and self.end_year and self.end_year < self.start_year:
            raise ValueError("Education cannot end before it starts.")
        return self


class CertificateInput(Correction):
    name: Line
    issuer: OptionalLine = None
    year: Year | None = None


class ResumeUpdate(Correction):
    """Only what is sent changes. Each list replaces the whole list."""

    personal_info: PersonalInfoInput | None = None
    work_experiences: Annotated[list[WorkExperienceInput], Field(max_length=100)] | None = None
    educations: Annotated[list[EducationInput], Field(max_length=100)] | None = None
    skills: Annotated[list[Line], Field(max_length=300)] | None = None
    certificates: Annotated[list[CertificateInput], Field(max_length=100)] | None = None
    achievements: Annotated[list[Line], Field(max_length=100)] | None = None
