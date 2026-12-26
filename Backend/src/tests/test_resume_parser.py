from datetime import date

import pytest

from scripts.make_mock_resumes import make_mock_resumes
from scripts.make_template import TEMPLATE_PATH, main
from src.config.settings import BASE_DIR
from src.schemas.resume_schema import ParsedResume
from src.services.file_check_service import MAX_FILE_SIZE, PdfText, read_pdf
from src.services.resume_parser_service import parse_resume
from src.services.skill_matching_service import WantedSkill, is_mentioned, match_skills
from src.utils.exceptions.custom_app_exception import CustomAppException

MOCKS = make_mock_resumes()
WORD_FOLDER = BASE_DIR.parent / "misc" / "sample_resumes_from_word"


def parse_file(name: str) -> ParsedResume:
    return parse_resume(read_pdf(name, MOCKS[name]))


def refusal(name: str, content: bytes) -> CustomAppException:
    with pytest.raises(CustomAppException) as refused:
        parse_resume(read_pdf(name, content))
    return refused.value


def resume_text(**sections: str) -> PdfText:
    """A small valid resume, with some sections replaced."""
    parts = {
        "header": "Asha Verma\nEmail: asha@example.com | Phone: +91 98400 12345",
        "work": "",
        "education": "B.Tech | Anna University | 2017 - 2021 | 8.2 CGPA",
        "skills": "Python, SQL",
        "certificates": "",
        "achievements": "",
    } | sections
    return PdfText(
        f"{parts['header']}\nWORK EXPERIENCE\n{parts['work']}\nEDUCATION\n{parts['education']}\n"
        f"TECHNICAL SKILLS\n{parts['skills']}\nCERTIFICATES\n{parts['certificates']}\n"
        f"ACHIEVEMENTS & AWARDS\n{parts['achievements']}",
        [],
    )


# --- The test resumes in the plan ---


@pytest.mark.parametrize(
    "name",
    [
        "good_match.pdf",
        "missing_a_required_skill.pdf",
        "mechanical_background.pdf",
        "fresher.pdf",
        "skills_heading.pdf",
    ],
)
def test_resumes_in_our_format_are_accepted(name: str):
    assert parse_file(name).skills


@pytest.mark.parametrize(
    ("name", "error_code", "message"),
    [
        ("missing_education_heading.pdf", "RESUME_WRONG_FORMAT", "Missing: Education heading."),
        ("headings_only.pdf", "RESUME_WRONG_FORMAT", "email address, phone number"),
        ("sample_text_left_in.pdf", "RESUME_WRONG_FORMAT", "sample text"),
        ("invoice.pdf", "RESUME_WRONG_FORMAT", "Work Experience, Education"),
        ("scanned.pdf", "RESUME_UNREADABLE", "scanned"),
        ("password_protected.pdf", "RESUME_UNREADABLE", "password"),
        ("damaged.pdf", "RESUME_UNREADABLE", "damaged"),
        ("renamed_text_file.pdf", "RESUME_NOT_PDF", "PDF"),
    ],
)
def test_other_files_are_refused(name: str, error_code: str, message: str):
    refused = refusal(name, MOCKS[name])
    assert refused.error_code == error_code
    assert message in refused.message


def test_file_name_and_size_are_checked():
    good = MOCKS["good_match.pdf"]
    assert refusal("resume.docx", good).error_code == "RESUME_NOT_PDF"
    too_large = good + b" " * MAX_FILE_SIZE
    assert refusal("resume.pdf", too_large).error_code == "RESUME_TOO_LARGE"
    read_pdf("RESUME.PDF", good)


def test_details_of_a_good_resume():
    data = parse_file("good_match.pdf")
    assert data.personal_info.model_dump() == {
        "full_name": "ASHA VERMA",
        "email": "asha.verma@example.com",
        "phone": "+91 98400 12345",
        "linkedin_url": "https://linkedin.com/in/asha",
    }
    current, earlier = data.work_experiences
    assert (current.job_title, current.company) == ("Frontend Developer", "Bluepeak Software")
    assert (current.start_date, current.end_date) == (date(2023, 1, 1), None)
    assert current.is_current and not earlier.is_current
    assert (earlier.start_date, earlier.end_date) == (date(2021, 6, 1), date(2022, 12, 1))
    # The first bullet was too long for one line of the page.
    assert len(current.description.splitlines()) == 2
    assert "every day across desktop and mobile browsers" in current.description
    assert data.educations[0].model_dump() == {
        "degree": "B.Tech Computer Science",
        "institution": "Anna University",
        "start_year": 2017,
        "end_year": 2021,
        "grade": "8.2 CGPA",
    }
    assert data.certificates[0].issuer == "Coursera" and data.certificates[0].year == 2022
    assert data.achievements == ["Won the 2020 college hackathon", "Employee of the quarter, 2023"]


# --- PDFs saved by Word itself, from scripts/make_template.py ---


def test_a_resume_saved_by_word():
    path = WORD_FOLDER / "word_resume.pdf"
    data = parse_resume(read_pdf(path.name, path.read_bytes()))
    assert data.personal_info.full_name == "Asha O'Brien-Verma"
    assert data.work_experiences[0].is_current  # "Present" is on the next line of the page.
    assert data.work_experiences[1].start_date == date(2021, 6, 1)
    assert data.educations[0].institution == "College of Engineering Guindy, Anna University"
    assert [education.end_year for education in data.educations] == [2021, 2017]
    assert "React (Hooks, Redux)" in data.skills and len(data.skills) == 14
    assert len(data.achievements) == 2


def test_the_unfilled_template_saved_by_word_is_refused():
    path = WORD_FOLDER / "template.pdf"
    assert "sample text" in refusal(path.name, path.read_bytes()).message


def test_the_template_can_be_created(tmp_path):
    main(tmp_path / "template.docx")
    assert (tmp_path / "template.docx").stat().st_size > 10_000
    assert TEMPLATE_PATH.is_file(), "Run scripts.make_template"


# --- Small differences in layout ---


def test_other_headings_do_not_leak_into_our_sections():
    data = parse_resume(resume_text(skills="Python, SQL\nPROJECTS\nBuilt a shop, with a cart"))
    assert data.skills == ["Python", "SQL"]


@pytest.mark.parametrize(
    ("lines", "expected"),
    [
        ("Python, SQL,\nMachine\nLearning", ["Python", "SQL", "Machine Learning"]),
        ("- Python\n- SQL", ["Python", "SQL"]),
        ("Python\nSQL", ["Python", "SQL"]),
        ("Languages: Python, C++\nTools: Git, Docker.", ["Python", "C++", "Git", "Docker"]),
        ("React (Hooks, Redux), python, Python", ["React (Hooks, Redux)", "python"]),
    ],
)
def test_ways_of_listing_skills(lines: str, expected: list[str]):
    assert parse_resume(resume_text(skills=lines)).skills == expected


@pytest.mark.parametrize(
    ("dates", "start", "end", "is_current"),
    [
        ("Jan 2023 - Present", date(2023, 1, 1), None, True),
        ("January 2020 – Sept 2022", date(2020, 1, 1), date(2022, 9, 1), False),
        ("01/2020 to 12/2021", date(2020, 1, 1), date(2021, 12, 1), False),
        ("2019 - 2021", date(2019, 1, 1), date(2021, 1, 1), False),
        ("Some time ago", None, None, False),
    ],
)
def test_ways_of_writing_dates(dates: str, start, end, is_current: bool):
    job = parse_resume(resume_text(work=f"Developer | Acme | {dates}\n- Work")).work_experiences[0]
    assert (job.start_date, job.end_date, job.is_current) == (start, end, is_current)
    assert (job.job_title, job.description) == ("Developer", "Work")


@pytest.mark.parametrize("nothing", ["None", "- N/A", "Not applicable.", "Fresher"])
def test_sections_that_say_none_are_empty(nothing: str):
    data = parse_resume(resume_text(work=nothing, certificates=nothing, achievements=nothing))
    assert data.work_experiences == data.certificates == data.achievements == []


@pytest.mark.parametrize(
    ("section", "missing"),
    [
        ({"header": "asha@example.com 9840012345"}, "your name"),
        ({"header": "Asha Verma\nPhone: 9840012345"}, "email address"),
        ({"header": "Asha Verma\nasha@example.com\nPhone: 12345"}, "phone number"),
        ({"education": "I studied at Anna University"}, "an education line"),
        ({"skills": "None"}, "technical skills"),
    ],
)
def test_missing_details_are_named(section: dict, missing: str):
    with pytest.raises(CustomAppException) as refused:
        parse_resume(resume_text(**section))
    assert missing in refused.value.message


# --- Matching ---


def wanted(**skills: bool) -> list[WantedSkill]:
    aliases = {"JavaScript": ("JS", "ECMAScript")}
    return [WantedSkill(name, aliases.get(name, ()), needed) for name, needed in skills.items()]


@pytest.mark.parametrize(
    ("skills", "percent", "is_matched"),
    [
        (["Python", "SQL", "React"], 75, True),
        (["Python", "React", "Docker"], 75, False),  # SQL is required.
        (["AutoCAD", "SolidWorks"], 0, False),
        (["Python", "SQL"], 50, False),  # Below the minimum of 60.
    ],
)
def test_the_examples_in_the_design(skills: list[str], percent: int, is_matched: bool):
    needs = wanted(Python=True, SQL=True, React=False, Docker=False)
    result = match_skills(needs, ", ".join(skills), skills, 60)
    assert (result.match_percent, result.is_matched) == (percent, is_matched)
    assert [skill.is_found for skill in result.skills] == [need.name in skills for need in needs]


def test_the_minimum_is_compared_before_rounding():
    needs = wanted(A1=False, B1=False, C1=False)
    assert match_skills(needs, "", ["A1", "B1"], 66).is_matched
    result = match_skills(needs, "", ["A1", "B1"], 67)
    assert (result.match_percent, result.is_matched) == (66, False)


@pytest.mark.parametrize(
    ("name", "text", "is_found"),
    [
        ("Java", "JavaScript", False),
        ("Java", "Used Java, daily", True),
        ("python", "PYTHON.", True),
        ("C++", "C++, C#", True),
        ("C#", "C++", False),
        ("Node.js", "Node.js/Express", True),
        ("Node", "Node.js", False),
        (".NET", "ASP.NET", False),
        (".NET", "(.NET)", True),
        ("SQL", "MySQL and NoSQL", False),
        ("Machine Learning", "machine\nlearning", True),
        ("Go", "Go to market", False),
        ("React", "linkedin.com/in/react-fan", True),
    ],
)
def test_whole_words_only(name: str, text: str, is_found: bool):
    assert is_mentioned(name, text, "") is is_found


@pytest.mark.parametrize(
    ("name", "listed", "is_found"),
    [
        ("C", "C++\nC#", False),
        ("C", "C and C++", True),
        ("R", "R&D", False),
        ("Go", "Go", True),
        ("JS", "Node.js", False),
        ("JS", "js", True),
    ],
)
def test_short_names_are_only_found_in_the_skills_section(name: str, listed: str, is_found: bool):
    assert is_mentioned(name, "", listed) is is_found


def test_addresses_do_not_count_as_skills():
    text = "python.fan@example.com linkedin.com/in/react-fan https://github.com/docker"
    result = match_skills(wanted(Python=False, React=False, Docker=False), text, [], 1)
    assert result.match_percent == 0


def test_other_names_count():
    assert match_skills(wanted(JavaScript=True), "", ["JS"], 100).is_matched
