from fastapi import status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from src.models import Application, ApplicationSkill, JobOpening, QuizStatus, User
from src.repositories.application_repository import ApplicationRepository
from src.schemas.application_schema import ApplicationResponse, NextStep
from src.services.file_check_service import read_pdf
from src.services.opening_service import OpeningService
from src.services.resume_parser_service import parse_resume
from src.services.resume_service import ResumeService
from src.services.skill_matching_service import MatchResult, WantedSkill, match_skills
from src.services.storage_service import delete_pdf, save_pdf
from src.utils.exceptions.custom_app_exception import CustomAppException
from src.utils.exceptions.error_codes import ErrorCode


class ApplicationService:
    """A candidate's own applications."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.applications = ApplicationRepository(session)
        self.resumes = ResumeService(session)

    def list_applications(self, user: User) -> list[ApplicationResponse]:
        return [_for_candidate(*row) for row in self.applications.list_for_user(user.id)]

    def get_application(self, application_id: int, user: User) -> ApplicationResponse:
        row = self.applications.get_for_user(application_id, user.id)
        if row is None:
            raise CustomAppException(
                status.HTTP_404_NOT_FOUND,
                ErrorCode.APPLICATION_NOT_FOUND,
                "Application not found.",
            )
        return _for_candidate(*row)

    def apply(
        self, opening_id: int, user: User, filename: str, content: bytes
    ) -> ApplicationResponse:
        """Check the resume, match it and save everything, or save no application at all."""
        opening = OpeningService(self.session).get_open(opening_id)
        if self.applications.has_applied(user.id, opening.id):
            raise _already_applied()
        try:
            pdf = read_pdf(filename, content)
            details = parse_resume(pdf)
        except CustomAppException as error:
            self.resumes.add_rejected(user, filename, content, error.error_code)
            self.session.commit()
            raise
        match = _match(opening, pdf.text, details.skills)

        stored_path = save_pdf(content)
        try:
            resume = self.resumes.add_accepted(
                user, filename, content, stored_path, pdf.text, details
            )
            application = self.applications.add(
                Application(
                    user_id=user.id,
                    job_opening_id=opening.id,
                    resume_id=resume.id,
                    match_percent=match.match_percent,
                    is_matched=match.is_matched,
                    skills=[
                        ApplicationSkill(
                            skill_name=skill.name,
                            is_required=skill.is_required,
                            is_found=skill.is_found,
                        )
                        for skill in match.skills
                    ],
                )
            )
            self.session.commit()
        except Exception as error:
            self.session.rollback()
            delete_pdf(stored_path)  # So the disk and the database never disagree.
            if isinstance(error, IntegrityError) and self.applications.has_applied(
                user.id, opening_id
            ):
                raise _already_applied() from None  # A double click on Apply.
            raise
        return self.get_application(application.id, user)


def _already_applied() -> CustomAppException:
    return CustomAppException(
        status.HTTP_409_CONFLICT,
        ErrorCode.ALREADY_APPLIED,
        "You have already applied for this opening.",
    )


def _match(opening: JobOpening, text: str, resume_skills: list[str]) -> MatchResult:
    wanted = [
        WantedSkill(row.name, tuple(alias.alias for alias in row.skill.aliases), row.is_required)
        for row in opening.skills
    ]
    return match_skills(wanted, text, resume_skills, opening.min_match_percent)


def _for_candidate(
    application: Application, opening: JobOpening, quiz_status: QuizStatus | None
) -> ApplicationResponse:
    if quiz_status is None:
        has_quiz = application.can_take_quiz and opening.is_open
    else:
        # Someone who has started can finish, even if the opening closes meanwhile.
        has_quiz = quiz_status == QuizStatus.IN_PROGRESS
    return ApplicationResponse(
        id=application.id,
        opening_id=opening.id,
        opening_title=opening.title,
        resume_id=application.resume_id,
        applied_at=application.created_at,
        next=NextStep.QUIZ if has_quiz else NextStep.RECEIVED,
    )
