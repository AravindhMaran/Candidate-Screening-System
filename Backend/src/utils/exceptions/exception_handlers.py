from collections.abc import Mapping
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException

from src.schemas.response_schema import ErrorResponse
from src.utils.exceptions.custom_app_exception import CustomAppException
from src.utils.exceptions.error_codes import ErrorCode
from src.utils.logger.logger import get_logger

logger = get_logger("errors")

HTTP_ERROR_CODES = {
    status.HTTP_404_NOT_FOUND: ErrorCode.NOT_FOUND,
    status.HTTP_405_METHOD_NOT_ALLOWED: ErrorCode.METHOD_NOT_ALLOWED,
}


def error_response(
    request: Request,
    status_code: int,
    error_code: ErrorCode,
    message: str,
    data: Any = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    body = ErrorResponse(
        request_id=request.state.request_id,
        code=status_code,
        error_code=error_code,
        message=message,
        data=data,
    )
    return JSONResponse(body.model_dump(mode="json"), status_code=status_code, headers=headers)


async def handle_app_exception(request: Request, exc: CustomAppException) -> JSONResponse:
    logger.warning("%s %s", exc.status_code, exc.error_code)
    return error_response(request, exc.status_code, exc.error_code, exc.message)


async def handle_validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
    # The submitted values are left out, because they may be private.
    fields = [
        {"field": ".".join(str(part) for part in error["loc"]), "message": error["msg"]}
        for error in exc.errors()
    ]
    return error_response(
        request,
        422,
        ErrorCode.VALIDATION_ERROR,
        "Some of the information sent is not valid.",
        data={"fields": fields},
    )


async def handle_http_exception(request: Request, exc: HTTPException) -> JSONResponse:
    is_server_error = exc.status_code >= 500
    default_code = ErrorCode.INTERNAL_ERROR if is_server_error else ErrorCode.BAD_REQUEST
    return error_response(
        request,
        exc.status_code,
        HTTP_ERROR_CODES.get(exc.status_code, default_code),
        HTTPStatus(exc.status_code).phrase,
        headers=exc.headers,
    )


async def handle_database_conflict(request: Request, exc: IntegrityError) -> JSONResponse:
    """The database refused a change that passed our checks, usually because two people
    saved at the same moment. Logged in full, in case it is a bug instead."""
    logger.error("Database conflict", exc_info=exc)
    return error_response(
        request,
        status.HTTP_409_CONFLICT,
        ErrorCode.CONFLICT,
        "Someone else changed this at the same time. Refresh the page and try again.",
    )


async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    logger.error("Unexpected error", exc_info=exc, extra={"request_id": request.state.request_id})
    return error_response(
        request,
        status.HTTP_500_INTERNAL_SERVER_ERROR,
        ErrorCode.INTERNAL_ERROR,
        "Something went wrong on our side. Please try again.",
    )


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(CustomAppException, handle_app_exception)
    app.add_exception_handler(RequestValidationError, handle_validation_error)
    app.add_exception_handler(HTTPException, handle_http_exception)
    app.add_exception_handler(IntegrityError, handle_database_conflict)
    app.add_exception_handler(Exception, handle_unexpected_error)
