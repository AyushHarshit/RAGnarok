import tempfile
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


def _spool_to_tempfile(upload: UploadFile, suffix: str) -> Path:
    """Stream the upload to a temp file and return its path.

    Pinecone is the source of truth; we just need the bytes on disk briefly so
    the existing path-based loaders (PDF/CSV/JSON) can read them.
    """
    tmp = tempfile.NamedTemporaryFile(suffix=suffix, delete=False)
    try:
        while True:
            chunk = upload.file.read(1024 * 1024)
            if not chunk:
                break
            tmp.write(chunk)
        tmp.flush()
    finally:
        tmp.close()
    return Path(tmp.name)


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
        ext = Path(upload.filename or "").suffix.lower()
        tmp_path = _spool_to_tempfile(upload, ext)
        try:
            try:
                text = load_document(tmp_path)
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
                filename=upload.filename or tmp_path.name,
                chunks=chunks,
            )
            results.append(
                UploadedFileInfo(
                    document_id=document_id,
                    filename=upload.filename or tmp_path.name,
                    chunks=n,
                )
            )
        finally:
            try:
                tmp_path.unlink(missing_ok=True)
            except Exception:
                pass

    return results
