from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base_model import Base


class Education(Base):
    __tablename__ = "educations"

    resume_id: Mapped[int] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"), index=True)
    degree: Mapped[str]
    institution: Mapped[str | None]
    start_year: Mapped[int | None]
    end_year: Mapped[int | None]
    grade: Mapped[str | None]
