# api/routes/dashboard.py
from __future__ import annotations

from collections import Counter
import math
from datetime import datetime, timezone

from fastapi import APIRouter, Body, Depends, HTTPException, Query
from pydantic import BaseModel

from api.auth import require_authenticated
from api.history import delete_all_history, prune_history, retention_days
from api.schemas import DashboardStats, HistoryItem, HistoryResponse


def _optional_finite_float(value):
    """Normalize numeric history values without turning missing evidence into 0."""
    if value is None or isinstance(value, bool):
        return None
    try:
        result = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return result if math.isfinite(result) else None


def _finite_float_or(value, default: float = 0.0) -> float:
    result = _optional_finite_float(value)
    return default if result is None else result

router = APIRouter(
    prefix="/dashboard",
    tags=["dashboard"],
    dependencies=[Depends(require_authenticated)],
)


class DeleteHistoryRequest(BaseModel):
    confirm: bool = False


@router.get("/stats", response_model=DashboardStats)
async def get_dashboard_stats():
    history, _ = prune_history()
    if not history:
        return DashboardStats(
            total_screened=0,
            avg_confidence=0.0,
            top_category="—",
            successful_matches=0,
            category_distribution={},
            top_skills={},
            confidence_distribution={},
            daily_volume={},
        )

    total = len(history)
    successful_entries = [
        e for e in history
        if isinstance(e, dict)
        and e.get("processing_status") != "failed"
        and not e.get("error")
        and e.get("category") != "Parse Error"
    ]
    confidence_values = []
    for entry in successful_entries:
        try:
            confidence_values.append(float(entry.get("classifier_confidence", entry.get("confidence", 0)) or 0))
        except (TypeError, ValueError):
            continue
    avg_c = round(sum(confidence_values) / len(confidence_values), 1) if confidence_values else 0.0
    top_cat = Counter(e.get("category", "Unknown") for e in history if isinstance(e, dict)).most_common(1)
    successful = len(successful_entries)
    cat_dist = dict(Counter(e.get("category", "Unknown") for e in history if isinstance(e, dict)).most_common(10))

    all_skills: list[str] = []
    for entry in history:
        if not isinstance(entry, dict):
            continue
        skills_dict = entry.get("skills", {})
        if isinstance(skills_dict, dict):
            for values in skills_dict.values():
                if isinstance(values, list):
                    all_skills.extend(str(value) for value in values if value)
    top_skills = dict(Counter(all_skills).most_common(12))

    buckets = {"<50%": 0, "50-70%": 0, "70-85%": 0, "85-95%": 0, "95-100%": 0}
    for entry in successful_entries:
        try:
            confidence = float(entry.get("classifier_confidence", entry.get("confidence", 0)) or 0)
        except (TypeError, ValueError):
            continue
        if confidence < 50:
            buckets["<50%"] += 1
        elif confidence < 70:
            buckets["50-70%"] += 1
        elif confidence < 85:
            buckets["70-85%"] += 1
        elif confidence < 95:
            buckets["85-95%"] += 1
        else:
            buckets["95-100%"] += 1

    daily_counts = Counter()
    for entry in history:
        if isinstance(entry, dict):
            timestamp = entry.get("ts")
            if isinstance(timestamp, str) and len(timestamp) >= 10:
                daily_counts[timestamp[:10]] += 1
    daily_volume = dict(sorted(daily_counts.items())[-14:])

    return DashboardStats(
        total_screened=total,
        avg_confidence=avg_c,
        top_category=top_cat[0][0] if top_cat else "—",
        successful_matches=successful,
        category_distribution=cat_dist,
        top_skills=top_skills,
        confidence_distribution=buckets,
        daily_volume=daily_volume,
    )


@router.get("/history", response_model=HistoryResponse)
async def get_history(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
):
    history, _ = prune_history()
    total = len(history)
    start = (page - 1) * page_size
    page_items = list(reversed(history))[start : start + page_size]

    items = []
    for entry in page_items:
        if not isinstance(entry, dict):
            continue
        # Old history rows may explicitly store jd_match=null. dict.get(key,
        # fallback) does not use the fallback in that case, so resolve None
        # explicitly. Missing JD evidence remains null, never a fabricated 0%.
        jd_value = entry.get("jd_semantic_similarity")
        if jd_value is None:
            jd_value = entry.get("jd_match")
        confidence_value = entry.get("classifier_confidence")
        if confidence_value is None:
            confidence_value = entry.get("confidence")

        items.append(HistoryItem(
            ts=str(entry.get("ts") or ""),
            filename=str(entry.get("filename") or "—"),
            candidate_id=entry.get("candidate_id"),
            screening_id=entry.get("screening_id"),
            category=str(entry.get("category") or "—"),
            confidence=_finite_float_or(entry.get("confidence"), 0.0),
            jd_match=_optional_finite_float(jd_value),
            classifier_confidence=_optional_finite_float(confidence_value),
            jd_semantic_similarity=_optional_finite_float(jd_value),
            model_version=entry.get("model_version"),
            taxonomy_version=entry.get("taxonomy_version"),
            ranking_basis=entry.get("ranking_basis"),
            processing_status=entry.get("processing_status"),
            rank=entry.get("rank"),
            batch_id=entry.get("batch_id"),
            job_description_provided=entry.get("job_description_provided"),
            name=entry.get("name"),
        ))
    return HistoryResponse(items=items, total=total, page=page, page_size=page_size)


@router.get("/retention")
async def get_history_retention():
    history, _ = prune_history()
    days = retention_days()
    return {"retention_days": days, "automatic_cleanup": days > 0, "records": len(history)}


@router.delete("/history")
async def clear_screening_history(payload: DeleteHistoryRequest = Body(...)):
    if payload.confirm is not True:
        raise HTTPException(status_code=400, detail="Explicit confirmation is required to delete screening history")
    deleted = delete_all_history()
    return {"deleted": deleted, "message": "Screening history cleared"}
