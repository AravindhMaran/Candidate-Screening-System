from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base_model import Base
from src.models.skill_alias_model import SkillAlias


class Skill(Base):
    __tablename__ = "skills"

    # NOCASE: "python" and "Python" are the same skill.
    name: Mapped[str] = mapped_column(String(collation="NOCASE"), unique=True)
    aliases: Mapped[list[SkillAlias]] = relationship(
        cascade="all, delete-orphan",
        passive_deletes=True,
        lazy="selectin",
        order_by=SkillAlias.id,
    )
