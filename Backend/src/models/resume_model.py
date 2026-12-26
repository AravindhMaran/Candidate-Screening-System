from enum import StrEnum

from sqlalchemy import ForeignKey, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from src.database.types import choice
from src.models.achievement_model import Achievement
from src.models.base_model import Base
from src.models.certificate_model import Certificate
from src.models.education_model import Education
from src.models.personal_info_model import PersonalInfo
from src.models.resume_skill_model import ResumeSkill
from src.models.work_experience_model import WorkExperience


class ResumeStatus(StrEnum):
    PARSED = "parsed"
    WRONG_FORMAT = "wrong_format"
    FAILED = "failed"


# These rows belong to one resume and are deleted with it.
OWNED = {"cascade": "all, delete-orphan", "passive_deletes": True}


class Resume(Base):
    __tablename__ = "resumes"

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    original_filename: Mapped[str]
    # Empty for rejected uploads: we do not keep their file or text.
    stored_path: Mapped[str | None] = mapped_column(unique=True)
    file_hash: Mapped[str]
    file_size: Mapped[int]
    status: Mapped[ResumeStatus] = mapped_column(choice(ResumeStatus, "status"))
    raw_text: Mapped[str | None] = mapped_column(Text)

    personal_info: Mapped[PersonalInfo | None] = relationship(**OWNED)
    work_experiences: Mapped[list[WorkExperience]] = relationship(
        **OWNED, order_by=WorkExperience.id
    )
    educations: Mapped[list[Education]] = relationship(**OWNED, order_by=Education.id)
    skills: Mapped[list[ResumeSkill]] = relationship(**OWNED, order_by=ResumeSkill.id)
    certificates: Mapped[list[Certificate]] = relationship(**OWNED, order_by=Certificate.id)
    achievements: Mapped[list[Achievement]] = relationship(**OWNED, order_by=Achievement.id)
