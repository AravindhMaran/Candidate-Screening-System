from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field

from src.utils.exceptions.error_codes import ErrorCode
from src.utils.logger.logger import request_id_var


class ApiResponse[T](BaseModel):
    """The shape of every successful JSON response."""

    request_id: str = Field(default_factory=request_id_var.get)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    code: int = 200
    message: str
    data: T | None = None


class ErrorResponse(BaseModel):
    """The shape of every error response."""

    request_id: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    code: int
    error_code: ErrorCode
    message: str
    data: Any = None
