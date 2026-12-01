# api/routes/health.py
from pathlib import Path
import logging
from fastapi import APIRouter, Depends, HTTPException
from starlette.concurrency import run_in_threadpool
from api.schemas import HealthResponse, ReloadResponse
from api.dependencies import get_backend, load_backend, get_device, reset_backend_cache
from api.auth import require_admin

logger = logging.getLogger(__name__)
router = APIRouter(tags=["health"])

_PROJECT_ROOT = Path(__file__).resolve().parents[2]
PRODUCTION_ARTIFACTS_DIR = _PROJECT_ROOT / "models" / "artifacts"
REQUIRED_ARTIFACTS = [
    "category_classifier.joblib",
    "tfidf_vectorizer.joblib",
    "sbert_scaler.joblib",
    "label_encoder.joblib",
]


def _resolve_artifacts_dir() -> Path:
    """Return the artifacts directory used by the currently-loaded backend.

    The experimental API loads app/services_experimental.py (which defines
    EXP_ARTIFACTS_DIR) via the monkey-patched api.dependencies module.  We
    read that attribute so the health endpoint always reflects the *actual*
    artifacts that were loaded, rather than always reporting the production
    path.
    """
    import sys
    svc_mod = sys.modules.get("app_services_experimental") or sys.modules.get("app_services_internal")
    if svc_mod is not None:
        exp_dir = getattr(svc_mod, "EXP_ARTIFACTS_DIR", None)
        if exp_dir is not None:
            return Path(exp_dir)
    return PRODUCTION_ARTIFACTS_DIR


@router.get("/health", response_model=HealthResponse)
async def health_check():
    # Module import and actual inference readiness are deliberately separate.
    backend = await run_in_threadpool(load_backend)
    module_loaded = bool(backend.get("module_loaded", backend.get("loaded", False)))
    artifacts_dir = _resolve_artifacts_dir()
    artifacts_exist = all((artifacts_dir / filename).exists() for filename in REQUIRED_ARTIFACTS)

    # Identify the experimental backend only when its service module is
    # actually loaded. Do not label the production backend experimental merely
    # because this endpoint is shared by both API entry points.
    import sys
    experimental_services = sys.modules.get("app_services_experimental")
    is_experimental = bool(
        experimental_services is not None
        and getattr(experimental_services, "EXP_ARTIFACTS_DIR", None) is not None
    )
    backend_label = "Experimental backend" if is_experimental else "Model"

    healthy = False
    model_ready = False
    message = "Processing module is not loaded"
    if is_experimental:
        message = "Experimental processing module is not loaded"

    check_fn = backend.get("check_health")
    if module_loaded and callable(check_fn):
        try:
            model_ready, _diagnostic = await run_in_threadpool(check_fn)
            model_ready = bool(model_ready)
            message = (
                f"{backend_label} ready"
                if model_ready
                else f"{backend_label} is not ready; inspect server logs"
            )
        except Exception as exc:
            logger.error("Backend health probe raised (%s)", type(exc).__name__)
            model_ready = False
            message = f"{backend_label} health probe failed; inspect server logs"
    elif module_loaded:
        message = f"{backend_label} readiness check is unavailable"

    healthy = module_loaded and model_ready and artifacts_exist
    if module_loaded and model_ready and not artifacts_exist:
        message = f"Required {backend_label.lower()} artifacts are missing"

    return HealthResponse(
        healthy=healthy,
        message=message,
        model_loaded=model_ready,
        module_loaded=module_loaded,
        model_ready=model_ready,
        artifacts_exist=artifacts_exist,
        device=get_device(),
    )


@router.post("/model/reload", response_model=ReloadResponse)
async def reload_model(_principal=Depends(require_admin)):

    backend = await run_in_threadpool(load_backend)
    if not backend.get("module_loaded", backend.get("loaded", False)):
        raise HTTPException(status_code=503, detail="Backend not initialized")

    reload_fn = backend["reload_artifacts"]
    if reload_fn is None:
        raise HTTPException(status_code=500, detail="Reload function not available")

    try:
        success = await run_in_threadpool(reload_fn)
        if success:
            reset_backend_cache()
            refreshed = await run_in_threadpool(load_backend)
            if not refreshed.get("model_ready", False):
                return ReloadResponse(success=False, message="Artifacts reloaded but model readiness check failed")
            return ReloadResponse(success=True, message="Model reloaded successfully")
        else:
            return ReloadResponse(success=False, message="Reload failed - check logs")
    except Exception:
        logger.exception("Model reload failed")
        return ReloadResponse(success=False, message="Model reload failed; check server logs")