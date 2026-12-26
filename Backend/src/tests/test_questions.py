from datetime import UTC, datetime
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile

import pytest
from fastapi.testclient import TestClient
from openpyxl import Workbook, load_workbook
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.models import (
    Application,
    JobOpening,
    JobSkill,
    OpeningStatus,
    Question,
    QuestionOption,
    QuizAttempt,
    Resume,
    ResumeStatus,
    Skill,
    User,
)
from src.repositories.question_repository import QuestionRepository
from src.services.question_import_service import HEADINGS, make_template, read_questions
from src.tests.helpers import assert_error
from src.utils.exceptions.custom_app_exception import CustomAppException

ADMIN = "/api/v1/admin"
GOOD = ["What is 3 + 2 * 2 in Python?", "10", "8", "7", "12", "C"]
OTHER = ["Which one is a list?", "[]", "{}", "()", "''", "A"]


def excel(*rows, headings=HEADINGS, formats: dict[str, str] | None = None) -> bytes:
    workbook = Workbook()
    workbook.active.append(headings)
    for row in rows:
        workbook.active.append(row)
    for cell, number_format in (formats or {}).items():
        workbook.active[cell].number_format = number_format
    file = BytesIO()
    workbook.save(file)
    return file.getvalue()


def changed(**cells) -> list:
    """The good row with some cells replaced, such as A="..." for option A."""
    keys = ["question", "A", "B", "C", "D", "answer"]
    return [cells.get(key, value) for key, value in zip(keys, GOOD, strict=True)]


def messages(items) -> list[tuple[int, str]]:
    return [(item.row, item.message) for item in items]


@pytest.fixture
def opening(session: Session) -> JobOpening:
    opening = JobOpening(
        title="Dev",
        description="Work",
        min_match_percent=50,
        pass_percent=50,
        time_limit_minutes=30,
    )
    opening.skills = [JobSkill(skill=Skill(name="Python"), is_required=True)]
    session.add(opening)
    session.commit()
    return opening


@pytest.fixture
def url(opening: JobOpening) -> str:
    return f"{ADMIN}/openings/{opening.id}/questions"


def send(admin: TestClient, url: str, content: bytes, name: str = "questions.xlsx"):
    return admin.post(url, files={"file": (name, content)})


def import_rows(admin: TestClient, url: str, *rows) -> list[dict]:
    response = send(admin, f"{url}/import", excel(*rows))
    assert response.status_code == 200, response.text
    return response.json()["data"]


def start_a_quiz(session: Session, opening: JobOpening) -> None:
    user = session.scalars(select(User)).first()
    resume = Resume(
        user_id=user.id,
        original_filename="a.pdf",
        stored_path="a.pdf",
        file_hash="x",
        file_size=1,
        status=ResumeStatus.PARSED,
        raw_text="",
    )
    session.add(resume)
    session.flush()
    application = Application(
        user_id=user.id,
        job_opening_id=opening.id,
        resume_id=resume.id,
        match_percent=100,
        is_matched=True,
    )
    session.add(application)
    session.flush()
    now = datetime.now(UTC)
    session.add(
        QuizAttempt(
            application_id=application.id, started_at=now, expires_at=now, total_questions=1
        )
    )
    session.commit()


# --- Reading the file ---


def test_a_good_file():
    preview = read_questions("Q.XLSX", excel(GOOD, [None] * 6, ["  "], OTHER))
    assert (preview.errors, preview.warnings) == ([], [])
    assert [question.row for question in preview.questions] == [2, 5]
    first = preview.questions[0]
    assert first.question_text == GOOD[0]
    assert [option.option_text for option in first.options] == ["10", "8", "7", "12"]
    assert [option.label for option in first.options if option.is_correct] == ["C"]


@pytest.mark.parametrize(
    ("row", "expected"),
    [
        (changed(question="  "), "Question is empty."),
        (changed(B=None), "Option B is empty."),
        (changed(answer=None), "Correct Answer must be A, B, C or D."),
        (changed(answer="E"), "Correct Answer must be A, B, C or D."),
        (changed(A="8 "), "Options A and B are the same."),
        (changed(question="x" * 2001), "Question is longer than 2000 characters."),
        (changed(D="x" * 501), "Option D is longer than 500 characters."),
        (changed(A="=1+1"), "Option A: contains a formula."),
        (changed(A="#N/A"), "Option A: contains an Excel error."),
        (changed(A=datetime(2026, 1, 2)), "Option A: Excel turned this into a date."),
    ],
)
def test_errors_name_the_row(row: list, expected: str):
    errors = messages(read_questions("q.xlsx", excel(OTHER, row)).errors)
    assert len(errors) == 1
    assert errors[0][0] == 3 and errors[0][1].startswith(expected)


def test_every_problem_is_reported_at_once():
    errors = read_questions(
        "q.xlsx", excel(changed(A=None, B=None, answer="?"), [None, "x"])
    ).errors
    assert [error.row for error in errors] == [2, 2, 2, 3, 3, 3, 3, 3]


@pytest.mark.parametrize(
    "option",
    [
        "All of the above",
        "none of these",
        "Both A and B",
        "A, B and C",
        "a & b",
        "(A) or (C)",
        "Only A",
        "Option B",
    ],
)
def test_options_that_break_when_shuffled_give_a_warning(option: str):
    preview = read_questions("q.xlsx", excel(changed(D=option)))
    assert preview.errors == []
    assert len(preview.warnings) == 1
    assert "Option D" in preview.warnings[0].message and preview.warnings[0].row == 2


@pytest.mark.parametrize(
    "option",
    [
        "A",
        "C and C++",
        "Only C#",
        "Only a list",
        "Above 100",
        "Both lists and tuples",
        "a and b are 1",
    ],
)
def test_ordinary_options_give_no_warning(option: str):
    assert read_questions("q.xlsx", excel(changed(D=option))).warnings == []


def test_repeated_question_gives_a_warning():
    repeated = changed(question=GOOD[0].upper().replace(" ", "  "))
    preview = read_questions("q.xlsx", excel(GOOD, OTHER, repeated))
    assert preview.errors == []
    assert messages(preview.warnings) == [(4, "This is the same question as row 2.")]


@pytest.mark.parametrize(
    ("value", "number_format", "expected"),
    [
        (10, "General", "10"),
        (10.0, "General", "10"),
        (100, "General", "100"),
        (0.1, "General", "0.1"),
        (0.00001, "General", "0.00001"),
        (-2.5, "General", "-2.5"),
        (10.5, "0.00", "10.50"),
        (0.5, "0%", "50%"),
        (1234567, "#,##0", "1,234,567"),
        (True, "General", "TRUE"),
        ("1/2", "@", "1/2"),
        ("for x in y:\n    pass", "General", "for x in y:\n    pass"),
    ],
)
def test_values_stay_as_typed(value, number_format: str, expected: str):
    content = excel(changed(A=value), formats={"B2": number_format})
    preview = read_questions("q.xlsx", content)
    assert preview.errors == []
    assert preview.questions[0].options[0].option_text == expected


def test_a_special_number_format_is_an_error():
    content = excel(changed(A=0.5), formats={"B2": "# ?/?"})
    assert "special number format" in read_questions("q.xlsx", content).errors[0].message


def test_headings_can_be_reordered_and_differ_in_case():
    headings = [" correct  answer ", "Notes", *[name.upper() for name in HEADINGS[:-1]]]
    preview = read_questions("q.xlsx", excel(["c", "ignored", *GOOD[:-1]], headings=headings))
    assert preview.errors == [] and preview.questions[0].options[2].is_correct


def zip_of(name: str, size: int) -> bytes:
    file = BytesIO()
    with ZipFile(file, "w", ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", "")
        archive.writestr(name, b"0" * size)
    return file.getvalue()


@pytest.mark.parametrize(
    ("name", "content", "message"),
    [
        ("q.xls", excel(GOOD), "ends in .xlsx"),
        ("q.xlsx", b"%PDF-1.7 not excel", "not a real .xlsx"),
        ("q.xlsx", b"", "not a real .xlsx"),
        ("q.xlsx", excel(GOOD)[:-200], "not a real .xlsx"),
        ("q.xlsx", zip_of("word/document.xml", 10), "could not read"),
        ("q.xlsx", zip_of("xl/huge.xml", 51 * 1024 * 1024), "too much data"),
        ("q.xlsx", b"x" * (2 * 1024 * 1024 + 1), "larger than 2 MB"),
        ("q.xlsx", excel(), "no questions"),
        ("q.xlsx", excel(GOOD, headings=HEADINGS[:-1]), '"Correct Answer"'),
        ("q.xlsx", excel(GOOD, headings=[*HEADINGS, "Question"]), "more than once"),
        ("q.xlsx", excel(*[GOOD] * 201), "at most 200"),
    ],
)
def test_unusable_files_are_refused(name: str, content: bytes, message: str):
    with pytest.raises(CustomAppException, match=".") as refused:
        read_questions(name, content)
    assert refused.value.error_code == "INVALID_EXCEL_FILE"
    assert message in refused.value.message


def test_the_template_works(admin: TestClient):
    response = admin.get(f"{ADMIN}/questions/template")
    assert "question_template.xlsx" in response.headers["content-disposition"]
    with pytest.raises(CustomAppException, match="no questions"):
        read_questions("q.xlsx", response.content)

    workbook = load_workbook(BytesIO(make_template()))
    for column, value in zip("ABCDEF", GOOD, strict=True):
        workbook["Questions"][f"{column}2"] = value
    filled = BytesIO()
    workbook.save(filled)
    preview = read_questions("q.xlsx", filled.getvalue())
    assert (len(preview.questions), preview.errors, preview.warnings) == (1, [], [])


# --- Importing ---


def test_preview_saves_nothing(session: Session, admin: TestClient, url: str):
    data = send(admin, f"{url}/preview", excel(GOOD, changed(answer="Z"))).json()["data"]
    assert len(data["questions"]) == 2
    assert data["errors"] == [{"row": 3, "message": "Correct Answer must be A, B, C or D."}]
    assert session.scalar(select(func.count(Question.id))) == 0


def test_import_then_publish(session: Session, admin: TestClient, opening, url: str):
    saved = import_rows(admin, url, GOOD, OTHER)
    assert [question["question_text"] for question in saved] == [GOOD[0], OTHER[0]]
    assert saved[0]["options"][2] == {"label": "C", "option_text": "7", "is_correct": True}
    assert admin.get(url).json()["data"] == saved
    assert session.scalars(select(Question.position)).all() == [1, 2]
    published = admin.patch(f"{ADMIN}/openings/{opening.id}", json={"status": "open"})
    assert published.json()["data"]["question_count"] == 2


def test_a_file_with_errors_changes_nothing(admin: TestClient, url: str):
    saved = import_rows(admin, url, GOOD)
    refused = send(admin, f"{url}/import", excel(OTHER, changed(B=None)))
    assert_error(refused, 422, "QUESTIONS_HAVE_ERRORS")
    assert_error(send(admin, f"{url}/import", b"no"), 400, "INVALID_EXCEL_FILE")
    assert admin.get(url).json()["data"] == saved


def test_importing_again_replaces_the_questions(session: Session, admin: TestClient, url: str):
    import_rows(admin, url, GOOD, OTHER)
    import_rows(admin, url, OTHER)
    assert [q["question_text"] for q in admin.get(url).json()["data"]] == [OTHER[0]]
    assert session.scalar(select(func.count(QuestionOption.id))) == 4


def test_a_failure_halfway_saves_nothing(admin: TestClient, url: str, monkeypatch):
    saved = import_rows(admin, url, GOOD)
    replace_all = QuestionRepository.replace_all

    def fail_after_saving(self, *args) -> None:
        replace_all(self, *args)
        raise RuntimeError("The disk is full")

    monkeypatch.setattr(QuestionRepository, "replace_all", fail_after_saving)
    assert_error(send(admin, f"{url}/import", excel(OTHER)), 500, "INTERNAL_ERROR")
    assert admin.get(url).json()["data"] == saved


def test_import_needs_a_file_and_an_opening(admin: TestClient, url: str):
    assert_error(admin.post(f"{url}/import"), 422, "VALIDATION_ERROR")
    missing = f"{ADMIN}/openings/999/questions"
    assert_error(admin.get(missing), 404, "OPENING_NOT_FOUND")
    assert_error(send(admin, f"{missing}/import", excel(GOOD)), 404, "OPENING_NOT_FOUND")


# --- Editing ---


def test_editing_a_question(admin: TestClient, url: str):
    question = import_rows(admin, url, GOOD)[0]
    options = [option | {"is_correct": option["label"] == "A"} for option in question["options"]]
    options[1]["option_text"] = " nine "
    body = {"question_text": "New?", "options": options}
    edited = admin.patch(f"{ADMIN}/questions/{question['id']}", json=body).json()["data"]
    assert edited["question_text"] == "New?"
    assert [option["is_correct"] for option in edited["options"]] == [True, False, False, False]
    assert edited["options"][1]["option_text"] == "nine"
    # And back from A to D, so both directions are covered.
    options = [option | {"is_correct": option["label"] == "D"} for option in options]
    edited = admin.patch(f"{ADMIN}/questions/{question['id']}", json={"options": options})
    assert edited.json()["data"]["options"][3]["is_correct"] is True


def test_bad_edits_are_refused(admin: TestClient, url: str):
    question = import_rows(admin, url, GOOD)[0]
    options = question["options"]
    for body in (
        {"question_text": " "},
        {"options": options[:3]},
        {"options": [option | {"is_correct": False} for option in options]},
        {"options": [option | {"is_correct": True} for option in options]},
        {"options": [option | {"option_text": "same"} for option in options]},
        {"options": [options[0] | {"option_text": ""}, *options[1:]]},
    ):
        response = admin.patch(f"{ADMIN}/questions/{question['id']}", json=body)
        assert_error(response, 422, "VALIDATION_ERROR")
    assert admin.get(url).json()["data"] == [question]


def test_deleting_and_restoring(session: Session, admin: TestClient, opening, url: str):
    first, second = import_rows(admin, url, GOOD, OTHER)
    question_url = f"{ADMIN}/questions/{first['id']}"
    count = lambda: admin.get(f"{ADMIN}/openings/{opening.id}").json()["data"]["question_count"]  # noqa: E731
    admin.delete(question_url)
    assert count() == 1
    admin.patch(question_url, json={"is_active": True})
    assert count() == 2
    admin.delete(f"{question_url}?permanent=true")
    assert [question["id"] for question in admin.get(url).json()["data"]] == [second["id"]]
    assert_error(admin.delete(question_url), 404, "QUESTION_NOT_FOUND")


def test_an_open_opening_keeps_its_last_question(session: Session, admin, opening, url: str):
    question = import_rows(admin, url, GOOD)[0]
    opening.status = OpeningStatus.OPEN
    session.commit()
    question_url = f"{ADMIN}/questions/{question['id']}"
    assert_error(admin.delete(question_url), 409, "OPENING_NOT_READY")
    assert_error(admin.delete(f"{question_url}?permanent=true"), 409, "OPENING_NOT_READY")
    refused = admin.patch(question_url, json={"is_active": False})
    assert_error(refused, 409, "OPENING_NOT_READY")
    assert len(admin.get(url).json()["data"]) == 1


def test_questions_lock_when_someone_starts_the_quiz(session: Session, admin, opening, url: str):
    question = import_rows(admin, url, GOOD)[0]
    opening_url = f"{ADMIN}/openings/{opening.id}"
    assert admin.get(opening_url).json()["data"]["questions_locked"] is False
    start_a_quiz(session, opening)
    assert admin.get(opening_url).json()["data"]["questions_locked"] is True

    question_url = f"{ADMIN}/questions/{question['id']}"
    for response in (
        send(admin, f"{url}/preview", excel(OTHER)),
        send(admin, f"{url}/import", excel(OTHER)),
        admin.patch(question_url, json={"question_text": "Changed"}),
        admin.delete(question_url),
        admin.delete(f"{question_url}?permanent=true"),
    ):
        assert_error(response, 409, "QUESTIONS_LOCKED")
    assert admin.get(url).json()["data"] == [question]
