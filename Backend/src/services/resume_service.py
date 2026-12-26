import hashlib
from pathlib import Path

from fastapi import status
from sqlalchemy.orm import Session

from src.models import (
    Achievement,
    Certificate,
    Education,
    PersonalInfo,
    Resume,
    ResumeSkill,
    ResumeStatus,
    User,
    WorkExperience,
)
from src.repositories.resume_repository import ResumeRepository
from src.repositories.skill_repository import SkillRepository
from src.schemas.resume_schema import ParsedResume, ResumeUpdate
from src.services.storage_service import delete_pdf, find_pdf
from src.utils.exceptions.custom_app_exception import CustomAppException
from src.utils.exceptions.error_codes import ErrorCode


class ResumeService:
    """Candidates can reach their own resumes only, and admins can reach every resume."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.resumes = ResumeRepository(session)

    def list_resumes(self, user: User) -> list[Resume]:
        return self.resumes.list_accepted(user.id)

    def get_resume(self, resume_id: int, user: User) -> Resume:
        return self._found(self.resumes.get_accepted(resume_id, user.id))

    def get_file(self, resume_id: int, user: User) -> tuple[Path, str]:
        """Where the PDF is, and the name the candidate gave it."""
        return self._file(self.get_resume(resume_id, user))

    def delete_resume(self, resume_id: int, user: User) -> None:
        resume = self.get_resume(resume_id, user)
        self._check_unused(resume, "You have applied with this resume, so it cannot be deleted.")
        self.resumes.soft_delete(resume)
        self.session.commit()

    # --- For admins ---

    def get_any_file(self, resume_id: int) -> tuple[Path, str]:
        return self._file(self._get_any(resume_id))

    def correct_resume(self, resume_id: int, changes: ResumeUpdate) -> Resume:
        """Change the details we read. This never changes the match result."""
        resume = self._get_any(resume_id)
        if changes.personal_info is not None:
            for field, value in changes.personal_info.model_dump().items():
                setattr(resume.personal_info, field, value)
        if changes.work_experiences is not None:
            resume.work_experiences = [
                WorkExperience(**row.model_dump()) for row in changes.work_experiences
            ]
        if changes.educations is not None:
            resume.educations = [Education(**row.model_dump()) for row in changes.educations]
        if changes.skills is not None:
            resume.skills = self._skill_rows(changes.skills)
        if changes.certificates is not None:
            resume.certificates = [Certificate(**row.model_dump()) for row in changes.certificates]
        if changes.achievements is not None:
            resume.achievements = [Achievement(description=text) for text in changes.achievements]
        self.session.commit()
        return resume

    def delete_any(self, resume_id: int, *, permanent: bool) -> None:
        resume = self._get_any(resume_id)
        # Otherwise the application and its quiz result would disappear with it.
        self._check_unused(
            resume, "This resume belongs to an application. Delete the application instead."
        )
        if permanent:
            stored_paths = self.remove_unused([resume.id])
            self.session.commit()
            for stored_path in stored_paths:
                delete_pdf(stored_path)
        else:
            self.resumes.soft_delete(resume)
            self.session.commit()

    def remove_unused(self, resume_ids: list[int]) -> list[str]:
        """Remove these resumes for good, unless an application still uses them.

        Does not commit. Delete the files it returns once the change is saved, so a failure
        cannot lose a file that is still needed.
        """
        stored_paths = []
        for resume_id in resume_ids:
            resume = self.resumes.get(resume_id, include_inactive=True)
            if resume is None or self.resumes.is_used(resume_id):
                continue
            if resume.stored_path:
                stored_paths.append(resume.stored_path)
            self.resumes.hard_delete(resume)
        return stored_paths

    # --- Shared ---

    def _get_any(self, resume_id: int) -> Resume:
        """Rejected uploads are left out, because nothing was kept from them."""
        resume = self.resumes.get(resume_id, include_inactive=True)
        is_accepted = resume is not None and resume.status == ResumeStatus.PARSED
        return self._found(resume if is_accepted else None)

    def _file(self, resume: Resume) -> tuple[Path, str]:
        return self._found(find_pdf(resume.stored_path)), resume.original_filename

    def _check_unused(self, resume: Resume, message: str) -> None:
        if self.resumes.is_used(resume.id):
            raise CustomAppException(status.HTTP_409_CONFLICT, ErrorCode.RESUME_IN_USE, message)

    def _skill_rows(self, names: list[str]) -> list[ResumeSkill]:
        skill_ids = SkillRepository(self.session).ids_by_name()
        unique = {name.lower(): name for name in reversed(names)}  # Keeps the first spelling.
        return [
            ResumeSkill(name=name, skill_id=skill_ids.get(key))
            for key, name in reversed(unique.items())
        ]

    def _found[T](self, value: T | None) -> T:
        if value is None:
            raise CustomAppException(
                status.HTTP_404_NOT_FOUND, ErrorCode.RESUME_NOT_FOUND, "Resume not found."
            )
        return value

    # --- Used when applying. These do not commit. ---

    def add_accepted(
        self,
        user: User,
        filename: str,
        content: bytes,
        stored_path: str,
        text: str,
        details: ParsedResume,
    ) -> Resume:
        return self.resumes.add(
            Resume(
                **self._file_details(user, filename, content),
                status=ResumeStatus.PARSED,
                stored_path=stored_path,
                raw_text=text,
                personal_info=PersonalInfo(**details.personal_info.model_dump()),
                work_experiences=[
                    WorkExperience(**row.model_dump()) for row in details.work_experiences
                ],
                educations=[Education(**row.model_dump()) for row in details.educations],
                skills=self._skill_rows(details.skills),
                certificates=[Certificate(**row.model_dump()) for row in details.certificates],
                achievements=[Achievement(description=text) for text in details.achievements],
            )
        )

    def add_rejected(
        self, user: User, filename: str, content: bytes, error_code: ErrorCode
    ) -> Resume:
        """Record that an upload failed, without keeping its file or text."""
        is_wrong_format = error_code == ErrorCode.RESUME_WRONG_FORMAT
        return self.resumes.add(
            Resume(
                **self._file_details(user, filename, content),
                status=ResumeStatus.WRONG_FORMAT if is_wrong_format else ResumeStatus.FAILED,
            )
        )

    def _file_details(self, user: User, filename: str, content: bytes) -> dict:
        # Browsers may send a full path. Keep the name only, without control characters.
        name = filename.replace("\\", "/").rsplit("/", 1)[-1]
        name = "".join(character for character in name if character.isprintable())
        return {
            "user_id": user.id,
            "original_filename": name[-200:] or "resume.pdf",
            "file_hash": hashlib.sha256(content).hexdigest(),
            "file_size": len(content),
        }
