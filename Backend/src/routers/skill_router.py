from fastapi import APIRouter, status

from src.dependencies.database_dependencies import DbSession
from src.schemas.response_schema import ApiResponse
from src.schemas.skill_schema import SkillCreate, SkillResponse, SkillUpdate
from src.services.skill_service import SkillService

router = APIRouter(prefix="/skills", tags=["Admin: skills"])


@router.get("")
def list_skills(db: DbSession) -> ApiResponse[list[SkillResponse]]:
    skills = [SkillResponse.model_validate(skill) for skill in SkillService(db).list_skills()]
    return ApiResponse(message="Skills loaded.", data=skills)


@router.post("", status_code=status.HTTP_201_CREATED)
def create_skill(details: SkillCreate, db: DbSession) -> ApiResponse[SkillResponse]:
    skill = SkillService(db).create_skill(details)
    return ApiResponse(
        code=status.HTTP_201_CREATED,
        message="Skill added.",
        data=SkillResponse.model_validate(skill),
    )


@router.patch("/{skill_id}")
def update_skill(skill_id: int, changes: SkillUpdate, db: DbSession) -> ApiResponse[SkillResponse]:
    skill = SkillService(db).update_skill(skill_id, changes)
    return ApiResponse(message="Skill updated.", data=SkillResponse.model_validate(skill))


@router.delete("/{skill_id}")
def delete_skill(skill_id: int, db: DbSession, permanent: bool = False) -> ApiResponse[None]:
    SkillService(db).delete_skill(skill_id, permanent=permanent)
    return ApiResponse(message="Skill deleted.")
