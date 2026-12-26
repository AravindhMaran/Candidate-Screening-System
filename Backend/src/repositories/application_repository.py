from sqlalchemy import Row, Select, and_, case, exists, func, select

from src.models import Application, JobOpening, PersonalInfo, QuizAttempt, QuizStatus, User
from src.repositories.base_repository import BaseRepository

# The status is empty until the quiz is started.
type ApplicationRow = Row[tuple[Application, JobOpening, QuizStatus | None]]

# The name is from the resume. The last value is whether they passed.
type CandidateRow = Row[
    tuple[Application, JobOpening, User, str | None, QuizAttempt | None, bool | None]
]

# Empty until the quiz ends. Someone who was blocked never passes, whatever their score.
HAS_PASSED = case(
    (QuizAttempt.status == QuizStatus.BLOCKED, False),
    (
        QuizAttempt.status.in_([QuizStatus.SUBMITTED, QuizStatus.EXPIRED]),
        QuizAttempt.score * 100 >= JobOpening.pass_percent * QuizAttempt.total_questions,
    ),
)


class ApplicationRepository(BaseRepository[Application]):
    model = Application

    def has_applied(self, user_id: int, opening_id: int) -> bool:
        """Deleted applications count too. Only a permanent delete lets someone apply again."""
        statement = select(
            exists().where(Application.user_id == user_id, Application.job_opening_id == opening_id)
        )
        return bool(self.session.scalar(statement))

    def list_for_user(self, user_id: int) -> list[ApplicationRow]:
        """Each application with its opening and quiz status, newest first."""
        statement = self._with_details(user_id).order_by(Application.id.desc())
        return list(self.session.execute(statement))

    def get_for_user(self, application_id: int, user_id: int) -> ApplicationRow | None:
        """Only if it belongs to this user."""
        statement = self._with_details(user_id).where(Application.id == application_id)
        return self.session.execute(statement).one_or_none()

    # --- For admins. These include deleted applications. ---

    def list_for_opening(self, opening_id: int, matched: bool | None) -> list[CandidateRow]:
        """Newest first."""
        statement = self._candidates().where(Application.job_opening_id == opening_id)
        if matched is not None:
            statement = statement.where(Application.is_matched == matched)
        return list(self.session.execute(statement.order_by(Application.id.desc())))

    def get_candidate(self, application_id: int) -> CandidateRow | None:
        statement = self._candidates().where(Application.id == application_id)
        return self.session.execute(statement).one_or_none()

    def resume_ids(self, opening_id: int) -> list[int]:
        statement = select(Application.resume_id).where(Application.job_opening_id == opening_id)
        return list(self.session.scalars(statement))

    def count_by_opening(self) -> list[Row]:
        """Totals for each opening, newest first. Deleted openings and applications are left out."""

        def count(condition):
            return func.count(case((condition, Application.id)))

        statement = (
            select(
                JobOpening.id,
                JobOpening.title,
                JobOpening.status,
                func.count(Application.id).label("applications"),
                count(Application.is_matched).label("matched"),
                count(QuizAttempt.status != QuizStatus.IN_PROGRESS).label("finished"),
                count(HAS_PASSED).label("passed"),
                count(QuizAttempt.status == QuizStatus.BLOCKED).label("blocked"),
            )
            .outerjoin(
                Application,
                and_(Application.job_opening_id == JobOpening.id, Application.is_active),
            )
            .outerjoin(QuizAttempt, QuizAttempt.application_id == Application.id)
            .where(JobOpening.is_active)
            .group_by(JobOpening.id)
            .order_by(JobOpening.id.desc())
        )
        return list(self.session.execute(statement))

    def _candidates(self) -> Select:
        return (
            select(
                Application,
                JobOpening,
                User,
                PersonalInfo.full_name,
                QuizAttempt,
                HAS_PASSED,
            )
            .join(JobOpening, JobOpening.id == Application.job_opening_id)
            .join(User, User.id == Application.user_id)
            .outerjoin(PersonalInfo, PersonalInfo.resume_id == Application.resume_id)
            .outerjoin(QuizAttempt, QuizAttempt.application_id == Application.id)
        )

    # --- Shared ---

    def _with_details(self, user_id: int) -> Select:
        return (
            select(Application, JobOpening, QuizAttempt.status)
            .join(JobOpening, JobOpening.id == Application.job_opening_id)
            .outerjoin(QuizAttempt, QuizAttempt.application_id == Application.id)
            .where(Application.user_id == user_id, Application.is_active)
        )
