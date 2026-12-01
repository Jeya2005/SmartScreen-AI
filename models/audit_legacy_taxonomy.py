"""Read-only inspection of legacy production artifacts; never makes them v2-compatible."""
from __future__ import annotations
import argparse, json
from pathlib import Path
import joblib
from models.role_taxonomy import migrate_legacy_label, TAXONOMY_VERSION

def inspect(path: Path) -> dict:
    path = Path(path)
    encoder_path = path / "label_encoder.joblib"
    if not encoder_path.is_file(): raise FileNotFoundError(encoder_path)
    encoder = joblib.load(encoder_path)
    classes = [str(x) for x in encoder.classes_]
    return {
        "legacy_taxonomy_version": "1.0 (from existing training_meta.json or inferred from the supplied class list)",
        "target_taxonomy_version": TAXONOMY_VERSION,
        "legacy_class_count": len(classes),
        "migration": {label: migrate_legacy_label(label) for label in classes},
        "runtime_compatible": False,
        "reason": "Legacy label mapping does not make the underlying fitted classifier a v2 model. Retraining and evaluation are required.",
    }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifacts-dir", default="models/artifacts")
    parser.add_argument("--output", default="reports/legacy_taxonomy_migration.json")
    args = parser.parse_args()
    report = inspect(Path(args.artifacts_dir))
    out = Path(args.output); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Legacy migration audit written: {out}")
    print(f"Legacy classes={report['legacy_class_count']}; mapped={sum(v['target_role'] is not None for v in report['migration'].values())}; unmapped={sum(v['target_role'] is None for v in report['migration'].values())}")
if __name__ == "__main__": main()
