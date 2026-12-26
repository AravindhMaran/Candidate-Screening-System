import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.models import (
    Application,
    ApplicationSkill,
    JobOpening,
    PersonalInfo,
    QuizAnswer,
    QuizAttempt,
    Resume,
    ResumeSkill,
    Skill,
    SkillAlias,
    User,
    WorkExperience,
)
from src.tests.helpers import ADMIN_EMAIL, USER_EMAIL, assert_error
from src.tests.test_quiz import (
    COUNT,
    add_application,
    add_opening,
    answer,
    report,
    start,
)

API = "/api/v1"
ADMIN = f"{API}/admin"
OTHER_EMAIL = "other@example.com"


@pytest.fixture
def opening(session: Session, clock) -> JobOpening:
    return add_opening(session, "React", "React")


@pytest.fixture
def user(sign_in, clock) -> TestClient:
    return sign_in(USER_EMAIL)


def add_candidate(
    session: Session, opening: JobOpening, resume_folder, email: str = USER_EMAIL, **values
) -> Application:
    """An application with a PDF and the details read from it."""
    application = add_application(session, opening, email, **values)
    resume = session.get(Resume, application.resume_id)
    resume_folder.mkdir(exist_ok=True)
    resume.stored_path = f"{application.id}.pdf"
    (resume_folder / resume.stored_path).write_bytes(b"%PDF-" + email.encode())
    resume.personal_info = PersonalInfo(full_name="Asha Verma", email="a@b.com", phone="98400")
    resume.work_experiences = [WorkExperience(job_title="Developer")]
    resume.skills = [ResumeSkill(name="Recat")]
    application.skills = [
        ApplicationSkill(skill_name="React", is_required=True, is_found=application.is_matched)
    ]
    session.commit()
    return application


@pytest.fixture
def candidate(session: Session, opening, user, resume_folder) -> Application:
    return add_candidate(session, opening, resume_folder)


def take_quiz(browser: TestClient, application: Application, correct: int) -> str:
    """Answer every question, with this many correct. Returns the quiz URL."""
    url = f"{API}/applications/{application.id}/quiz"
    for number, question in enumerate(start(browser, url)["questions"]):
        answer(browser, url, question, "B" if number < correct else "A")
    return url


def details(admin: TestClient, application: Application) -> dict:
    response = admin.get(f"{ADMIN}/applications/{application.id}")
    assert response.status_code == 200, response.text
    return response.json()["data"]


def count(session: Session, model) -> int:
    return session.scalar(select(func.count(model.id)))


# --- List ---


def test_list_with_filter(session: Session, admin, user, sign_in, opening, resume_folder):
    matched = add_candidate(session, opening, resume_folder)
    sign_in(OTHER_EMAIL)
    unmatched = add_candidate(
        session, opening, resume_folder, OTHER_EMAIL, is_matched=False, match_percent=0
    )
    elsewhere = add_opening(session, "Python", "Python")
    add_candidate(session, elsewhere, resume_folder)

    url = f"{ADMIN}/openings/{opening.id}/applications"
    ids = lambda query="": [row["id"] for row in admin.get(url + query).json()["data"]]  # noqa: E731
    assert ids() == [unmatched.id, matched.id]
    assert ids("?matched=true") == [matched.id] and ids("?matched=false") == [unmatched.id]
    row = admin.get(url).json()["data"][1]
    assert (row["full_name"], row["email"]) == ("Asha Verma", USER_EMAIL)
    assert (row["quiz_status"], row["score"], row["has_passed"]) == (None, None, None)
    assert_error(admin.get(f"{ADMIN}/openings/999/applications"), 404, "OPENING_NOT_FOUND")
    assert_error(admin.get(url + "?matched=maybe"), 422, "VALIDATION_ERROR")


# The pass mark is 60%, which is 7.2 of 12.
@pytest.mark.parametrize(("correct", "has_passed"), [(7, False), (8, True)])
def test_pass_mark(admin, user, candidate, correct: int, has_passed: bool):
    url = take_quiz(user, candidate, correct)
    running = details(admin, candidate)
    assert (running["quiz_status"], running["score"]) == ("in_progress", None)
    assert running["has_passed"] is None
    user.post(f"{url}/submit")
    data = details(admin, candidate)
    assert (data["score"], data["total_questions"]) == (correct, COUNT)
    assert data["has_passed"] is has_passed and data["quiz_status"] == "submitted"


def test_exactly_the_pass_mark_passes(session: Session, admin, user, opening, candidate):
    opening.pass_percent = 50
    session.commit()
    user.post(f"{take_quiz(user, candidate, 6)}/submit")
    assert details(admin, candidate)["has_passed"] is True


@pytest.mark.parametrize("page", ["list", "details", "stats"])
def test_a_quiz_left_open_is_scored_when_an_admin_looks(
    session: Session, admin, user, opening, candidate, clock, page: str
):
    take_quiz(user, candidate, COUNT)
    clock.advance(minutes=30)
    if page == "list":
        data = admin.get(f"{ADMIN}/openings/{opening.id}/applications").json()["data"][0]
        assert (data["quiz_status"], data["score"]) == ("expired", COUNT)
    elif page == "details":
        assert details(admin, candidate)["quiz_status"] == "expired"
    else:
        assert admin.get(f"{ADMIN}/stats").json()["data"]["passed"] == 1
    session.expire_all()
    attempt = session.scalars(select(QuizAttempt)).one()
    assert (attempt.score, attempt.submitted_at) == (COUNT, attempt.expires_at)


# --- Full view ---


def test_details(session: Session, admin, user, candidate, clock):
    url = take_quiz(user, candidate, 10)
    report(user, url, "left_page")
    clock.advance(minutes=1)
    report(user, url, "copy_paste")
    data = details(admin, candidate)
    # Blocked is never a pass, even with enough correct answers.
    assert (data["quiz_status"], data["score"], data["has_passed"]) == ("blocked", 10, False)
    assert [event["event_type"] for event in data["quiz"]["rule_breaks"]] == [
        "left_page",
        "copy_paste",
    ]
    assert data["quiz"]["ended_at"] > data["quiz"]["started_at"]
    assert data["skills"] == [{"skill_name": "React", "is_required": True, "is_found": True}]
    assert data["resume"]["personal_info"]["full_name"] == "Asha Verma"

    answers = data["quiz"]["answers"]
    assert len(answers) == COUNT
    right = [any(o["is_correct"] and o["is_selected"] for o in row["options"]) for row in answers]
    assert right == [True] * 10 + [False] * 2
    order = session.scalars(select(QuizAnswer).order_by(QuizAnswer.position)).first().option_order
    assert len(order) == len(answers[0]["options"]) == 4


def test_a_missing_application(admin):
    for response in (
        admin.get(f"{ADMIN}/applications/999"),
        admin.post(f"{ADMIN}/applications/999/allow-quiz"),
        admin.delete(f"{ADMIN}/applications/999"),
    ):
        assert_error(response, 404, "APPLICATION_NOT_FOUND")


# --- Allowing the quiz ---


def test_allow_an_unmatched_candidate(session, admin, user, opening, resume_folder, clock):
    candidate = add_candidate(session, opening, resume_folder, is_matched=False, match_percent=0)
    quiz = f"{API}/applications/{candidate.id}/quiz"
    assert_error(user.post(f"{quiz}/start"), 404, "QUIZ_NOT_AVAILABLE")

    url = f"{ADMIN}/applications/{candidate.id}/allow-quiz"
    data = admin.post(url).json()["data"]
    assert (data["can_take_quiz"], data["is_matched"]) == (True, False)
    assert data["allowed_by"] == "The Admin"
    clock.advance(minutes=1)
    assert admin.post(url).json()["data"]["allowed_at"] == data["allowed_at"]

    assert user.get(f"{API}/applications").json()["data"][0]["next"] == "quiz"
    assert user.post(f"{quiz}/start").status_code == 200


def test_allowing_a_matched_candidate_changes_nothing(admin, candidate):
    data = admin.post(f"{ADMIN}/applications/{candidate.id}/allow-quiz").json()["data"]
    assert (data["can_take_quiz"], data["allowed_by"]) == (True, None)


# --- Deleting an application ---


def test_soft_delete(session: Session, admin, user, opening, candidate, resume_folder):
    url = f"{ADMIN}/applications/{candidate.id}"
    assert admin.delete(url).status_code == 200
    assert user.get(f"{API}/applications").json()["data"] == []
    assert_error(user.get(f"{API}/applications/{candidate.id}"), 404, "APPLICATION_NOT_FOUND")
    assert_error(admin.post(f"{url}/allow-quiz"), 404, "APPLICATION_NOT_FOUND")
    listed = admin.get(f"{ADMIN}/openings/{opening.id}/applications").json()["data"]
    assert [row["is_active"] for row in listed] == [False]
    assert details(admin, candidate)["is_active"] is False
    assert len(list(resume_folder.iterdir())) == 1


def test_permanent_delete_lets_them_apply_again(
    session: Session, admin, user, opening, candidate, resume_folder
):
    take_quiz(user, candidate, 3)
    assert admin.delete(f"{ADMIN}/applications/{candidate.id}?permanent=true").status_code == 200
    for model in (Application, ApplicationSkill, Resume, PersonalInfo, QuizAttempt, QuizAnswer):
        assert count(session, model) == 0, model
    assert list(resume_folder.iterdir()) == []
    add_candidate(session, opening, resume_folder)  # The database allows it again.


def test_a_failed_delete_keeps_the_pdf(session, admin, candidate, resume_folder, monkeypatch):
    def fail():
        raise RuntimeError("The disk is full")

    monkeypatch.setattr(session, "commit", fail)
    response = admin.delete(f"{ADMIN}/applications/{candidate.id}?permanent=true")
    assert_error(response, 500, "INTERNAL_ERROR")
    monkeypatch.undo()
    assert count(session, Application) == 1 and len(list(resume_folder.iterdir())) == 1


def test_permanently_deleting_an_opening_removes_its_resumes(
    session: Session, admin, user, opening, candidate, resume_folder
):
    kept = add_candidate(session, add_opening(session, "Python", "Python"), resume_folder)
    path = session.get(Resume, kept.resume_id).stored_path
    admin.delete(f"{ADMIN}/openings/{opening.id}")
    assert len(list(resume_folder.iterdir())) == 2
    admin.delete(f"{ADMIN}/openings/{opening.id}?permanent=true")
    assert [file.name for file in resume_folder.iterdir()] == [path]
    assert count(session, Application) == count(session, Resume) == 1


# --- Resumes ---


def test_download(admin, candidate):
    response = admin.get(f"{ADMIN}/resumes/{candidate.resume_id}/file")
    assert response.content == b"%PDF-" + USER_EMAIL.encode()
    assert response.headers["content-type"] == "application/pdf"
    assert_error(admin.get(f"{ADMIN}/resumes/999/file"), 404, "RESUME_NOT_FOUND")


def test_correct_details(session: Session, admin, user, candidate):
    react = session.scalars(select(Skill).where(Skill.name == "React")).one()
    react.aliases = [SkillAlias(alias="ReactJS")]
    session.commit()
    url = f"{ADMIN}/resumes/{candidate.resume_id}"
    changes = {
        "personal_info": {
            "full_name": " Asha V ",
            "email": "asha@example.com",
            "phone": "1",
            "linkedin_url": " ",
        },
        "work_experiences": [
            {"job_title": "Lead", "company": "", "start_date": "2024-01-01", "is_current": True},
            {"job_title": "Developer"},
        ],
        "educations": [{"degree": "B.Tech", "start_year": 2018, "end_year": 2022}],
        "skills": ["reactjs", "Sewing", "sewing"],
        "certificates": [{"name": "AWS", "year": 2023}],
        "achievements": ["Won a prize"],
    }
    data = admin.patch(url, json=changes).json()["data"]
    assert data["personal_info"] == changes["personal_info"] | {
        "full_name": "Asha V",
        "linkedin_url": None,
    }
    assert [job["job_title"] for job in data["work_experiences"]] == ["Lead", "Developer"]
    assert data["work_experiences"][0]["company"] is None
    assert (data["skills"], data["achievements"]) == (["reactjs", "Sewing"], ["Won a prize"])
    linked = session.scalars(select(ResumeSkill.skill_id).order_by(ResumeSkill.id)).all()
    assert linked == [react.id, None]
    assert count(session, WorkExperience) == 2 and count(session, PersonalInfo) == 1

    # Only what is sent changes, and an empty list clears it.
    data = admin.patch(url, json={"skills": []}).json()["data"]
    assert data["skills"] == [] and data["educations"][0]["degree"] == "B.Tech"
    assert user.get(f"{API}/resumes/{candidate.resume_id}").json()["data"] == data
    after = details(admin, candidate)
    assert (after["is_matched"], after["match_percent"], after["full_name"]) == (
        True,
        100,
        "Asha V",
    )
    admin_id = session.scalar(select(User.id).where(User.email == ADMIN_EMAIL))
    assert session.scalars(select(PersonalInfo.modified_by)).one() == admin_id


PERSON = {"full_name": "A", "email": "a@b.com", "phone": "1"}


@pytest.mark.parametrize(
    "changes",
    [
        {"personal_info": PERSON | {"full_name": " "}},
        {"personal_info": PERSON | {"email": "nobody"}},
        {"personal_info": PERSON | {"linkedin_url": "javascript:alert(1)"}},
        {"work_experiences": [{"job_title": ""}]},
        {
            "work_experiences": [
                {"job_title": "A", "start_date": "2024-01-01", "end_date": "2023-01-01"}
            ]
        },
        {"work_experiences": [{"job_title": "A", "end_date": "2024-01-01", "is_current": True}]},
        {"educations": [{"degree": "B.Tech", "start_year": 2022, "end_year": 2018}]},
        {"certificates": [{"name": "AWS", "year": 20}]},
        {"skills": [""]},
        {"raw_text": "changed"},
    ],
)
def test_corrections_are_checked(session: Session, admin, candidate, changes: dict):
    response = admin.patch(f"{ADMIN}/resumes/{candidate.resume_id}", json=changes)
    assert_error(response, 422, "VALIDATION_ERROR")
    assert session.scalars(select(PersonalInfo.full_name)).one() == "Asha Verma"


def test_deleting_a_resume(session: Session, admin, user, candidate, resume_folder):
    url = f"{ADMIN}/resumes/{candidate.resume_id}"
    for query in ("", "?permanent=true"):
        assert_error(admin.delete(url + query), 409, "RESUME_IN_USE")
    session.delete(session.get(Application, candidate.id))
    session.commit()
    assert admin.delete(url).status_code == 200
    assert user.get(f"{API}/resumes").json()["data"] == []
    assert len(list(resume_folder.iterdir())) == 1
    assert admin.delete(f"{url}?permanent=true").status_code == 200
    assert list(resume_folder.iterdir()) == [] and count(session, Resume) == 0
    assert_error(admin.delete(url), 404, "RESUME_NOT_FOUND")


# --- Dashboard ---


def test_stats(session: Session, admin, user, sign_in, opening, candidate, resume_folder, clock):
    other = sign_in(OTHER_EMAIL)
    unmatched = add_candidate(session, opening, resume_folder, OTHER_EMAIL, is_matched=False)
    python = add_opening(session, "Python", "Python")
    blocked = add_candidate(session, python, resume_folder)
    running = add_candidate(session, python, resume_folder, OTHER_EMAIL)
    user.post(f"{take_quiz(user, candidate, COUNT)}/submit")
    url = take_quiz(user, blocked, COUNT)
    report(user, url)
    clock.advance(minutes=1)
    report(user, url)
    take_quiz(other, running, COUNT)

    data = admin.get(f"{ADMIN}/stats").json()["data"]
    react = {
        "id": opening.id,
        "title": "React",
        "status": "open",
        "applications": 2,
        "matched": 1,
        "finished": 1,
        "passed": 1,
        "blocked": 0,
    }
    assert data["openings"][1] == react
    names = ("open_openings", "applications", "matched", "finished", "passed", "blocked")
    assert [data[name] for name in names] == [2, 4, 3, 2, 1, 1]

    # Deleted applications and openings are not counted.
    admin.delete(f"{ADMIN}/applications/{unmatched.id}")
    admin.delete(f"{ADMIN}/openings/{python.id}")
    data = admin.get(f"{ADMIN}/stats").json()["data"]
    assert [data[name] for name in names] == [1, 1, 1, 1, 1, 0]


def test_stats_with_nothing_yet(admin):
    data = admin.get(f"{ADMIN}/stats").json()["data"]
    assert data["openings"] == [] and data["applications"] == 0
