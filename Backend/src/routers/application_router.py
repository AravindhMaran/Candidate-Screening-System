from fastapi import APIRouter, UploadFile, status

from src.dependencies.auth_dependencies import CurrentUser
from src.dependencies.database_dependencies import DbSession
from src.schemas.application_schema import ApplicationResponse
from src.schemas.response_schema import ApiResponse
from src.services.application_service import ApplicationService
from src.services.file_check_service import MAX_FILE_SIZE

router = APIRouter(tags=["Applications"])


@router.post("/openings/{opening_id}/applications", status_code=status.HTTP_201_CREATED)
def apply(
    opening_id: int, file: UploadFile, db: DbSession, user: CurrentUser
) -> ApiResponse[ApplicationResponse]:
    # One byte over the limit is enough to know that the file is too large.
    content = file.file.read(MAX_FILE_SIZE + 1)
    application = ApplicationService(db).apply(opening_id, user, file.filename or "", content)
    return ApiResponse(
        code=status.HTTP_201_CREATED,
        message="Your response has been received.",
        data=application,
    )


@router.get("/applications")
def list_applications(db: DbSession, user: CurrentUser) -> ApiResponse[list[ApplicationResponse]]:
    applications = ApplicationService(db).list_applications(user)
    return ApiResponse(message="Applications loaded.", data=applications)


@router.get("/applications/{application_id}")
def get_application(
    application_id: int, db: DbSession, user: CurrentUser
) -> ApiResponse[ApplicationResponse]:
    application = ApplicationService(db).get_application(application_id, user)
    return ApiResponse(message="Application loaded.", data=application)
