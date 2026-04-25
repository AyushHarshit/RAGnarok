import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from config.settings import get_settings
from models.schemas import UploadedFileInfo
from services.vectorstore import add_chunks, count_user_documents
from utils.file_loader import load_document
from utils.text_splitter import split_text


def _validate_extension(filename: str) -> str:
    settings = get_settings()
    ext = Path(filename).suffix.lower()
    if ext not in settings.ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Unsupported file type '{ext}'. "
                f"Allowed: {', '.join(settings.ALLOWED_EXTENSIONS)}"
            ),
        )
    return ext


def _save_upload(user_id: str, upload: UploadFile) -> Path:
    settings = get_settings()
    safe_user = "".join(c for c in user_id if c.isalnum() or c in ("-", "_"))
    user_dir = settings.upload_path / safe_user
    user_dir.mkdir(parents=True, exist_ok=True)
    target = user_dir / f"{uuid.uuid4().hex}_{Path(upload.filename).name}"
    with target.open("wb") as f:
        while True:
            chunk = upload.file.read(1024 * 1024)
            if not chunk:
                break
            f.write(chunk)
    return target


async def ingest_files(user_id: str, files: list[UploadFile]) -> list[UploadedFileInfo]:
    settings = get_settings()

    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No files were provided.",
        )

    existing = count_user_documents(user_id)
    if existing + len(files) > settings.MAX_FILES_PER_USER:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Max {settings.MAX_FILES_PER_USER} files per user. "
                f"You have {existing} already; tried to add {len(files)}."
            ),
        )

    for f in files:
        _validate_extension(f.filename or "")

    results: list[UploadedFileInfo] = []
    for upload in files:
        saved_path = _save_upload(user_id, upload)
        try:
            text = load_document(saved_path)
        except Exception as e:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Failed to read '{upload.filename}': {e}",
            ) from e

        if not text.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"No extractable text in '{upload.filename}'.",
            )

        chunks = split_text(text, settings.CHUNK_SIZE, settings.CHUNK_OVERLAP)
        document_id = uuid.uuid4().hex
        n = add_chunks(
            user_id=user_id,
            document_id=document_id,
            filename=upload.filename or saved_path.name,
            chunks=chunks,
        )
        results.append(
            UploadedFileInfo(
                document_id=document_id,
                filename=upload.filename or saved_path.name,
                chunks=n,
            )
        )

    return results
