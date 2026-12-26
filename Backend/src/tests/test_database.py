import re
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path

import pytest
from alembic import command
from sqlalchemy import func, inspect, select, text
from sqlalchemy.exc import IntegrityError, StatementError
from sqlalchemy.orm import Session

from scripts.create_admin import create_admin
from scripts.seed_skills import STARTING_SKILLS, seed_skills
from src.config.settings import BASE_DIR
from src.models import (
    Achievement,
    Application,
    ApplicationSkill,
    Base,
    Certificate,
    Education,
    JobOpening,
    JobSkill,
    PersonalInfo,
    Question,
    QuestionOption,
    QuizAnswer,
    QuizAttempt,
    QuizEvent,
    QuizEventType,
    Resume,
    ResumeSkill,
    ResumeStatus,
    Skill,
    SkillAlias,
    User,
    UserRole,
    WorkExperience,
)
from src.repositories.base_repository import BaseRepository
from src.repositories.user_repository import UserRepository
from src.tests.conftest import alembic_config

AUDIT_COLUMNS = {"created_at", "created_by", "modified_at", "modified_by", "is_active"}


class OpeningRepository(BaseRepository[JobOpening]):
    model = JobOpening


def save(session: Session, row):
    session.add(row)
    session.flush()
    return row


def count(session: Session, model: type[Base]) -> int:
    return session.scalar(select(func.count()).select_from(model))


def make_user(session: Session, email: str = "candidate@example.com", **values) -> User:
    return UserRepository(session).create(User(email=email, full_name="Test User", **values))


def make_opening(session: Session, **values) -> JobOpening:
    defaults = {
        "title": "Developer",
        "description": "Builds things",
        "min_match_percent": 60,
        "pass_percent": 50,
        "time_limit_minutes": 15,
    }
    return save(session, JobOpening(**defaults | values))


def make_application(session: Session, user: User, opening: JobOpening) -> Application:
    resume = save(
        session,
        Resume(
            user_id=user.id,
            original_filename="resume.pdf",
            file_hash="hash",
            file_size=1000,
            status=ResumeStatus.PARSED,
        ),
    )
    return save(
        session,
        Application(
            user_id=user.id,
            job_opening_id=opening.id,
            resume_id=resume.id,
            match_percent=75,
            is_matched=True,
        ),
    )


def fill_every_table(session: Session) -> tuple[User, User, JobOpening]:
    """One candidate who applied and took a quiz for an opening created by an admin."""
    admin = make_user(session, "admin@example.com", role=UserRole.ADMIN)
    session.info["user_id"] = admin.id
    skill = save(session, Skill(name="JavaScript"))
    save(session, SkillAlias(skill_id=skill.id, alias="JS"))
    opening = make_opening(session)
    save(session, JobSkill(job_opening_id=opening.id, skill_id=skill.id, is_required=True))
    question = save(session, Question(job_opening_id=opening.id, question_text="2+2?", position=1))
    option = save(
        session,
        QuestionOption(question_id=question.id, label="A", option_text="4", is_correct=True),
    )

    session.info["user_id"] = None
    candidate = make_user(session)
    session.info["user_id"] = candidate.id
    application = make_application(session, candidate, opening)
    resume_id = application.resume_id
    save(session, PersonalInfo(resume_id=resume_id, full_name="A", email="a@b.co", phone="1"))
    save(session, WorkExperience(resume_id=resume_id, job_title="Intern"))
    save(session, Education(resume_id=resume_id, degree="B.Tech"))
    save(session, ResumeSkill(resume_id=resume_id, skill_id=skill.id, name="JS"))
    save(session, Certificate(resume_id=resume_id, name="Cloud"))
    save(session, Achievement(resume_id=resume_id, description="Winner"))
    save(
        session,
        ApplicationSkill(
            application_id=application.id, skill_name="JavaScript", is_required=True, is_found=True
        ),
    )
    now = datetime.now(UTC)
    attempt = save(
        session,
        QuizAttempt(
            application_id=application.id,
            started_at=now,
            expires_at=now + timedelta(minutes=15),
            total_questions=1,
        ),
    )
    save(
        session,
        QuizAnswer(
            quiz_attempt_id=attempt.id,
            question_id=question.id,
            option_id=option.id,
            position=1,
            option_order=[option.id],
        ),
    )
    save(session, QuizEvent(quiz_attempt_id=attempt.id, event_type=QuizEventType.LEFT_PAGE))
    session.commit()
    return admin, candidate, opening


# --- Migration ---


def test_migration_matches_the_models(migrated_database: Path):
    # Fails if a model changes without a new migration.
    command.check(alembic_config(migrated_database))


def test_tables_match_the_design_document(session: Session):
    design = (BASE_DIR.parent / "misc" / "design" / "database_diagram.md").read_text(
        encoding="utf-8"
    )
    designed = {
        table: set(re.findall(r"^\s+\w+ (\w+)", body, re.MULTILINE)) | AUDIT_COLUMNS
        for table, body in re.findall(r"^    (\w+) \{\n(.*?)^    \}", design, re.M | re.S)
    }
    inspector = inspect(session.connection())
    actual = {
        table: {column["name"] for column in inspector.get_columns(table)}
        for table in inspector.get_table_names()
        if table != "alembic_version"
    }
    assert len(designed) == 19
    assert actual == designed


def test_migration_can_be_undone(tmp_path: Path):
    config = alembic_config(tmp_path / "undo.db")
    command.upgrade(config, "head")
    command.downgrade(config, "base")
    command.upgrade(config, "head")


# --- Audit columns ---


def test_audit_columns_record_who_and_when(session: Session):
    first, second = make_user(session), make_user(session, "second@example.com")
    session.info["user_id"] = first.id
    opening = make_opening(session)
    session.commit()
    assert opening.created_by == opening.modified_by == first.id
    assert opening.created_at == opening.modified_at
    assert opening.created_at.tzinfo is UTC
    assert opening.is_active
    created_at = opening.created_at

    session.info["user_id"] = second.id
    opening.title = "Senior Developer"
    session.commit()
    assert (opening.created_by, opening.modified_by) == (first.id, second.id)
    assert opening.created_at == created_at
    assert opening.modified_at > created_at


def test_new_user_is_recorded_as_their_own_creator(session: Session):
    user = make_user(session)
    session.commit()
    assert user.created_by == user.modified_by == user.id
    assert session.info["user_id"] is None


def test_times_are_stored_as_utc_and_need_a_time_zone(session: Session):
    user = make_user(session)
    india = timezone(timedelta(hours=5, minutes=30))
    user.last_login_at = datetime(2026, 12, 23, 10, 0, tzinfo=india)
    session.commit()
    assert user.last_login_at == datetime(2026, 12, 23, 4, 30, tzinfo=UTC)

    user.last_login_at = datetime(2026, 12, 23, 10, 0)
    with pytest.raises(StatementError):
        session.flush()


# --- Soft delete ---


def test_soft_deleted_rows_are_hidden_and_can_be_restored(session: Session):
    openings = OpeningRepository(session)
    opening, other = make_opening(session), make_opening(session)
    openings.soft_delete(opening)
    assert openings.get(opening.id) is None
    assert openings.list_all() == [other]
    assert openings.get(opening.id, include_inactive=True) is opening
    assert openings.list_all(include_inactive=True) == [opening, other]
    openings.restore(opening)
    assert openings.get(opening.id) is opening


def test_email_of_a_deactivated_user_stays_reserved(session: Session):
    user = make_user(session, "  Person@Example.com ")
    assert user.email == "person@example.com"
    users = UserRepository(session)
    users.soft_delete(user)
    assert users.get_by_email("PERSON@example.com") is None
    assert users.get_by_email("PERSON@example.com", include_inactive=True) is user
    with pytest.raises(IntegrityError):
        make_user(session, "person@example.com")


# --- Permanent delete ---


def test_deleting_a_user_removes_their_data_only(session: Session):
    admin, candidate, opening = fill_every_table(session)
    UserRepository(session).hard_delete(candidate)
    session.commit()

    for model in (Resume, PersonalInfo, WorkExperience, Education, ResumeSkill, Certificate):
        assert count(session, model) == 0, model
    for model in (Achievement, Application, ApplicationSkill, QuizAttempt, QuizAnswer, QuizEvent):
        assert count(session, model) == 0, model
    assert session.scalars(select(User)).all() == [admin]
    for model in (JobOpening, JobSkill, Question, QuestionOption, Skill, SkillAlias):
        assert count(session, model) == 1, model


def test_deleting_an_admin_keeps_what_they_created(session: Session):
    admin, candidate, opening = fill_every_table(session)
    UserRepository(session).hard_delete(admin)
    session.commit()
    assert opening.created_by is None
    assert opening.modified_by is None
    assert count(session, Application) == 1


def test_deleting_an_opening_removes_its_quiz_and_applications(session: Session):
    _, _, opening = fill_every_table(session)
    OpeningRepository(session).hard_delete(opening)
    session.commit()
    for model in (JobSkill, Question, QuestionOption, Application, QuizAttempt, QuizAnswer):
        assert count(session, model) == 0, model
    assert count(session, Resume) == 1


@pytest.mark.parametrize("model", [Question, QuestionOption, Skill])
def test_rows_in_use_cannot_be_deleted_on_their_own(session: Session, model: type[Base]):
    fill_every_table(session)
    session.delete(session.scalars(select(model)).one())
    with pytest.raises(IntegrityError):
        session.flush()


def test_ids_of_deleted_users_are_not_reused(session: Session):
    user = make_user(session)
    old_id = user.id
    UserRepository(session).hard_delete(user)
    assert make_user(session, "new@example.com").id > old_id


# --- Rules enforced by the database ---


def test_one_application_per_user_and_opening(session: Session):
    user, opening = make_user(session), make_opening(session)
    make_application(session, user, opening)
    make_application(session, user, make_opening(session))
    with pytest.raises(IntegrityError):
        make_application(session, user, opening)


def test_one_quiz_attempt_per_application(session: Session):
    fill_every_table(session)
    first = session.scalars(select(QuizAttempt)).one()
    with pytest.raises(IntegrityError):
        save(
            session,
            QuizAttempt(
                application_id=first.application_id,
                started_at=first.started_at,
                expires_at=first.expires_at,
                total_questions=1,
            ),
        )


def test_only_one_correct_option_per_question(session: Session):
    question = save(
        session, Question(job_opening_id=make_opening(session).id, question_text="?", position=1)
    )

    def add_option(label: str, is_correct: bool) -> None:
        save(
            session,
            QuestionOption(
                question_id=question.id, label=label, option_text=label, is_correct=is_correct
            ),
        )

    add_option("A", True)
    add_option("B", False)
    add_option("C", False)
    with pytest.raises(IntegrityError):
        add_option("D", True)


@pytest.mark.parametrize(
    "values",
    [
        {"min_match_percent": 101},
        {"min_match_percent": -1},
        {"pass_percent": 101},
        {"time_limit_minutes": 0},
    ],
)
def test_opening_numbers_are_limited(session: Session, values: dict):
    with pytest.raises(IntegrityError):
        make_opening(session, **values)


def test_status_is_limited_even_outside_the_app(session: Session):
    make_opening(session)
    with pytest.raises(IntegrityError):
        session.execute(text("UPDATE job_openings SET status = 'unknown'"))


def test_skill_names_ignore_letter_case(session: Session):
    save(session, Skill(name="Python"))
    with pytest.raises(IntegrityError):
        save(session, Skill(name="PYTHON"))


def test_private_values_are_not_in_database_errors(session: Session):
    make_user(session, "private@example.com")
    with pytest.raises(IntegrityError) as error:
        make_user(session, "private@example.com")
    assert "private@example.com" not in str(error.value)


# --- Scripts ---


def test_create_admin(session: Session):
    assert "created" in create_admin(session, "Boss@Example.com", "The Boss")
    admin = UserRepository(session).get_by_email("boss@example.com")
    assert admin.role == UserRole.ADMIN
    assert admin.google_id is None
    assert admin.created_by == admin.id
    assert "already an admin" in create_admin(session, "boss@example.com", "The Boss")
    assert count(session, User) == 1


def test_create_admin_promotes_an_existing_user(session: Session):
    user = make_user(session)
    assert "now an admin" in create_admin(session, user.email, "Ignored")
    assert user.role == UserRole.ADMIN
    assert user.full_name == "Test User"


def test_create_admin_leaves_a_deactivated_user_alone(session: Session):
    user = make_user(session, is_active=False)
    assert "deactivated" in create_admin(session, user.email, "Ignored")
    assert user.role == UserRole.USER


def test_seed_skills_can_run_twice(session: Session):
    assert seed_skills(session) == len(STARTING_SKILLS)
    # No other name was skipped, so none belongs to two skills.
    assert count(session, SkillAlias) == sum(len(names) for names in STARTING_SKILLS.values())
    assert seed_skills(session) == 0
