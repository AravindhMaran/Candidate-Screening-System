from fastapi import APIRouter

from src.dependencies.auth_dependencies import CurrentUser
from src.dependencies.database_dependencies import DbSession
from src.schemas.candidate_schema import CandidateDetails, CandidateSummary, StatsResponse
from src.schemas.response_schema import ApiResponse
from src.services.candidate_service import CandidateService

router = APIRouter(tags=["Admin: candidates"])


@router.get("/openings/{opening_id}/applications")
def list_candidates(
    opening_id: int, db: DbSession, matched: bool | None = None
) -> ApiResponse[list[CandidateSummary]]:
    candidates = CandidateService(db).list_candidates(opening_id, matched)
    return ApiResponse(message="Candidates loaded.", data=candidates)


@router.get("/applications/{application_id}")
def get_candidate(application_id: int, db: DbSession) -> ApiResponse[CandidateDetails]:
    candidate = CandidateService(db).get_candidate(application_id)
    return ApiResponse(message="Candidate loaded.", data=candidate)


@router.post("/applications/{application_id}/allow-quiz")
def allow_quiz(
    application_id: int, db: DbSession, admin: CurrentUser
) -> ApiResponse[CandidateDetails]:
    candidate = CandidateService(db).allow_quiz(application_id, admin)
    return ApiResponse(message="This candidate can now take the quiz.", data=candidate)


@router.delete("/applications/{application_id}")
def delete_application(
    application_id: int, db: DbSession, permanent: bool = False
) -> ApiResponse[None]:
    CandidateService(db).delete_application(application_id, permanent=permanent)
    return ApiResponse(message="Application deleted.")


@router.get("/stats")
def get_stats(db: DbSession) -> ApiResponse[StatsResponse]:
    return ApiResponse(message="Totals loaded.", data=CandidateService(db).get_stats())
