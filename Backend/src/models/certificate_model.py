from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base_model import Base


class Certificate(Base):
    __tablename__ = "certificates"

    resume_id: Mapped[int] = mapped_column(ForeignKey("resumes.id", ondelete="CASCADE"), index=True)
    name: Mapped[str]
    issuer: Mapped[str | None]
    year: Mapped[int | None]
