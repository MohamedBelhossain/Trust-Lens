"""Measure image retrieval on a large catalogue: floor, transformations, cost.

Seeds a throwaway database with the photographs listed in the catalogue manifest,
then answers three questions on the real search pipeline (``search_reuse``):

1. what similarity floor stops an unrelated image from returning the catalogue;
2. does a transformed copy of a catalogue photo still rank its product first;
3. what do a search and the process cost at this catalogue size.

    DJANGO_SECRET_KEY=benchmark python person1_image_intelligence/scripts/benchmark_retrieval_scale.py \
        --manifest datasets/processed/retrieval_catalogue.manifest.json \
        --unrelated datasets/processed/retrieval_unrelated.manifest.json \
        --out docs/retrieval-scale.json
"""

from __future__ import annotations

import argparse
import json
import os
import random
import resource
import statistics
import sys
import time
from io import BytesIO

import django
import numpy as np
from PIL import Image

sys.path.insert(0, os.getcwd())
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "backend.config.benchmark_settings")
os.environ.setdefault("DJANGO_SECRET_KEY", "benchmark")


def load_manifest(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)["items"]


def seed_catalogue(items: list[dict], root: str) -> int:
    from django.core.files.base import ContentFile

    from backend.app.models import Product

    created = 0
    for item in items:
        path = os.path.join(root, item["file"])
        if not os.path.exists(path):
            continue
        product, is_new = Product.objects.get_or_create(
            external_id=item["id"],
            defaults={
                "title": item.get("title") or item["id"],
                "category": (item.get("category") or "")[:120],
                "price": 9.99,
                "currency": "EUR",
            },
        )
        if not is_new and product.image and product.tile_hashes:
            continue
        with open(path, "rb") as handle:
            product.image.save(item["id"] + ".jpg", ContentFile(handle.read()), save=False)
        product.save()
        created += 1
    return created


def best_similarities(query_image, limit: int = 3) -> list[float]:
    from backend.app.services.visual_search import extract_feature_vector

    buffer = BytesIO()
    query_image.save(buffer, format="PNG")
    buffer.seek(0)
    embedding = np.asarray(extract_feature_vector(buffer), dtype=np.float32)
    from backend.app.services.image_reuse import _catalogue_vectors
    from backend.app.services.visual_search import embedding_model_name

    rows, matrix, centre_matrix, _hashes, _tiles = _catalogue_vectors(embedding_model_name())
    from backend.app.services.image_reuse import image_signature

    buffer.seek(0)
    signature = image_signature(buffer)
    scores = matrix @ embedding
    if signature.get("centre") is not None:
        scores = (scores + centre_matrix @ np.asarray(signature["centre"], dtype=np.float32)) / 2
    return [round(float(value), 4) for value in np.sort(scores)[::-1][:limit]]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", default="datasets/processed/retrieval_catalogue.manifest.json")
    parser.add_argument("--unrelated", default="datasets/processed/retrieval_unrelated.manifest.json")
    parser.add_argument("--root", default="/tmp/trustlens-catalogue")
    parser.add_argument("--out", default="docs/retrieval-scale.json")
    parser.add_argument("--queries", type=int, default=120)
    parser.add_argument("--seed", type=int, default=7)
    parser.add_argument("--skip-seed", action="store_true")
    parser.add_argument("--only", default="", help="Comma-separated transformations to run (default: all).")
    args = parser.parse_args()

    django.setup()
    from django.core.management import call_command
    from django.contrib.auth import get_user_model

    from backend.app.models import Product
    from backend.app.services.image_reuse import RETRIEVAL_FLOOR, search_reuse
    from person1_image_intelligence.src.image_transforms import (
        TRANSFORMS, centre_crop, composite_background, corner_crop, grayscale, mirror, resize_jpeg, rotate,
    )

    call_command("migrate", verbosity=0, interactive=False)
    items = load_manifest(args.manifest)
    if not args.skip_seed:
        added = seed_catalogue(items, args.root)
        print(f"seeded {added} products", flush=True)

    products = list(Product.objects.exclude(image_embedding=None).exclude(tile_hashes=None))
    print(f"catalogue size {len(products)}", flush=True)
    user = get_user_model().objects.filter(username="benchmark").first()
    if user is None:
        user = get_user_model().objects.create_user("benchmark", "benchmark@example.test", "benchmark-pass-1!")

    # 1. What an unrelated photograph scores against the catalogue.
    unrelated_path = args.unrelated
    unrelated_scores: list[float] = []
    unrelated_files: list[str] = []
    if os.path.exists(unrelated_path):
        for item in load_manifest(unrelated_path):
            path = os.path.join(args.root, item["file"])
            if os.path.exists(path):
                unrelated_files.append(item["file"])
                unrelated_scores.append(best_similarities(Image.open(path).convert("RGB"), 1)[0])
    # 2. How close two different catalogue products get, which is the same question
    #    from inside the catalogue.
    rnd = random.Random(args.seed)
    sample = rnd.sample(products, min(80, len(products)))
    confusable: list[float] = []
    for product in sample:
        from backend.app.services.visual_search import extract_feature_vector

        embedding = np.asarray(extract_feature_vector(product.image.path), dtype=np.float32)
        from backend.app.services.image_reuse import _catalogue_vectors
        from backend.app.services.visual_search import embedding_model_name

        rows, matrix, centre_matrix, _hashes, _tiles = _catalogue_vectors(embedding_model_name())
        centre = product.image_embedding_centre
        scores = matrix @ embedding
        if centre:
            scores = (scores + centre_matrix @ np.asarray(centre, dtype=np.float32)) / 2
        index = next(i for i, row in enumerate(rows) if row["external_id"] == product.external_id)
        scores[index] = -1
        confusable.append(round(float(scores.max()), 4))

    floor_stats = {
        "catalogue_size": len(products),
        "unrelated_images": len(unrelated_scores),
        "unrelated_best_similarity": {
            "max": max(unrelated_scores) if unrelated_scores else None,
            "p99": round(float(np.percentile(unrelated_scores, 99)), 4) if unrelated_scores else None,
            "median": round(statistics.median(unrelated_scores), 4) if unrelated_scores else None,
        },
        "different_product_best_similarity": {
            "max": max(confusable) if confusable else None,
            "p99": round(float(np.percentile(confusable, 99)), 4) if confusable else None,
            "median": round(statistics.median(confusable), 4) if confusable else None,
        },
    }

    # 3. Transformations, measured on the real pipeline.
    query_products = rnd.sample(products, min(args.queries, len(products)))
    transform_results = {}
    existing = {}
    if args.only and os.path.exists(args.out):
        with open(args.out, encoding="utf-8") as handle:
            existing = json.load(handle).get("transforms", {})
    transform_results.update(existing)
    selected = [name.strip() for name in args.only.split(",") if name.strip()] or list(TRANSFORMS)
    for label in selected:
        top1 = same = 0
        timings = []
        for product in query_products:
            image = Image.open(product.image.path).convert("RGB")
            if label == "resize":
                query = resize_jpeg(image)
            elif label == "corner_crop":
                query = corner_crop(image)
            elif label == "centre_crop":
                query = centre_crop(image)
            elif label == "rotate":
                query = rotate(image)
            elif label == "mirror":
                query = mirror(image)
            elif label == "grayscale":
                query = grayscale(image)
            else:
                background = Image.open(rnd.choice(products).image.path).convert("RGB")
                query = composite_background(image, background)
            buffer = BytesIO()
            query.save(buffer, format="PNG")
            buffer.seek(0)
            started = time.perf_counter()
            outcome = search_reuse(buffer, user=user)
            timings.append(time.perf_counter() - started)
            matches = [row for row in outcome["matches"] if row["kind"] == "catalog"]
            if matches and matches[0]["product_id"] == product.external_id:
                top1 += 1
            if any(row["product_id"] == product.external_id and row["same_image"] for row in matches):
                same += 1
        transform_results[label] = {
            "description": TRANSFORMS[label],
            "top1": top1,
            "labelled_same_image": same,
            "queries": len(query_products),
            "median_ms": round(1000 * statistics.median(timings), 1),
            "p95_ms": round(1000 * sorted(timings)[int(len(timings) * 0.95) - 1], 1),
        }
        print(label, transform_results[label], flush=True)
        # Written after every transformation so a slow run keeps its progress.
        with open(args.out, "w", encoding="utf-8") as handle:
            json.dump({"protocol": {"catalogue": f"{len(products)} distinct products",
                                    "query_sample": len(query_products), "seed": args.seed},
                       "floor": floor_stats, "shipped_floor": RETRIEVAL_FLOOR,
                       "transforms": transform_results}, handle, indent=2)
            handle.write("\n")

    matrix_bytes = len(products) * 1280 * 4
    report = {
        "protocol": {
            "catalogue": f"{len(products)} distinct products, real photographs, licence recorded per image in the manifest",
            "sources": "Open Food Facts (CC BY-SA 3.0 photographs) and Wikimedia Commons (per-file licence recorded)",
            "query_sample": len(query_products),
            "metric": "top-1: the product the image came from is ranked first",
            "seed": args.seed,
            "embedding": "MobileNetV2, 1280 dimensions, cosine similarity",
        },
        "floor": floor_stats,
        "shipped_floor": RETRIEVAL_FLOOR,
        "transforms": transform_results,
        "cost": {
            "catalogue_embedding_matrix_mb": round(matrix_bytes / 1024 / 1024, 2),
            "process_peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
            "budget_mb": 500,
        },
    }
    with open(args.out, "w", encoding="utf-8") as handle:
        json.dump(report, handle, indent=2)
        handle.write("\n")
    print(json.dumps(report["floor"], indent=1))
    print(f"written {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
