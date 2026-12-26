from fastapi import APIRouter

from src.dependencies.auth_dependencies import CurrentUser
from src.dependencies.database_dependencies import DbSession
from src.schemas.response_schema import ApiResponse
from src.schemas.user_schema import UserResponse, UserUpdate
from src.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["Admin: users"])


@router.get("")
def list_users(db: DbSession) -> ApiResponse[list[UserResponse]]:
    users = [UserResponse.model_validate(user) for user in UserService(db).list_users()]
    return ApiResponse(message="Users loaded.", data=users)


@router.get("/{user_id}")
def get_user(user_id: int, db: DbSession) -> ApiResponse[UserResponse]:
    user = UserService(db).get_user(user_id)
    return ApiResponse(message="User loaded.", data=UserResponse.model_validate(user))


@router.patch("/{user_id}")
def update_user(
    user_id: int, changes: UserUpdate, db: DbSession, admin: CurrentUser
) -> ApiResponse[UserResponse]:
    user = UserService(db).update_user(user_id, changes, admin)
    return ApiResponse(message="User updated.", data=UserResponse.model_validate(user))


@router.delete("/{user_id}")
def delete_user(
    user_id: int, db: DbSession, admin: CurrentUser, permanent: bool = False
) -> ApiResponse[None]:
    UserService(db).delete_user(user_id, admin, permanent=permanent)
    return ApiResponse(message="User deleted.")
