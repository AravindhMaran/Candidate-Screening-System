"""Keeps the PDFs on disk under random names. The original name is only in the database."""

from pathlib import Path
from uuid import uuid4

from src.config.settings import get_settings
from src.utils.logger.logger import get_logger

logger = get_logger("storage")


def save_pdf(content: bytes) -> str:
    """Return the name to keep in the database."""
    folder = get_settings().resume_folder
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{uuid4().hex}.pdf"
    (folder / name).write_bytes(content)
    return name


def find_pdf(stored_path: str) -> Path | None:
    path = get_settings().resume_folder / stored_path
    return path if path.is_file() else None


def delete_pdf(stored_path: str) -> None:
    try:
        (get_settings().resume_folder / stored_path).unlink(missing_ok=True)
    except OSError as error:
        # The database change is already saved, so report it and carry on.
        logger.error("Could not delete %s: %s", stored_path, type(error).__name__)
