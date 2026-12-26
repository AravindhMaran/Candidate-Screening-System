from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base_model import Base


class ApplicationSkill(Base):
    """What was found when the user applied. Kept even if the opening changes later."""

    __tablename__ = "application_skills"

    application_id: Mapped[int] = mapped_column(
        ForeignKey("applications.id", ondelete="CASCADE"), index=True
    )
    skill_name: Mapped[str]
    is_required: Mapped[bool]
    is_found: Mapped[bool]
