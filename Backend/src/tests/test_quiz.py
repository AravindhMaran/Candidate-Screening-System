from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.models import (
    Application,
    JobOpening,
    JobSkill,
    OpeningStatus,
    Question,
    QuestionOption,
    QuizAnswer,
    QuizAttempt,
    QuizEvent,
    Resume,
    ResumeStatus,
    Skill,
    User,
)
from src.repositories.quiz_repository import QuizRepository
from src.tests.helpers import USER_EMAIL, assert_error

API = "/api/v1"
COUNT = 12


def add_opening(session: Session, title: str, skill: str) -> JobOpening:
    opening = JobOpening(
        title=title,
        description="Work",
        status=OpeningStatus.OPEN,
        min_match_percent=50,
        pass_percent=60,
        time_limit_minutes=30,
        skills=[JobSkill(skill=Skill(name=skill), is_required=True)],
    )
    session.add(opening)
    session.flush()
    session.add_all(
        Question(
            job_opening_id=opening.id,
            question_text=f"{title} question {number}",
            position=number,
            options=[
                QuestionOption(label=label, option_text=f"{label}{number}", is_correct=label == "B")
                for label in "ABCD"
            ],
        )
        for number in range(1, COUNT + 1)
    )
    session.commit()
    return opening


def add_application(session: Session, opening: JobOpening, email: str, **values) -> Application:
    user_id = session.scalar(select(User.id).where(User.email == email))
    resume = Resume(
        user_id=user_id,
        original_filename="a.pdf",
        file_hash="x",
        file_size=1,
        status=ResumeStatus.PARSED,
    )
    session.add(resume)
    session.flush()
    details = {"match_percent": 100, "is_matched": True} | values
    application = Application(
        user_id=user_id, job_opening_id=opening.id, resume_id=resume.id, **details
    )
    session.add(application)
    session.commit()
    return application


@pytest.fixture
def opening(session: Session, clock) -> JobOpening:
    return add_opening(session, "React", "React")


@pytest.fixture
def user(sign_in, clock) -> TestClient:
    return sign_in(USER_EMAIL)


@pytest.fixture
def application(session: Session, opening: JobOpening, user) -> Application:
    return add_application(session, opening, USER_EMAIL)


@pytest.fixture
def url(application: Application) -> str:
    return f"{API}/applications/{application.id}/quiz"


def start(user: TestClient, url: str) -> dict:
    response = user.post(f"{url}/start")
    assert response.status_code == 200, response.text
    return response.json()["data"]


def option_id(question: dict, letter: str) -> int:
    """The id of an option by its letter in the Excel file. B is always correct."""
    return next(o["id"] for o in question["options"] if o["option_text"].startswith(letter))


def answer(user: TestClient, url: str, question: dict, letter: str):
    body = {"option_id": option_id(question, letter)}
    return user.put(f"{url}/answers/{question['id']}", json=body)


def report(user: TestClient, url: str, event_type: str = "left_page") -> str:
    response = user.post(f"{url}/events", json={"event_type": event_type})
    assert response.status_code == 200, response.text
    return response.json()["data"]["result"]


def saved_attempt(session: Session) -> QuizAttempt:
    session.expire_all()
    return session.scalars(select(QuizAttempt)).one()


# --- Starting ---


def test_instructions_before_starting(session: Session, user, url: str):
    data = user.get(url).json()["data"]
    assert (data["status"], data["question_count"]) == ("not_started", COUNT)
    assert (data["time_limit_minutes"], data["questions"]) == (30, [])
    assert session.scalar(select(func.count(QuizAttempt.id))) == 0


def test_order_is_shuffled_once_and_kept(session: Session, user, url: str, clock):
    first = start(user, url)
    clock.advance(minutes=5)
    again = start(user, url)
    refreshed = user.get(url).json()["data"]
    assert first["questions"] == again["questions"] == refreshed["questions"]
    assert (first["seconds_left"], again["seconds_left"]) == (1800, 1500)
    assert session.scalar(select(func.count(QuizAttempt.id))) == 1

    texts = [question["question_text"] for question in first["questions"]]
    in_file = [f"React question {number}" for number in range(1, COUNT + 1)]
    assert sorted(texts) == sorted(in_file) and texts != in_file
    letters = {"".join(o["option_text"][0] for o in q["options"]) for q in first["questions"]}
    assert len(letters) > 1 and all(sorted(order) == list("ABCD") for order in letters)


def test_two_candidates_get_different_orders(session: Session, sign_in, opening, user, url: str):
    other = sign_in("other@example.com")
    application = add_application(session, opening, "other@example.com")
    mine = start(user, url)["questions"]
    theirs = start(other, f"{API}/applications/{application.id}/quiz")["questions"]
    assert [q["id"] for q in mine] != [q["id"] for q in theirs]


def test_a_double_click_on_start(session: Session, user, url: str, monkeypatch):
    first = start(user, url)
    get_by_application = QuizRepository.get_by_application
    answers = iter([None])  # The first check runs before the other request has saved.
    monkeypatch.setattr(
        QuizRepository,
        "get_by_application",
        lambda self, row_id: next(answers, get_by_application(self, row_id)),
    )
    assert start(user, url)["questions"] == first["questions"]
    assert session.scalar(select(func.count(QuizAnswer.id))) == COUNT


def test_deleted_questions_are_left_out(session: Session, user, opening, url: str):
    session.scalars(select(Question)).first().is_active = False
    session.commit()
    assert len(start(user, url)["questions"]) == COUNT - 1


def test_an_unmatched_candidate_cannot_start(session: Session, user, application, url: str):
    application.is_matched = False
    session.commit()
    assert_error(user.get(url), 404, "QUIZ_NOT_AVAILABLE")
    assert_error(user.post(f"{url}/start"), 404, "QUIZ_NOT_AVAILABLE")

    application.override_at = datetime.now(UTC)  # An admin allowed it.
    session.commit()
    assert start(user, url)["status"] == "in_progress"


def test_closing_the_opening(session: Session, user, opening, url: str):
    listed = lambda: user.get(f"{API}/applications").json()["data"][0]["next"]  # noqa: E731
    opening.status = OpeningStatus.CLOSED
    session.commit()
    assert_error(user.post(f"{url}/start"), 404, "QUIZ_NOT_AVAILABLE")
    assert listed() == "received"

    opening.status = OpeningStatus.OPEN
    session.commit()
    questions = start(user, url)["questions"]
    opening.status = OpeningStatus.CLOSED
    session.commit()
    assert listed() == "quiz"  # Someone who has started can finish.
    assert answer(user, url, questions[0], "B").status_code == 200
    assert user.post(f"{url}/submit").json()["data"]["status"] == "submitted"


def test_nobody_else_can_use_the_quiz(client, user, sign_in, admin, url: str):
    question = start(user, url)["questions"][0]
    for browser in (sign_in("other@example.com"), admin):
        for response in (
            browser.get(url),
            browser.post(f"{url}/start"),
            browser.post(f"{url}/submit"),
            answer(browser, url, question, "B"),
            browser.post(f"{url}/events", json={"event_type": "left_page"}),
        ):
            assert_error(response, 404, "APPLICATION_NOT_FOUND")
    client.cookies.clear()
    assert_error(client.get(url), 401, "NOT_LOGGED_IN")


# --- Answering and scoring ---


def test_answers_are_kept_and_scored(session: Session, user, url: str):
    questions = start(user, url)["questions"]
    for question in questions[:3]:
        assert answer(user, url, question, "B").status_code == 200
    answer(user, url, questions[3], "A")
    answer(user, url, questions[0], "C")  # Changing an answer replaces it.

    shown = user.get(url).json()["data"]["questions"]
    assert shown[0]["selected_option_id"] == option_id(questions[0], "C")
    assert shown[4]["selected_option_id"] is None

    assert user.post(f"{url}/submit").json()["data"]["status"] == "submitted"
    attempt = saved_attempt(session)
    assert (attempt.score, attempt.total_questions) == (2, COUNT)
    assert user.get(f"{API}/applications").json()["data"][0]["next"] == "received"


def test_everything_right_scores_everything(session: Session, user, url: str):
    for question in start(user, url)["questions"]:
        answer(user, url, question, "B")
    user.post(f"{url}/submit")
    assert saved_attempt(session).score == COUNT


def test_candidates_never_see_answers_or_scores(user, url: str, clock):
    question = start(user, url)["questions"][0]
    assert set(question) == {"id", "question_text", "options", "selected_option_id"}
    assert set(question["options"][0]) == {"id", "option_text"}
    replies = [
        user.get(url).text,
        answer(user, url, question, "B").text,
        user.post(f"{url}/events", json={"event_type": "left_page"}).text,
        user.post(f"{url}/submit").text,
        user.get(url).text,
        user.get(f"{API}/applications").text,
    ]
    for word in ("correct", "score", "pass", "label", "position"):
        assert not any(word in reply for reply in replies), word


def test_options_and_questions_must_belong_together(session: Session, user, url: str):
    questions = start(user, url)["questions"]
    other = add_opening(session, "Python", "Python")
    foreign = session.scalars(select(Question).where(Question.job_opening_id == other.id)).first()
    first = f"{url}/answers/{questions[0]['id']}"
    wrong_option = {"option_id": option_id(questions[1], "B")}
    assert_error(user.put(first, json=wrong_option), 404, "OPTION_NOT_FOUND")
    body = {"option_id": foreign.options[1].id}
    assert_error(user.put(first, json=body), 404, "OPTION_NOT_FOUND")
    assert_error(user.put(f"{url}/answers/{foreign.id}", json=body), 404, "QUESTION_NOT_FOUND")
    assert_error(user.put(first, json={"option_id": "B"}), 422, "VALIDATION_ERROR")


def test_nothing_can_be_done_before_starting(user, url: str):
    assert_error(user.post(f"{url}/submit"), 409, "QUIZ_NOT_STARTED")
    assert_error(user.put(f"{url}/answers/1", json={"option_id": 1}), 409, "QUIZ_NOT_STARTED")
    response = user.post(f"{url}/events", json={"event_type": "left_page"})
    assert_error(response, 409, "QUIZ_NOT_STARTED")


def test_nothing_changes_after_submitting(session: Session, user, url: str, clock):
    questions = start(user, url)["questions"]
    answer(user, url, questions[0], "B")
    user.post(f"{url}/submit")
    submitted_at = saved_attempt(session).submitted_at
    clock.advance(minutes=1)
    assert_error(answer(user, url, questions[1], "B"), 409, "QUIZ_ENDED")
    assert user.post(f"{url}/submit").json()["data"]["status"] == "submitted"
    assert start(user, url)["status"] == "submitted"
    assert report(user, url) == "ignored"
    attempt = saved_attempt(session)
    assert (attempt.score, attempt.submitted_at) == (1, submitted_at)
    assert user.get(url).json()["data"]["questions"] == []


# --- Time ---


def test_an_answer_just_in_time_and_one_too_late(session: Session, user, url: str, clock):
    questions = start(user, url)["questions"]
    clock.advance(minutes=29, seconds=59.5)
    assert user.get(url).json()["data"]["seconds_left"] == 1
    assert answer(user, url, questions[0], "B").status_code == 200
    clock.advance(seconds=0.5)
    assert_error(answer(user, url, questions[1], "B"), 409, "QUIZ_ENDED")
    attempt = saved_attempt(session)
    assert (attempt.status, attempt.score) == ("expired", 1)
    assert attempt.submitted_at == attempt.expires_at


@pytest.mark.parametrize("action", ["open", "start", "submit"])
def test_saved_answers_count_when_the_time_runs_out(
    session: Session, user, url: str, clock, action: str
):
    answer(user, url, start(user, url)["questions"][0], "B")
    clock.advance(days=2)
    response = user.get(url) if action == "open" else user.post(f"{url}/{action}")
    assert response.json()["data"]["status"] == "expired"
    assert saved_attempt(session).score == 1


def test_changing_the_time_limit_does_not_affect_a_running_quiz(session, user, opening, url: str):
    start(user, url)
    opening.time_limit_minutes = 5
    session.commit()
    assert user.get(url).json()["data"]["seconds_left"] == 1800


# --- Breaking the rules ---


def test_one_warning_then_blocked(session: Session, user, url: str, clock):
    questions = start(user, url)["questions"]
    answer(user, url, questions[0], "B")
    assert user.get(url).json()["data"]["warning_used"] is False
    assert report(user, url, "right_click") == "warning"
    assert user.get(url).json()["data"]["warning_used"] is True
    assert answer(user, url, questions[1], "B").status_code == 200

    clock.advance(seconds=10)
    assert report(user, url, "left_page") == "blocked"
    attempt = saved_attempt(session)
    assert (attempt.status, attempt.score) == ("blocked", 2)
    assert_error(answer(user, url, questions[2], "B"), 409, "QUIZ_BLOCKED")
    assert_error(user.post(f"{url}/submit"), 409, "QUIZ_BLOCKED")
    assert user.get(url).json()["data"]["status"] == "blocked"
    clock.advance(seconds=10)
    assert report(user, url) == "blocked"
    assert session.scalars(select(QuizEvent.event_type)).all() == ["right_click", "left_page"]


def test_repeats_within_two_seconds_are_the_same_action(session: Session, user, url, clock):
    start(user, url)
    assert report(user, url, "copy_paste") == "warning"
    for _ in range(3):
        clock.advance(seconds=0.6)
        assert report(user, url, "right_click") == "ignored"
    clock.advance(seconds=0.2)  # Exactly two seconds after the one that was recorded.
    assert report(user, url) == "ignored"
    clock.advance(seconds=0.1)
    assert report(user, url) == "blocked"
    assert session.scalar(select(func.count(QuizEvent.id))) == 2


def test_a_rule_break_after_time_ran_out_does_not_block(session: Session, user, url, clock):
    start(user, url)
    report(user, url)
    clock.advance(minutes=31)
    assert report(user, url) == "ignored"
    assert saved_attempt(session).status == "expired"


def test_unknown_events_are_refused(user, url: str):
    start(user, url)
    response = user.post(f"{url}/events", json={"event_type": "sneezed"})
    assert_error(response, 422, "VALIDATION_ERROR")


def test_only_this_quiz_is_blocked(session: Session, user, url: str, clock):
    start(user, url)
    report(user, url)
    clock.advance(seconds=5)
    report(user, url)
    other = add_application(session, add_opening(session, "Python", "Python"), USER_EMAIL)
    assert start(user, f"{API}/applications/{other.id}/quiz")["status"] == "in_progress"
