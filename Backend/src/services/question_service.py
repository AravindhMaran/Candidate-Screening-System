from fastapi import status
from sqlalchemy.orm import Session

from src.models import JobOpening, OpeningStatus, Question, QuestionOption
from src.repositories.question_repository import QuestionRepository
from src.schemas.question_schema import ImportPreview, QuestionUpdate
from src.services.opening_service import OpeningService
from src.services.question_import_service import read_questions
from src.utils.exceptions.custom_app_exception import CustomAppException
from src.utils.exceptions.error_codes import ErrorCode


class QuestionService:
    """An opening's questions, for admins."""

    def __init__(self, session: Session) -> None:
        self.session = session
        self.questions = QuestionRepository(session)
        self.openings = OpeningService(session)

    def list_questions(self, opening_id: int) -> list[Question]:
        self.openings.get_opening(opening_id)
        return self.questions.list_for_opening(opening_id)

    def preview_import(self, opening_id: int, filename: str, content: bytes) -> ImportPreview:
        self._check_unlocked(self.openings.get_opening(opening_id))
        return read_questions(filename, content)

    def import_questions(self, opening_id: int, filename: str, content: bytes) -> list[Question]:
        """Replace all the questions. Checks the file again, then saves everything or nothing."""
        self._check_unlocked(self.openings.get_opening(opening_id))
        checked = read_questions(filename, content)
        if checked.errors:
            raise CustomAppException(
                422,
                ErrorCode.QUESTIONS_HAVE_ERRORS,
                "Nothing was imported, because some rows have errors. Fix the file and try again.",
            )
        questions = [
            Question(
                job_opening_id=opening_id,
                question_text=question.question_text,
                position=position,
                options=[QuestionOption(**option.model_dump()) for option in question.options],
            )
            for position, question in enumerate(checked.questions, start=1)
        ]
        self.questions.replace_all(opening_id, questions)
        self.session.commit()
        return self.questions.list_for_opening(opening_id)

    def update_question(self, question_id: int, changes: QuestionUpdate) -> Question:
        question, opening = self._get_editable(question_id)
        if changes.question_text is not None:
            question.question_text = changes.question_text
        if changes.options is not None:
            # The database allows one correct option at a time, so clear the old one first.
            for option in question.options:
                option.is_correct = False
            self.session.flush()
            for option, wanted in zip(question.options, changes.options, strict=True):
                option.option_text = wanted.option_text
                option.is_correct = wanted.is_correct
        if changes.is_active is False:
            self._check_not_the_last(question, opening)
        if changes.is_active is not None:
            question.is_active = changes.is_active
        self.session.commit()
        return question

    def delete_question(self, question_id: int, *, permanent: bool) -> None:
        question, opening = self._get_editable(question_id)
        self._check_not_the_last(question, opening)
        if permanent:
            self.questions.hard_delete(question)
        else:
            self.questions.soft_delete(question)
        self.session.commit()

    def _get_editable(self, question_id: int) -> tuple[Question, JobOpening]:
        question = self.questions.get(question_id, include_inactive=True)
        if question is None:
            raise CustomAppException(
                status.HTTP_404_NOT_FOUND, ErrorCode.QUESTION_NOT_FOUND, "Question not found."
            )
        opening = self.openings.get_opening(question.job_opening_id)
        self._check_unlocked(opening)
        return question, opening

    def _check_unlocked(self, opening: JobOpening) -> None:
        if opening.questions_locked:
            raise CustomAppException(
                status.HTTP_409_CONFLICT,
                ErrorCode.QUESTIONS_LOCKED,
                "Someone has already started this quiz, so its questions cannot be changed.",
            )

    def _check_not_the_last(self, question: Question, opening: JobOpening) -> None:
        is_open = opening.status == OpeningStatus.OPEN
        if is_open and question.is_active and opening.question_count == 1:
            raise CustomAppException(
                status.HTTP_409_CONFLICT,
                ErrorCode.OPENING_NOT_READY,
                "This is the only question in an open job opening. Close the opening first.",
            )
