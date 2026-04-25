from pathlib import Path
from unittest.mock import patch


def _upload(client, user_id: str, sample_txt: Path) -> None:
    with sample_txt.open("rb") as f:
        r = client.post(
            "/upload",
            data={"user_id": user_id},
            files=[("files", ("sample.txt", f, "text/plain"))],
        )
        assert r.status_code == 200, r.text


def test_ask_rejects_empty_question(client):
    r = client.post("/ask", json={"user_id": "u1", "question": " "})
    # Pydantic validates min_length=1 first → 422.
    assert r.status_code in (400, 422)


def test_ask_returns_answer_with_sources(client, sample_txt: Path):
    user = "ask_user"
    _upload(client, user, sample_txt)

    fake_answer = "FastAPI was created by Sebastián Ramírez. Sources: [sample.txt]"
    with patch("routers.ask.generate", return_value=fake_answer) as gen:
        r = client.post(
            "/ask",
            json={"user_id": user, "question": "Who created FastAPI?"},
        )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["answer"] == fake_answer
    assert len(body["sources"]) >= 1
    assert body["sources"][0]["filename"] == "sample.txt"
    gen.assert_called_once()


def test_ask_no_documents_returns_idk(client):
    r = client.post(
        "/ask",
        json={"user_id": "ghost", "question": "anything?"},
    )
    assert r.status_code == 200
    body = r.json()
    assert body["sources"] == []
    assert "I don't know" in body["answer"]


def test_rate_limit_returns_429(monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_ASK", "3/minute")
    from config.settings import get_settings

    get_settings.cache_clear()

    from fastapi.testclient import TestClient

    from main import create_app

    with TestClient(create_app()) as c:
        body = {"user_id": "rl_user", "question": "hello?"}
        statuses = [c.post("/ask", json=body).status_code for _ in range(4)]

    assert statuses[:3] == [200, 200, 200], statuses
    assert statuses[3] == 429, statuses

    monkeypatch.setenv("RATE_LIMIT_ASK", "10000/minute")
    get_settings.cache_clear()
