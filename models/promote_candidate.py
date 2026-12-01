"""Promote a staged model only after compatibility/evaluation review.

Usage:
  python -m models.promote_candidate --candidate-dir experiments/tech_role_classifier_v2/artifacts \
      --production-dir models/artifacts --approve
"""
from __future__ import annotations
import argparse, json, shutil
from datetime import datetime, timezone
from pathlib import Path
from models.artifact_contract import validate_artifact_bundle, REQUIRED_ARTIFACTS, MANIFEST_NAME

def promote(candidate_dir: Path, production_dir: Path, *, approve: bool, allow_synthetic_only: bool = False) -> Path:
    if not approve:
        raise RuntimeError("Promotion requires --approve after manual review of reports.")
    candidate_dir = Path(candidate_dir).resolve(); production_dir = Path(production_dir).resolve()
    if candidate_dir == production_dir or candidate_dir in production_dir.parents:
        raise RuntimeError("Candidate and production directories must be separate.")
    manifest = validate_artifact_bundle(candidate_dir)
    blockers = list(manifest.get("promotion_blockers", []))
    if not manifest.get("production_use_allowed_by_source_licenses", False):
        blockers.append("source license registry does not permit production use")
    if manifest.get("synthetic_only_classes") and not allow_synthetic_only:
        blockers.append("synthetic-only model classes require --allow-synthetic-only after explicit product review")
    external = manifest.get("external_independent_holdout", {})
    if external.get("status") != "ASSESSED" or int(external.get("rows", 0)) <= 0:
        blockers.append("a genuinely independent external holdout has not been evaluated")
    if external.get("licensing_summary", {}).get("production_use_allowed") is not True:
        blockers.append("external holdout source licensing is not cleared for production")
    if external.get("evaluation", {}).get("trained_classes_below_20_external_examples"):
        blockers.append("one or more trained classes have fewer than 20 independent external examples")
    if int(external.get("source_count", 0)) <= 0:
        blockers.append("external holdout source manifest is empty")
    comparison = manifest.get("production_comparison", {})
    if comparison.get("status") != "COMPARED_ON_SAME_EXTERNAL_HOLDOUT":
        blockers.append("existing production model was not compared on the same external independent holdout")
    candidate_macro_f1 = external.get("evaluation", {}).get("macro_f1")
    production_macro_f1 = comparison.get("production_macro_f1_after_explicit_v2_mapping")
    try:
        if candidate_macro_f1 is None or production_macro_f1 is None:
            blockers.append("candidate/production external macro-F1 comparison is incomplete")
        elif float(candidate_macro_f1) < float(production_macro_f1):
            blockers.append("candidate macro-F1 is below production on the same external holdout")
    except (TypeError, ValueError):
        blockers.append("candidate/production external macro-F1 values are invalid")
    if blockers:
        raise RuntimeError("Promotion blocked: " + "; ".join(sorted(set(blockers))))
    production_dir.parent.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    staging = production_dir.with_name(production_dir.name + f".staging.{stamp}")
    backup = production_dir.with_name(production_dir.name + f".backup.{stamp}")
    if staging.exists(): shutil.rmtree(staging)
    staging.mkdir(parents=True)
    try:
        for name in (*REQUIRED_ARTIFACTS, MANIFEST_NAME):
            shutil.copy2(candidate_dir / name, staging / name)
        promoted_manifest = dict(manifest)
        promoted_manifest["promotion_status"] = "PROMOTED"
        promoted_manifest["promotion_timestamp"] = datetime.now(timezone.utc).isoformat()
        (staging / MANIFEST_NAME).write_text(
            json.dumps(promoted_manifest, indent=2, ensure_ascii=False, allow_nan=False),
            encoding="utf-8",
        )
        validate_artifact_bundle(staging, require_promoted=True)
        if production_dir.exists():
            production_dir.rename(backup)
        try:
            staging.rename(production_dir)
            validate_artifact_bundle(production_dir, require_promoted=True)
        except Exception:
            if production_dir.exists(): shutil.rmtree(production_dir)
            if backup.exists(): backup.rename(production_dir)
            raise
    finally:
        if staging.exists(): shutil.rmtree(staging)
    return backup if backup.exists() else production_dir

def main(argv=None):
    parser = argparse.ArgumentParser(description="Explicitly promote a verified SmartScreen AI model candidate.")
    parser.add_argument("--candidate-dir", required=True)
    parser.add_argument("--production-dir", default="models/artifacts")
    parser.add_argument("--approve", action="store_true", help="Confirm that model/data/evaluation reports were reviewed.")
    parser.add_argument("--allow-synthetic-only", action="store_true", help="Explicitly accept synthetic-only classes remaining visibly unvalidated.")
    args = parser.parse_args(argv)
    result = promote(Path(args.candidate_dir), Path(args.production_dir), approve=args.approve, allow_synthetic_only=args.allow_synthetic_only)
    print(f"Promotion completed. Backup/result: {result}")

if __name__ == "__main__": main()
