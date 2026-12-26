from fastapi import APIRouter, Depends, status

from src.dependencies.auth_dependencies import get_current_user
from src.dependencies.database_dependencies import DbSession
from src.schemas.opening_schema import (
    AdminOpeningResponse,
    OpeningCreate,
    OpeningResponse,
    OpeningUpdate,
)
from src.schemas.response_schema import ApiResponse
from src.services.opening_service import OpeningService

router = APIRouter(prefix="/openings", tags=["Openings"], dependencies=[Depends(get_current_user)])
admin_router = APIRouter(prefix="/openings", tags=["Admin: openings"])


# --- For candidates ---


@router.get("")
def list_open_openings(db: DbSession) -> ApiResponse[list[OpeningResponse]]:
    openings = [OpeningResponse.model_validate(row) for row in OpeningService(db).list_open()]
    return ApiResponse(message="Openings loaded.", data=openings)


@router.get("/{opening_id}")
def get_open_opening(opening_id: int, db: DbSession) -> ApiResponse[OpeningResponse]:
    opening = OpeningService(db).get_open(opening_id)
    return ApiResponse(message="Opening loaded.", data=OpeningResponse.model_validate(opening))


# --- For admins ---


@admin_router.get("")
def list_openings(db: DbSession) -> ApiResponse[list[AdminOpeningResponse]]:
    rows = OpeningService(db).list_openings()
    openings = [AdminOpeningResponse.model_validate(row) for row in rows]
    return ApiResponse(message="Openings loaded.", data=openings)


@admin_router.post("", status_code=status.HTTP_201_CREATED)
def create_opening(details: OpeningCreate, db: DbSession) -> ApiResponse[AdminOpeningResponse]:
    opening = OpeningService(db).create_opening(details)
    return ApiResponse(
        code=status.HTTP_201_CREATED,
        message="Opening created.",
        data=AdminOpeningResponse.model_validate(opening),
    )


@admin_router.get("/{opening_id}")
def get_opening(opening_id: int, db: DbSession) -> ApiResponse[AdminOpeningResponse]:
    opening = OpeningService(db).get_opening(opening_id)
    return ApiResponse(message="Opening loaded.", data=AdminOpeningResponse.model_validate(opening))


@admin_router.patch("/{opening_id}")
def update_opening(
    opening_id: int, changes: OpeningUpdate, db: DbSession
) -> ApiResponse[AdminOpeningResponse]:
    opening = OpeningService(db).update_opening(opening_id, changes)
    return ApiResponse(
        message="Opening updated.", data=AdminOpeningResponse.model_validate(opening)
    )


@admin_router.delete("/{opening_id}")
def delete_opening(opening_id: int, db: DbSession, permanent: bool = False) -> ApiResponse[None]:
    OpeningService(db).delete_opening(opening_id, permanent=permanent)
    return ApiResponse(message="Opening deleted.")
