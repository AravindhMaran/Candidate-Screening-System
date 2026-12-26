from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base_model import Base


class PersonalInfo(Base):
    __tablename__ = "personal_info"

    resume_id: Mapped[int] = mapped_column(
        ForeignKey("resumes.id", ondelete="CASCADE"), unique=True
    )
    full_name: Mapped[str]
    email: Mapped[str]
    phone: Mapped[str]
    linkedin_url: Mapped[str | None]
