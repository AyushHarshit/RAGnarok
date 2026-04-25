from pydantic import BaseModel, Field


class UploadedFileInfo(BaseModel):
    document_id: str
    filename: str
    chunks: int


class UploadResponse(BaseModel):
    user_id: str
    files: list[UploadedFileInfo]
    total_files_for_user: int
    message: str


class AskRequest(BaseModel):
    user_id: str = Field(..., min_length=1)
    question: str = Field(..., min_length=1)
    top_k: int | None = None
    stream: bool = False


class SourceChunk(BaseModel):
    filename: str
    document_id: str
    score: float
    snippet: str


class AskResponse(BaseModel):
    answer: str
    sources: list[SourceChunk]


class ErrorResponse(BaseModel):
    detail: str
