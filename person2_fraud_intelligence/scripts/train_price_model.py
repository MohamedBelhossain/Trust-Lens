"""Fit and evaluate the expected-price model, including what it does off its patch.

The model is trained on the UCI "Online Retail" table (CC BY 4.0): real sale lines
from a UK online gift retailer in 2011, with a product description and a unit price.

Three protocols are reported, because they answer three different questions:

* ``random_row_split`` - the shipped protocol: does it fit prices it has seen
  descriptions of before? This number is flattering, because the same description
  appears in train and test.
* ``unseen_products`` - products the model never saw, inside categories it has seen.
* ``unseen_categories`` - grouped 5-fold by product category: the model is asked
  about a category of goods it was never trained on. This is the honest number for a
  scam-detection tool, which meets new product families every day.

    python person2_fraud_intelligence/scripts/train_price_model.py \
        --xlsx "/tmp/retail/Online Retail.xlsx" \
        --out person2_fraud_intelligence/models/price_estimator_v1.joblib
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from person2_fraud_intelligence.src.price_model import PriceEstimator, _prepare  # noqa: E402

CATEGORIES = [
    ("christmas", r"christmas|xmas|advent|santa|reindeer|snowman"),
    ("bags", r"\bbag\b|handbag|purse|tote|backpack|pouch|wallet"),
    ("candles", r"candle|tealight|t.?light|votive"),
    ("mugs_and_cups", r"\bmug\b|\bcup\b|teacup|beaker|tumbler|egg cup"),
    ("tableware", r"plate|bowl|dish|jug|jar|bottle|glass|cutlery|spoon|fork|knife|teapot|cakestand|cake stand|tray"),
    ("textiles", r"cushion|pillow|blanket|throw|towel|apron|tablecloth|runner|fabric|bunting|quilt|duvet|curtain"),
    ("stationery", r"card|notebook|journal|pencil|pen\b|sticker|paper|envelope|diary|postcard|wrap|ribbon"),
    ("lighting", r"light|lamp|lantern|candle ?holder|tealight holder|night ?light|torch"),
    ("decorations", r"ornament|decoration|garland|wreath|frame|mirror|sign|plaque|clock|vase|figurine|heart"),
    ("kitchen", r"kitchen|utensil|tin|storage|container|box|basket|hook|rack|sieve|whisk|grater|pan\b|pot\b|tin ?opener|bottle opener|corkscrew"),
    ("garden", r"garden|plant|flower|seed|water(ing)? can|bird|outdoor|grow"),
    ("toys", r"toy|game|puzzle|doll|teddy|playhouse|skipping|ball\b|kite"),
    ("jewellery", r"necklace|bracelet|earring|ring\b|brooch|bead|pendant|jewellery|jewelry"),
    ("clothing", r"shirt|dress|scarf|glove|hat\b|sock|slipper|shoe|umbrella"),
    ("health_beauty", r"cream|soap|bath|salts|perfume|make ?up|nail|brush|comb|shampoo"),
]


def category_of(description: str) -> str:
    """A coarse product family from the description. First match wins; else 'other'."""
    for name, pattern in CATEGORIES:
        if re.search(pattern, description):
            return name
    return "other"


def r2(y_true: np.ndarray, y_pred: np.ndarray) -> float:
    return float(1 - np.sum((y_true - y_pred) ** 2) / np.sum((y_true - y_true.mean()) ** 2))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--xlsx", required=True, help="Path to the UCI Online Retail workbook.")
    parser.add_argument("--out", default="person2_fraud_intelligence/models/price_estimator_v1.joblib")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    from sklearn.model_selection import GroupKFold, GroupShuffleSplit, train_test_split

    frame = pd.read_excel(args.xlsx)
    data = _prepare(frame)
    data["category"] = data["description"].map(category_of)

    estimator = PriceEstimator().fit(frame, seed=args.seed)
    metrics = dict(estimator.metrics)

    train, test = train_test_split(data, test_size=0.2, random_state=args.seed)
    metrics["random_row_split"] = {
        "rows_train": int(len(train)), "rows_test": int(len(test)),
        "r2": round(r2(test["log_price"].to_numpy(), estimator.pipeline.predict(test["description"])), 4),
    }

    splitter = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=args.seed)
    train_index, test_index = next(splitter.split(data, groups=data["description"]))
    # Built from the prepared table: the raw workbook's index does not line up with it.
    train_frame = pd.DataFrame({
        "Description": data["description"].iloc[train_index],
        "UnitPrice": np.expm1(data["log_price"].iloc[train_index]),
    })
    unseen = PriceEstimator().fit(train_frame, seed=args.seed)
    metrics["unseen_products"] = {
        "rows_train": int(len(train_index)), "rows_test": int(len(test_index)),
        "r2": round(r2(data["log_price"].iloc[test_index].to_numpy(),
                       unseen.pipeline.predict(data["description"].iloc[test_index])), 4),
    }

    unique = data.groupby("description", as_index=False).agg(
        log_price=("log_price", "median"), category=("category", "first"))
    grouped_predictions = np.zeros(len(unique))
    raw_predictions = np.zeros(len(unique))
    for fold_train, fold_test in GroupKFold(n_splits=5).split(unique["description"], unique["log_price"], unique["category"]):
        # One row per distinct description, so a fold fits in a second and the fold
        # boundary is the category, not a row index.
        fold_frame = pd.DataFrame({
            "Description": unique["description"].iloc[fold_train],
            "UnitPrice": np.expm1(unique["log_price"].iloc[fold_train]),
        })
        fold_model = PriceEstimator().fit(fold_frame, seed=args.seed)
        grouped_predictions[fold_test] = [
            float(np.log1p(fold_model.estimate(text)["expected_price"]))
            for text in unique["description"].iloc[fold_test]
        ]
        raw_predictions[fold_test] = fold_model.pipeline.predict(unique["description"].iloc[fold_test])
    metrics["unseen_categories"] = {
        "rows": int(len(unique)), "folds": 5,
        "r2": round(r2(unique["log_price"].to_numpy(), grouped_predictions), 4),
        "r2_without_novelty_handling": round(r2(unique["log_price"].to_numpy(), raw_predictions), 4),
        "note": "grouped by product category; the model never sees the category it is scored on",
    }

    metrics["dataset"] = "UCI Online Retail (Online Retail.xlsx), real sales of a UK online gift retailer"
    metrics["licence"] = "CC BY 4.0"
    metrics["rows_prepared"] = int(len(data))
    metrics["distinct_descriptions"] = int(data["description"].nunique())
    metrics["novelty"] = {"shrinkage": 0.5, "band_widening": 2.0,
                          "note": "unfamiliar descriptions are pulled toward the average price and get a wider band"}

    estimator.save(args.out)
    Path(args.out + ".metrics.json").write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({key: value for key, value in metrics.items()
                      if key in ("random_row_split", "unseen_products", "unseen_categories")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
