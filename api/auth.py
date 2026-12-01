# api\auth.py
"""Local single-recruiter authentication for the SmartScreen AI demo.

Sessions are opaque, server-side, process-local records. This deliberately
supports one local API process; use a shared identity provider and persistent
session store before multi-user or public deployment.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import threading
import time
from collections import deque
from dataclasses import dataclass
from pathlib import Path
from typing import Deque

from fastapi import HTTPException, Request, status

PROJECT_ROOT = Path(__file__).resolve().parents[1]
AUTH_CONFIG_PATH = Path(
    os.getenv("SMARTSCREEN_AUTH_CONFIG", str(PROJECT_ROOT / "configs" / "local_auth.json"))
).expanduser()
SESSION_COOKIE_NAME = "smartscreen_session"
SESSION_TTL_SECONDS = max(900, min(int(os.getenv("SMARTSCREEN_SESSION_TTL_SECONDS", "28800")), 43200))
PASSWORD_HASH_ITERATIONS = 390_000
MAX_LOGIN_ATTEMPTS = 5
LOGIN_WINDOW_SECONDS = 900

_SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
_lock = threading.RLock()
_sessions: dict[str, "SessionRecord"] = {}
_login_attempts: dict[str, Deque[float]] = {}


@dataclass(frozen=True)
class Principal:
    username: str
    role: str = "admin"
    subject: str = "local-recruiter"


@dataclass
class SessionRecord:
    principal: Principal
    csrf_token: str
    created_at: float
    expires_at: float


def auth_configured() -> bool:
    return load_auth_config() is not None


def load_auth_config() -> dict | None:
    """Load the provisioned local account; malformed files fail closed."""
    try:
        data = json.loads(AUTH_CONFIG_PATH.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            return None
        username = data.get("username")
        encoded = data.get("password_hash")
        if not isinstance(username, str) or not username or not isinstance(encoded, str):
            return None
        parts = encoded.split("$")
        if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
            return None
        iterations = int(parts[1])
        if iterations < 200_000 or iterations > 2_000_000:
            return None
        base64.b64decode(parts[2], validate=True)
        base64.b64decode(parts[3], validate=True)
        return {"username": username, "password_hash": encoded}
    except (OSError, ValueError, TypeError, json.JSONDecodeError):
        return None


def hash_password(password: str, *, salt: bytes | None = None, iterations: int = PASSWORD_HASH_ITERATIONS) -> str:
    if not isinstance(password, str) or len(password) < 12:
        raise ValueError("Password must contain at least 12 characters")
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return "pbkdf2_sha256${}${}${}".format(
        iterations,
        base64.b64encode(salt).decode("ascii"),
        base64.b64encode(digest).decode("ascii"),
    )


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, raw_iterations, raw_salt, raw_digest = encoded.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        iterations = int(raw_iterations)
        if iterations < 200_000 or iterations > 2_000_000:
            return False
        salt = base64.b64decode(raw_salt, validate=True)
        expected = base64.b64decode(raw_digest, validate=True)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError, UnicodeError):
        return False


def check_login_rate_limit(client_key: str) -> None:
    now = time.monotonic()
    with _lock:
        attempts = _login_attempts.setdefault(client_key, deque())
        while attempts and now - attempts[0] > LOGIN_WINDOW_SECONDS:
            attempts.popleft()
        if len(attempts) >= MAX_LOGIN_ATTEMPTS:
            retry_after = max(1, int(LOGIN_WINDOW_SECONDS - (now - attempts[0])))
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many login attempts. Try again later.",
                headers={"Retry-After": str(retry_after)},
            )


def record_login_failure(client_key: str) -> None:
    now = time.monotonic()
    with _lock:
        attempts = _login_attempts.setdefault(client_key, deque())
        while attempts and now - attempts[0] > LOGIN_WINDOW_SECONDS:
            attempts.popleft()
        attempts.append(now)


def clear_login_failures(client_key: str) -> None:
    with _lock:
        _login_attempts.pop(client_key, None)


def authenticate_credentials(username: str, password: str) -> bool:
    config = load_auth_config()
    if config is None:
        return False
    # Always evaluate the password hash to reduce username-enumeration timing differences.
    username_ok = hmac.compare_digest(username.encode("utf-8"), config["username"].encode("utf-8"))
    password_ok = verify_password(password, config["password_hash"])
    return username_ok and password_ok


def create_session(username: str) -> tuple[str, SessionRecord]:
    now = time.monotonic()
    session_id = secrets.token_urlsafe(32)
    record = SessionRecord(
        principal=Principal(username=username),
        csrf_token=secrets.token_urlsafe(32),
        created_at=now,
        expires_at=now + SESSION_TTL_SECONDS,
    )
    with _lock:
        _purge_expired_locked(now)
        _sessions[session_id] = record
    return session_id, record


def _purge_expired_locked(now: float) -> None:
    expired = [key for key, item in _sessions.items() if item.expires_at <= now]
    for key in expired:
        _sessions.pop(key, None)


def get_session(session_id: str | None) -> tuple[str, SessionRecord] | None:
    if not session_id:
        return None
    now = time.monotonic()
    with _lock:
        _purge_expired_locked(now)
        record = _sessions.get(session_id)
        if record is None:
            return None
        # Absolute lifetime matches the browser cookie expiry; activity does not extend it.
        return session_id, record


def revoke_session(session_id: str | None) -> None:
    if not session_id:
        return
    with _lock:
        _sessions.pop(session_id, None)


async def require_authenticated(request: Request) -> Principal:
    session_pair = get_session(request.cookies.get(SESSION_COOKIE_NAME))
    if session_pair is None:
        raise HTTPException(status_code=401, detail="Authentication required")

    session_id, record = session_pair
    if request.method.upper() not in _SAFE_METHODS:
        provided = request.headers.get("X-CSRF-Token", "")
        if not provided or not hmac.compare_digest(provided, record.csrf_token):
            raise HTTPException(status_code=403, detail="CSRF validation failed")

    request.state.auth_session_id = session_id
    request.state.auth_csrf_token = record.csrf_token
    return record.principal


async def require_admin(request: Request) -> Principal:
    principal = await require_authenticated(request)
    if principal.role != "admin":
        raise HTTPException(status_code=403, detail="Administrator permission required")
    return principal
