import json

from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import StreamingResponse

from config.settings import get_settings
from models.schemas import AskRequest, AskResponse, SourceChunk
from services.llm import generate, generate_stream
from services.rate_limit import limiter
from services.vectorstore import search

router = APIRouter(tags=["ask"])


def _build_context(hits) -> tuple[list[tuple[str, str]], list[SourceChunk]]:
    context_blocks: list[tuple[str, str]] = []
    sources: list[SourceChunk] = []
    for h in hits:
        context_blocks.append((h.metadata.filename, h.metadata.text))
        snippet = h.metadata.text[:280] + ("..." if len(h.metadata.text) > 280 else "")
        sources.append(
            SourceChunk(
                filename=h.metadata.filename,
                document_id=h.metadata.document_id,
                score=round(h.score, 4),
                snippet=snippet,
            )
        )
    return context_blocks, sources


@router.post("/ask", response_model=AskResponse)
@limiter.limit(lambda: get_settings().RATE_LIMIT_ASK)
async def ask(request: Request, payload: AskRequest):
    settings = get_settings()
    question = payload.question.strip()
    if not question:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Question must not be empty.",
        )

    top_k = payload.top_k or settings.TOP_K
    top_k = max(1, min(top_k, 10))

    hits = search(payload.user_id, question, top_k)
    if not hits:
        return AskResponse(
            answer="I don't know based on the provided documents. (No documents have been uploaded for this user.)",
            sources=[],
        )

    context_blocks, sources = _build_context(hits)

    if payload.stream:
        async def event_stream():
            # Emit sources first as a JSON event so the UI can render them.
            yield "event: sources\ndata: " + json.dumps([s.model_dump() for s in sources]) + "\n\n"
            try:
                async for token in generate_stream(question, context_blocks):
                    yield "event: token\ndata: " + json.dumps({"t": token}) + "\n\n"
            except Exception as e:
                yield "event: error\ndata: " + json.dumps({"error": str(e)}) + "\n\n"
                return
            yield "event: done\ndata: {}\n\n"

        return StreamingResponse(event_stream(), media_type="text/event-stream")

    try:
        answer = generate(question, context_blocks)
    except RuntimeError as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(e),
        ) from e

    return AskResponse(answer=answer, sources=sources)
