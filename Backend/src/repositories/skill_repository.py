from sqlalchemy import func, select

from src.models import JobSkill, Skill, SkillAlias
from src.repositories.base_repository import BaseRepository


class SkillRepository(BaseRepository[Skill]):
    model = Skill

    def list_by_name(self) -> list[Skill]:
        """Every skill, including deleted ones."""
        return list(self.session.scalars(self.query(include_inactive=True).order_by(Skill.name)))

    def find_active(self, skill_ids: set[int]) -> list[Skill]:
        return list(self.session.scalars(self.query().where(Skill.id.in_(skill_ids))))

    def find_by_any_name(self, names: list[str], *, except_id: int | None) -> Skill | None:
        """Another skill that already uses one of these as its name or other name."""
        alias_owners = select(SkillAlias.skill_id).where(SkillAlias.alias.in_(names))
        statement = self.query(include_inactive=True).where(
            Skill.name.in_(names) | Skill.id.in_(alias_owners)
        )
        if except_id is not None:
            statement = statement.where(Skill.id != except_id)
        return self.session.scalars(statement.limit(1)).first()

    def ids_by_name(self) -> dict[str, int]:
        """Every active skill's id, by its name and other names in lower case."""
        ids = {}
        for skill in self.session.scalars(self.query()):
            for name in (skill.name, *(row.alias for row in skill.aliases)):
                ids[name.lower()] = skill.id
        return ids

    def count_openings(self, skill_id: int) -> int:
        """How many openings use this skill, including deleted ones, which can be restored."""
        statement = select(func.count(JobSkill.id)).where(JobSkill.skill_id == skill_id)
        return self.session.scalar(statement) or 0
