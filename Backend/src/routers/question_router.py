from fastapi import APIRouter, Response, UploadFile

from src.dependencies.database_dependencies import DbSession
from src.schemas.question_schema import ImportPreview, QuestionResponse, QuestionUpdate
from src.schemas.response_schema import ApiResponse
from src.services.question_import_service import MAX_FILE_SIZE, make_template
from src.services.question_service import QuestionService

router = APIRouter(tags=["Admin: questions"])

XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def read_upload(file: UploadFile) -> tuple[str, bytes]:
    # One byte over the limit is enough to know that the file is too large.
    return file.filename or "", file.file.read(MAX_FILE_SIZE + 1)


@router.get("/questions/template", response_class=Response)
def download_template() -> Response:
    return Response(
        make_template(),
        media_type=XLSX,
        headers={"Content-Disposition": 'attachment; filename="question_template.xlsx"'},
    )


@router.get("/openings/{opening_id}/questions")
def list_questions(opening_id: int, db: DbSession) -> ApiResponse[list[QuestionResponse]]:
    rows = QuestionService(db).list_questions(opening_id)
    questions = [QuestionResponse.model_validate(row) for row in rows]
    return ApiResponse(message="Questions loaded.", data=questions)


@router.post("/openings/{opening_id}/questions/preview")
def preview_import(opening_id: int, file: UploadFile, db: DbSession) -> ApiResponse[ImportPreview]:
    preview = QuestionService(db).preview_import(opening_id, *read_upload(file))
    return ApiResponse(message="File checked. Nothing has been saved.", data=preview)


@router.post("/openings/{opening_id}/questions/import")
def import_questions(
    opening_id: int, file: UploadFile, db: DbSession
) -> ApiResponse[list[QuestionResponse]]:
    rows = QuestionService(db).import_questions(opening_id, *read_upload(file))
    questions = [QuestionResponse.model_validate(row) for row in rows]
    return ApiResponse(message="Questions imported.", data=questions)


@router.patch("/questions/{question_id}")
def update_question(
    question_id: int, changes: QuestionUpdate, db: DbSession
) -> ApiResponse[QuestionResponse]:
    question = QuestionService(db).update_question(question_id, changes)
    return ApiResponse(message="Question updated.", data=QuestionResponse.model_validate(question))


@router.delete("/questions/{question_id}")
def delete_question(question_id: int, db: DbSession, permanent: bool = False) -> ApiResponse[None]:
    QuestionService(db).delete_question(question_id, permanent=permanent)
    return ApiResponse(message="Question deleted.")
