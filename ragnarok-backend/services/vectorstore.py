import json
import threading
from dataclasses import asdict, dataclass
from pathlib import Path

import faiss
import numpy as np

from config.settings import get_settings
from services.embeddings import embed_query, embed_texts, embedding_dim


@dataclass
class ChunkMetadata:
    user_id: str
    document_id: str
    filename: str
    chunk_index: int
    text: str


_locks: dict[str, threading.Lock] = {}
_locks_guard = threading.Lock()


def _user_lock(user_id: str) -> threading.Lock:
    with _locks_guard:
        lock = _locks.get(user_id)
        if lock is None:
            lock = threading.Lock()
            _locks[user_id] = lock
        return lock


def _user_dir(user_id: str) -> Path:
    settings = get_settings()
    safe = "".join(c for c in user_id if c.isalnum() or c in ("-", "_"))
    if not safe:
        raise ValueError("Invalid user_id")
    p = settings.vectorstore_path / safe
    p.mkdir(parents=True, exist_ok=True)
    return p


def _index_path(user_id: str) -> Path:
    return _user_dir(user_id) / "index.faiss"


def _meta_path(user_id: str) -> Path:
    return _user_dir(user_id) / "meta.json"


def _load_index(user_id: str) -> tuple[faiss.Index, list[ChunkMetadata]]:
    idx_path = _index_path(user_id)
    meta_path = _meta_path(user_id)

    if idx_path.exists() and meta_path.exists():
        index = faiss.read_index(str(idx_path))
        raw = json.loads(meta_path.read_text(encoding="utf-8"))
        metas = [ChunkMetadata(**m) for m in raw]
        return index, metas

    dim = embedding_dim()
    # Inner product on normalized vectors == cosine similarity
    index = faiss.IndexFlatIP(dim)
    return index, []


def _save_index(user_id: str, index: faiss.Index, metas: list[ChunkMetadata]) -> None:
    faiss.write_index(index, str(_index_path(user_id)))
    _meta_path(user_id).write_text(
        json.dumps([asdict(m) for m in metas], ensure_ascii=False),
        encoding="utf-8",
    )


def list_user_documents(user_id: str) -> list[str]:
    with _user_lock(user_id):
        _, metas = _load_index(user_id)
        seen: dict[str, str] = {}
        for m in metas:
            seen.setdefault(m.document_id, m.filename)
        return list(seen.keys())


def count_user_documents(user_id: str) -> int:
    return len(list_user_documents(user_id))


def add_chunks(
    user_id: str,
    document_id: str,
    filename: str,
    chunks: list[str],
) -> int:
    if not chunks:
        return 0
    vectors = embed_texts(chunks)
    with _user_lock(user_id):
        index, metas = _load_index(user_id)
        index.add(vectors)
        for i, text in enumerate(chunks):
            metas.append(
                ChunkMetadata(
                    user_id=user_id,
                    document_id=document_id,
                    filename=filename,
                    chunk_index=i,
                    text=text,
                )
            )
        _save_index(user_id, index, metas)
    return len(chunks)


@dataclass
class SearchHit:
    score: float
    metadata: ChunkMetadata


def search(user_id: str, query: str, top_k: int) -> list[SearchHit]:
    with _user_lock(user_id):
        index, metas = _load_index(user_id)
        if index.ntotal == 0 or not metas:
            return []
        q = np.array([embed_query(query)], dtype="float32")
        k = min(top_k, index.ntotal)
        scores, ids = index.search(q, k)

    hits: list[SearchHit] = []
    for score, idx in zip(scores[0].tolist(), ids[0].tolist()):
        if idx < 0 or idx >= len(metas):
            continue
        hits.append(SearchHit(score=float(score), metadata=metas[idx]))
    return hits
