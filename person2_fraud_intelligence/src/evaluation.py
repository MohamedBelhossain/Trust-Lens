"""Evaluation metrics for held-out listing classification."""

from __future__ import annotations

from typing import Any

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    average_precision_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)


def classification_metrics(y_true: Any, scores: Any, *, threshold: float = 0.5) -> dict[str, Any]:
    """Compute metrics using Suspicious as the positive class."""
    truth = np.asarray(y_true, dtype=int)
    probability = np.asarray(scores, dtype=float)
    predicted = (probability >= threshold).astype(int)
    result: dict[str, Any] = {
        "threshold": float(threshold),
        "accuracy": float(accuracy_score(truth, predicted)),
        "precision": float(precision_score(truth, predicted, zero_division=0)),
        "recall": float(recall_score(truth, predicted, zero_division=0)),
        "f1": float(f1_score(truth, predicted, zero_division=0)),
        "confusion_matrix_labels": ["Legitimate", "Suspicious"],
        "confusion_matrix": confusion_matrix(truth, predicted, labels=[0, 1]).tolist(),
    }
    if len(np.unique(truth)) == 2:
        result["roc_auc"] = float(roc_auc_score(truth, probability))
        result["pr_auc"] = float(average_precision_score(truth, probability))
    else:
        result["roc_auc"] = None
        result["pr_auc"] = None
    return result
