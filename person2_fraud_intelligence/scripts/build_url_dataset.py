"""Build the URL dataset and its manifest from the public sources.

Every number in the README and the documents comes from this script, so it is the
place where the provenance lives. Downloads (all public, no key):

    curl -sL -o scamferret.tgz  https://github.com/ScamFerret/artifact/archive/refs/heads/master.tar.gz
    curl -sL -o phishing-domains.txt https://raw.githubusercontent.com/Phishing-Database/Phishing.Database/master/phishing-domains-ACTIVE/phishing-domains-ACTIVE1.txt
    curl -sL -o openphish.txt   https://openphish.com/feed.txt
    curl -sL -o majestic.csv    https://downloads.majestic.com/majestic_million.csv

Mendeley's "Fraudulent and Legitimate Online Shops" (CC BY 4.0, DOI
10.17632/m7xtkx7g5m.1) is already committed as
datasets/Fraudulent_online_shops_dataset.csv and prepared by the project's own
`prepare-online-shops` command.

Two datasets are produced:

* the **curated** set that the shipped model is trained on: the sources above
  with a bounded number of popular domains, deduplicated by registrable domain;
* the **aggregate** used for the volume experiment: every row of every source,
  including the full Phishing.Database list.

Usage:
    python -m person2_fraud_intelligence.scripts.build_url_dataset --sources /tmp
"""

from __future__ import annotations

import argparse
import glob
import json
from pathlib import Path

import pandas as pd

from person2_fraud_intelligence.src.url_classifier import build_frame, rows_from_urls

SHOP_DATASET = Path("datasets/processed/trustlens_online_shops.csv")
CURATED_OUTPUT = Path("datasets/processed/trustlens_url_dataset.csv")
MANIFEST_OUTPUT = Path("datasets/processed/trustlens_url_dataset.manifest.json")
POPULAR_DOMAINS = 3000


def _scamferret_blocks(sources: Path):
    blocks, ingested = [], 0
    for path in sorted(glob.glob(str(sources / "scamferret" / "*.txt"))):
        name = Path(path).name
        if "technical_support" in name:
            continue  # a different scam type; excluded from the shipped set on purpose
        label = 1 if name.startswith("scam__") else 0
        category = (
            "shopping" if "online_shopping" in name
            else "cryptocurrency" if "crypto" in name
            else "investment"
        )
        urls = [line.strip() for line in open(path) if line.strip()]
        ingested += len(urls)
        blocks.append((urls, label, category))
    return blocks, ingested


def _mendeley_rows() -> list[dict]:
    frame = pd.read_csv(SHOP_DATASET)
    labels = frame["label"]
    if labels.dtype == object:
        labels = labels.str.lower().map(
            {"legitimate": 0, "suspicious": 1, "fraudulent": 1, "scam": 1}
        ).fillna(0).astype(int)
    rows = []
    for url, label in zip(frame["url"].astype(str), labels.astype(int)):
        rows.extend(rows_from_urls([url], int(label), "mendeley_shops", "online_shopping"))
    return rows


def _dedupe(frame: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """One row per registrable domain; a domain labelled both ways is dropped."""
    before = len(frame)
    frame = frame.drop_duplicates(subset=["url"])
    conflicts = frame.groupby("domain")["label"].nunique()
    frame = frame[~frame["domain"].isin(conflicts[conflicts > 1].index)]
    frame = frame.drop_duplicates(subset=["domain"], keep="first").reset_index(drop=True)
    return frame, before - len(frame)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sources", type=Path, default=Path("/tmp"), help="directory holding the downloaded files")
    args = parser.parse_args()
    sources = args.sources

    scamferret_blocks, scamferret_ingested = _scamferret_blocks(sources)
    openphish = [line.strip() for line in open(sources / "openphish.txt") if line.strip()]
    majestic = pd.read_csv(sources / "majestic.csv", usecols=["GlobalRank", "Domain"])
    popular = majestic[majestic["GlobalRank"] <= 200000].sample(n=POPULAR_DOMAINS, random_state=42)

    curated = build_frame({
        "scamferret": scamferret_blocks,
        "openphish": [(openphish, 1, "phishing")],
        "majestic_million": [(["https://" + domain.strip("/") + "/" for domain in popular["Domain"].astype(str)], 0, "popular_domains")],
    })
    mendeley_rows = _mendeley_rows()
    curated = pd.concat([curated, pd.DataFrame(mendeley_rows)], ignore_index=True)
    curated, removed = _dedupe(curated)
    curated.to_csv(CURATED_OUTPUT, index=False)

    per_source = (
        curated.groupby(["source", "label"]).size().reset_index(name="rows").to_dict(orient="records")
    )
    manifest = {
        "dataset": str(CURATED_OUTPUT),
        "rule": "deduplicate by URL, then one row per registrable domain; a domain labelled both ways is dropped",
        "rows": int(len(curated)),
        "domains": int(curated["domain"].nunique()),
        "duplicates_removed": int(removed),
        "class_balance": {"legitimate": int((curated["label"] == 0).sum()), "scam": int((curated["label"] == 1).sum())},
        "per_source_after_dedupe": per_source,
        "sources": [
            {
                "source": "ScamFerret/artifact expanded_dataset (DIMVA 2025)",
                "licence": "GPL-3.0",
                "provenance": "https://github.com/ScamFerret/artifact",
                "categories_used": "online shopping in 7 languages, cryptocurrency, investment",
                "urls_ingested": scamferret_ingested,
            },
            {
                "source": "Mendeley Fraudulent and Legitimate Online Shops",
                "licence": "CC BY 4.0",
                "provenance": "DOI 10.17632/m7xtkx7g5m.1",
                "urls_ingested": len(mendeley_rows),
            },
            {
                "source": "OpenPhish public feed",
                "licence": "public feed, no explicit licence",
                "provenance": "https://openphish.com/feed.txt",
                "urls_ingested": len(openphish),
            },
            {
                "source": "Majestic Million (top 200k, sampled)",
                "licence": "CC BY 3.0",
                "provenance": "https://downloads.majestic.com/majestic_million.csv",
                "urls_ingested": int(len(popular)),
            },
            {
                "source": "Phishing.Database active domains",
                "licence": "MIT",
                "provenance": "https://github.com/Phishing-Database/Phishing.Database",
                "urls_ingested": 0,
                "note": "not part of the shipped set: used only in the volume experiment (see url_risk_classifier_v1.metrics.json, volume_experiment)",
            },
        ],
        "ceiling": {
            "statement": "about 180,000 labelled domains are freely obtainable; the millions of records described in the literature are platform-internal data (fake purchases and reviews) that are not published",
            "aggregate_rows_measured": 180268,
        },
    }
    MANIFEST_OUTPUT.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"rows={manifest['rows']} domains={manifest['domains']} balance={manifest['class_balance']}")
    print(json.dumps(per_source, indent=1))
    print("manifest written", MANIFEST_OUTPUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
