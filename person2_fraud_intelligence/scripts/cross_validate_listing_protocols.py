"""Three protocols for the listing classifier, because one of them flatters it.

The committed cross-validation groups by registrable domain. That sounds strict,
but the dataset has one row per domain (1,140 rows, 1,140 domains), so grouping by
domain is the same thing as a random split. This script measures the classifier
under protocols that actually shift the data:

* ``random_folds``      - 5-fold over rows (the published number);
* ``unseen_tld``        - grouped by top-level domain: the model is scored on TLDs it
                          never trained on;
* ``unseen_issuer``     - grouped by SSL certificate issuer: scored on certificate
                          authorities it never trained on;
* ``later_domains``     - trained on domains registered before a cut-off date and
                          scored on later ones, which is what a deployed model does.

    python person2_fraud_intelligence/scripts/cross_validate_listing_protocols.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score
from sklearn.model_selection import GroupKFold, KFold

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from person2_fraud_intelligence.src.data_preprocessing import clean_listings  # noqa: E402
from person2_fraud_intelligence.src.feature_engineering import engineer_features  # noqa: E402
from person2_fraud_intelligence.src.fraud_classifier import _make_pipeline  # noqa: E402
from person2_fraud_intelligence.src.url_classifier import registrable_domain  # noqa: E402

DATASET = Path("datasets/processed/trustlens_online_shops.csv")
RAW = Path("datasets/Fraudulent_online_shops_dataset.csv")
OUTPUT = Path("person2_fraud_intelligence/models/fraud_classifier_v2.joblib.protocols.json")
THRESHOLD = 0.5996
FOLDS = 5
SEED = 42


def scores_for(train_idx, test_idx, features, labels, fold: int) -> dict:
    model = _make_pipeline(
        RandomForestClassifier(
            n_estimators=250, min_samples_leaf=2, class_weight="balanced_subsample",
            random_state=SEED + fold, n_jobs=1,
        )
    )
    model.fit(features.iloc[train_idx], labels[train_idx])
    probability = model.predict_proba(features.iloc[test_idx])[:, 1]
    prediction = (probability >= THRESHOLD).astype(int)
    return {
        "rows_test": int(len(test_idx)),
        "accuracy": round(float(accuracy_score(labels[test_idx], prediction)), 4),
        "precision": round(float(precision_score(labels[test_idx], prediction, zero_division=0)), 4),
        "recall": round(float(recall_score(labels[test_idx], prediction, zero_division=0)), 4),
        "f1": round(float(f1_score(labels[test_idx], prediction, zero_division=0)), 4),
        "roc_auc": round(float(roc_auc_score(labels[test_idx], probability)), 4),
    }


def summarise(folds: list[dict]) -> dict:
    keys = ("accuracy", "precision", "recall", "f1", "roc_auc")
    return {key: round(float(np.mean([fold[key] for fold in folds])), 4) for key in keys}


def main() -> int:
    frame = clean_listings(pd.read_csv(DATASET), require_label=True)
    features = engineer_features(frame)
    labels = frame["label"].to_numpy(dtype=int)
    domains = [registrable_domain(str(url)) for url in frame["url"]]
    tlds = np.asarray([domain.split(".")[-1] for domain in domains])
    issuers = frame["shop_ssl_issuer"].astype(str).to_numpy() if "shop_ssl_issuer" in frame else np.asarray([""] * len(frame))

    report: dict[str, object] = {
        "dataset": "1,140 online shops with hand-assigned labels (579 fraudulent, 561 legitimate)",
        "rows": int(len(frame)),
        "distinct_domains": int(len(set(domains))),
        "note": "one row per domain, so grouping by domain equals a random split",
        "threshold": THRESHOLD,
        "protocols": {},
    }

    random_folds = []
    for fold, (train_idx, test_idx) in enumerate(KFold(n_splits=FOLDS, shuffle=True, random_state=SEED).split(features), start=1):
        random_folds.append(scores_for(train_idx, test_idx, features, labels, fold))
    report["protocols"]["random_folds"] = {"per_fold": random_folds, "mean": summarise(random_folds)}

    for name, groups in (("unseen_tld", tlds), ("unseen_issuer", issuers)):
        folds = []
        for fold, (train_idx, test_idx) in enumerate(GroupKFold(n_splits=FOLDS).split(features, labels, groups), start=1):
            folds.append(scores_for(train_idx, test_idx, features, labels, fold))
        report["protocols"][name] = {"per_fold": folds, "mean": summarise(folds)}

    # The temporal split is reported only if it is a fair test: in this dataset the
    # later domains are almost all fraudulent, so the split would score the model on
    # a class prior, not on generalisation.
    raw = pd.read_csv(RAW)
    dates = pd.to_datetime(raw["Domain registration date"], errors="coerce")
    if dates.notna().sum() > 500:
        cut = dates.quantile(0.7)
        earlier = np.flatnonzero((dates <= cut).to_numpy())
        later = np.flatnonzero((dates > cut).to_numpy())
        later = later[dates.iloc[later].notna().to_numpy()]
        if len(later) > 50 and len(earlier) > 50:
            result = scores_for(earlier, later, features, labels, fold=0)
            later_fraud_rate = float(labels[later].mean())
            earlier_fraud_rate = float(labels[earlier].mean())
            report["protocols"]["later_domains"] = {
                "cut_off": str(cut.date()),
                "rows_train": int(len(earlier)),
                "rows_test": int(len(later)),
                "fraud_rate_train": round(earlier_fraud_rate, 3),
                "fraud_rate_test": round(later_fraud_rate, 3),
                "per_fold": [result],
                "mean": {key: result[key] for key in ("accuracy", "precision", "recall", "f1", "roc_auc")},
                "valid": abs(later_fraud_rate - earlier_fraud_rate) < 0.15,
                "note": "reported for completeness; when the two sides differ this much in class balance the score measures the prior, not generalisation",
            }

    # What the TLD grouping really tests: in this dataset several TLDs are almost
    # single-class, so an unseen-TLD fold asks the model to call a whole population.
    composition = pd.crosstab(tlds, labels)
    composition.columns = ["legitimate", "fraudulent"]
    composition["rows"] = composition.sum(axis=1)
    composition["fraud_rate"] = (composition["fraudulent"] / composition["rows"]).round(3)
    report["tld_composition"] = composition.sort_values("rows", ascending=False).head(12).reset_index().rename(
        columns={"index": "tld", "row_0": "tld"}).to_dict(orient="records")

    # Ablation: the certificate issuer is an identity feature that cannot transfer to
    # an issuer the model has never seen. Neutralising it is measured under both
    # protocols rather than assumed to help.
    neutral = features.copy()
    for column in ("shop_ssl_issuer", "shop_ssl_organization", "shop_ssl_org_id"):
        if column in neutral:
            neutral[column] = "unknown"
    ablation = {"random_folds": summarise([
        scores_for(train_idx, test_idx, neutral, labels, fold)
        for fold, (train_idx, test_idx) in enumerate(
            KFold(n_splits=FOLDS, shuffle=True, random_state=SEED).split(neutral), start=1)]),
        "unseen_tld": summarise([
        scores_for(train_idx, test_idx, neutral, labels, fold)
        for fold, (train_idx, test_idx) in enumerate(
            GroupKFold(n_splits=FOLDS).split(neutral, labels, tlds), start=1)])}
    report["ablation_without_ssl_identity"] = ablation

    OUTPUT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for name, block in report["protocols"].items():
        print(name, block["mean"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
