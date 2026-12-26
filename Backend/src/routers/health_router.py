from fastapi import APIRouter

from src.schemas.response_schema import ApiResponse

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("")
def health() -> ApiResponse[None]:
    return ApiResponse(message="The API is running.")
