import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from src.models import JobOpening, JobSkill, Question, SkillAlias
from src.repositories.skill_repository import SkillRepository
from src.tests.helpers import USER_EMAIL, assert_error

SKILLS = "/api/v1/admin/skills"
OPENINGS = "/api/v1/admin/openings"
PUBLIC = "/api/v1/openings"


def add_skill(admin: TestClient, name: str, *aliases: str) -> int:
    response = admin.post(SKILLS, json={"name": name, "aliases": aliases})
    assert (response.status_code, response.json()["code"]) == (201, 201)
    return response.json()["data"]["id"]


def details(**changes) -> dict:
    return {
        "title": "Python Developer",
        "description": "Build APIs.",
        "min_match_percent": 60,
        "pass_percent": 70,
        "time_limit_minutes": 30,
        "skills": [],
    } | changes


def add_opening(admin: TestClient, **changes) -> dict:
    response = admin.post(OPENINGS, json=details(**changes))
    assert (response.status_code, response.json()["code"]) == (201, 201)
    return response.json()["data"]


def add_question(session: Session, opening_id: int, **values) -> Question:
    question = Question(job_opening_id=opening_id, question_text="?", position=1, **values)
    session.add(question)
    session.commit()
    return question


@pytest.fixture
def published(session: Session, admin: TestClient) -> dict:
    skill = {"skill_id": add_skill(admin, "Python"), "is_required": True}
    opening = add_opening(admin, skills=[skill])
    add_question(session, opening["id"])
    response = admin.patch(f"{OPENINGS}/{opening['id']}", json={"status": "open"})
    assert response.status_code == 200
    return response.json()["data"]


# --- Skills ---


def test_skill_names_are_tidied(admin: TestClient):
    response = admin.post(
        SKILLS, json={"name": "  Node   JS ", "aliases": ["Node", "node", "NODE JS", " Nodejs "]}
    )
    skill = response.json()["data"]
    assert (skill["name"], skill["aliases"]) == ("Node JS", ["Node", "Nodejs"])


@pytest.mark.parametrize("taken", ["python", "PY"])
@pytest.mark.parametrize("used_as", ["name", "alias"])
def test_a_name_cannot_belong_to_two_skills(admin: TestClient, taken: str, used_as: str):
    add_skill(admin, "Python", "py")
    body = {"name": taken} if used_as == "name" else {"name": "Other", "aliases": [taken]}
    assert_error(admin.post(SKILLS, json=body), 409, "SKILL_NAME_TAKEN")
    other = add_skill(admin, "Something else")
    assert_error(admin.patch(f"{SKILLS}/{other}", json=body), 409, "SKILL_NAME_TAKEN")
    assert len(admin.get(SKILLS).json()["data"]) == 2


@pytest.mark.parametrize(
    "body",
    [
        {"name": "  "},
        {"name": "A, B"},
        {"name": "x" * 101},
        {"name": "A", "aliases": [""]},
        {"name": "A", "id": 5},
        {},
    ],
)
def test_bad_skills_are_refused(admin: TestClient, body: dict):
    assert_error(admin.post(SKILLS, json=body), 422, "VALIDATION_ERROR")


def test_editing_a_skill(session: Session, admin: TestClient):
    skill_id = add_skill(admin, "Javascript", "js", "ecmascript")
    kept = session.scalar(select(SkillAlias.id).where(SkillAlias.alias == "js"))
    url = f"{SKILLS}/{skill_id}"

    changed = admin.patch(url, json={"name": "JavaScript", "aliases": ["JS", "Vanilla JS"]})
    assert changed.json()["data"]["aliases"] == ["JS", "Vanilla JS"]
    assert session.scalar(select(SkillAlias.id).where(SkillAlias.alias == "JS")) == kept

    # Using one of its own other names as the main name is fine.
    changed = admin.patch(url, json={"name": "js"}).json()["data"]
    assert (changed["name"], changed["aliases"]) == ("js", ["Vanilla JS"])
    add_skill(admin, "ECMAScript")  # The removed name is free again.


def test_deleting_and_restoring_a_skill(session: Session, admin: TestClient):
    skill_id = add_skill(admin, "Python", "py")
    assert admin.delete(f"{SKILLS}/{skill_id}").status_code == 200
    assert admin.get(SKILLS).json()["data"][0]["is_active"] is False
    refused = admin.post(SKILLS, json={"name": "python"})
    assert_error(refused, 409, "SKILL_NAME_TAKEN")
    assert "restore" in refused.json()["message"]
    skill = {"skill_id": skill_id, "is_required": True}
    assert_error(admin.post(OPENINGS, json=details(skills=[skill])), 404, "SKILL_NOT_FOUND")

    admin.patch(f"{SKILLS}/{skill_id}", json={"is_active": True})
    add_opening(admin, skills=[skill])


def test_permanently_deleting_a_skill(session: Session, admin: TestClient):
    skill_id = add_skill(admin, "Python", "py")
    assert admin.delete(f"{SKILLS}/{skill_id}?permanent=true").status_code == 200
    assert session.scalars(select(SkillAlias)).all() == []
    assert_error(admin.delete(f"{SKILLS}/{skill_id}"), 404, "SKILL_NOT_FOUND")


def test_a_skill_in_use_cannot_be_deleted(admin: TestClient):
    skill_id = add_skill(admin, "Python")
    opening = add_opening(admin, skills=[{"skill_id": skill_id, "is_required": True}])
    admin.delete(f"{OPENINGS}/{opening['id']}")  # It can be restored, so it still counts.
    url = f"{SKILLS}/{skill_id}"
    assert_error(admin.delete(url), 409, "SKILL_IN_USE")
    assert_error(admin.delete(f"{url}?permanent=true"), 409, "SKILL_IN_USE")
    assert_error(admin.patch(url, json={"is_active": False}), 409, "SKILL_IN_USE")
    admin.delete(f"{OPENINGS}/{opening['id']}?permanent=true")
    assert admin.delete(url).status_code == 200


def test_two_people_adding_the_same_skill_at_once(admin: TestClient, monkeypatch):
    add_skill(admin, "Python")
    # The other request saved after this one had checked.
    monkeypatch.setattr(SkillRepository, "find_by_any_name", lambda *args, **kwargs: None)
    refused = admin.post(SKILLS, json={"name": "Python"})
    assert_error(refused, 409, "CONFLICT")
    assert IntegrityError.__name__ not in refused.text


# --- Openings, as an admin ---


def test_new_opening_is_a_draft(session: Session, admin: TestClient):
    python, react = add_skill(admin, "Python"), add_skill(admin, "React")
    opening = add_opening(
        admin,
        title="  Python Developer ",
        skills=[
            {"skill_id": python, "is_required": True},
            {"skill_id": react, "is_required": False},
        ],
    )
    assert opening["status"] == "draft" and opening["title"] == "Python Developer"
    assert opening["question_count"] == 0
    assert opening["skills"] == [
        {"skill_id": python, "name": "Python", "is_required": True},
        {"skill_id": react, "name": "React", "is_required": False},
    ]
    assert admin.get(f"{OPENINGS}/{opening['id']}").json()["data"] == opening
    assert admin.get(OPENINGS).json()["data"] == [opening]
    assert session.get(JobOpening, opening["id"]).created_by is not None


@pytest.mark.parametrize(
    "changes",
    [
        {"min_match_percent": -1},
        {"min_match_percent": 101},
        {"pass_percent": -1},
        {"pass_percent": 101},
        {"time_limit_minutes": 0},
        {"title": "  "},
        {"description": ""},
        {"skills": [{"skill_id": 1, "is_required": True}, {"skill_id": 1, "is_required": False}]},
    ],
)
def test_bad_openings_are_refused(admin: TestClient, changes: dict):
    assert_error(admin.post(OPENINGS, json=details(**changes)), 422, "VALIDATION_ERROR")
    opening = add_opening(admin)
    url = f"{OPENINGS}/{opening['id']}"
    assert_error(admin.patch(url, json=changes), 422, "VALIDATION_ERROR")
    assert admin.get(url).json()["data"] == opening


def test_percentages_can_be_0_and_100(admin: TestClient):
    add_opening(admin, min_match_percent=0, pass_percent=100)


def test_a_new_opening_cannot_be_created_as_open(admin: TestClient):
    assert_error(admin.post(OPENINGS, json=details(status="open")), 422, "VALIDATION_ERROR")


def test_changing_skills_keeps_the_others(session: Session, admin: TestClient):
    ids = [add_skill(admin, name) for name in ("Python", "SQL", "React")]
    chosen = [{"skill_id": skill_id, "is_required": True} for skill_id in ids]
    url = f"{OPENINGS}/{add_opening(admin, skills=chosen[:2])['id']}"
    kept = session.scalar(select(JobSkill.id).where(JobSkill.skill_id == ids[1]))

    wanted = [chosen[1] | {"is_required": False}, chosen[2]]
    changed = admin.patch(url, json={"skills": wanted}).json()["data"]
    assert {(s["name"], s["is_required"]) for s in changed["skills"]} == {
        ("SQL", False),
        ("React", True),
    }
    assert session.scalar(select(JobSkill.id).where(JobSkill.skill_id == ids[1])) == kept
    # Changing something else leaves the skills alone.
    assert admin.patch(url, json={"title": "New"}).json()["data"]["skills"] == changed["skills"]


def test_publishing_needs_a_skill_and_a_question(session: Session, admin: TestClient):
    opening = add_opening(admin)
    url = f"{OPENINGS}/{opening['id']}"

    def publish():
        return admin.patch(url, json={"status": "open"})

    assert_error(publish(), 409, "OPENING_NOT_READY")
    assert "one skill and one question" in publish().json()["message"]
    skill = {"skill_id": add_skill(admin, "Python"), "is_required": False}
    admin.patch(url, json={"skills": [skill]})
    assert publish().json()["message"].endswith("at least one question.")
    add_question(session, opening["id"], is_active=False)  # Deleted questions do not count.
    assert_error(publish(), 409, "OPENING_NOT_READY")
    assert admin.get(url).json()["data"]["status"] == "draft"

    add_question(session, opening["id"])
    data = publish().json()["data"]
    assert (data["status"], data["question_count"]) == ("open", 1)


def test_an_open_opening_keeps_at_least_one_skill(admin: TestClient, published: dict):
    url = f"{OPENINGS}/{published['id']}"
    assert_error(admin.patch(url, json={"skills": []}), 409, "OPENING_NOT_READY")
    assert len(admin.get(url).json()["data"]["skills"]) == 1


def test_permanently_deleting_an_opening(session: Session, admin: TestClient, published: dict):
    url = f"{OPENINGS}/{published['id']}"
    assert admin.delete(f"{url}?permanent=true").status_code == 200
    assert_error(admin.get(url), 404, "OPENING_NOT_FOUND")
    assert session.scalars(select(JobSkill)).all() == session.scalars(select(Question)).all() == []


# --- Openings, as a candidate ---


def test_candidates_never_receive_admin_only_fields(sign_in, published: dict):
    user = sign_in(USER_EMAIL)
    expected = {key: published[key] for key in ("id", "title", "description", "skills")}
    assert user.get(PUBLIC).json()["data"] == [expected]
    assert user.get(f"{PUBLIC}/{published['id']}").json()["data"] == expected


@pytest.mark.parametrize(
    "change", [{"status": "draft"}, {"status": "closed"}, {"is_active": False}]
)
def test_candidates_only_see_open_openings(admin, sign_in, published: dict, change: dict):
    user = sign_in(USER_EMAIL)
    admin.patch(f"{OPENINGS}/{published['id']}", json=change)
    assert user.get(PUBLIC).json()["data"] == []
    assert_error(user.get(f"{PUBLIC}/{published['id']}"), 404, "OPENING_NOT_FOUND")


def test_visitors_cannot_see_openings(client: TestClient, sign_in, published: dict):
    client.cookies.clear()
    assert_error(client.get(PUBLIC), 401, "NOT_LOGGED_IN")
    assert_error(client.get(f"{PUBLIC}/{published['id']}"), 401, "NOT_LOGGED_IN")
