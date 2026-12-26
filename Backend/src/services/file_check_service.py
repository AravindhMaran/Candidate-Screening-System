"""Checks 1 and 2: is it really a PDF, and can we read its text?"""

import logging
import re
import unicodedata
from dataclasses import dataclass
from io import BytesIO

import pdfplumber
from fastapi import status

from src.utils.exceptions.custom_app_exception import CustomAppException
from src.utils.exceptions.error_codes import ErrorCode
from src.utils.logger.logger import get_logger

logger = get_logger("file_check")
# pdfminer warns about small faults in many ordinary PDFs.
logging.getLogger("pdfminer").setLevel(logging.ERROR)

MAX_FILE_SIZE = 5 * 1024 * 1024
MAX_PAGES = 10
MIN_TEXT_LENGTH = 100


@dataclass(frozen=True)
class PdfText:
    text: str
    links: list[str]


def read_pdf(filename: str, content: bytes) -> PdfText:
    if not filename.lower().endswith(".pdf") or not content.startswith(b"%PDF"):
        raise CustomAppException(
            status.HTTP_400_BAD_REQUEST, ErrorCode.RESUME_NOT_PDF, "Please upload a PDF file."
        )
    if len(content) > MAX_FILE_SIZE:
        raise CustomAppException(
            status.HTTP_400_BAD_REQUEST,
            ErrorCode.RESUME_TOO_LARGE,
            f"Your file is larger than {MAX_FILE_SIZE // 1024 // 1024} MB.",
        )
    try:
        with pdfplumber.open(BytesIO(content)) as pdf:
            page_count = len(pdf.pages)
            pages, links = [], []
            for page in pdf.pages[:MAX_PAGES]:
                # A gap is a space if it is wide for that font size, so small text reads well too.
                pages.append(page.extract_text(x_tolerance_ratio=0.15))
                links += [link["uri"] for link in page.hyperlinks if link.get("uri")]
                page.close()
    except Exception as error:
        # Damaged and password-protected files raise many kinds of error.
        logger.warning("Could not read a PDF: %s", type(error).__name__)
        raise _unreadable() from None
    if page_count > MAX_PAGES:
        raise CustomAppException(
            422,
            ErrorCode.RESUME_WRONG_FORMAT,
            f"Your resume has {page_count} pages. The most we accept is {MAX_PAGES}.",
        )
    # NFKC turns look-alike characters, such as joined "fi" letters, into the usual ones.
    text = unicodedata.normalize("NFKC", "\n".join(pages))
    # pdfplumber writes "(cid:127)" for a symbol it cannot name. At the start of a line that is
    # a bullet. If the whole page is like this, too little text is left and the file is refused.
    text = re.sub(r"^\s*\(cid:\d+\)", "•", text, flags=re.M)
    text = re.sub(r"\(cid:\d+\)", "", text)
    if len("".join(text.split())) < MIN_TEXT_LENGTH:
        raise _unreadable()
    return PdfText(text, links)


def _unreadable() -> CustomAppException:
    return CustomAppException(
        422,
        ErrorCode.RESUME_UNREADABLE,
        "We could not read the text in this PDF. It may be scanned, damaged or have a password. "
        "Save your resume as a PDF from Word and try again.",
    )
