"""PR-AUC-first fraud metrics and validation-only threshold helpers."""

from __future__ import annotations

import numpy as np
from sklearn.metrics import (
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_recall_curve,
    roc_auc_score,
)


def classification_metrics(
    labels: np.ndarray,
    probabilities: np.ndarray,
    threshold: float = 0.5,
) -> dict[str, float]:
    """Compute bounded binary-fraud metrics without assuming a minimum target."""
    y_true = np.asarray(labels, dtype=np.int64).reshape(-1)
    y_score = np.asarray(probabilities, dtype=np.float64).reshape(-1)
    if y_true.shape != y_score.shape:
        raise ValueError("labels and probabilities must have identical shapes")
    if not np.all(np.isfinite(y_score)):
        raise ValueError("probabilities must be finite")
    y_pred = (y_score >= threshold).astype(np.int64)

    pr_auc = float(average_precision_score(y_true, y_score))
    try:
        roc_auc = float(roc_auc_score(y_true, y_score))
    except ValueError:
        roc_auc = 0.0
    tn, fp, fn, tp = confusion_matrix(y_true, y_pred, labels=[0, 1]).ravel()
    specificity = tn / (tn + fp) if (tn + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    return {
        "pr_auc": pr_auc,
        "roc_auc": roc_auc,
        "precision": float(precision),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
        "false_positive_rate": float(fp / (fp + tn)) if (fp + tn) else 0.0,
        "specificity": float(specificity),
        "recall": float(recall),
    }


def select_threshold(
    labels: np.ndarray,
    probabilities: np.ndarray,
    *,
    target_recall: float = 0.80,
) -> float:
    """Choose the lowest threshold meeting target recall on validation data."""
    y_true = np.asarray(labels, dtype=np.int64)
    y_score = np.asarray(probabilities, dtype=np.float64)
    if not 0.0 < target_recall <= 1.0:
        raise ValueError("target_recall must be in (0, 1]")
    precision, recall, thresholds = precision_recall_curve(y_true, y_score)
    for threshold, recall_value in zip(thresholds, recall[:-1], strict=True):
        if recall_value >= target_recall:
            return float(threshold)
    return 1.0
