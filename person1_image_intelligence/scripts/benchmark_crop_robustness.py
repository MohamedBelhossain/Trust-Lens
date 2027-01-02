"""Measure how well the image search survives a transformed copy of a catalogue photo.

Run against a seeded demo catalogue:

    python manage.py seed_demo_catalog --settings=backend.config.sqlite_settings
    python person1_image_intelligence/scripts/benchmark_crop_robustness.py

The transforms are the ones the report quotes (resize + JPEG q70, a corner crop, a
centre crop, a 5 degree rotation). "top-1" counts the queries where the product the
image came from is the one the pipeline ranks first. The output is the table in
docs/crop-robustness.json.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import statistics
import sys
import time

import django
from PIL import Image

TRANSFORMS = {
    "resize": "half size, then JPEG quality 70",
    "crop20": "corner crop, keep the top-left 80% x 80%",
    "crop30": "centre crop, drop 15% from every side",
    "rotate5": "rotate 5 degrees, expand the canvas, fill white",
}


def transformed(image: Image.Image, label: str) -> Image.Image:
    if label == "resize":
        small = image.resize((max(32, image.width // 2), max(32, image.height // 2)))
        buffer = io.BytesIO()
        small.save(buffer, format="JPEG", quality=70)
        buffer.seek(0)
        return Image.open(buffer).convert("RGB")
    if label == "crop20":
        return image.crop((0, 0, int(image.width * 0.8), int(image.height * 0.8)))
    if label == "crop30":
        return image.crop((int(image.width * 0.15), int(image.height * 0.15), int(image.width * 0.85), int(image.height * 0.85)))
    if label == "rotate5":
        return image.rotate(5, expand=True, fillcolor=(255, 255, 255))
    raise ValueError(label)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--settings", default=os.environ.get("DJANGO_SETTINGS_MODULE", "backend.config.sqlite_settings"))
    parser.add_argument("--json", dest="json_path", default="")
    args = parser.parse_args()

    sys.path.insert(0, os.getcwd())
    os.environ["DJANGO_SETTINGS_MODULE"] = args.settings
    django.setup()

    from django.contrib.auth import get_user_model

    from backend.app.models import Product
    from backend.app.services.image_reuse import search_reuse

    user = get_user_model().objects.filter(username="demo").first()
    if user is None:
        user = get_user_model().objects.create_user("demo", "demo@example.test", "N3w-Sample-Pass-77")
    products = list(Product.objects.exclude(image_embedding=None).exclude(tile_hashes=None))
    if not products:
        print("No catalogue products with a stored signature. Run seed_demo_catalog first.")
        return 1

    results = {}
    for label in TRANSFORMS:
        top1 = same = 0
        timings = []
        for product in products:
            query = transformed(Image.open(product.image.path).convert("RGB"), label)
            buffer = io.BytesIO()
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
        results[label] = {
            "top1": top1,
            "labelled_same_image": same,
            "of": len(products),
            "median_ms": round(1000 * statistics.median(timings), 1),
            "p95_ms": round(1000 * sorted(timings)[int(len(timings) * 0.95) - 1], 1),
        }
        print(label, results[label])

    if args.json_path:
        with open(args.json_path, "w", encoding="utf-8") as handle:
            json.dump({"transforms": TRANSFORMS, "results": results}, handle, indent=2)
            handle.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
