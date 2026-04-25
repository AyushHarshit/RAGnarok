import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(scope="session", autouse=True)
def _isolated_storage(tmp_path_factory):
    """Redirect uploads + vectorstore into a temp dir for the test session."""
    tmp = tmp_path_factory.mktemp("rag_test")
    import os

    os.environ["UPLOAD_DIR"] = str(tmp / "uploads")
    os.environ["VECTORSTORE_DIR"] = str(tmp / "vectorstore")
    # Make sure the cached settings pick this up.
    from config.settings import get_settings

    get_settings.cache_clear()
    yield
    shutil.rmtree(tmp, ignore_errors=True)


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
