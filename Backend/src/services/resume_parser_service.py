"""Checks 3 and 4, then reads the details from the text of a resume in our format."""

import re
from datetime import date

from src.schemas.resume_schema import (
    CertificateData,
    EducationData,
    ParsedResume,
    PersonalInfoData,
    WorkExperienceData,
)
from src.services.file_check_service import PdfText
from src.utils.exceptions.custom_app_exception import CustomAppException
from src.utils.exceptions.error_codes import ErrorCode
from src.utils.resume_format import (
    BAR,
    HEADINGS,
    SAMPLE_TEXTS,
    SECTION_BY_HEADING,
    heading_key,
)

# Word's own bullets often arrive as characters from the private use area (U+E000 to U+F8FF).
BULLET = re.compile(r"^\s*(?:[-*•‣◦▪▫●○■□➢➤✓·–—\ue000-\uf8ff]|o(?=\s))\s*")
PAGE_NUMBER = re.compile(r"^(page\s*)?\d{1,2}(\s*(/|of)\s*\d{1,2})?$", re.I)
NOTHING = {"", "none", "n/a", "na", "nil", "not applicable", "no experience", "fresher"}

EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
PHONE = re.compile(r"\+?\(?\d[\d\s().-]{8,20}\d")
LINKEDIN = re.compile(r"(?:https?://)?(?:[\w-]+\.)?linkedin\.com/(?:in|pub)/[\w%-]+", re.I)

MONTHS = ("jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec")
YEAR = r"(?:19|20)\d{2}"
MONTH_AND_YEAR = re.compile(
    rf"(?:(?P<name>{'|'.join(MONTHS)})[a-z]*\.?,?\s+|(?P<number>0?[1-9]|1[0-2])\s*[/.-]\s*)?"
    rf"(?P<year>{YEAR})",
    re.I,
)
PRESENT = re.compile(r"present|current(ly)?|now|today|till\s+date|ongoing", re.I)
RANGE_DASH = re.compile(r"\s*(?:[-–—]|\bto\b|\buntil\b)\s*", re.I)


def parse_resume(pdf: PdfText) -> ParsedResume:
    header, sections = _split_sections(pdf.text)

    missing = [heading for section, heading in HEADINGS.items() if section not in sections]
    if missing:
        raise _wrong_format(f"Missing: {_listed(missing, 'heading')}.")

    text = _squash(pdf.text)
    leftovers = [sample for sample in SAMPLE_TEXTS if _squash(sample) in text]
    if leftovers:
        raise _wrong_format(f'Replace or remove the sample text "{leftovers[0]}".')

    name = _find_name(header)
    contact = "\n".join(header)
    email = EMAIL.search(contact)
    phone = _find_phone(contact)
    educations = _read_education(sections["education"])
    skills = _read_skills(sections["skills"])
    missing = [
        label
        for label, value in (
            ("your name on the first line", name),
            ("email address", email),
            ("phone number", phone),
            ("an education line such as Degree | College | 2019 - 2023 | Grade", educations),
            ("technical skills", skills),
        )
        if not value
    ]
    if missing:
        raise _wrong_format(f"Missing: {_listed(missing)}.")

    return ParsedResume(
        personal_info=PersonalInfoData(
            full_name=name,
            email=email.group(),
            phone=phone,
            linkedin_url=_find_linkedin(contact, pdf.links),
        ),
        work_experiences=_read_work(sections["work_experience"]),
        educations=educations,
        skills=skills,
        certificates=_read_certificates(sections["certificates"]),
        achievements=_read_bullets(sections["achievements"]),
    )


def _wrong_format(reason: str) -> CustomAppException:
    return CustomAppException(
        422, ErrorCode.RESUME_WRONG_FORMAT, f"Please use the sample format. {reason}"
    )


def _listed(items: list[str], noun: str = "") -> str:
    ending = f" {noun}{'s' if len(items) > 1 else ''}" if noun else ""
    return ", ".join(items) + ending


def _squash(text: str) -> str:
    """Ignore letter case, spacing and line breaks when comparing."""
    return re.sub(r"\s+", "", text).lower()


# --- Splitting the page ---


def _split_sections(text: str) -> tuple[list[str], dict[str, list[str]]]:
    header: list[str] = []
    sections: dict[str, list[str]] = {}
    current: list[str] = header
    for raw_line in text.splitlines():
        line = re.sub(r"[│¦｜]", BAR, raw_line).strip()
        if not line or PAGE_NUMBER.match(line):
            continue
        key = heading_key(BULLET.sub("", line))
        if key in SECTION_BY_HEADING:
            section = SECTION_BY_HEADING[key]
            # Text under a heading we do not use goes into a list that nothing reads.
            current = [] if section is None else sections.setdefault(section, [])
        else:
            current.append(line)
    for section, lines in sections.items():
        sections[section] = [line for line in lines if not _says_nothing(line)]
    return header, sections


def _says_nothing(line: str) -> bool:
    return BULLET.sub("", line).strip(" .").lower() in NOTHING


def _cells(line: str) -> list[str]:
    return [" ".join(cell.split()) for cell in line.split(BAR)]


def _cell(cells: list[str], index: int) -> str | None:
    return cells[index] or None if index < len(cells) else None


# --- Personal details ---


def _find_name(header: list[str]) -> str | None:
    for line in header:
        candidate = " ".join(line.split(BAR)[0].split())
        if heading_key(candidate) in ("resume", "cv", "curriculum vitae"):
            continue
        # Letters of any language, with the marks that names use.
        is_name = (
            2 <= len(candidate) <= 100
            and sum(character.isalpha() for character in candidate) >= 2
            and not re.search(r"[\d@:/_]", candidate)
        )
        return candidate if is_name else None
    return None


def _find_phone(contact: str) -> str | None:
    for line in contact.splitlines():
        for match in PHONE.finditer(line):
            digits = sum(character.isdigit() for character in match.group())
            if 10 <= digits <= 15:
                return " ".join(match.group().split())
    return None


def _find_linkedin(contact: str, links: list[str]) -> str | None:
    # The page may only say "LinkedIn", with the address behind the link.
    match = LINKEDIN.search(contact) or LINKEDIN.search("\n".join(links))
    if match is None:
        return None
    url = match.group()
    return url if url.lower().startswith("http") else f"https://{url}"


# --- Dates ---


def _find_date(text: str) -> date | None:
    match = MONTH_AND_YEAR.fullmatch(text.strip())
    if match is None:
        return None
    month = 1
    if match["name"]:
        month = MONTHS.index(match["name"].lower()) + 1
    elif match["number"]:
        month = int(match["number"])
    return date(int(match["year"]), month, 1)


def _read_dates(text: str | None) -> tuple[date | None, date | None, bool]:
    """Start, end and whether it is the current job. All empty if this is not a date range."""
    parts = [part for part in RANGE_DASH.split(text or "") if part]
    if len(parts) == 1:
        return _find_date(parts[0]), None, False
    if len(parts) == 2 and (start := _find_date(parts[0])):
        if PRESENT.fullmatch(parts[1].strip()):
            return start, None, True
        if end := _find_date(parts[1]):
            return start, end, False
    return None, None, False


# --- Sections ---


def _read_bullets(lines: list[str]) -> list[str]:
    """One entry per bullet, joining lines that were too long for the page."""
    has_bullets = any(BULLET.match(line) for line in lines)
    entries: list[str] = []
    for line in lines:
        text = BULLET.sub("", line).strip()
        if entries and has_bullets and not BULLET.match(line):
            entries[-1] += f" {text}"
        else:
            entries.append(text)
    return [entry for entry in entries if entry]


def _group_entries(lines: list[str], is_complete) -> list[tuple[list[str], list[str]]]:
    """Pairs of (cells, the lines below them).

    A line with bars that was too long for the page is joined to the next one, if that
    makes it complete.
    """
    entries: list[tuple[list[str], list[str]]] = []
    for line in lines:
        plain = BULLET.sub("", line)
        cells = _cells(plain)
        if entries and not entries[-1][1] and not is_complete(entries[-1][0]):
            joined = _cells(f"{BAR.join(entries[-1][0])} {plain}")
            if is_complete(joined) and not is_complete(cells):
                entries[-1] = (joined, [])
                continue
        is_entry = BAR in line and (is_complete(cells) or not BULLET.match(line))
        if is_entry and cells[0]:
            entries.append((cells, []))
        elif entries:
            entries[-1][1].append(line)
    return entries


def _is_job(cells: list[str]) -> bool:
    start, end, is_current = _read_dates(_cell(cells, 2))
    return bool(start and (end or is_current))


def _read_work(lines: list[str]) -> list[WorkExperienceData]:
    jobs = []
    for cells, details in _group_entries(lines, _is_job):
        start, end, is_current = _read_dates(_cell(cells, 2))
        jobs.append(
            WorkExperienceData(
                job_title=cells[0],
                company=_cell(cells, 1),
                start_date=start,
                end_date=end,
                is_current=is_current,
                description="\n".join(_read_bullets(details)) or None,
            )
        )
    return jobs


def _years(text: str | None) -> list[int]:
    return [int(year) for year in re.findall(rf"\b{YEAR}\b", text or "")]


def _is_education(cells: list[str]) -> bool:
    return len(cells) >= 3 and all(cells[:2]) and bool(_years(cells[2]))


def _read_education(lines: list[str]) -> list[EducationData]:
    """Only lines in our layout, because at least one is needed to accept a resume."""
    entries = []
    for cells, extra in _group_entries(lines, _is_education):
        if not _is_education(cells):
            continue
        years = _years(cells[2])
        is_ongoing = len(years) == 1 and PRESENT.search(cells[2]) is not None
        grade = _cell(cells, 3)
        if grade and extra and len(extra[0]) <= 15 and not BULLET.match(extra[0]):
            grade += f" {extra[0]}"  # "8.2" at the end of one line and "CGPA" on the next.
        entries.append(
            EducationData(
                degree=cells[0],
                institution=cells[1],
                start_year=years[0] if len(years) > 1 or is_ongoing else None,
                end_year=None if is_ongoing else years[-1],
                grade=grade,
            )
        )
    return entries


def _is_certificate(cells: list[str]) -> bool:
    return len(cells) >= 3 and all(cells[:2]) and bool(_years(cells[2]))


def _read_certificates(lines: list[str]) -> list[CertificateData]:
    certificates = []
    if not any(BAR in line for line in lines):
        # Not our layout, but the names are still useful.
        return [CertificateData(name=name) for name in _read_bullets(lines)]
    for cells, _ in _group_entries(lines, _is_certificate):
        years = _years(_cell(cells, 2))
        certificates.append(
            CertificateData(
                name=cells[0], issuer=_cell(cells, 1), year=years[-1] if years else None
            )
        )
    return certificates


def _read_skills(lines: list[str]) -> list[str]:
    has_commas = any(re.search(r"[,;|]", line) for line in lines)
    text = ""
    for line in lines:
        # "Languages: Python, Java" is a group name followed by skills.
        plain = re.sub(r"^[^,;:|]{1,40}:\s*", "", BULLET.sub("", line))
        starts_new = not has_commas or plain != line
        text += (", " if starts_new else " ") + plain
    skills: dict[str, str] = {}
    # Commas inside brackets do not separate skills: "React (Hooks, Redux)".
    for item in re.split(r"[,;|](?![^()]*\))", text):
        name = " ".join(item.split()).rstrip(".").strip()
        if any(character.isalnum() for character in name):
            skills.setdefault(name.lower(), name)
    return list(skills.values())
