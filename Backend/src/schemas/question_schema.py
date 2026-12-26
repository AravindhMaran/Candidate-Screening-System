from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, StringConstraints

MAX_QUESTION_LENGTH = 2000
MAX_OPTION_LENGTH = 500


class QuestionOptionData(BaseModel):
    """Only for admins: it says which option is correct."""

    model_config = ConfigDict(from_attributes=True)

    label: Literal["A", "B", "C", "D"]
    option_text: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_OPTION_LENGTH)
    ]
    is_correct: bool


class QuestionResponse(BaseModel):
    """Only for admins."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    question_text: str
    options: list[QuestionOptionData]
    is_active: bool


def check_options(options: list[QuestionOptionData]) -> list[QuestionOptionData]:
    if [option.label for option in options] != ["A", "B", "C", "D"]:
        raise ValueError("Send options A, B, C and D, in that order.")
    if sum(option.is_correct for option in options) != 1:
        raise ValueError("Exactly one option must be correct.")
    if len({option.option_text for option in options}) != len(options):
        raise ValueError("Two options are the same.")
    return options


class QuestionUpdate(BaseModel):
    """Only what is sent changes. `options` replaces all four."""

    model_config = ConfigDict(extra="forbid")

    question_text: (
        Annotated[
            str,
            StringConstraints(strip_whitespace=True, min_length=1, max_length=MAX_QUESTION_LENGTH),
        ]
        | None
    ) = None
    options: Annotated[list[QuestionOptionData], AfterValidator(check_options)] | None = None
    is_active: bool | None = None


class RowMessage(BaseModel):
    row: int
    message: str


class PreviewOption(BaseModel):
    label: str
    option_text: str
    is_correct: bool


class PreviewQuestion(BaseModel):
    """A row as it was read. It may still have errors, so nothing is enforced here."""

    row: int
    question_text: str
    options: list[PreviewOption]


class ImportPreview(BaseModel):
    questions: list[PreviewQuestion]
    errors: list[RowMessage]
    warnings: list[RowMessage]
