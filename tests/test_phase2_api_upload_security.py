from __future__ import annotations

import io
import json
import zipfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api.dependencies import get_backend
import api.routes.health as health_route
from api.main import app

def make_pdf() -> bytes:
    import fitz

    document = fitz.open()
    page = document.new_page()
    page.insert_text((72, 72), "Synthetic candidate resume")
    payload = document.tobytes()
    document.close()
    return payload


MINIMAL_PDF = make_pdf()


@pytest.fixture
def client_and_backend(tmp_path, monkeypatch):
    import api.auth as auth
    auth.AUTH_CONFIG_PATH = tmp_path / "local_auth.json"
    auth.AUTH_CONFIG_PATH.write_text(
        json.dumps({"username": "test-recruiter", "password_hash": auth.hash_password("a-long-test-password-123")}),
        encoding="utf-8",
    )
    seen_paths: list[str] = []

    def process_one(path: str, _jd: str):
        seen_paths.append(path)
        assert Path(path).read_bytes().startswith(b"%PDF-")
        return {
            "predicted_category": "Software Engineer",
            "confidence": 80.0,
            "full_text": "PRIVATE RAW RESUME TEXT",
            "okf": {"doc_type": "resume", "full_text": "PRIVATE RAW RESUME TEXT"},
        }

    def process_batch(paths: list[str], _jd: str):
        seen_paths.extend(paths)
        return [
            {
                "filename": Path(path).name,
                "predicted_category": "Software Engineer",
                "confidence": 80.0 - index,
            }
            for index, path in enumerate(paths)
        ]

    app.dependency_overrides[get_backend] = lambda: {
        "process_resume_file": process_one,
        "process_resume_batch": process_batch,
    }
    try:
        with TestClient(app) as client:
            login = client.post("/auth/login", json={"username": "test-recruiter", "password": "a-long-test-password-123"})
            assert login.status_code == 200
            client.headers.update({"X-CSRF-Token": login.json()["csrf_token"]})
            yield client, seen_paths
            client.post("/auth/logout")
    finally:
        app.dependency_overrides.pop(get_backend, None)


def make_zip(entries: list[tuple[str, bytes]]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
        for name, payload in entries:
            archive.writestr(name, payload)
    return buffer.getvalue()


def test_single_resume_uses_generated_temp_path_and_cleans_it(client_and_backend):
    client, seen_paths = client_and_backend
    response = client.post(
        "/screen/resume",
        files={"file": ("candidate.pdf", MINIMAL_PDF, "application/pdf")},
    )

    assert response.status_code == 200
    assert response.json()["filename"] == "candidate.pdf"
    assert len(seen_paths) == 1
    assert not Path(seen_paths[0]).exists()


def test_response_does_not_return_raw_resume_text(client_and_backend):
    client, _ = client_and_backend
    response = client.post(
        "/screen/resume",
        files={"file": ("candidate.pdf", MINIMAL_PDF, "application/pdf")},
    )

    assert response.status_code == 200
    data = response.json()
    assert "full_text" not in data
    assert "full_text" not in data["okf"]
    assert "PRIVATE RAW RESUME TEXT" not in response.text


def test_batch_resumes_keep_original_names_and_cleanup(client_and_backend):
    client, seen_paths = client_and_backend
    response = client.post(
        "/screen/batch",
        files=[
            ("files", ("first.pdf", MINIMAL_PDF, "application/pdf")),
            ("files", ("second.pdf", MINIMAL_PDF, "application/pdf")),
        ],
    )

    assert response.status_code == 200
    assert {item["filename"] for item in response.json()["results"]} == {"first.pdf", "second.pdf"}
    assert len(seen_paths) == 2
    assert all(not Path(path).exists() for path in seen_paths)


def test_zip_batch_rejects_path_traversal_before_backend_processing(client_and_backend):
    client, seen_paths = client_and_backend
    payload = make_zip([("../escape.pdf", MINIMAL_PDF)])
    response = client.post(
        "/screen/batch-zip",
        files={"zip_file": ("resumes.zip", payload, "application/zip")},
    )

    assert response.status_code == 400
    assert "path traversal" in response.json()["detail"].lower()
    assert seen_paths == []


def test_zip_batch_accepts_valid_archive_and_cleans_extracted_files(client_and_backend):
    client, seen_paths = client_and_backend
    payload = make_zip([("folder/first.pdf", MINIMAL_PDF), ("folder/second.pdf", MINIMAL_PDF)])
    response = client.post(
        "/screen/batch-zip",
        files={"zip_file": ("resumes.zip", payload, "application/zip")},
    )

    assert response.status_code == 200
    assert {item["filename"] for item in response.json()["results"]} == {"first.pdf", "second.pdf"}
    assert len(seen_paths) == 2
    assert all(not Path(path).exists() for path in seen_paths)


def test_single_resume_rejects_extension_signature_mismatch(client_and_backend):
    client, seen_paths = client_and_backend
    response = client.post(
        "/screen/resume",
        files={"file": ("fake.pdf", b"not a PDF", "application/pdf")},
    )
    assert response.status_code == 400
    assert seen_paths == []


def test_health_check_fails_closed_on_backend_exception(client_and_backend, monkeypatch):
    client, _ = client_and_backend

    def broken_health_check():
        raise RuntimeError("internal path /srv/private/model-artifact")

    monkeypatch.setattr(
        health_route,
        "load_backend",
        lambda: {"loaded": True, "check_health": broken_health_check, "error": None},
    )
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["healthy"] is False
    assert "private" not in response.text


def test_backend_initialization_error_is_not_returned_to_client(monkeypatch):
    from fastapi import HTTPException
    import api.dependencies as dependencies

    monkeypatch.setattr(
        dependencies,
        "load_backend",
        lambda: {"loaded": False, "error": "/srv/private/model-artifact"},
    )
    with pytest.raises(HTTPException) as exc:
        dependencies.get_backend()

    assert exc.value.status_code == 503
    assert "/srv/private" not in str(exc.value.detail)
