import json

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from scripts.make_mock_resumes import make_mock_resumes
from src.models import (
    Application,
    ApplicationSkill,
    JobOpening,
    JobSkill,
    OpeningStatus,
    PersonalInfo,
    Resume,
    ResumeSkill,
    Skill,
    SkillAlias,
    User,
)
from src.repositories.application_repository import ApplicationRepository
from src.tests.helpers import USER_EMAIL, assert_error

MOCKS = make_mock_resumes()
API = "/api/v1"


@pytest.fixture
def opening(session: Session) -> JobOpening:
    """Needs React. JavaScript is optional."""
    react = Skill(name="React")
    javascript = Skill(name="JavaScript", aliases=[SkillAlias(alias="JS")])
    opening = JobOpening(
        title="React Developer",
        description="Build pages.",
        status=OpeningStatus.OPEN,
        min_match_percent=50,
        pass_percent=60,
        time_limit_minutes=30,
        skills=[
            JobSkill(skill=react, is_required=True),
            JobSkill(skill=javascript, is_required=False),
        ],
    )
    session.add(opening)
    session.commit()
    return opening


@pytest.fixture
def user(sign_in) -> TestClient:
    return sign_in(USER_EMAIL)


def apply(browser: TestClient, opening: JobOpening, mock: str, name: str | None = None):
    return browser.post(
        f"{API}/openings/{opening.id}/applications",
        files={"file": (name or mock, MOCKS[mock], "application/pdf")},
    )


def count(session: Session, model) -> int:
    return session.scalar(select(func.count(model.id)))


def test_a_matching_resume_leads_to_the_quiz(
    session: Session, user: TestClient, opening, resume_folder
):
    response = apply(user, opening, "good_match.pdf", "C:\\My files\\asha.pdf")
    assert (response.status_code, response.json()["code"]) == (201, 201)
    data = response.json()["data"]
    assert data["next"] == "quiz" and data["opening_title"] == "React Developer"

    application = session.scalars(select(Application)).one()
    assert (application.is_matched, application.match_percent) == (True, 100)
    resume = session.scalars(select(Resume)).one()
    assert resume.original_filename == "asha.pdf" and resume.created_by == application.user_id
    assert "ASHA VERMA" in resume.raw_text
    stored = resume_folder / resume.stored_path
    assert stored.read_bytes() == MOCKS["good_match.pdf"] and "asha" not in stored.name
    known = session.scalars(select(ResumeSkill).where(ResumeSkill.skill_id.is_not(None))).all()
    assert {skill.name for skill in known} == {"JavaScript", "React"}


@pytest.mark.parametrize("mock", ["missing_a_required_skill.pdf", "mechanical_background.pdf"])
def test_an_unmatched_resume_is_only_received(session: Session, user, opening, mock: str):
    response = apply(user, opening, mock)
    assert response.status_code == 201
    assert response.json()["data"]["next"] == "received"
    assert session.scalars(select(Application)).one().is_matched is False
    found = session.execute(select(ApplicationSkill.skill_name, ApplicationSkill.is_found)).all()
    assert found == [("React", False), ("JavaScript", False)]


def test_candidates_never_see_the_match_result(user: TestClient, sign_in, opening):
    other = sign_in("other@example.com")
    matched = apply(user, opening, "good_match.pdf", "a.pdf")
    unmatched = apply(other, opening, "mechanical_background.pdf", "b.pdf")
    fields = {"id", "opening_id", "opening_title", "resume_id", "applied_at", "next"}
    for browser, response in ((user, matched), (other, unmatched)):
        assert set(response.json()["data"]) == fields
        application = response.json()["data"]
        replies = [
            response.text,
            browser.get(f"{API}/applications").text,
            browser.get(f"{API}/applications/{application['id']}").text,
            browser.get(f"{API}/resumes").text,
            browser.get(f"{API}/resumes/{application['resume_id']}").text,
        ]
        for word in ("match", "percent", "found", "required", "score", "raw_text", "stored"):
            assert not any(word in reply for reply in replies), word
    # Apart from "next", nothing gives away which of the two was matched.
    assert matched.json()["message"] == unmatched.json()["message"]


def test_applying_twice_is_refused(session: Session, user: TestClient, opening, resume_folder):
    apply(user, opening, "good_match.pdf")
    assert_error(apply(user, opening, "good_match.pdf"), 409, "ALREADY_APPLIED")
    assert count(session, Resume) == len(list(resume_folder.iterdir())) == 1


def test_a_double_click_on_apply(session: Session, user, opening, resume_folder, monkeypatch):
    apply(user, opening, "good_match.pdf")
    # The first check runs before the other request has saved, and the second one after.
    answers = iter([False, True])
    monkeypatch.setattr(ApplicationRepository, "has_applied", lambda *args: next(answers))
    assert_error(apply(user, opening, "good_match.pdf"), 409, "ALREADY_APPLIED")
    assert count(session, Resume) == len(list(resume_folder.iterdir())) == 1


@pytest.mark.parametrize(
    ("mock", "status"),
    [
        ("missing_education_heading.pdf", "wrong_format"),
        ("scanned.pdf", "failed"),
        ("renamed_text_file.pdf", "failed"),
    ],
)
def test_a_refused_file_does_not_use_up_the_application(
    session: Session, user: TestClient, opening, resume_folder, mock: str, status: str
):
    response = apply(user, opening, mock)
    assert response.status_code in (400, 422) and response.json()["data"] is None
    rejected = session.scalars(select(Resume)).one()
    assert (rejected.status, rejected.stored_path, rejected.raw_text) == (status, None, None)
    assert not resume_folder.exists() and count(session, PersonalInfo) == 0
    assert user.get(f"{API}/resumes").json()["data"] == []
    assert_error(user.get(f"{API}/resumes/{rejected.id}"), 404, "RESUME_NOT_FOUND")

    assert apply(user, opening, "good_match.pdf").status_code == 201


@pytest.mark.parametrize("status", [OpeningStatus.DRAFT, OpeningStatus.CLOSED])
def test_only_open_openings_accept_applications(session: Session, user, opening, status):
    opening.status = status
    session.commit()
    assert_error(apply(user, opening, "good_match.pdf"), 404, "OPENING_NOT_FOUND")
    assert count(session, Resume) == 0


def test_a_failed_save_leaves_no_pdf(session: Session, user, opening, resume_folder, monkeypatch):
    def fail(*args):
        raise RuntimeError("The disk is full")

    monkeypatch.setattr(ApplicationRepository, "add", fail)
    assert_error(apply(user, opening, "good_match.pdf"), 500, "INTERNAL_ERROR")
    assert list(resume_folder.iterdir()) == []
    assert count(session, Resume) == 0


def test_resume_details_and_file(user: TestClient, opening):
    resume_id = apply(user, opening, "good_match.pdf").json()["data"]["resume_id"]
    data = user.get(f"{API}/resumes/{resume_id}").json()["data"]
    assert data["personal_info"]["email"] == "asha.verma@example.com"
    assert data["skills"][0] == "JavaScript" and data["achievements"][0].startswith("Won")
    assert data["work_experiences"][0]["start_date"] == "2023-01-01"
    file = user.get(f"{API}/resumes/{resume_id}/file")
    assert file.content == MOCKS["good_match.pdf"]
    assert file.headers["content-type"] == "application/pdf"
    assert "good_match.pdf" in file.headers["content-disposition"]


def test_nobody_else_can_open_a_resume_or_application(client, user, sign_in, admin, opening):
    data = apply(user, opening, "good_match.pdf").json()["data"]
    resume, application = f"{API}/resumes/{data['resume_id']}", f"{API}/applications/{data['id']}"
    client.cookies.clear()
    for browser in (sign_in("other@example.com"), admin):
        assert_error(browser.get(resume), 404, "RESUME_NOT_FOUND")
        assert_error(browser.get(f"{resume}/file"), 404, "RESUME_NOT_FOUND")
        assert_error(browser.delete(resume), 404, "RESUME_NOT_FOUND")
        assert_error(browser.get(application), 404, "APPLICATION_NOT_FOUND")
        assert browser.get(f"{API}/applications").json()["data"] == []
    for url in (resume, f"{resume}/file", application, f"{API}/applications", f"{API}/resumes"):
        assert_error(client.get(url), 401, "NOT_LOGGED_IN")
    assert_error(apply(client, opening, "good_match.pdf"), 401, "NOT_LOGGED_IN")


def test_a_used_resume_cannot_be_deleted(session: Session, user: TestClient, opening):
    data = apply(user, opening, "good_match.pdf").json()["data"]
    url = f"{API}/resumes/{data['resume_id']}"
    assert_error(user.delete(url), 409, "RESUME_IN_USE")
    session.delete(session.get(Application, data["id"]))
    session.commit()
    assert user.delete(url).status_code == 200
    assert_error(user.get(url), 404, "RESUME_NOT_FOUND")
    assert session.get(Resume, data["resume_id"]).is_active is False


def test_permanently_deleting_a_user_removes_their_pdfs(
    session: Session, user, admin, sign_in, opening, resume_folder
):
    apply(user, opening, "good_match.pdf")
    apply(sign_in("other@example.com"), opening, "fresher.pdf")
    user_id = session.scalar(select(User.id).where(User.email == USER_EMAIL))
    admin.delete(f"{API}/admin/users/{user_id}")
    assert len(list(resume_folder.iterdir())) == 2
    admin.delete(f"{API}/admin/users/{user_id}?permanent=true")
    assert [path.name for path in resume_folder.iterdir()] == [
        session.scalars(select(Resume.stored_path)).one()
    ]


def test_logs_hold_no_resume_details(user: TestClient, opening, caplog, capfd):
    apply(user, opening, "good_match.pdf")
    apply(user, opening, "good_match.pdf")
    logged = caplog.text + json.dumps(capfd.readouterr())
    assert "/applications" in logged
    assert not any(text in logged for text in ("ASHA", "asha", "98400", "Bluepeak"))
