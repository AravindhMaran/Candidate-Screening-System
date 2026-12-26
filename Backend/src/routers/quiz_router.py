from fastapi import APIRouter

from src.dependencies.auth_dependencies import CurrentUser
from src.dependencies.database_dependencies import DbSession
from src.schemas.quiz_schema import AnswerInput, EventInput, EventResponse, QuizResponse
from src.schemas.response_schema import ApiResponse
from src.services.quiz_service import QuizService

router = APIRouter(prefix="/applications/{application_id}/quiz", tags=["Quiz"])


@router.get("")
def get_quiz(application_id: int, db: DbSession, user: CurrentUser) -> ApiResponse[QuizResponse]:
    quiz = QuizService(db).get_quiz(application_id, user)
    return ApiResponse(message="Quiz loaded.", data=quiz)


@router.post("/start")
def start_quiz(application_id: int, db: DbSession, user: CurrentUser) -> ApiResponse[QuizResponse]:
    quiz = QuizService(db).start(application_id, user)
    return ApiResponse(message="Quiz started.", data=quiz)


@router.put("/answers/{question_id}")
def save_answer(
    application_id: int, question_id: int, answer: AnswerInput, db: DbSession, user: CurrentUser
) -> ApiResponse[None]:
    QuizService(db).save_answer(application_id, question_id, answer.option_id, user)
    return ApiResponse(message="Answer saved.")


@router.post("/submit")
def submit_quiz(application_id: int, db: DbSession, user: CurrentUser) -> ApiResponse[QuizResponse]:
    quiz = QuizService(db).submit(application_id, user)
    return ApiResponse(message="Your response has been received.", data=quiz)


@router.post("/events")
def report_event(
    application_id: int, event: EventInput, db: DbSession, user: CurrentUser
) -> ApiResponse[EventResponse]:
    result = QuizService(db).report_event(application_id, event.event_type, user)
    return ApiResponse(message="Event recorded.", data=EventResponse(result=result))
