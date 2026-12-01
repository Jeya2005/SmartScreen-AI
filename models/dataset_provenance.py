"""Dataset provenance, license-gate, and privacy-preserving fingerprint helpers."""
from __future__ import annotations
import hashlib, json
from pathlib import Path

DEFAULT_LICENSE_REGISTRY = Path(__file__).resolve().parents[1] / "configs" / "dataset_license_registry.json"

def sha256_file(path: Path, chunk_size: int = 1024 * 1024) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(chunk_size), b""):
            digest.update(chunk)
    return digest.hexdigest()

def load_license_registry(path: Path | None = None) -> dict:
    path = Path(path or DEFAULT_LICENSE_REGISTRY)
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        return {"schema_version": 1, "sources": {}}
    if not isinstance(value, dict) or not isinstance(value.get("sources", {}), dict):
        raise ValueError(f"Invalid dataset license registry: {path}")
    return value

def license_record_for_path(path: Path, data_root: Path, registry: dict | None = None) -> dict:
    registry = registry or load_license_registry()
    path = Path(path).resolve()
    keys = [path.name.lower()]
    try:
        keys.insert(0, path.relative_to(Path(data_root).resolve()).as_posix().lower())
    except ValueError:
        pass
    sources = registry.get("sources", {})
    record = next((sources[k] for k in keys if k in sources), None)
    if record is None:
        normalized_path = path.as_posix().lower()
        suffix_matches = [record for key, record in sources.items()
                          if "/" in key and normalized_path.endswith("/" + key.lower())]
        if len(suffix_matches) == 1:
            record = suffix_matches[0]
    if record is None:
        return {
            "license": None, "license_status": "UNKNOWN", "allowed_contexts": [],
            "production_use_allowed": False, "evidence_url": None,
            "audit_note": "No explicit source-license record found; verify upstream terms before use.",
        }
    return {
        "license": record.get("license"),
        "license_status": record.get("license_status", "UNKNOWN"),
        "allowed_contexts": list(record.get("allowed_contexts", [])),
        "production_use_allowed": bool(record.get("production_use_allowed", False)),
        "evidence_url": record.get("evidence_url"),
        "evidence_note": record.get("evidence_note"),
        "audit_note": record.get("audit_note"),
    }

def fingerprint_frame(frame) -> str:
    """Hash source+canonical-label+cleaned-text digests; never persist resume text."""
    rows = []
    for row in frame[["source", "category", "text", "is_synthetic"]].itertuples(index=False, name=None):
        source, category, text, synthetic = row
        text_digest = hashlib.sha256(str(text).encode("utf-8", errors="replace")).hexdigest()
        rows.append((str(source), str(category), text_digest, bool(synthetic)))
    payload = json.dumps(sorted(rows), ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()

def license_summary(source_records: list[dict]) -> dict:
    # Skipped schemas/derived corpora do not contribute to this run's training data.
    used_records = [x for x in source_records if x.get("status") == "loaded" and int(x.get("accepted_rows", 0)) > 0]
    unknown = [x.get("path") for x in used_records if x.get("license_status") == "UNKNOWN"]
    restricted = [x.get("path") for x in used_records if x.get("license_status") in {"RESTRICTED", "EXPERIMENT_ONLY"}]
    production_blocked = [x.get("path") for x in used_records if not x.get("production_use_allowed", False)]
    return {
        "unknown_sources": unknown,
        "restricted_or_experiment_only_sources": restricted,
        "production_blocked_sources": production_blocked,
        "production_use_allowed": len(production_blocked) == 0 and len(used_records) > 0,
        "status": "CLEAR_FOR_PRODUCTION" if not production_blocked and used_records else "REVIEW_REQUIRED",
    }
