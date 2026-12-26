from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse

from src.dependencies.auth_dependencies import CurrentUser
from src.dependencies.database_dependencies import DbSession
from src.schemas.response_schema import ApiResponse
from src.schemas.resume_schema import ResumeResponse, ResumeSummary, ResumeUpdate
from src.services.resume_service import ResumeService

router = APIRouter(prefix="/resumes", tags=["Resumes"])
admin_router = APIRouter(prefix="/resumes", tags=["Admin: candidates"])


# --- For candidates ---


@router.get("")
def list_resumes(db: DbSession, user: CurrentUser) -> ApiResponse[list[ResumeSummary]]:
    resumes = [ResumeSummary.model_validate(row) for row in ResumeService(db).list_resumes(user)]
    return ApiResponse(message="Resumes loaded.", data=resumes)


@router.get("/{resume_id}")
def get_resume(resume_id: int, db: DbSession, user: CurrentUser) -> ApiResponse[ResumeResponse]:
    resume = ResumeService(db).get_resume(resume_id, user)
    return ApiResponse(message="Resume loaded.", data=ResumeResponse.model_validate(resume))


@router.get("/{resume_id}/file", response_class=FileResponse)
def download_resume(resume_id: int, db: DbSession, user: CurrentUser) -> FileResponse:
    return _pdf(*ResumeService(db).get_file(resume_id, user))


@router.delete("/{resume_id}")
def delete_resume(resume_id: int, db: DbSession, user: CurrentUser) -> ApiResponse[None]:
    ResumeService(db).delete_resume(resume_id, user)
    return ApiResponse(message="Resume deleted.")


# --- For admins ---


@admin_router.get("/{resume_id}/file", response_class=FileResponse)
def download_any_resume(resume_id: int, db: DbSession) -> FileResponse:
    return _pdf(*ResumeService(db).get_any_file(resume_id))


@admin_router.patch("/{resume_id}")
def correct_resume(
    resume_id: int, changes: ResumeUpdate, db: DbSession
) -> ApiResponse[ResumeResponse]:
    resume = ResumeService(db).correct_resume(resume_id, changes)
    return ApiResponse(message="Details corrected.", data=ResumeResponse.model_validate(resume))


@admin_router.delete("/{resume_id}")
def delete_any_resume(resume_id: int, db: DbSession, permanent: bool = False) -> ApiResponse[None]:
    ResumeService(db).delete_any(resume_id, permanent=permanent)
    return ApiResponse(message="Resume deleted.")


def _pdf(path: Path, filename: str) -> FileResponse:
    return FileResponse(
        path,
        media_type="application/pdf",
        filename=filename,
        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, no-store"},
    )
