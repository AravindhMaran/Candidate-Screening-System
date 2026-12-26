from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.models.base_model import Base
from src.models.skill_model import Skill


class JobSkill(Base):
    __tablename__ = "job_skills"
    __table_args__ = (UniqueConstraint("job_opening_id", "skill_id"),)

    job_opening_id: Mapped[int] = mapped_column(ForeignKey("job_openings.id", ondelete="CASCADE"))
    # No cascade: a skill cannot be permanently deleted while an opening uses it.
    skill_id: Mapped[int] = mapped_column(ForeignKey("skills.id"), index=True)
    is_required: Mapped[bool]
    skill: Mapped[Skill] = relationship(lazy="joined", innerjoin=True)

    @property
    def name(self) -> str:
        return self.skill.name
