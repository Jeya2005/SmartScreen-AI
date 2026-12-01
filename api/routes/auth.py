from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, Field

from api.auth import (
    SESSION_COOKIE_NAME,
    SESSION_TTL_SECONDS,
    authenticate_credentials,
    auth_configured,
    check_login_rate_limit,
    clear_login_failures,
    create_session,
    record_login_failure,
    require_authenticated,
    revoke_session,
)
from api.auth import Principal

router = APIRouter(prefix="/auth", tags=["authentication"])


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=256)


@router.get("/status")
async def auth_status():
    return {"authentication_required": True, "configured": auth_configured()}


@router.post("/login")
async def login(payload: LoginRequest, request: Request, response: Response):
    if not auth_configured():
        raise HTTPException(
            status_code=503,
            detail="Local authentication is not configured. Run: python -m scripts.setup_local_auth",
        )

    client_key = request.client.host if request.client else "unknown"
    check_login_rate_limit(client_key)
    if not authenticate_credentials(payload.username, payload.password):
        record_login_failure(client_key)
        raise HTTPException(status_code=401, detail="Invalid username or password")

    clear_login_failures(client_key)
    session_id, record = create_session(payload.username)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=session_id,
        max_age=SESSION_TTL_SECONDS,
        httponly=True,
        secure=False,  # Localhost HTTP demo only; this auth module must not be used in production.
        samesite="strict",
        path="/",
    )
    return {"authenticated": True, "username": record.principal.username, "role": record.principal.role, "csrf_token": record.csrf_token}


@router.get("/me")
async def current_user(request: Request, principal: Principal = Depends(require_authenticated)):
    return {
        "authenticated": True,
        "username": principal.username,
        "role": principal.role,
        "csrf_token": getattr(request.state, "auth_csrf_token", ""),
    }


@router.post("/logout")
async def logout(request: Request, response: Response, _principal: Principal = Depends(require_authenticated)):
    revoke_session(getattr(request.state, "auth_session_id", None))
    response.delete_cookie(
        key=SESSION_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=False,
        samesite="strict",
    )
    return {"logged_out": True}
