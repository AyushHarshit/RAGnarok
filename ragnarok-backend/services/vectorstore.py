import logging
import re
import time
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

from pinecone import Pinecone

from config.settings import get_settings
from services.embeddings import embed_query, embed_texts

log = logging.getLogger(__name__)

# Pinecone hard limit is 40 KB metadata per vector. Leave headroom for
# filename, document_id, chunk_index, user_id, plus JSON overhead.
_TEXT_METADATA_BUDGET = 35_000

_NAMESPACE_RE = re.compile(r"[^a-zA-Z0-9_-]")

_DOC_CACHE_TTL = 60.0
_doc_cache: dict[str, tuple[float, list[str]]] = {}


@dataclass
class ChunkMetadata:
    user_id: str
    document_id: str
    filename: str
    chunk_index: int
    text: str


@dataclass
class SearchHit:
    score: float
    metadata: ChunkMetadata


@lru_cache
def _index():
    settings = get_settings()
    if not settings.PINECONE_API_KEY:
        raise RuntimeError(
            "PINECONE_API_KEY is not set. Add it to .env or your deployment env."
        )
    pc = Pinecone(api_key=settings.PINECONE_API_KEY)
    return pc.Index(settings.PINECONE_INDEX)


def _namespace(user_id: str) -> str:
    settings = get_settings()
    safe = _NAMESPACE_RE.sub("_", user_id).strip("_")
    if not safe:
        raise ValueError("Invalid user_id (no allowed characters)")
    prefix = settings.PINECONE_NAMESPACE_PREFIX
    return f"{prefix}{safe}" if prefix else safe


def _truncate(text: str, limit: int = _TEXT_METADATA_BUDGET) -> str:
    if len(text.encode("utf-8")) <= limit:
        return text
    while len(text.encode("utf-8")) > limit:
        text = text[: max(0, len(text) - 1024)]
    return text


def _to_list(vec: Any) -> list[float]:
    tolist = getattr(vec, "tolist", None)
    return tolist() if callable(tolist) else list(vec)


def add_chunks(
    user_id: str,
    document_id: str,
    filename: str,
    chunks: list[str],
) -> int:
    if not chunks:
        return 0

    vectors = embed_texts(chunks)
    ns = _namespace(user_id)

    items: list[dict[str, Any]] = []
    for i, text in enumerate(chunks):
        items.append(
            {
                "id": f"{document_id}:{i}",
                "values": _to_list(vectors[i]),
                "metadata": {
                    "user_id": user_id,
                    "document_id": document_id,
                    "filename": filename,
                    "chunk_index": i,
                    "text": _truncate(text),
                },
            }
        )

    idx = _index()
    BATCH = 100
    for start in range(0, len(items), BATCH):
        idx.upsert(vectors=items[start : start + BATCH], namespace=ns)

    _doc_cache.pop(ns, None)
    return len(chunks)


def search(user_id: str, query: str, top_k: int) -> list[SearchHit]:
    ns = _namespace(user_id)
    qvec = _to_list(embed_query(query))
    idx = _index()
    try:
        res = idx.query(
            namespace=ns,
            vector=qvec,
            top_k=top_k,
            include_metadata=True,
        )
    except Exception as e:
        log.exception("Pinecone query failed: %s", e)
        return []

    matches = getattr(res, "matches", None)
    if matches is None and isinstance(res, dict):
        matches = res.get("matches", [])
    matches = matches or []

    hits: list[SearchHit] = []
    for m in matches:
        md = getattr(m, "metadata", None)
        if md is None and isinstance(m, dict):
            md = m.get("metadata") or {}
        md = md or {}
        score = getattr(m, "score", None)
        if score is None and isinstance(m, dict):
            score = m.get("score")
        try:
            meta = ChunkMetadata(
                user_id=md.get("user_id", user_id),
                document_id=md.get("document_id", ""),
                filename=md.get("filename", ""),
                chunk_index=int(md.get("chunk_index", 0)),
                text=md.get("text", ""),
            )
        except Exception:
            continue
        hits.append(SearchHit(score=float(score or 0.0), metadata=meta))
    return hits


def list_user_documents(user_id: str) -> list[str]:
    """Distinct document_ids in this user's namespace.

    Pinecone Starter has no native distinct op — we list vector IDs and parse
    the `{document_id}:{chunk_index}` prefix. Cached in-process for 60s.
    """
    ns = _namespace(user_id)
    now = time.time()
    cached = _doc_cache.get(ns)
    if cached and now - cached[0] < _DOC_CACHE_TTL:
        return cached[1]

    idx = _index()
    seen: set[str] = set()
    try:
        for page in idx.list(namespace=ns):
            ids = page if isinstance(page, list) else list(page)
            for vid in ids:
                if isinstance(vid, dict):
                    vid = vid.get("id", "")
                if isinstance(vid, str) and ":" in vid:
                    seen.add(vid.split(":", 1)[0])
    except Exception as e:
        log.warning("Pinecone list failed for namespace %s: %s", ns, e)

    docs = sorted(seen)
    _doc_cache[ns] = (now, docs)
    return docs


def count_user_documents(user_id: str) -> int:
    return len(list_user_documents(user_id))


def reset_caches() -> None:
    _doc_cache.clear()
    cc = getattr(_index, "cache_clear", None)
    if callable(cc):
        cc()
