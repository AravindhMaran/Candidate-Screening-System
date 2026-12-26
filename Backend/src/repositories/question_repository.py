from sqlalchemy import delete

from src.models import Question
from src.repositories.base_repository import BaseRepository


class QuestionRepository(BaseRepository[Question]):
    model = Question

    def list_for_opening(self, opening_id: int) -> list[Question]:
        """Every question in file order, including deleted ones."""
        statement = self.query(include_inactive=True).where(Question.job_opening_id == opening_id)
        return list(self.session.scalars(statement.order_by(Question.position, Question.id)))

    def replace_all(self, opening_id: int, questions: list[Question]) -> None:
        # The database deletes the options along with their questions.
        self.session.execute(delete(Question).where(Question.job_opening_id == opening_id))
        self.session.add_all(questions)
        self.session.flush()
