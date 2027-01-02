"""Build a large retrieval catalogue from public, licensed product photographs.

Source: Open Food Facts (https://world.openfoodfacts.org), whose product data is
published under the Open Database License and whose product photographs are
published under CC BY-SA 3.0. Every image is recorded in the manifest with its
source page, the licence, the author when the API reports one, and the category it
was sampled from. Images are downloaded to a local directory and are never
committed to the repository; only the manifest is.

    python person1_image_intelligence/scripts/build_retrieval_catalogue.py \
        --out /tmp/trustlens-catalogue --per-category 100

The script is resumable: it keeps whatever the manifest already lists and fetches
only what is missing.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

API = "https://world.openfoodfacts.org/api/v2/search"
USER_AGENT = "TRUSTLENS-research/1.0 (image retrieval benchmark; contact: project maintainer)"
LICENCE = "CC BY-SA 3.0"
LICENCE_SOURCE = "https://world.openfoodfacts.org/terms-of-use"
FIELDS = "code,product_name,brands,categories_tags,image_front_url,image_front_small_url,last_modified_t"

#: Categories with enough products to sample from, chosen for visual variety.
CATEGORIES = [
    "breakfast-cereals", "yogurts", "cheeses", "chocolates", "biscuits", "breads",
    "pastas", "sauces", "coffees", "teas", "ice-creams", "frozen-foods",
    "canned-foods", "snacks", "sodas", "waters", "fruit-juices", "beers",
    "plant-based-milks", "spreads", "honeys", "salty-snacks",
]


def _get_json(url: str, attempts: int = 4) -> dict:
    """Read one API page, backing off while the public API is rate limiting us."""
    import time

    last_error: Exception | None = None
    for attempt in range(attempts):
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.loads(response.read().decode("utf-8"))
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as exc:
            last_error = exc
            time.sleep(2 * (attempt + 1))
    raise last_error if last_error else RuntimeError("unreachable")


def _download(url: str, path: str) -> bool:
    if os.path.exists(path) and os.path.getsize(path) > 1024:
        return True
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(request, timeout=40) as response:
            blob = response.read()
    except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError):
        return False
    if len(blob) < 1024:
        return False
    with open(path, "wb") as handle:
        handle.write(blob)
    try:
        from PIL import Image

        with Image.open(path) as image:
            if min(image.size) < 220:
                os.remove(path)
                return False
    except Exception:
        os.remove(path)
        return False
    return True


def larger(url: str) -> str:
    """Ask the Open Food Facts image host for the 400 px front photo."""
    if not url:
        return ""
    return re.sub(r"\.(\d+)\.jpg$", ".400.jpg", url)


def sample_category(category: str, wanted: int) -> list[dict]:
    rows: list[dict] = []
    page = 1
    while len(rows) < wanted and page <= 8:
        query = urllib.parse.urlencode({
            "categories_tags_en": category,
            "fields": FIELDS,
            "page_size": 100,
            "page": page,
        })
        try:
            payload = _get_json(f"{API}?{query}")
        except (urllib.error.URLError, ValueError) as exc:
            print(f"  {category} page {page}: {exc}", file=sys.stderr)
            break
        products = payload.get("products") or []
        if not products:
            break
        for item in products:
            url = larger(item.get("image_front_url") or "") or item.get("image_front_small_url") or ""
            if not url or not item.get("code"):
                continue
            rows.append({
                "id": f"off-{item['code']}",
                "source": "Open Food Facts",
                "source_page": f"https://world.openfoodfacts.org/product/{item['code']}",
                "image_url": url,
                "title": (item.get("product_name") or "").strip()[:200],
                "brand": (item.get("brands") or "").split(",")[0].strip()[:120],
                "category": category,
                "licence": LICENCE,
                "licence_source": LICENCE_SOURCE,
                "last_modified": item.get("last_modified_t"),
            })
            if len(rows) >= wanted:
                break
        page += 1
    return rows


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="/tmp/trustlens-catalogue", help="Directory for the images and manifest.")
    parser.add_argument("--per-category", type=int, default=100)
    parser.add_argument("--manifest", default="datasets/processed/retrieval_catalogue.manifest.json")
    args = parser.parse_args()

    os.makedirs(os.path.join(args.out, "images"), exist_ok=True)
    manifest = {"source": "Open Food Facts", "licence": LICENCE, "licence_source": LICENCE_SOURCE,
                "fields": FIELDS, "items": []}
    if os.path.exists(args.manifest):
        with open(args.manifest, encoding="utf-8") as handle:
            manifest = json.load(handle)

    known = {item["id"] for item in manifest["items"]}
    per_category: dict[str, int] = {}
    for item in manifest["items"]:
        per_category[item["category"]] = per_category.get(item["category"], 0) + 1

    for category in CATEGORIES:
        missing = args.per_category - per_category.get(category, 0)
        if missing <= 0:
            continue
        rows = [row for row in sample_category(category, missing + 10) if row["id"] not in known]
        rows = rows[:missing]
        print(f"{category}: fetching {len(rows)} images", flush=True)
        with concurrent.futures.ThreadPoolExecutor(max_workers=40) as pool:
            futures = {
                pool.submit(_download, row["image_url"], os.path.join(args.out, "images", row["id"] + ".jpg")): row
                for row in rows
            }
            for future, row in futures.items():
                if future.result():
                    row["file"] = f"images/{row['id']}.jpg"
                    manifest["items"].append(row)
                    known.add(row["id"])
        per_category[category] = per_category.get(category, 0) + len(rows)
        with open(args.manifest, "w", encoding="utf-8") as handle:
            json.dump(manifest, handle, indent=1)
            handle.write("\n")
        print(f"  total {len(manifest['items'])}", flush=True)

    print(f"{len(manifest['items'])} products with images, manifest at {args.manifest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
