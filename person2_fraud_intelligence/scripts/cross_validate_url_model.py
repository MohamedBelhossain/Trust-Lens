"""Grouped cross-validation and threshold sweep for the shipped URL classifier.

Usage: python -m person2_fraud_intelligence.scripts.cross_validate_url_model
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import f1_score, precision_score, recall_score
from sklearn.model_selection import GroupKFold

from person2_fraud_intelligence.src.url_classifier import FEATURE_KEYS, UrlRiskClassifier

DATASET = Path("datasets/processed/trustlens_url_dataset.csv")
METRICS = Path("person2_fraud_intelligence/models/url_risk_classifier_v1.metrics.json")


def main() -> int:
    frame = pd.read_csv(DATASET)
    model = UrlRiskClassifier().fit(frame, seed=42)
    print(f"rows={len(frame)} domains={frame['domain'].nunique()}")
    for metric in ("accuracy", "precision", "recall", "f1", "roc_auc"):
        value = model.metrics[metric]
        print(f"{metric}: {value['mean']:.4f} ± {value['std']:.4f} CI95 {value['ci95']}")

    X = frame[FEATURE_KEYS].to_numpy(float)
    y = frame["label"].to_numpy()
    groups = frame["domain"].to_numpy()
    scores = np.zeros(len(frame))
    for fold, (train_idx, test_idx) in enumerate(GroupKFold(n_splits=5).split(X, y, groups), start=1):
        estimator = GradientBoostingClassifier(random_state=42 + fold, n_estimators=150, max_depth=3, learning_rate=0.1)
        estimator.fit(X[train_idx], y[train_idx])
        scores[test_idx] = estimator.predict_proba(X[test_idx])[:, 1]

    sweep = []
    for threshold in (0.30, 0.35, 0.40, 0.45, 0.50, 0.60, 0.70):
        predictions = (scores >= threshold).astype(int)
        sweep.append({
            "threshold": threshold,
            "precision": round(precision_score(y, predictions, zero_division=0), 3),
            "recall": round(recall_score(y, predictions, zero_division=0), 3),
            "f1": round(f1_score(y, predictions, zero_division=0), 3),
        })
        print(sweep[-1])

    if METRICS.is_file():
        metrics = json.loads(METRICS.read_text())
        metrics["all_rows"] = {key: value for key, value in model.metrics.items() if key != "composition"}
        metrics["threshold_selection"]["table"] = sweep
        METRICS.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
        print("metrics file refreshed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
