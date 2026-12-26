"""Reads questions from our Excel template. Nothing here touches the database."""

import re
from datetime import date, time, timedelta
from decimal import Decimal
from io import BytesIO
from zipfile import BadZipFile, ZipFile

from fastapi import status
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

from src.schemas.question_schema import (
    MAX_OPTION_LENGTH,
    MAX_QUESTION_LENGTH,
    ImportPreview,
    PreviewOption,
    PreviewQuestion,
    RowMessage,
)
from src.utils.exceptions.custom_app_exception import CustomAppException
from src.utils.exceptions.error_codes import ErrorCode
from src.utils.logger.logger import get_logger

logger = get_logger("question_import")

LABELS = ("A", "B", "C", "D")
HEADINGS = ("Question", *(f"Option {label}" for label in LABELS), "Correct Answer")
MAX_FILE_SIZE = 2 * 1024 * 1024
MAX_UNZIPPED_SIZE = 50 * 1024 * 1024  # An .xlsx is a zip, so a small file can hide a huge one.
MAX_QUESTIONS = 200

# These stop making sense when the options are shuffled.
LETTER = r"\(?[A-D]\)?"
SHUFFLE_PROBLEMS = (
    re.compile(r"\b(all|any|both|either|neither|none)\s+of\s+(the\s+)?(above|these|those)\b", re.I),
    re.compile(r"\bthe\s+above\b", re.I),
    # "Both A and B", "A, B and C", "a & b"
    re.compile(
        rf"^\W*((both|either|neither|only|options?)\s+)?{LETTER}"
        rf"((\s*,\s*|\s+)?(and|or|nor|&|,)\s*(options?\s+)?{LETTER})+(\s+only)?[\s.]*$",
        re.I,
    ),
    # "Only A", "Option B". Capital letters only, because "a" is also a word.
    re.compile(rf"^\W*(?i:both|only|options?)\s+{LETTER}[\s.]*$"),
)
NUMBER_FORMAT = re.compile(r"(?P<thousands>#,##)?0(\.(?P<decimals>0+))?(?P<percent>%)?")


class CellError(ValueError):
    """The cell holds something that cannot be shown the way the admin typed it."""


def read_questions(filename: str, content: bytes) -> ImportPreview:
    """Check a file and return its questions, with any errors and warnings by row number."""
    _check_file(filename, content)
    try:
        rows = _read_rows(content)
    except CustomAppException:
        raise
    except Exception as error:
        # openpyxl raises many kinds of error for damaged files.
        logger.warning("Could not read an Excel file: %s", type(error).__name__)
        raise _bad_file("We could not read this file. It may be damaged.") from None
    if not rows:
        raise _bad_file("There are no questions in the first sheet of this file.")
    if len(rows) > MAX_QUESTIONS:
        raise _bad_file(f"A file can have at most {MAX_QUESTIONS} questions.")

    preview = ImportPreview(questions=[], errors=[], warnings=[])
    first_seen: dict[str, int] = {}
    for number, cells in rows:
        _check_row(number, cells, preview)
        question = " ".join(preview.questions[-1].question_text.lower().split())
        if question and question in first_seen:
            message = f"This is the same question as row {first_seen[question]}."
            preview.warnings.append(RowMessage(row=number, message=message))
        first_seen.setdefault(question, number)
    return preview


def _bad_file(message: str) -> CustomAppException:
    return CustomAppException(status.HTTP_400_BAD_REQUEST, ErrorCode.INVALID_EXCEL_FILE, message)


def _check_file(filename: str, content: bytes) -> None:
    if not filename.lower().endswith(".xlsx"):
        raise _bad_file("Please upload an Excel file that ends in .xlsx.")
    if len(content) > MAX_FILE_SIZE:
        raise _bad_file(f"The file is larger than {MAX_FILE_SIZE // 1024 // 1024} MB.")
    try:
        with ZipFile(BytesIO(content)) as archive:
            is_workbook = "[Content_Types].xml" in archive.namelist()
            unzipped_size = sum(entry.file_size for entry in archive.infolist())
    except BadZipFile:
        is_workbook, unzipped_size = False, 0
    if not is_workbook:
        raise _bad_file("This is not a real .xlsx file, or it has a password.")
    if unzipped_size > MAX_UNZIPPED_SIZE:
        raise _bad_file("This file holds too much data. Use a new copy of the template.")


def _read_rows(content: bytes) -> list[tuple[int, dict]]:
    """Row numbers and their cells by heading, from the first sheet. Blank rows are skipped."""
    workbook = load_workbook(BytesIO(content), read_only=True)
    try:
        sheet = workbook.worksheets[0]
        sheet.reset_dimensions()  # Some programs save the wrong size, which would hide rows.
        rows = sheet.iter_rows()
        columns = _find_columns(next(rows, ()))
        found = []
        for number, row in enumerate(rows, start=2):
            cells = {
                heading: row[index] if index < len(row) else None
                for heading, index in columns.items()
            }
            if any(cell is not None and _has_content(cell.value) for cell in cells.values()):
                found.append((number, cells))
        return found
    finally:
        workbook.close()


def _has_content(value: object) -> bool:
    return value is not None and str(value).strip() != ""


def _find_columns(first_row: tuple) -> dict[str, int]:
    names = [" ".join(str(cell.value or "").lower().split()) for cell in first_row]
    for heading in HEADINGS:
        count = names.count(heading.lower())
        if count == 0:
            raise _bad_file(f'The first row has no "{heading}" heading. Please use our template.')
        if count > 1:
            raise _bad_file(f'The first row has the heading "{heading}" more than once.')
    return {heading: names.index(heading.lower()) for heading in HEADINGS}


def _check_row(number: int, cells: dict, preview: ImportPreview) -> None:
    def error(message: str) -> None:
        preview.errors.append(RowMessage(row=number, message=message))

    texts = {}
    unreadable = set()
    for heading in HEADINGS:
        try:
            texts[heading] = _cell_text(cells[heading])
        except CellError as problem:
            texts[heading] = ""
            unreadable.add(heading)
            error(f"{heading}: {problem}")

    for heading in HEADINGS[:-1]:
        limit = MAX_QUESTION_LENGTH if heading == "Question" else MAX_OPTION_LENGTH
        if not texts[heading] and heading not in unreadable:
            error(f"{heading} is empty.")
        elif len(texts[heading]) > limit:
            error(f"{heading} is longer than {limit} characters.")

    answer = texts["Correct Answer"].upper()
    if answer not in LABELS and "Correct Answer" not in unreadable:
        error("Correct Answer must be A, B, C or D.")

    options = [
        PreviewOption(label=label, option_text=texts[f"Option {label}"], is_correct=label == answer)
        for label in LABELS
    ]
    labels_by_text: dict[str, str] = {}
    for option in options:
        # Letter case matters: "print" and "Print" are different answers in a coding question.
        same = labels_by_text.setdefault(option.option_text, option.label)
        if option.option_text and same != option.label:
            error(f"Options {same} and {option.label} are the same.")
        if any(pattern.search(option.option_text) for pattern in SHUFFLE_PROBLEMS):
            preview.warnings.append(
                RowMessage(
                    row=number,
                    message=f'Option {option.label} says "{option.option_text}". Options are '
                    "shuffled for each candidate, so this may not make sense.",
                )
            )
    preview.questions.append(
        PreviewQuestion(row=number, question_text=texts["Question"], options=options)
    )


def _cell_text(cell) -> str:
    """The text of a cell as the admin sees it in Excel."""
    value = None if cell is None else cell.value
    if value is None:
        return ""
    if cell.data_type == "f":
        raise CellError("contains a formula. Format the cell as Text and type it again.")
    if cell.data_type == "e":
        raise CellError("contains an Excel error.")
    if isinstance(value, str):
        return value.replace("_x000D_", "").replace("\r\n", "\n").strip()
    if isinstance(value, bool):
        return str(value).upper()
    if isinstance(value, date | time | timedelta):
        raise CellError("Excel turned this into a date. Format the cell as Text and type it again.")
    return _number_text(value, cell.number_format)


def _number_text(value: int | float, number_format: str) -> str:
    if number_format in ("General", "@"):
        # Decimal avoids "1e-05". A whole number is shown as "10", not "10.0".
        text = format(Decimal(repr(value)), "f")
        return text.rstrip("0").rstrip(".") if "." in text else text
    match = NUMBER_FORMAT.fullmatch(number_format)
    if match is None:
        raise CellError("uses a special number format. Format the cell as Text and type it again.")
    style = f"{',' if match['thousands'] else ''}.{len(match['decimals'] or '')}"
    return format(value, style + ("%" if match["percent"] else "f"))


def make_template() -> bytes:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Questions"
    sheet.append(HEADINGS)
    sheet.freeze_panes = "A2"
    for column, width in zip("ABCDEF", (60, 25, 25, 25, 25, 16), strict=True):
        sheet.column_dimensions[column].width = width
        heading = sheet[f"{column}1"]
        heading.font = Font(bold=True, color="FFFFFF")
        heading.fill = PatternFill("solid", fgColor="1D63B8")
        for row in range(2, MAX_QUESTIONS + 2):
            # As text, Excel keeps "1/2" and "50%" exactly as typed.
            sheet[f"{column}{row}"].number_format = "@"
            sheet[f"{column}{row}"].alignment = Alignment(wrap_text=True, vertical="top")
    answers = DataValidation(type="list", formula1='"A,B,C,D"', allow_blank=True)
    answers.error = "Choose A, B, C or D."
    answers.showErrorMessage = True
    answers.add(f"F2:F{MAX_QUESTIONS + 1}")
    sheet.add_data_validation(answers)

    # On its own sheet, so the example is never imported by mistake.
    guide = workbook.create_sheet("How to fill this in")
    guide.column_dimensions["A"].width = 60
    for column in "BCDEF":
        guide.column_dimensions[column].width = 16
    for line in (
        "Write your questions in the Questions sheet, one per row. This sheet is not imported.",
        "Keep the headings in the first row as they are.",
        "Fill in all four options, and choose A, B, C or D as the correct answer.",
        'Avoid options such as "All of the above", because options are shuffled.',
        f"A file can have up to {MAX_QUESTIONS} questions.",
    ):
        guide.append([line])
    guide.append([])
    guide.append(["Example:"])
    guide.append(HEADINGS)
    for cell in guide[guide.max_row]:
        cell.font = Font(bold=True)
    guide.append(["What is 3 + 2 * 2 in Python?", "10", "8", "7", "12", "C"])

    file = BytesIO()
    workbook.save(file)
    return file.getvalue()
