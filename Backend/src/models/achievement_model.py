from sqlalchemy import ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base_model import Base


class Achievement(Base):
    __tablename__ = "achievements"

    resume_id: Mapped[int] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"), index=True)
    description: Mapped[str] = mapped_column(Text)
