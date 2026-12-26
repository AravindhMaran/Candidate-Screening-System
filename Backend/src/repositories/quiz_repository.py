from datetime import datetime

from sqlalchemy import Row, func, select, update

from src.models import Question, QuestionOption, QuizAnswer, QuizAttempt, QuizEvent, QuizStatus
from src.repositories.base_repository import BaseRepository


class QuizRepository(BaseRepository[QuizAttempt]):
    model = QuizAttempt

    def get_by_application(self, application_id: int) -> QuizAttempt | None:
        return self.session.scalar(self.query().where(QuizAttempt.application_id == application_id))

    def list_overdue(self, now: datetime) -> list[QuizAttempt]:
        statement = self.query().where(
            QuizAttempt.status == QuizStatus.IN_PROGRESS, QuizAttempt.expires_at <= now
        )
        return list(self.session.scalars(statement))

    def lock(self, attempt: QuizAttempt) -> None:
        """Make other changes to this quiz wait until ours is saved, then load it again.

        Without this, an answer could be saved just after the quiz was scored. SQLite lets one
        request write at a time, so any update is enough to take that place.
        """
        self.session.execute(
            update(QuizAttempt)
            .where(QuizAttempt.id == attempt.id)
            .values(status=QuizAttempt.status)
            .execution_options(synchronize_session=False)
        )
        self.session.refresh(attempt)

    def answers_with_questions(self, attempt_id: int) -> list[Row[tuple[QuizAnswer, Question]]]:
        """In the shuffled order."""
        statement = (
            select(QuizAnswer, Question)
            .join(Question, Question.id == QuizAnswer.question_id)
            .where(QuizAnswer.quiz_attempt_id == attempt_id)
            .order_by(QuizAnswer.position)
        )
        return list(self.session.execute(statement))

    def get_answer(self, attempt_id: int, question_id: int) -> QuizAnswer | None:
        statement = select(QuizAnswer).where(
            QuizAnswer.quiz_attempt_id == attempt_id, QuizAnswer.question_id == question_id
        )
        return self.session.scalar(statement)

    def count_correct(self, attempt_id: int) -> int:
        statement = (
            select(func.count(QuizAnswer.id))
            .join(QuestionOption, QuestionOption.id == QuizAnswer.option_id)
            .where(QuizAnswer.quiz_attempt_id == attempt_id, QuestionOption.is_correct)
        )
        return self.session.scalar(statement) or 0

    def list_events(self, attempt_id: int) -> list[QuizEvent]:
        statement = select(QuizEvent).where(QuizEvent.quiz_attempt_id == attempt_id)
        return list(self.session.scalars(statement.order_by(QuizEvent.id)))


def is_running(attempt: QuizAttempt) -> bool:
    return attempt.status == QuizStatus.IN_PROGRESS
