import os
from collections import defaultdict
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient


# ---------------------------------------------------------------------------
# In-memory Pinecone double — used by all tests so we never hit the real API.
# ---------------------------------------------------------------------------


class FakeMatch:
    def __init__(self, vid: str, score: float, metadata: dict[str, Any]) -> None:
        self.id = vid
        self.score = score
        self.metadata = metadata


class FakeQueryResponse:
    def __init__(self, matches: list[FakeMatch]) -> None:
        self.matches = matches


class FakePineconeIndex:
    """Minimal stand-in for pinecone.Index used in tests."""

    def __init__(self) -> None:
        # namespace -> { vector_id -> (values, metadata) }
        self._store: dict[str, dict[str, tuple[list[float], dict[str, Any]]]] = (
            defaultdict(dict)
        )

    def upsert(self, vectors: list[dict[str, Any]], namespace: str) -> dict:
        for v in vectors:
            self._store[namespace][v["id"]] = (list(v["values"]), v["metadata"])
        return {"upserted_count": len(vectors)}

    def query(
        self,
        namespace: str,
        vector: list[float],
        top_k: int,
        include_metadata: bool = True,
    ) -> FakeQueryResponse:
        ns = self._store.get(namespace, {})
        scored: list[tuple[float, str, dict[str, Any]]] = []
        for vid, (values, meta) in ns.items():
            score = _cosine(vector, values)
            scored.append((score, vid, meta))
        scored.sort(key=lambda x: x[0], reverse=True)
        top = scored[:top_k]
        return FakeQueryResponse(
            [FakeMatch(vid, score, meta) for score, vid, meta in top]
        )

    def list(self, namespace: str):
        # Mimic Pinecone's paginated id iterator.
        ns = self._store.get(namespace, {})
        yield list(ns.keys())


def _cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = sum(x * x for x in a) ** 0.5
    nb = sum(y * y for y in b) ** 0.5
    if na == 0 or nb == 0:
        return 0.0
    return dot / (na * nb)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


@pytest.fixture(scope="session", autouse=True)
def _env_setup():
    """Set env vars and clear caches before any settings are constructed."""
    os.environ["PINECONE_API_KEY"] = "test-key-not-real"
    os.environ["PINECONE_INDEX"] = "ragnarok-test"
    os.environ["GROQ_API_KEY"] = "test-key-not-real"
    os.environ["HF_API_TOKEN"] = "test-key-not-real"
    os.environ["RATE_LIMIT_UPLOAD"] = "10000/minute"
    os.environ["RATE_LIMIT_ASK"] = "10000/minute"

    from config.settings import get_settings

    get_settings.cache_clear()
    yield


@pytest.fixture(autouse=True)
def _fake_pinecone(monkeypatch):
    """Replace `_index()` with a fresh in-memory fake for every test."""
    fake = FakePineconeIndex()
    from services import vectorstore

    monkeypatch.setattr(vectorstore, "_index", lambda: fake)
    vectorstore.reset_caches()
    yield fake
    vectorstore.reset_caches()


@pytest.fixture(autouse=True)
def _fake_embeddings(monkeypatch):
    """Replace HF API calls with a deterministic local hash-based stub.

    Tests don't need real semantic similarity — they just need stable,
    distinct, normalized 384-d vectors so Pinecone search is meaningful.
    """
    import hashlib

    def _stub_one(text: str) -> list[float]:
        # Generate a 384-dim vector seeded by SHA-256 of the text so embeddings
        # are deterministic and distinct between texts.
        seed = hashlib.sha256(text.encode("utf-8")).digest()
        # Stretch the 32-byte digest into 384 floats.
        raw = [(b - 128) / 128.0 for b in (seed * 12)[:384]]
        norm = sum(x * x for x in raw) ** 0.5 or 1.0
        return [x / norm for x in raw]

    def fake_embed_texts(texts: list[str]) -> list[list[float]]:
        return [_stub_one(t) for t in texts]

    def fake_embed_query(text: str) -> list[float]:
        return _stub_one(text)

    from services import embeddings, vectorstore

    monkeypatch.setattr(embeddings, "embed_texts", fake_embed_texts)
    monkeypatch.setattr(embeddings, "embed_query", fake_embed_query)
    # vectorstore imports them by reference at module load; patch there too.
    monkeypatch.setattr(vectorstore, "embed_texts", fake_embed_texts)
    monkeypatch.setattr(vectorstore, "embed_query", fake_embed_query)
    yield


@pytest.fixture
def client():
    from main import create_app

    app = create_app()
    with TestClient(app) as c:
        yield c


@pytest.fixture
def sample_txt(tmp_path: Path) -> Path:
    p = tmp_path / "sample.txt"
    p.write_text(
        "FastAPI is a modern, high-performance web framework for building APIs with Python "
        "based on standard Python type hints. It was created by Sebastián Ramírez. "
        "FAISS is a library for efficient similarity search developed by Facebook AI Research.",
        encoding="utf-8",
    )
    return p


@pytest.fixture
def sample_md(tmp_path: Path) -> Path:
    p = tmp_path / "sample.md"
    p.write_text(
        "# Project Notes\n\n"
        "RAGnarok uses **FAISS** for vector search and Ollama for the LLM.\n"
        "- Phase 1 supports PDF, CSV, TXT, JSON, and Markdown.\n",
        encoding="utf-8",
    )
    return p


@pytest.fixture
def sample_json(tmp_path: Path) -> Path:
    import json as _json

    p = tmp_path / "sample.json"
    p.write_text(
        _json.dumps(
            {
                "project": "ragnarok",
                "owners": ["alice", "bob"],
                "settings": {"top_k": 4, "model": "mistral"},
            }
        ),
        encoding="utf-8",
    )
    return p
