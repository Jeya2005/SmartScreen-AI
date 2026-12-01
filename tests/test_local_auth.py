from __future__ import annotations

import json

import pytest
from fastapi.testclient import TestClient

import api.auth as auth
from api.auth import hash_password
from api.dependencies import get_backend
from api.main import app


@pytest.fixture
def configured_client(tmp_path, monkeypatch):
    config_path = tmp_path / "local_auth.json"
    monkeypatch.setattr(auth, "AUTH_CONFIG_PATH", config_path)
    config_path.write_text(
        json.dumps({"username": "local-admin", "password_hash": hash_password("Correct horse battery 47!")}),
        encoding="utf-8",
    )
    app.dependency_overrides[get_backend] = lambda: {
        "process_resume_file": lambda *_: {},
        "process_resume_batch": lambda *_: [],
    }
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.pop(get_backend, None)


def test_protected_routes_reject_requests_without_session(configured_client):
    client = configured_client
    assert client.get("/dashboard/stats").status_code == 401
    assert client.get("/dashboard/history").status_code == 401
    assert client.get("/config").status_code == 401
    assert client.post("/screen/rank-explanation", json={}).status_code == 401
    assert client.post("/screen/resume", files={"file": ("empty.pdf", b"", "application/pdf")}).status_code == 401
    assert client.post("/model/reload").status_code == 401


def test_login_issues_httponly_samesite_cookie_and_csrf_token(configured_client):
    response = configured_client.post(
        "/auth/login",
        json={"username": "local-admin", "password": "Correct horse battery 47!"},
    )
    assert response.status_code == 200
    assert response.json()["authenticated"] is True
    assert response.json()["csrf_token"]
    cookie_header = response.headers["set-cookie"].lower()
    assert "httponly" in cookie_header
    assert "samesite=strict" in cookie_header
    assert "secure" not in cookie_header


def test_login_rejects_bad_credentials(configured_client):
    response = configured_client.post("/auth/login", json={"username": "local-admin", "password": "wrong-password-value"})
    assert response.status_code == 401
    assert response.json()["detail"] == "Invalid username or password"


def test_login_rate_limit_blocks_sixth_failed_attempt(configured_client):
    auth.clear_login_failures("testclient")
    client = configured_client
    for _ in range(auth.MAX_LOGIN_ATTEMPTS):
        assert client.post("/auth/login", json={"username": "local-admin", "password": "wrong-password-value"}).status_code == 401
    blocked = client.post("/auth/login", json={"username": "local-admin", "password": "wrong-password-value"})
    assert blocked.status_code == 429
    auth.clear_login_failures("testclient")


def test_state_changing_protected_route_requires_csrf(configured_client):
    client = configured_client
    login = client.post("/auth/login", json={"username": "local-admin", "password": "Correct horse battery 47!"})
    assert login.status_code == 200
    response = client.post("/auth/logout")
    assert response.status_code == 403
    client.headers.update({"X-CSRF-Token": login.json()["csrf_token"]})
    response = client.post("/auth/logout")
    assert response.status_code == 200
    assert client.get("/dashboard/history").status_code == 401


def test_auth_status_reports_missing_provisioning_without_opening_api(tmp_path, monkeypatch):
    monkeypatch.setattr(auth, "AUTH_CONFIG_PATH", tmp_path / "missing.json")
    with TestClient(app) as client:
        assert client.get("/auth/status").json() == {"authentication_required": True, "configured": False}
        assert client.get("/dashboard/stats").status_code == 401
        unavailable = client.post("/auth/login", json={"username": "admin", "password": "not-a-real-password"})
        assert unavailable.status_code == 503


def test_password_hash_is_salted_and_verifiable():
    one = hash_password("Long enough password 123")
    two = hash_password("Long enough password 123")
    assert one != two
    assert auth.verify_password("Long enough password 123", one)
    assert not auth.verify_password("different password 123", one)


def test_expired_session_is_rejected(configured_client):
    client = configured_client
    login = client.post("/auth/login", json={"username": "local-admin", "password": "Correct horse battery 47!"})
    session_id = client.cookies.get(auth.SESSION_COOKIE_NAME)
    assert session_id
    with auth._lock:
        auth._sessions[session_id].expires_at = 0
    assert client.get("/dashboard/history").status_code == 401


def test_history_retention_endpoint_and_delete_require_auth_csrf_and_confirmation(configured_client, tmp_path, monkeypatch):
    import api.history as history_store
    monkeypatch.setattr(history_store, "HISTORY_PATH", tmp_path / "screening_history.json")
    monkeypatch.setenv("SMARTSCREEN_HISTORY_RETENTION_DAYS", "45")
    history_store.write_history([
        {"ts": "2026-11-17T00:00:00+00:00", "filename": "candidate-a.pdf"},
        {"ts": "2026-11-17T01:00:00+00:00", "filename": "candidate-b.pdf"},
    ])
    client = configured_client
    assert client.get("/dashboard/retention").status_code == 401
    login = client.post("/auth/login", json={"username": "local-admin", "password": "Correct horse battery 47!"})
    csrf = login.json()["csrf_token"]
    info = client.get("/dashboard/retention")
    assert info.status_code == 200
    assert info.json() == {"retention_days": 45, "automatic_cleanup": True, "records": 2}

    no_csrf = client.request("DELETE", "/dashboard/history", json={"confirm": True})
    assert no_csrf.status_code == 403
    client.headers.update({"X-CSRF-Token": csrf})
    no_confirmation = client.request("DELETE", "/dashboard/history", json={"confirm": False})
    assert no_confirmation.status_code == 400
    deleted = client.request("DELETE", "/dashboard/history", json={"confirm": True})
    assert deleted.status_code == 200
    assert deleted.json()["deleted"] == 2
    assert history_store.read_history() == []


def test_public_health_does_not_disclose_internal_backend_diagnostics(configured_client, monkeypatch):
    import api.routes.health as health_route
    monkeypatch.setattr(
        health_route,
        "load_backend",
        lambda: {"loaded": True, "check_health": lambda: (False, "private path C:/Users/demo/model.bin"), "error": None},
    )
    response = configured_client.get("/health")
    assert response.status_code == 200
    assert response.json()["healthy"] is False
    assert "C:/Users/demo" not in response.text
