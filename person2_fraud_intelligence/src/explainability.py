"""Model feature importance and local score-ablation explanations."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import numpy as np
import pandas as pd

from .feature_engineering import FEATURE_COLUMNS, engineer_features


def feature_importance(classifier: Any, *, limit: int = 20) -> list[dict[str, Any]]:
    """Return global RF importance or absolute logistic coefficient importance."""
    _require_trained(classifier)
    names = _transformed_feature_names(classifier)
    estimators = _fitted_estimators(classifier.pipeline)
    importance_vectors = []
    for estimator in estimators:
        final = _final_estimator(estimator)
        if hasattr(final, "feature_importances_"):
            importance_vectors.append(np.asarray(final.feature_importances_, dtype=float))
        elif hasattr(final, "coef_"):
            importance_vectors.append(np.mean(np.abs(np.asarray(final.coef_, dtype=float)), axis=0))
    if not importance_vectors:
        return []
    values = np.mean(np.vstack(importance_vectors), axis=0)
    rows = [
        {"feature": _base_feature(name), "transformed_feature": name, "importance": float(value)}
        for name, value in zip(names, values, strict=False)
    ]
    rows.sort(key=lambda item: item["importance"], reverse=True)
    return rows[:limit]


def explain_listing(
    classifier: Any,
    listing: Mapping[str, Any],
    *,
    limit: int = 5,
) -> list[dict[str, Any]]:
    """Explain how replacing each input with its training baseline changes model score.

    This is a model-consistent one-feature ablation, not an additive SHAP value.
    Effects can interact and descriptions deliberately avoid causal claims.
    """
    _require_trained(classifier)
    original_features = engineer_features(dict(listing))
    observed_score = float(classifier.pipeline.predict_proba(original_features)[:, 1][0])
    effects: list[dict[str, Any]] = []
    for feature in FEATURE_COLUMNS:
        if feature not in classifier.feature_baseline:
            continue
        modified = original_features.astype(object).copy()
        modified[feature] = [classifier.feature_baseline[feature]]
        baseline_score = float(classifier.pipeline.predict_proba(modified)[:, 1][0])
        delta = observed_score - baseline_score
        if abs(delta) < 0.005:
            continue
        direction = "raises" if delta > 0 else "lowers"
        effects.append({
            "feature": feature,
            "impact": abs(delta),
            "direction": direction,
            "description": (
                f"The observed {feature.replace('_', ' ')} {direction} the Suspicious model score "
                f"by about {abs(delta) * 100:.1f} percentage points versus its typical training value."
            ),
        })
    effects.sort(key=lambda item: item["impact"], reverse=True)
    for effect in effects[:limit]:
        effect["impact_level"] = "high" if effect["impact"] >= 0.15 else "medium" if effect["impact"] >= 0.05 else "low"
        effect["impact"] = round(effect["impact"], 4)
    return effects[:limit]


def _require_trained(classifier: Any) -> None:
    if not getattr(classifier, "is_trained", False):
        raise RuntimeError("A trained FraudClassifier is required for explainability")


def _fitted_estimators(model: Any) -> list[Any]:
    calibrated = getattr(model, "calibrated_classifiers_", None)
    if calibrated:
        estimators = [
            getattr(item, "estimator", getattr(item, "base_estimator", None))
            for item in calibrated
        ]
        return [estimator for estimator in estimators if estimator is not None]
    return [model]


def _final_estimator(model: Any) -> Any:
    if hasattr(model, "named_steps"):
        return model.named_steps.get("classifier", model)
    return model


def _transformed_feature_names(classifier: Any) -> list[str]:
    estimators = _fitted_estimators(classifier.pipeline)
    if not estimators:
        return []
    pipeline = estimators[0]
    try:
        return list(pipeline.named_steps["preprocessing"].get_feature_names_out())
    except (AttributeError, ValueError):
        return []


def _base_feature(name: str) -> str:
    if name.startswith("numeric__"):
        return name.removeprefix("numeric__").split("_", 1)[0] if name.endswith("_missing") else name.removeprefix("numeric__")
    if name.startswith("categorical__"):
        return name.removeprefix("categorical__").split("_", 1)[0]
    return name
