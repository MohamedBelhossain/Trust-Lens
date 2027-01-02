"""Grouped cross-validation for the committed listing classifier.

The shipped metrics come from one stratified split. A single split says nothing
about how much the score would move on a different one, and a row-level split
can put the same shop on both sides. This script re-evaluates the same pipeline
with GroupKFold, grouping by registrable domain, and writes the distribution.

Usage: python -m person2_fraud_intelligence.scripts.cross_validate_listing_model
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import GroupKFold

from person2_fraud_intelligence.src.data_preprocessing import clean_listings
from person2_fraud_intelligence.src.feature_engineering import engineer_features
from person2_fraud_intelligence.src.fraud_classifier import _make_pipeline
from person2_fraud_intelligence.src.url_classifier import registrable_domain

DATASET = Path("datasets/processed/trustlens_online_shops.csv")
OUTPUT = Path("person2_fraud_intelligence/models/fraud_classifier_v2.joblib.cv.json")
THRESHOLD = 0.5996
FOLDS = 5
SEED = 42


def main() -> int:
    frame = clean_listings(pd.read_csv(DATASET), require_label=True)
    features = engineer_features(frame)
    labels = frame["label"].to_numpy(dtype=int)
    urls = frame["url"] if "url" in frame else pd.Series([""] * len(frame))
    groups = np.asarray([registrable_domain(str(url)) for url in urls])
    print(f"rows={len(frame)} distinct_domains={len(set(groups))}")

    per_fold = []
    for fold, (train_idx, test_idx) in enumerate(GroupKFold(n_splits=FOLDS).split(features, labels, groups), start=1):
        model = _make_pipeline(
            RandomForestClassifier(
                n_estimators=250, min_samples_leaf=2, class_weight="balanced_subsample",
                random_state=SEED + fold, n_jobs=1,
            )
        )
        model.fit(features.iloc[train_idx], labels[train_idx])
        scores = model.predict_proba(features.iloc[test_idx])[:, 1]
        predictions = (scores >= THRESHOLD).astype(int)
        per_fold.append({
            "fold": fold,
            "rows_train": int(len(train_idx)),
            "rows_test": int(len(test_idx)),
            "accuracy": accuracy_score(labels[test_idx], predictions),
            "precision": precision_score(labels[test_idx], predictions, zero_division=0),
            "recall": recall_score(labels[test_idx], predictions, zero_division=0),
            "f1": f1_score(labels[test_idx], predictions, zero_division=0),
            "roc_auc": roc_auc_score(labels[test_idx], scores),
        })
        print(f"fold {fold}: accuracy {per_fold[-1]['accuracy']:.4f} f1 {per_fold[-1]['f1']:.4f} auc {per_fold[-1]['roc_auc']:.4f}")

    summary = {"folds": per_fold, "protocol": f"GroupKFold({FOLDS}) grouped by registrable domain, threshold {THRESHOLD}"}
    for metric in ("accuracy", "precision", "recall", "f1", "roc_auc"):
        values = np.asarray([row[metric] for row in per_fold], dtype=float)
        mean, std = float(values.mean()), float(values.std(ddof=1))
        half = 1.96 * std / math.sqrt(len(values))
        summary[metric] = {"mean": round(mean, 4), "std": round(std, 4), "ci95": [round(max(0.0, mean - half), 4), round(min(1.0, mean + half), 4)]}
        print(f"{metric}: {mean:.4f} ± {std:.4f} CI95 {summary[metric]['ci95']}")

    OUTPUT.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print("written", OUTPUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
