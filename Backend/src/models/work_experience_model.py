from datetime import date

from sqlalchemy import ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base_model import Base


class WorkExperience(Base):
    __tablename__ = "work_experiences"

    resume_id: Mapped[int] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"), index=True)
    job_title: Mapped[str]
    company: Mapped[str | None]
    start_date: Mapped[date | None]
    end_date: Mapped[date | None]
    is_current: Mapped[bool] = mapped_column(default=False)
    description: Mapped[str | None] = mapped_column(Text)
