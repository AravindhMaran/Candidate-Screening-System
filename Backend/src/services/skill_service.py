from fastapi import status
from sqlalchemy.orm import Session

from src.models import Skill, SkillAlias
from src.repositories.skill_repository import SkillRepository
from src.schemas.skill_schema import SkillCreate, SkillUpdate
from src.utils.exceptions.custom_app_exception import CustomAppException
from src.utils.exceptions.error_codes import ErrorCode


class SkillService:
    """The skills list, for admins."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.skills = SkillRepository(session)

    def list_skills(self) -> list[Skill]:
        return self.skills.list_by_name()

    def create_skill(self, details: SkillCreate) -> Skill:
        skill = Skill()
        self._set_names(skill, details.name, details.aliases)
        self.skills.add(skill)
        self.session.commit()
        return skill

    def update_skill(self, skill_id: int, changes: SkillUpdate) -> Skill:
        skill = self._get_skill(skill_id)
        if changes.name is not None or changes.aliases is not None:
            name = skill.name if changes.name is None else changes.name
            aliases = changes.aliases
            if aliases is None:
                aliases = [row.alias for row in skill.aliases]
            self._set_names(skill, name, aliases)
        if changes.is_active is False:
            self._check_not_in_use(skill)
        if changes.is_active is not None:
            skill.is_active = changes.is_active
        self.session.commit()
        return skill

    def delete_skill(self, skill_id: int, *, permanent: bool) -> None:
        skill = self._get_skill(skill_id)
        self._check_not_in_use(skill)
        if permanent:
            self.skills.hard_delete(skill)
        else:
            self.skills.soft_delete(skill)
        self.session.commit()

    def _get_skill(self, skill_id: int) -> Skill:
        skill = self.skills.get(skill_id, include_inactive=True)
        if skill is None:
            raise CustomAppException(
                status.HTTP_404_NOT_FOUND, ErrorCode.SKILL_NOT_FOUND, "Skill not found."
            )
        return skill

    def _set_names(self, skill: Skill, name: str, aliases: list[str]) -> None:
        # Drop repeats, ignoring letter case, and other names that equal the skill's own name.
        wanted: dict[str, str] = {}
        for alias in aliases:
            if alias.lower() != name.lower():
                wanted.setdefault(alias.lower(), alias)
        # Every name must lead to one skill, or matching a resume would be ambiguous.
        other = self.skills.find_by_any_name([name, *wanted.values()], except_id=skill.id)
        if other is not None:
            hint = "" if other.is_active else " It is deleted, but you can restore it."
            raise CustomAppException(
                status.HTTP_409_CONFLICT,
                ErrorCode.SKILL_NAME_TAKEN,
                f"One of these names is already used by the skill {other.name}.{hint}",
            )
        skill.name = name
        existing = {row.alias.lower(): row for row in skill.aliases}
        rows = []
        for key, alias in wanted.items():
            row = existing.get(key) or SkillAlias()
            row.alias = alias
            rows.append(row)
        skill.aliases = rows

    def _check_not_in_use(self, skill: Skill) -> None:
        count = self.skills.count_openings(skill.id)
        if count:
            openings = "1 job opening" if count == 1 else f"{count} job openings"
            raise CustomAppException(
                status.HTTP_409_CONFLICT,
                ErrorCode.SKILL_IN_USE,
                f"{skill.name} is used by {openings}, including any deleted ones. "
                "Remove it from there first.",
            )
