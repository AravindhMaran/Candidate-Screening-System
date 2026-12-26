from src.utils.exceptions.error_codes import ErrorCode


class CustomAppException(Exception):
    """Every expected error is raised as this. The message is shown to the user."""

    def __init__(self, status_code: int, error_code: ErrorCode, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.error_code = error_code
        self.message = message
