from fastapi import status
from sqlalchemy.orm import Session

from src.models import Application, OpeningStatus, Question, QuizAnswer, QuizAttempt, User
from src.repositories.application_repository import ApplicationRepository, CandidateRow
from src.repositories.quiz_repository import QuizRepository
from src.repositories.resume_repository import ResumeRepository
from src.repositories.user_repository import UserRepository
from src.schemas.candidate_schema import (
    AnswerOption,
    AnswerReview,
    CandidateDetails,
    CandidateSummary,
    OpeningTotals,
    QuizReview,
    RuleBreak,
    SkillCheck,
    StatsResponse,
)
from src.schemas.resume_schema import ResumeResponse
from src.services.opening_service import OpeningService
from src.services.quiz_service import QuizService
from src.services.resume_service import ResumeService
from src.services.storage_service import delete_pdf
from src.utils import clock
from src.utils.exceptions.custom_app_exception import CustomAppException
from src.utils.exceptions.error_codes import ErrorCode


class CandidateService:
    """Everything admins see and do with applications."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.applications = ApplicationRepository(session)
        self.quizzes = QuizRepository(session)

    def list_candidates(self, opening_id: int, matched: bool | None) -> list[CandidateSummary]:
        OpeningService(self.session).get_opening(opening_id)
        QuizService(self.session).end_all_overdue()
        rows = self.applications.list_for_opening(opening_id, matched)
        return [CandidateSummary(**_summary(row)) for row in rows]

    def get_candidate(self, application_id: int) -> CandidateDetails:
        QuizService(self.session).end_all_overdue()
        row = self._get_row(application_id)
        application, opening, _, _, attempt, _ = row
        allowed_by = application.override_by and UserRepository(self.session).get(
            application.override_by, include_inactive=True
        )
        resume = ResumeRepository(self.session).get(application.resume_id, include_inactive=True)
        return CandidateDetails(
            **_summary(row),
            opening_id=opening.id,
            opening_title=opening.title,
            min_match_percent=opening.min_match_percent,
            pass_percent=opening.pass_percent,
            skills=[SkillCheck.model_validate(skill) for skill in application.skills],
            allowed_by=allowed_by.full_name if allowed_by else None,
            allowed_at=application.override_at,
            quiz=self._review(attempt) if attempt else None,
            resume=ResumeResponse.model_validate(resume),
        )

    def allow_quiz(self, application_id: int, admin: User) -> CandidateDetails:
        """Let an unmatched candidate take the quiz. Doing it twice changes nothing."""
        application = self._get_row(application_id)[0]
        if not application.is_active:
            raise _not_found()
        if not application.can_take_quiz:
            application.override_by = admin.id
            application.override_at = clock.now()
            self.session.commit()
        return self.get_candidate(application_id)

    def delete_application(self, application_id: int, *, permanent: bool) -> None:
        """A permanent delete also removes the resume, and lets the candidate apply again."""
        application: Application = self._get_row(application_id)[0]
        if not permanent:
            self.applications.soft_delete(application)
            self.session.commit()
            return
        resume_id = application.resume_id
        self.applications.hard_delete(application)
        stored_paths = ResumeService(self.session).remove_unused([resume_id])
        self.session.commit()
        for stored_path in stored_paths:
            delete_pdf(stored_path)

    def get_stats(self) -> StatsResponse:
        QuizService(self.session).end_all_overdue()
        openings = [
            OpeningTotals.model_validate(row) for row in self.applications.count_by_opening()
        ]
        totals = {
            name: sum(getattr(opening, name) for opening in openings)
            for name in ("applications", "matched", "finished", "passed", "blocked")
        }
        return StatsResponse(
            open_openings=sum(opening.status == OpeningStatus.OPEN for opening in openings),
            **totals,
            openings=openings,
        )

    def _get_row(self, application_id: int) -> CandidateRow:
        row = self.applications.get_candidate(application_id)
        if row is None:
            raise _not_found()
        return row

    def _review(self, attempt: QuizAttempt) -> QuizReview:
        return QuizReview(
            started_at=attempt.started_at,
            ended_at=attempt.submitted_at,
            answers=[
                _review_answer(answer, question)
                for answer, question in self.quizzes.answers_with_questions(attempt.id)
            ],
            rule_breaks=[
                RuleBreak.model_validate(event) for event in self.quizzes.list_events(attempt.id)
            ],
        )


def _not_found() -> CustomAppException:
    return CustomAppException(
        status.HTTP_404_NOT_FOUND, ErrorCode.APPLICATION_NOT_FOUND, "Application not found."
    )


def _summary(row: CandidateRow) -> dict:
    application, _, user, resume_name, attempt, has_passed = row
    return {
        "id": application.id,
        "full_name": resume_name or user.full_name,
        "email": user.email,
        "applied_at": application.created_at,
        "match_percent": application.match_percent,
        "is_matched": application.is_matched,
        "can_take_quiz": application.can_take_quiz,
        "quiz_status": attempt.status if attempt else None,
        "score": attempt.score if attempt else None,
        "total_questions": attempt.total_questions if attempt else None,
        "has_passed": has_passed,
        "is_active": application.is_active,
    }


def _review_answer(answer: QuizAnswer, question: Question) -> AnswerReview:
    options = {option.id: option for option in question.options}
    return AnswerReview(
        question_text=question.question_text,
        options=[
            AnswerOption(
                option_text=options[option_id].option_text,
                is_correct=options[option_id].is_correct,
                is_selected=option_id == answer.option_id,
            )
            for option_id in answer.option_order
        ],
    )
