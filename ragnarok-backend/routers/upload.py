from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile, status

from config.settings import get_settings
from models.schemas import UploadResponse
from services.ingestion import ingest_files
from services.rate_limit import limiter
from services.vectorstore import count_user_documents, list_user_documents

router = APIRouter(tags=["upload"])


@router.post("/upload", response_model=UploadResponse)
@limiter.limit(lambda: get_settings().RATE_LIMIT_UPLOAD)
async def upload(
    request: Request,
    user_id: str = Form(...),
    files: list[UploadFile] = File(...),
) -> UploadResponse:
    if not user_id.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="user_id is required.",
        )

    settings = get_settings()
    if len(files) > settings.MAX_FILES_PER_USER:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot upload more than {settings.MAX_FILES_PER_USER} files at once.",
        )

    infos = await ingest_files(user_id, files)
    return UploadResponse(
        user_id=user_id,
        files=infos,
        total_files_for_user=count_user_documents(user_id),
        message=f"Ingested {len(infos)} file(s).",
    )


@router.get("/documents/{user_id}")
def list_documents(user_id: str) -> dict:
    return {
        "user_id": user_id,
        "document_ids": list_user_documents(user_id),
        "count": count_user_documents(user_id),
    }
