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
