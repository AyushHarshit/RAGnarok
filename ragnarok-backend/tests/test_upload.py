from pathlib import Path


def test_upload_txt(client, sample_txt: Path):
    with sample_txt.open("rb") as f:
        resp = client.post(
            "/upload",
            data={"user_id": "alice"},
            files=[("files", ("sample.txt", f, "text/plain"))],
        )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["user_id"] == "alice"
    assert len(body["files"]) == 1
    assert body["files"][0]["chunks"] >= 1
    assert body["total_files_for_user"] == 1


def test_upload_rejects_unsupported_extension(client, tmp_path: Path):
    bad = tmp_path / "evil.exe"
    bad.write_bytes(b"MZ\x00\x00")
    with bad.open("rb") as f:
        resp = client.post(
            "/upload",
            data={"user_id": "bob"},
            files=[("files", ("evil.exe", f, "application/octet-stream"))],
        )
    assert resp.status_code == 400
    assert "Unsupported file type" in resp.json()["detail"]


def test_upload_rejects_when_over_max(client, sample_txt: Path):
    user = "charlie"
    # Push 5 successful uploads.
    for i in range(5):
        with sample_txt.open("rb") as f:
            r = client.post(
                "/upload",
                data={"user_id": user},
                files=[("files", (f"s{i}.txt", f, "text/plain"))],
            )
            assert r.status_code == 200, r.text

    # 6th must fail.
    with sample_txt.open("rb") as f:
        r = client.post(
            "/upload",
            data={"user_id": user},
            files=[("files", ("overflow.txt", f, "text/plain"))],
        )
    assert r.status_code == 400
    assert "Max" in r.json()["detail"]


def test_upload_md(client, sample_md: Path):
    with sample_md.open("rb") as f:
        resp = client.post(
            "/upload",
            data={"user_id": "md_user"},
            files=[("files", ("sample.md", f, "text/markdown"))],
        )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["files"][0]["chunks"] >= 1


def test_upload_json(client, sample_json: Path):
    with sample_json.open("rb") as f:
        resp = client.post(
            "/upload",
            data={"user_id": "json_user"},
            files=[("files", ("sample.json", f, "application/json"))],
        )
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["files"][0]["chunks"] >= 1


def test_user_isolation(client, sample_txt: Path):
    with sample_txt.open("rb") as f:
        client.post(
            "/upload",
            data={"user_id": "user_a"},
            files=[("files", ("a.txt", f, "text/plain"))],
        )
    r = client.get("/documents/user_b")
    assert r.status_code == 200
    assert r.json()["count"] == 0
