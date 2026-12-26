from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, field_validator

from src.models import SkillAlias


def clean_name(value: str) -> str:
    value = " ".join(value.split())
    if not value:
        raise ValueError("A skill name cannot be empty.")
    if "," in value:
        # Resumes list skills separated by commas, so such a name would never be found.
        raise ValueError("A skill name cannot contain a comma.")
    return value


SkillName = Annotated[str, Field(max_length=100), AfterValidator(clean_name)]
Aliases = Annotated[list[SkillName], Field(max_length=50)]


class SkillResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    aliases: list[str]
    is_active: bool

    @field_validator("aliases", mode="before")
    @classmethod
    def only_the_names(cls, value: list[SkillAlias | str]) -> list[str]:
        return [item.alias if isinstance(item, SkillAlias) else item for item in value]


class SkillCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: SkillName
    aliases: Aliases = []


class SkillUpdate(BaseModel):
    """Only what is sent changes. `aliases` replaces the whole list."""

    model_config = ConfigDict(extra="forbid")

    name: SkillName | None = None
    aliases: Aliases | None = None
    is_active: bool | None = None
