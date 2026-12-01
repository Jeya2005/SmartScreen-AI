# api/routes/config.py
from pathlib import Path

from fastapi import APIRouter, Depends

from api.auth import require_authenticated
from api.schemas import AppConfig, UploadCapabilities
from api.upload_security import (
    ALLOWED_RESUME_EXTENSIONS, MAX_RESUME_BYTES, MAX_BATCH_FILES,
    MAX_BATCH_TOTAL_BYTES, MAX_ZIP_BYTES,
)

router = APIRouter(
    prefix="/config",
    tags=["config"],
    dependencies=[Depends(require_authenticated)],
)

_CONFIG_PATH = Path(__file__).parent.parent.parent / "configs" / "model_config.yaml"


def _load_yaml_config() -> dict:
    import yaml

    if _CONFIG_PATH.exists():
        return yaml.safe_load(_CONFIG_PATH.read_text(encoding="utf-8")) or {}
    return {}


@router.get("", response_model=AppConfig)
async def get_config():
    config = _load_yaml_config()
    return AppConfig(
        app=config.get("app", {}),
        model=config.get("model", {}),
    )


@router.get("/capabilities", response_model=UploadCapabilities)
async def get_upload_capabilities():
    """Expose upload constraints from the same constants enforced by the API."""
    return UploadCapabilities(
        allowed_extensions=sorted(ALLOWED_RESUME_EXTENSIONS),
        zip_extension=".zip",
        max_file_size_bytes=MAX_RESUME_BYTES,
        max_batch_files=MAX_BATCH_FILES,
        max_batch_total_bytes=MAX_BATCH_TOTAL_BYTES,
        max_zip_bytes=MAX_ZIP_BYTES,
    )
