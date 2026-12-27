"""Command line entry point for Person 2 training and inference workflows."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import pandas as pd

from .config import DEFAULT_MODEL_PATH, DEFAULT_PRICE_MODEL_PATH, RANDOM_STATE
from .src.data_preprocessing import clean_listings, load_listings, save_splits, split_dataset
from .src.fraud_classifier import FraudClassifier
from .src.price_anomaly import PriceAnomalyDetector
from .src.risk_engine import RiskEngine
from .src.synthetic_data import generate_synthetic_listings


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="TRUSTLENS Person 2 listing intelligence")
    commands = parser.add_subparsers(dest="command", required=True)

    synthetic = commands.add_parser("generate-synthetic", help="create explicitly synthetic demo rows")
    synthetic.add_argument("--output", type=Path, default=Path("person2_fraud_intelligence/data/synthetic_listings.csv"))
    synthetic.add_argument("--rows", type=int, default=800)
    synthetic.add_argument("--seed", type=int, default=RANDOM_STATE)

    shop_data = commands.add_parser("prepare-online-shops", help="normalize the Mendeley online-shops CSV")
    shop_data.add_argument("--input", type=Path, required=True)
    shop_data.add_argument("--output", type=Path, default=Path("/tmp/trustlens-online-shops.csv"))

    prepare = commands.add_parser("prepare", help="validate and write leakage-safe dataset splits")
    prepare.add_argument("--input", required=True, type=Path)
    prepare.add_argument("--output-dir", required=True, type=Path)
    prepare.add_argument("--seed", type=int, default=RANDOM_STATE)

    train = commands.add_parser("train", help="compare, calibrate, evaluate, and persist models")
    train.add_argument("--input", required=True, type=Path)
    train.add_argument("--model-output", type=Path, default=DEFAULT_MODEL_PATH)
    train.add_argument("--price-model-output", type=Path, default=DEFAULT_PRICE_MODEL_PATH)
    train.add_argument("--classifier-only", action="store_true", help="train the fraud classifier without a price model")
    train.add_argument("--seed", type=int, default=RANDOM_STATE)
    train.add_argument("--trees", type=int, default=250)

    evaluate = commands.add_parser("evaluate", help="evaluate a saved classifier on labeled holdout CSV")
    evaluate.add_argument("--model", type=Path, default=DEFAULT_MODEL_PATH)
    evaluate.add_argument("--input", required=True, type=Path)

    predict = commands.add_parser("predict", help="score one listing JSON or a CSV")
    predict.add_argument("--model", type=Path, default=DEFAULT_MODEL_PATH)
    group = predict.add_mutually_exclusive_group(required=True)
    group.add_argument("--listing", type=Path, help="JSON file containing one listing object")
    group.add_argument("--input", type=Path, help="CSV file containing listing rows")
    predict.add_argument("--output", type=Path)

    analyze = commands.add_parser("analyze", help="produce a unified risk report for one JSON listing")
    analyze.add_argument("--model", type=Path, default=DEFAULT_MODEL_PATH)
    analyze.add_argument("--price-model", type=Path, default=DEFAULT_PRICE_MODEL_PATH)
    analyze.add_argument("--listing", required=True, type=Path)
    analyze.add_argument("--image-analysis", type=Path, help="optional JSON from Person 1")
    analyze.add_argument("--output", type=Path)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)
    if args.command == "generate-synthetic":
        args.output.parent.mkdir(parents=True, exist_ok=True)
        generate_synthetic_listings(args.rows, random_state=args.seed).to_csv(args.output, index=False)
        metadata = {
            "synthetic": True,
            "description": "Scenario-based generated data for software development only; not real fraud data.",
            "rows": args.rows,
            "random_state": args.seed,
        }
        args.output.with_suffix(args.output.suffix + ".metadata.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        _emit({"output": str(args.output), **metadata})
        return 0

    if args.command == "prepare-online-shops":
        source = pd.read_csv(args.input)
        columns = {
            "Online shop URL": "url",
            "Label": "label",
            "Domain length": "shop_domain_length",
            "Top domain length": "shop_tld_length",
            "Presence of prefix 'www' ": "shop_www_present",
            "Number  of digits": "shop_url_digit_count",
            "Number  of letters": "shop_url_letter_count",
            "Number  of dots (.)": "shop_url_dot_count",
            "Number  of hyphens (-)": "shop_url_hyphen_count",
            "Presence of credit card payment": "shop_card_payment",
            "Presence of money back payment": "shop_refund_payment",
            "Presence of cash on delivery payment": "shop_cash_on_delivery",
            "Presence of crypto currency": "shop_crypto_payment",
            "Presence of free contact emails": "shop_contact_email_type",
            "Presence of logo URL": "shop_has_logo",
            "SSL certificate issuer": "shop_ssl_issuer",
            "Issuer organization": "shop_ssl_organization",
            "SSL certificate issuer organization list item": "shop_ssl_org_id",
            "Indication of young domain ": "shop_domain_age_signal",
            "Presence of TrustPilot reviews": "shop_has_trustpilot",
            "TrustPilot score": "shop_trustpilot_score",
            "Presence of SiteJabber reviews": "shop_has_sitejabber",
            "Presence in the standard Tranco list": "shop_in_tranco",
            "Tranco List rank": "shop_tranco_rank",
        }
        missing = {"Online shop URL", "Label"}.difference(source.columns)
        if missing:
            raise ValueError(f"Online-shops CSV is missing required columns: {sorted(missing)}")
        normalized = source[[column for column in columns if column in source]].rename(columns=columns)
        normalized["url"] = normalized["url"].astype("string").str.strip()
        normalized["label"] = normalized["label"].astype("string").str.strip().str.lower()
        for column in normalized.columns.difference(["url", "label", "shop_ssl_issuer", "shop_ssl_organization"]):
            normalized[column] = pd.to_numeric(normalized[column], errors="coerce")
        for column in ("shop_trustpilot_score", "shop_tranco_rank"):
            if column in normalized:
                normalized.loc[normalized[column] < 0, column] = pd.NA
        clean_listings(normalized, require_label=True)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        normalized.to_csv(args.output, index=False)
        metadata = {
            "synthetic": False,
            "source": "Fraudulent and Legitimate Online Shops Dataset, Mendeley Data v1",
            "doi": "10.17632/m7xtkx7g5m.1",
            "license": "CC BY 4.0",
            "source_note": "Collected June-July 2023; labels refer to fraudulent or legitimate e-shops.",
            "rows": len(normalized),
            "label_counts": {str(key): int(value) for key, value in normalized["label"].value_counts().items()},
            "used_columns": list(normalized.columns),
            "excluded_historical_dates": ["SSL certificate expire date", "Domain registration date"],
        }
        args.output.with_suffix(args.output.suffix + ".metadata.json").write_text(
            json.dumps(metadata, indent=2), encoding="utf-8"
        )
        _emit({"output": str(args.output), "rows": len(normalized), "label_counts": metadata["label_counts"]})
        return 0

    if args.command == "prepare":
        frame = load_listings(args.input)
        splits = split_dataset(frame, random_state=args.seed)
        save_splits(splits, args.output_dir, random_state=args.seed)
        (args.output_dir / "manifest.json").write_text(
            json.dumps({
                "split_rows": {"train": len(splits.train), "validation": len(splits.validation), "test": len(splits.test)},
                "random_state": args.seed,
                "label_mapping": {"Legitimate": 0, "Suspicious": 1},
                "preprocessing_note": "Transformers are fitted on training data only during model training.",
                "data_origin": _dataset_origin(args.input),
            }, indent=2), encoding="utf-8"
        )
        _emit({"output_dir": str(args.output_dir), "rows": {"train": len(splits.train), "validation": len(splits.validation), "test": len(splits.test)}})
        return 0

    if args.command == "train":
        frame = load_listings(args.input)
        classifier = FraudClassifier(random_state=args.seed, n_estimators=args.trees).fit(frame)
        classifier.save(args.model_output)
        price_detector = None
        if not args.classifier_only:
            splits = split_dataset(frame, random_state=args.seed)
            price_detector = PriceAnomalyDetector(random_state=args.seed).fit(splits.train)
            price_detector.save(args.price_model_output)
        origin = _dataset_origin(args.input)
        report = {
            "dataset": str(args.input),
            "data_origin": origin,
            "best_model": classifier.best_model_name,
            "probability_calibrated": classifier.is_calibrated,
            "classification_threshold": classifier.threshold,
            "validation_metrics": classifier.validation_metrics,
            "test_metrics": classifier.test_metrics,
            "model_comparison_on_validation": classifier.model_comparison,
            "training_rows": classifier.training_rows,
            "test_interpretation": "Pipeline demonstration only" if origin.get("synthetic") else "Metrics are specific to this dataset and split; validate before operational use",
            "artifacts": {
                "classifier": str(args.model_output),
                "price_anomaly": str(args.price_model_output) if price_detector else None,
            },
        }
        report_path = args.model_output.with_suffix(args.model_output.suffix + ".metrics.json")
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
        _emit(report)
        return 0

    if args.command == "evaluate":
        classifier = FraudClassifier.load(args.model)
        metrics = classifier.evaluate(load_listings(args.input))
        _emit({"metrics": metrics, "model": str(args.model), "data_origin": _dataset_origin(args.input)})
        return 0

    if args.command == "predict":
        classifier = FraudClassifier.load(args.model)
        if args.listing:
            prediction: Any = classifier.predict(_read_json(args.listing))
        else:
            prediction = classifier.predict(pd.read_csv(args.input))
        _write_or_emit(prediction, args.output)
        return 0

    if args.command == "analyze":
        classifier = FraudClassifier.load(args.model)
        price_detector = PriceAnomalyDetector.load(args.price_model) if args.price_model.is_file() else None
        image = _read_json(args.image_analysis) if args.image_analysis else None
        report = RiskEngine().analyze_listing(
            _read_json(args.listing), image, fraud_classifier=classifier, price_detector=price_detector
        )
        _write_or_emit(report, args.output)
        return 0
    return 2


def _dataset_origin(path: Path) -> dict[str, Any]:
    metadata_path = path.with_suffix(path.suffix + ".metadata.json")
    if metadata_path.is_file():
        try:
            return json.loads(metadata_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    manifest_path = path.parent / "manifest.json"
    if manifest_path.is_file():
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if isinstance(manifest.get("data_origin"), dict):
                return manifest["data_origin"]
        except json.JSONDecodeError:
            pass
    return {"synthetic": False, "description": "No synthetic data provenance marker was found."}


def _read_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"Expected a JSON object in {path}")
    return value


def _emit(value: Any) -> None:
    print(json.dumps(value, indent=2, default=str))


def _write_or_emit(value: Any, path: Path | None) -> None:
    if path is None:
        _emit(value)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, default=str), encoding="utf-8")
    print(f"Wrote {path}")


if __name__ == "__main__":
    raise SystemExit(main())
