import math
from datetime import datetime, timedelta
from random import SystemRandom

from fastapi import status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from src.models import (
    Application,
    JobOpening,
    Question,
    QuizAnswer,
    QuizAttempt,
    QuizEvent,
    QuizEventType,
    QuizStatus,
    User,
)
from src.repositories.application_repository import ApplicationRepository
from src.repositories.question_repository import QuestionRepository
from src.repositories.quiz_repository import QuizRepository, is_running
from src.schemas.quiz_schema import EventResult, QuizOption, QuizQuestion, QuizResponse
from src.utils import clock
from src.utils.exceptions.custom_app_exception import CustomAppException
from src.utils.exceptions.error_codes import ErrorCode

SAME_ACTION = timedelta(seconds=2)
random = SystemRandom()


class QuizService:
    """A candidate's own quiz. The backend decides the order, the time and the score."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.applications = ApplicationRepository(session)
        self.questions = QuestionRepository(session)
        self.quizzes = QuizRepository(session)

    def get_quiz(self, application_id: int, user: User) -> QuizResponse:
        application, opening = self._get_application(application_id, user)
        attempt = self._get_attempt(application)
        if attempt is None:
            self._check_can_start(application, opening)
            return QuizResponse(
                status="not_started",
                opening_title=opening.title,
                question_count=opening.question_count,
                time_limit_minutes=opening.time_limit_minutes,
            )
        return self._show(attempt, opening)

    def start(self, application_id: int, user: User) -> QuizResponse:
        """Shuffle once and start the timer. Starting again returns the same quiz."""
        application, opening = self._get_application(application_id, user)
        attempt = self._get_attempt(application)
        if attempt is None:
            self._check_can_start(application, opening)
            try:
                attempt = self._create_attempt(application, opening)
                self.session.commit()
            except IntegrityError:
                # A double click on Start. The other request created the quiz.
                self.session.rollback()
                attempt = self.quizzes.get_by_application(application_id)
                if attempt is None:
                    raise
        return self._show(attempt, opening)

    def save_answer(
        self, application_id: int, question_id: int, option_id: int, user: User
    ) -> None:
        attempt = self._change_attempt(application_id, user)
        self._check_running(attempt)
        answer = self.quizzes.get_answer(attempt.id, question_id)
        if answer is None:
            raise CustomAppException(
                status.HTTP_404_NOT_FOUND,
                ErrorCode.QUESTION_NOT_FOUND,
                "This question is not in your quiz.",
            )
        if option_id not in answer.option_order:
            raise CustomAppException(
                status.HTTP_404_NOT_FOUND,
                ErrorCode.OPTION_NOT_FOUND,
                "This option does not belong to the question.",
            )
        answer.option_id = option_id
        self.session.commit()

    def submit(self, application_id: int, user: User) -> QuizResponse:
        """Finish and score. Submitting again, or just after the time ran out, is not an error."""
        attempt = self._change_attempt(application_id, user)
        if attempt.status == QuizStatus.BLOCKED:
            self._check_running(attempt)
        if is_running(attempt):
            self._finish(attempt, QuizStatus.SUBMITTED, clock.now())
        self.session.commit()
        _, opening = self._get_application(application_id, user)
        return self._show(attempt, opening)

    def report_event(
        self, application_id: int, event_type: QuizEventType, user: User
    ) -> EventResult:
        """Count a broken rule. The first is a warning, and the second ends the quiz."""
        attempt = self._change_attempt(application_id, user)
        if not is_running(attempt):
            self.session.commit()
            is_blocked = attempt.status == QuizStatus.BLOCKED
            return EventResult.BLOCKED if is_blocked else EventResult.IGNORED

        events = self.quizzes.list_events(attempt.id)
        if events and clock.now() - events[-1].created_at <= SAME_ACTION:
            self.session.commit()
            return EventResult.IGNORED
        self.session.add(QuizEvent(quiz_attempt_id=attempt.id, event_type=event_type))
        if events:
            self._finish(attempt, QuizStatus.BLOCKED, clock.now())
        self.session.commit()
        return EventResult.BLOCKED if events else EventResult.WARNING

    # --- Loading ---

    def _get_application(self, application_id: int, user: User) -> tuple[Application, JobOpening]:
        row = self.applications.get_for_user(application_id, user.id)
        if row is None:
            raise CustomAppException(
                status.HTTP_404_NOT_FOUND,
                ErrorCode.APPLICATION_NOT_FOUND,
                "Application not found.",
            )
        application, opening, _ = row
        return application, opening

    def _get_attempt(self, application: Application) -> QuizAttempt | None:
        attempt = self.quizzes.get_by_application(application.id)
        if attempt is not None and self._is_overdue(attempt):
            self.quizzes.lock(attempt)
            self.end_if_overdue(attempt)
            self.session.commit()
        return attempt

    def _change_attempt(self, application_id: int, user: User) -> QuizAttempt:
        """The attempt, held for this request until the next commit."""
        application, _ = self._get_application(application_id, user)
        attempt = self.quizzes.get_by_application(application.id)
        if attempt is None:
            raise CustomAppException(
                status.HTTP_409_CONFLICT,
                ErrorCode.QUIZ_NOT_STARTED,
                "You have not started this quiz.",
            )
        self.quizzes.lock(attempt)
        self.end_if_overdue(attempt)
        return attempt

    def _check_can_start(self, application: Application, opening: JobOpening) -> None:
        # The same answer for every reason, so it does not say whether the resume matched.
        if not (application.can_take_quiz and opening.is_open):
            raise CustomAppException(
                status.HTTP_404_NOT_FOUND,
                ErrorCode.QUIZ_NOT_AVAILABLE,
                "There is no quiz to take for this application.",
            )

    def _check_running(self, attempt: QuizAttempt) -> None:
        if is_running(attempt):
            return
        self.session.commit()  # Keeps the score if the time has only just run out.
        if attempt.status == QuizStatus.BLOCKED:
            raise CustomAppException(
                status.HTTP_409_CONFLICT,
                ErrorCode.QUIZ_BLOCKED,
                "Your quiz has ended because the test rules were broken twice.",
            )
        raise CustomAppException(
            status.HTTP_409_CONFLICT, ErrorCode.QUIZ_ENDED, "This quiz has already ended."
        )

    # --- Changing ---

    def _create_attempt(self, application: Application, opening: JobOpening) -> QuizAttempt:
        questions = [q for q in self.questions.list_for_opening(opening.id) if q.is_active]
        random.shuffle(questions)
        started_at = clock.now()
        attempt = self.quizzes.add(
            QuizAttempt(
                application_id=application.id,
                started_at=started_at,
                expires_at=started_at + timedelta(minutes=opening.time_limit_minutes),
                total_questions=len(questions),
            )
        )
        for position, question in enumerate(questions, start=1):
            option_ids = [option.id for option in question.options]
            random.shuffle(option_ids)
            self.session.add(
                QuizAnswer(
                    quiz_attempt_id=attempt.id,
                    question_id=question.id,
                    position=position,
                    option_order=option_ids,
                )
            )
        return attempt

    def _is_overdue(self, attempt: QuizAttempt) -> bool:
        return is_running(attempt) and clock.now() >= attempt.expires_at

    def end_all_overdue(self) -> None:
        """So admins always see the final result, even if the candidate never came back."""
        for attempt in self.quizzes.list_overdue(clock.now()):
            self.quizzes.lock(attempt)
            self.end_if_overdue(attempt)
        self.session.commit()

    def end_if_overdue(self, attempt: QuizAttempt) -> None:
        """Score the saved answers if the time ran out. Does not commit."""
        if self._is_overdue(attempt):
            self._finish(attempt, QuizStatus.EXPIRED, attempt.expires_at)

    def _finish(self, attempt: QuizAttempt, new_status: QuizStatus, ended_at: datetime) -> None:
        attempt.status = new_status
        attempt.submitted_at = ended_at
        attempt.score = self.quizzes.count_correct(attempt.id)

    # --- Showing ---

    def _show(self, attempt: QuizAttempt, opening: JobOpening) -> QuizResponse:
        response = QuizResponse(
            status=attempt.status,
            opening_title=opening.title,
            question_count=attempt.total_questions,
        )
        if is_running(attempt):
            time_left = attempt.expires_at - clock.now()
            response.seconds_left = max(0, math.ceil(time_left.total_seconds()))
            response.warning_used = bool(self.quizzes.list_events(attempt.id))
            response.questions = [
                _for_candidate(answer, question)
                for answer, question in self.quizzes.answers_with_questions(attempt.id)
            ]
        return response


def _for_candidate(answer: QuizAnswer, question: Question) -> QuizQuestion:
    texts = {option.id: option.option_text for option in question.options}
    return QuizQuestion(
        id=question.id,
        question_text=question.question_text,
        options=[
            QuizOption(id=option_id, option_text=texts[option_id])
            for option_id in answer.option_order
        ],
        selected_option_id=answer.option_id,
    )
