from fastapi import status
from sqlalchemy.orm import Session

from src.models import JobOpening, JobSkill, OpeningStatus
from src.repositories.application_repository import ApplicationRepository
from src.repositories.opening_repository import OpeningRepository
from src.repositories.skill_repository import SkillRepository
from src.schemas.opening_schema import OpeningCreate, OpeningSkillInput, OpeningUpdate
from src.services.resume_service import ResumeService
from src.services.storage_service import delete_pdf
from src.utils.exceptions.custom_app_exception import CustomAppException
from src.utils.exceptions.error_codes import ErrorCode


class OpeningService:
    def __init__(self, session: Session) -> None:
        self.session = session
        self.openings = OpeningRepository(session)
        self.skills = SkillRepository(session)

    # --- For candidates: open openings only ---

    def list_open(self) -> list[JobOpening]:
        return self.openings.list_open()

    def get_open(self, opening_id: int) -> JobOpening:
        return self._found(self.openings.get_open(opening_id))

    # --- For admins ---

    def list_openings(self) -> list[JobOpening]:
        return self.openings.list_newest_first()

    def get_opening(self, opening_id: int) -> JobOpening:
        return self._found(self.openings.get(opening_id, include_inactive=True))

    def create_opening(self, details: OpeningCreate) -> JobOpening:
        opening = JobOpening(**details.model_dump(exclude={"skills"}))
        self._set_skills(opening, details.skills)
        self.openings.add(opening)
        self.session.commit()
        return opening

    def update_opening(self, opening_id: int, changes: OpeningUpdate) -> JobOpening:
        opening = self.get_opening(opening_id)
        for field, value in changes.model_dump(exclude={"skills"}, exclude_none=True).items():
            setattr(opening, field, value)
        if changes.skills is not None:
            self._set_skills(opening, changes.skills)
        # Checked on every change, so an open opening cannot lose its last skill either.
        if opening.status == OpeningStatus.OPEN:
            self._check_ready(opening)
        self.session.commit()
        return opening

    def delete_opening(self, opening_id: int, *, permanent: bool) -> None:
        opening = self.get_opening(opening_id)
        if not permanent:
            self.openings.soft_delete(opening)
            self.session.commit()
            return
        resume_ids = ApplicationRepository(self.session).resume_ids(opening.id)
        self.openings.hard_delete(opening)
        stored_paths = ResumeService(self.session).remove_unused(resume_ids)
        self.session.commit()
        for stored_path in stored_paths:
            delete_pdf(stored_path)

    def _found(self, opening: JobOpening | None) -> JobOpening:
        if opening is None:
            raise CustomAppException(
                status.HTTP_404_NOT_FOUND, ErrorCode.OPENING_NOT_FOUND, "Job opening not found."
            )
        return opening

    def _set_skills(self, opening: JobOpening, wanted: list[OpeningSkillInput]) -> None:
        with self.session.no_autoflush:
            found = {
                skill.id: skill
                for skill in self.skills.find_active({item.skill_id for item in wanted})
            }
        if len(found) != len(wanted):
            raise CustomAppException(
                status.HTTP_404_NOT_FOUND,
                ErrorCode.SKILL_NOT_FOUND,
                "One of the chosen skills no longer exists. Refresh the page and try again.",
            )
        existing = {row.skill_id: row for row in opening.skills}
        rows = []
        for item in wanted:
            row = existing.get(item.skill_id) or JobSkill(
                skill_id=item.skill_id, skill=found[item.skill_id]
            )
            row.is_required = item.is_required
            rows.append(row)
        opening.skills = rows

    def _check_ready(self, opening: JobOpening) -> None:
        missing = []
        if not opening.skills:
            missing.append("one skill")
        if not opening.question_count:
            missing.append("one question")
        if missing:
            raise CustomAppException(
                status.HTTP_409_CONFLICT,
                ErrorCode.OPENING_NOT_READY,
                f"An open job opening needs at least {' and '.join(missing)}.",
            )
