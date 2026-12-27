"""Evaluation helpers for labeled image-pair similarity results."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any


def evaluate_matches(rows: Iterable[Mapping[str, Any]], *, threshold: float = 0.90) -> dict[str, float | int]:
    """Summarize thresholded pair predictions using explicit boolean labels.

    Each row must contain a numeric ``similarity_score`` and boolean ``is_reuse``.
    """
    values = list(rows)
    if not values:
        raise ValueError("At least one labeled pair is required")
    tp = fp = tn = fn = 0
    for row in values:
        label = row.get("is_reuse")
        score = row.get("similarity_score")
        if not isinstance(label, bool) or not isinstance(score, (int, float)):
            raise ValueError("Each row needs a numeric similarity_score and boolean is_reuse")
        prediction = float(score) >= threshold
        tp += int(prediction and label)
        fp += int(prediction and not label)
        tn += int(not prediction and not label)
        fn += int(not prediction and label)
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    return {"pairs": len(values), "threshold": threshold, "true_positive": tp, "false_positive": fp, "true_negative": tn, "false_negative": fn, "precision": precision, "recall": recall, "accuracy": (tp + tn) / len(values)}
