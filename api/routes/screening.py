# api/routes/screening.py
from __future__ import annotations

import inspect
import logging
from datetime import datetime, timezone
import tempfile
import uuid
from pathlib import Path
from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from starlette.concurrency import run_in_threadpool

from api.dependencies import get_backend
from api.auth import require_authenticated
from api.history import prune_history, upsert_history_entry_by_screening_id
from api.upload_security import (
    MAX_BATCH_FILES,
    MAX_BATCH_TOTAL_BYTES,
    MAX_RESUME_BYTES,
    MAX_ZIP_BYTES,
    UploadSecurityError,
    extract_safe_zip,
    stream_upload_to_temp,
)
from api.schemas import (
    ScreeningResponse,
    BatchScreeningResponse,
    RankingExplanationRequest,
    RankingExplanationResponse,
    RankingExplanationErrorResponse,
)
from nlp.ranking_explainer import generate_ranking_explanation
from nlp.requirement_evidence import build_history_context, build_requirement_context

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/screen", tags=["screening"], dependencies=[Depends(require_authenticated)])


def _client_safe_error() -> str:
    return "The document could not be processed. Check the server logs for diagnostic details."


def _accepts_keyword(function, keyword: str) -> bool:
    """Allow tests/older backend adapters to keep their former call shape."""
    try:
        parameters = inspect.signature(function).parameters.values()
    except (TypeError, ValueError):
        return False
    return any(
        parameter.name == keyword or parameter.kind == inspect.Parameter.VAR_KEYWORD
        for parameter in parameters
    )


def _run_single_processor(function, temp_path: str, jd: str, identity: dict) -> dict:
    kwargs = {}
    for key in ("candidate_id", "screening_id"):
        if _accepts_keyword(function, key):
            kwargs[key] = identity[key]
    result = function(temp_path, jd, **kwargs)
    return result if isinstance(result, dict) else {"error": "Invalid processing result"}


def _run_batch_processor(function, temp_paths: list[str], jd: str, identities: dict) -> list[dict]:
    kwargs = {}
    if _accepts_keyword(function, "identities"):
        kwargs["identities"] = identities
    results = function(temp_paths, jd, **kwargs)
    if not isinstance(results, list):
        raise TypeError("Batch processor returned an invalid result")
    return results


def _canonicalize_result(result: dict, *, job_description: str | None = None) -> dict:
    """Expose canonical score names while retaining the old API aliases."""
    confidence = result.get("classifier_confidence", result.get("confidence", 0.0))
    similarity = result.get("jd_semantic_similarity", result.get("jd_match_score", 0.0))
    try:
        confidence = round(float(confidence or 0.0), 4)
    except (TypeError, ValueError):
        confidence = 0.0
    try:
        similarity = round(float(similarity or 0.0), 4)
    except (TypeError, ValueError):
        similarity = 0.0
    result["classifier_confidence"] = confidence
    result["jd_semantic_similarity"] = similarity if job_description and job_description.strip() else None
    # Deprecated aliases remain temporarily for existing clients.
    result["confidence"] = confidence
    result["jd_match_score"] = similarity
    result["job_description_provided"] = bool(job_description and job_description.strip())
    result["ranking_basis"] = (
        "jd_semantic_similarity" if job_description and job_description.strip()
        else "classifier_confidence"
    )
    requirement_context = build_requirement_context(job_description, result)
    result["requirement_comparison"] = requirement_context["requirement_comparison"]
    result["evidence"] = requirement_context["evidence"]
    return result


def _persist_context(
    result: dict,
    *,
    original_filename: str,
    job_description: str | None,
    batch_id: str | None = None,
    rank: int | None = None,
    ranking_basis: str | None = None,
) -> None:
    """Upsert compact evidence context by screening_id; never persist raw resume text."""
    screening_id = result.get("screening_id")
    if not screening_id:
        return
    result = _canonicalize_result(dict(result), job_description=job_description)
    result["filename"] = original_filename
    context = build_history_context(
        job_description, result, batch_id=batch_id, rank=rank, ranking_basis=ranking_basis
    )
    # Only safe, compact extracted fields are saved. Full resume text and contact
    # details are intentionally omitted. The original JD is retained to make the
    # screening's requirement basis reproducible, under normal history retention.
    raw_skills = result.get("skills")
    safe_skills = {
        key: values[:8]
        for key, values in raw_skills.items()
        if isinstance(values, list)
    } if isinstance(raw_skills, dict) else {}
    upsert_history_entry_by_screening_id(
        str(screening_id),
        {
            "ts": datetime.now(timezone.utc).isoformat(),
            **context,
            "skills": safe_skills,
            "name": result.get("name"),
        },
        create_if_missing=True,
    )


def _build_batch_response(
    batch_results: list[dict],
    temp_name_to_original: dict[str, str],
    job_description: str | None,
    temp_name_to_identity: dict[str, dict] | None = None,
    *,
    batch_id: str | None = None,
) -> BatchScreeningResponse:
    results: list[ScreeningResponse] = []
    identity_by_screening_id = {
        identity["screening_id"]: (temp_name, identity)
        for temp_name, identity in (temp_name_to_identity or {}).items()
    }

    for batch_result in batch_results:
        result = _canonicalize_result(dict(batch_result), job_description=job_description)
        result_filename = str(result.get("filename", ""))
        temp_basename = Path(result_filename).name
        screening_id = result.get("screening_id")
        if screening_id and screening_id in identity_by_screening_id:
            temp_basename, expected_identity = identity_by_screening_id[screening_id]
        else:
            expected_identity = (temp_name_to_identity or {}).get(temp_basename, {})

        original_filename = temp_name_to_original.get(temp_basename, "Unknown file")
        if not result.get("candidate_id"):
            result["candidate_id"] = expected_identity.get("candidate_id")
        if not result.get("screening_id"):
            result["screening_id"] = expected_identity.get("screening_id")
        result["source_index"] = expected_identity.get("source_index")
        result["filename"] = original_filename
        if result.get("error"):
            response_item = ScreeningResponse(
                candidate_id=result.get("candidate_id"),
                screening_id=result.get("screening_id"),
                source_index=result.get("source_index"),
                predicted_category="Parse Error" if str(result.get("error_code", "")).startswith("parse_") else "N/A",
                classifier_confidence=0.0, confidence=0.0,
                jd_semantic_similarity=None, jd_match_score=0.0,
                filename=original_filename, error=_client_safe_error(),
                error_code=result.get("error_code", "processing_failed"),
                job_description_provided=bool(job_description and job_description.strip()),
                batch_id=batch_id,
            )
        else:
            result["batch_id"] = batch_id
            response_item = ScreeningResponse(**result)
        results.append(response_item)

    ranking_basis = "jd_semantic_similarity" if job_description and job_description.strip() else "classifier_confidence"
    results.sort(
        key=lambda item: float(
            (item.jd_semantic_similarity if ranking_basis == "jd_semantic_similarity" else item.classifier_confidence) or 0.0
        ),
        reverse=True,
    )
    for index, item in enumerate(results, 1):
        item.rank = index
        item.batch_id = batch_id
        item.ranking_basis = ranking_basis
        raw_result = item.model_dump() if hasattr(item, "model_dump") else item.dict()
        _persist_context(
            raw_result,
            original_filename=item.filename or "Unknown file",
            job_description=job_description,
            batch_id=batch_id,
            rank=index,
            ranking_basis=ranking_basis,
        )

    return BatchScreeningResponse(
        results=results,
        total=len(results),
        successful=sum(1 for item in results if not item.error),
        ranked_by="JD semantic similarity" if ranking_basis == "jd_semantic_similarity" else "Classifier confidence",
        ranking_basis=ranking_basis,
        batch_id=batch_id,
    )


async def _close_uploads(files: list[UploadFile]) -> None:
    for upload in files:
        try:
            await upload.close()
        except Exception:
            logger.warning("Could not close an upload stream")


@router.post("/resume", response_model=ScreeningResponse)
async def screen_single_resume(
    file: UploadFile = File(...),
    jd: Optional[str] = Form(None),
    backend: dict = Depends(get_backend),
):
    try:
        with tempfile.TemporaryDirectory(prefix="smartscreen-api-") as work_dir:
            temp_path, display_name, _ = await stream_upload_to_temp(
                file, work_dir, max_bytes=MAX_RESUME_BYTES
            )
            identity = {
                "candidate_id": str(uuid.uuid4()),
                "screening_id": str(uuid.uuid4()),
            }
            try:
                result = await run_in_threadpool(
                    _run_single_processor,
                    backend["process_resume_file"],
                    temp_path,
                    jd or "",
                    identity,
                )
            except Exception as exc:
                logger.error("Single-resume processing failed (%s)", type(exc).__name__)
                raise HTTPException(status_code=500, detail="Resume processing failed") from None

            result = dict(result)
            result.setdefault("candidate_id", identity["candidate_id"])
            result.setdefault("screening_id", identity["screening_id"])
            result["filename"] = display_name
            result = _canonicalize_result(result, job_description=jd)
            _persist_context(
                result, original_filename=display_name, job_description=jd,
                ranking_basis="classifier_confidence" if not (jd and jd.strip()) else "jd_semantic_similarity",
            )
            if result.get("error"):
                return ScreeningResponse(
                    candidate_id=result["candidate_id"],
                    screening_id=result["screening_id"],
                    predicted_category="Parse Error" if str(result.get("error_code", "")).startswith("parse_") else "N/A",
                    classifier_confidence=0.0, confidence=0.0,
                    jd_semantic_similarity=None, jd_match_score=0.0,
                    filename=display_name, error=_client_safe_error(),
                    error_code=result.get("error_code", "processing_failed"),
                    job_description_provided=bool(jd and jd.strip()),
                )
            return ScreeningResponse(**result)
    except UploadSecurityError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from None
    finally:
        await _close_uploads([file])


@router.post("/batch", response_model=BatchScreeningResponse)
async def screen_batch_resumes(
    files: List[UploadFile] = File(...),
    jd: Optional[str] = Form(None),
    backend: dict = Depends(get_backend),
):
    try:
        batch_id = str(uuid.uuid4())
        if not files:
            raise HTTPException(status_code=400, detail="At least one resume file is required")
        if len(files) > MAX_BATCH_FILES:
            raise HTTPException(status_code=413, detail=f"Maximum {MAX_BATCH_FILES} files allowed")

        with tempfile.TemporaryDirectory(prefix="smartscreen-batch-") as work_dir:
            temp_paths: list[str] = []
            temp_name_to_original: dict[str, str] = {}
            temp_name_to_identity: dict[str, dict] = {}
            identities_by_path: dict[str, dict] = {}
            total_bytes = 0

            for upload in files:
                remaining_batch_bytes = MAX_BATCH_TOTAL_BYTES - total_bytes
                if remaining_batch_bytes <= 0:
                    raise UploadSecurityError("Batch upload exceeds the 100 MB total limit", status_code=413)
                temp_path, display_name, file_size = await stream_upload_to_temp(
                    upload,
                    work_dir,
                    max_bytes=min(MAX_RESUME_BYTES, remaining_batch_bytes),
                )
                total_bytes += file_size
                temp_paths.append(temp_path)
                temp_basename = Path(temp_path).name
                temp_name_to_original[temp_basename] = display_name
                identity = {
                    "candidate_id": str(uuid.uuid4()),
                    "screening_id": str(uuid.uuid4()),
                    "source_index": len(temp_paths) - 1,
                }
                temp_name_to_identity[temp_basename] = identity
                identities_by_path[temp_path] = identity

            try:
                batch_results = await run_in_threadpool(
                    _run_batch_processor,
                    backend["process_resume_batch"],
                    temp_paths,
                    jd or "",
                    identities_by_path,
                )
            except Exception as exc:
                logger.error("Batch-resume processing failed (%s)", type(exc).__name__)
                raise HTTPException(status_code=500, detail="Batch resume processing failed") from None

            return _build_batch_response(batch_results, temp_name_to_original, jd, temp_name_to_identity, batch_id=batch_id)
    except UploadSecurityError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from None
    finally:
        await _close_uploads(files)


@router.post("/batch-zip", response_model=BatchScreeningResponse)
async def screen_batch_zip(
    zip_file: UploadFile = File(...),
    jd: Optional[str] = Form(None),
    backend: dict = Depends(get_backend),
):
    try:
        batch_id = str(uuid.uuid4())
        with tempfile.TemporaryDirectory(prefix="smartscreen-zip-") as work_dir:
            archive_path, _, _ = await stream_upload_to_temp(
                zip_file,
                work_dir,
                max_bytes=MAX_ZIP_BYTES,
                allowed_extensions={".zip"},
            )
            extracted = await run_in_threadpool(extract_safe_zip, archive_path, work_dir)
            temp_paths = [path for path, _ in extracted]
            temp_name_to_original = {}
            temp_name_to_identity = {}
            identities_by_path = {}
            for source_index, (path, original_name) in enumerate(extracted):
                temp_basename = Path(path).name
                temp_name_to_original[temp_basename] = original_name
                identity = {
                    "candidate_id": str(uuid.uuid4()),
                    "screening_id": str(uuid.uuid4()),
                    "source_index": source_index,
                }
                temp_name_to_identity[temp_basename] = identity
                identities_by_path[path] = identity

            try:
                batch_results = await run_in_threadpool(
                    _run_batch_processor,
                    backend["process_resume_batch"],
                    temp_paths,
                    jd or "",
                    identities_by_path,
                )
            except Exception as exc:
                logger.error("ZIP batch processing failed (%s)", type(exc).__name__)
                raise HTTPException(status_code=500, detail="ZIP batch processing failed") from None

            return _build_batch_response(batch_results, temp_name_to_original, jd, temp_name_to_identity, batch_id=batch_id)
    except UploadSecurityError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from None
    finally:
        await _close_uploads([zip_file])


def _load_history():
    """Load screening history after applying the configured retention policy."""
    return prune_history()[0]


@router.post(
    "/rank-explanation",
    response_model=RankingExplanationResponse,
    responses={400: {"model": RankingExplanationErrorResponse}, 500: {"model": RankingExplanationErrorResponse}},
)
async def explain_ranking(request: RankingExplanationRequest):
    """Compare stored evidence for two screening records; never infer a causal rank story."""
    history = await run_in_threadpool(_load_history)

    def resolve(*, screening_id: str | None, candidate_id: str | None, filename: str | None, label: str) -> dict:
        if screening_id:
            matches = [row for row in history if isinstance(row, dict) and row.get("screening_id") == screening_id]
        elif candidate_id:
            matches = [row for row in history if isinstance(row, dict) and row.get("candidate_id") == candidate_id]
        elif filename:
            matches = [row for row in history if isinstance(row, dict) and row.get("filename") == filename]
            if len(matches) > 1:
                raise HTTPException(status_code=409, detail=f"{label} filename is ambiguous; use screening_id")
        else:
            raise HTTPException(status_code=422, detail=f"{label} screening ID is required")
        if not matches:
            raise HTTPException(status_code=404, detail=f"{label} screening record was not found")
        return matches[-1]

    candidate_a = resolve(
        screening_id=request.screening_a_id, candidate_id=request.candidate_a_id,
        filename=request.candidate_a_filename, label="Candidate A",
    )
    candidate_b = resolve(
        screening_id=request.screening_b_id, candidate_id=request.candidate_b_id,
        filename=request.candidate_b_filename, label="Candidate B",
    )
    if candidate_a.get("original_jd_sha256") != candidate_b.get("original_jd_sha256"):
        raise HTTPException(status_code=409, detail="Candidates were not screened against the same stored job description")

    stored_jd = candidate_a.get("original_jd") or ""
    try:
        return await run_in_threadpool(
            generate_ranking_explanation,
            candidate_a=candidate_a, candidate_b=candidate_b, job_description=stored_jd,
        )
    except Exception as exc:
        logger.error("Ranking evidence comparison failed (%s)", type(exc).__name__)
        raise HTTPException(status_code=500, detail="Ranking evidence comparison failed") from None

