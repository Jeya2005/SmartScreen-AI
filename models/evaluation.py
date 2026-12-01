"""Evaluation helpers for calibration, selective prediction, and optional group audits."""
from __future__ import annotations
import numpy as np
from sklearn.metrics import accuracy_score, f1_score

def calibration_metrics(y_true, probabilities, n_bins: int = 10) -> dict:
    y_true = np.asarray(y_true, dtype=int)
    probs = np.asarray(probabilities, dtype=float)
    if probs.ndim != 2 or len(probs) != len(y_true) or len(y_true) == 0:
        return {"status": "NOT_ASSESSED", "reason": "Empty or malformed probability output."}
    if not np.isfinite(probs).all() or (probs < 0).any():
        return {"status": "NOT_ASSESSED", "reason": "Invalid predicted probabilities."}
    row_sums = probs.sum(axis=1)
    if not np.allclose(row_sums, 1.0, atol=1e-3):
        return {"status": "NOT_ASSESSED", "reason": "Probability rows do not sum to one."}
    pred = probs.argmax(axis=1)
    confidence = probs.max(axis=1)
    correct = (pred == y_true).astype(float)
    one_hot = np.zeros_like(probs)
    valid = (y_true >= 0) & (y_true < probs.shape[1])
    one_hot[np.arange(len(y_true))[valid], y_true[valid]] = 1.0
    brier = float(np.mean(np.sum((probs - one_hot) ** 2, axis=1)))
    bins = []
    ece = 0.0
    edges = np.linspace(0.0, 1.0, n_bins + 1)
    for i in range(n_bins):
        lo, hi = edges[i], edges[i + 1]
        mask = (confidence >= lo) & ((confidence < hi) if i < n_bins - 1 else (confidence <= hi))
        count = int(mask.sum())
        if count:
            avg_conf = float(confidence[mask].mean())
            avg_acc = float(correct[mask].mean())
            ece += count / len(y_true) * abs(avg_conf - avg_acc)
        else:
            avg_conf = avg_acc = None
        bins.append({"lower": float(lo), "upper": float(hi), "count": count, "mean_confidence": avg_conf, "accuracy": avg_acc})
    return {"status": "ASSESSED", "multiclass_brier_score": brier, "top_label_ece": float(ece), "bins": bins,
            "note": "Calibration metrics describe this held-out population; they do not guarantee calibration under distribution shift."}

def abstention_metrics(y_true, y_pred, probabilities, thresholds=(0.40, 0.50, 0.60, 0.70, 0.80, 0.90)) -> dict:
    y_true = np.asarray(y_true, dtype=int); y_pred = np.asarray(y_pred, dtype=int)
    probs = np.asarray(probabilities, dtype=float)
    if probs.ndim != 2 or len(probs) != len(y_true) or len(y_pred) != len(y_true) or len(y_true) == 0:
        return {"status": "NOT_ASSESSED", "reason": "Empty or malformed predictions."}
    confidence = probs.max(axis=1)
    rows = []
    for threshold in thresholds:
        accepted = confidence >= float(threshold)
        n = int(accepted.sum())
        rows.append({
            "threshold": float(threshold), "accepted": n,
            "coverage": float(n / len(y_true)),
            "selective_accuracy": float(accuracy_score(y_true[accepted], y_pred[accepted])) if n else None,
            "selective_error_rate": float(1.0 - accuracy_score(y_true[accepted], y_pred[accepted])) if n else None,
        })
    return {"status": "ASSESSED", "rows": rows,
            "ood_status": "NOT_ASSESSED",
            "ood_limitation": "A max-probability confidence threshold is selective prediction, not a validated out-of-distribution detector. OOD performance requires a separately sourced, labelled out-of-domain evaluation set."}

def fairness_metrics(y_true, y_pred, group_labels=None, *, min_group_size: int = 20) -> dict:
    """Descriptive group audit only; never infer demographic/protected attributes from resume text."""
    if group_labels is None:
        return {"status": "NOT_ASSESSED", "reason": "No lawful, independently supplied audit-group labels were provided. Protected attributes were not inferred from resume content."}
    y_true = np.asarray(y_true); y_pred = np.asarray(y_pred); groups = np.asarray(group_labels, dtype=object)
    if len(groups) != len(y_true) or len(y_pred) != len(y_true):
        return {"status": "NOT_ASSESSED", "reason": "Audit-group length does not match evaluation rows."}
    results = {}
    for group in sorted({str(x) for x in groups if x is not None and str(x).strip()}):
        mask = np.asarray([str(x) == group for x in groups])
        n = int(mask.sum())
        if n < min_group_size:
            results[group] = {"support": n, "status": "INSUFFICIENT_SAMPLE"}
            continue
        labels = np.unique(y_true[mask])
        results[group] = {"support": n, "status": "DESCRIPTIVE_ONLY",
                          "accuracy": float(accuracy_score(y_true[mask], y_pred[mask])),
                          "macro_f1": float(f1_score(y_true[mask], y_pred[mask], labels=labels, average="macro", zero_division=0))}
    return {"status": "ASSESSED_DESCRIPTIVELY", "minimum_group_size": min_group_size,
            "groups": results, "warning": "Descriptive disparities are not causal findings or a legal fairness determination. Review data quality, job-related validity, and applicable law with qualified reviewers."}
