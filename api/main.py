# api/main.py
"""Local-only FastAPI entry point for the single-recruiter college demo."""
from __future__ import annotations

import os
import socket
from urllib.parse import urlparse

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.routes import auth, screening, dashboard, health, config

APP_ENV = os.getenv("APP_ENV", "development").strip().lower()
HOST = os.getenv("HOST", "127.0.0.1").strip()
PORT = int(os.getenv("PORT", "8000"))

# The local PBKDF2 account and process-local sessions are intentionally not a
# production or multi-user identity system. Refuse that deployment mode.
if APP_ENV == "production":
    raise RuntimeError(
        "Local single-user authentication is for localhost demos only. "
        "Integrate an organization identity provider and shared session store before production deployment."
    )

try:
    resolved_host = socket.gethostbyname(HOST)
except OSError as exc:
    raise RuntimeError("HOST must resolve to a loopback address for the local demo") from exc
if not resolved_host.startswith("127."):
    raise RuntimeError("SmartScreen AI local demo must bind to 127.0.0.1; LAN/public binding is disabled")

_DEFAULT_LOCAL_ORIGINS = [
    "http://localhost:3000",
    "http://127.0.0.1:3000",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
]
ALLOWED_ORIGINS = [
    origin.strip()
    for origin in os.getenv("ALLOWED_ORIGINS", ",".join(_DEFAULT_LOCAL_ORIGINS)).split(",")
    if origin.strip()
]
for origin in ALLOWED_ORIGINS:
    parsed = urlparse(origin)
    if parsed.scheme != "http" or parsed.hostname not in {"localhost", "127.0.0.1"} or parsed.username or parsed.password:
        raise RuntimeError("Local demo ALLOWED_ORIGINS may contain http localhost/127.0.0.1 origins only")

app = FastAPI(
    title="SmartScreen AI API",
    description="Local single-recruiter API for AI-assisted resume screening",
    version="1.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "X-CSRF-Token", "X-Request-ID"],
)

app.include_router(auth.router)
app.include_router(screening.router)
app.include_router(dashboard.router)
app.include_router(health.router)
app.include_router(config.router)


@app.get("/")
async def root():
    from api.auth import auth_configured

    return {
        "name": "SmartScreen AI API",
        "version": "1.1.0",
        "authentication_required": True,
        "authentication_configured": auth_configured(),
        "deployment_mode": "local-single-recruiter",
        "docs": "/docs",
        "endpoints": {
            "screen_resume": "POST /screen/resume",
            "screen_batch": "POST /screen/batch",
            "screen_batch_zip": "POST /screen/batch-zip",
            "dashboard_stats": "GET /dashboard/stats",
            "dashboard_history": "GET /dashboard/history",
            "health": "GET /health",
            "reload_model": "POST /model/reload",
            "config": "GET /config",
        },
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host=HOST, port=PORT, reload=False)
