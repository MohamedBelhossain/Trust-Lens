"""Add Wikimedia Commons photographs to the retrieval catalogue, with per-file licences.

Commons is used for two jobs:

* ``--mode products`` adds photographs of real consumer products (shampoo bottles,
  laptops, shoes, kitchen appliances...) so the retrieval catalogue covers many
  distinct objects, not only food packaging;
* ``--mode unrelated`` collects photographs that are deliberately *not* products
  (landscapes, buildings, people) to measure what an unrelated upload scores
  against the catalogue.

Every file is recorded with the licence Commons reports for it, the author when
reported, and the file page URL. Images are downloaded locally and never committed;
the manifest is.

    python person1_image_intelligence/scripts/build_commons_catalogue.py --mode products --wanted 40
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

API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "TRUSTLENS-research/1.0 (image retrieval benchmark; contact: project maintainer)"
THUMB_WIDTH = 400

PRODUCT_TERMS = [
    "shampoo bottle", "sneakers", "laptop computer", "backpack", "coffee machine",
    "perfume bottle", "wristwatch", "headphones", "toaster", "sofa",
    "bicycle", "digital camera", "smartphone", "table lamp", "cookware pot",
    "water bottle", "teddy bear", "running shoes", "sunglasses", "handbag",
    "leather jacket", "dress", "t-shirt", "jeans", "lipstick",
    "toothpaste", "laundry detergent", "vacuum cleaner", "electric kettle", "blender",
    "microwave oven", "office chair", "bookshelf", "rug carpet", "mattress",
    "pillow", "towel", "dinner plate", "wine glass", "cutlery",
    "teapot", "cereal box", "pasta package", "chocolate bar", "coffee beans bag",
    "washing machine", "refrigerator", "hair dryer", "electric shaver", "power drill",
]

UNRELATED_TERMS = [
    "mountain landscape", "cathedral interior", "portrait photograph woman",
    "forest path", "bridge over river", "desert dunes", "snowy mountain peak",
    "street market scene", "old castle ruins", "sunset over sea",
    "wildflower meadow", "train station platform", "bird in flight", "waterfall",
    "harbour boats", "church stained glass", "museum gallery room", "library shelves",
]


def _get_json(url: str, attempts: int = 3) -> dict:
    import time

    last: Exception | None = None
    for attempt in range(attempts):
        request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return json.loads(response.read().decode("utf-8"))
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError) as exc:
            last = exc
            time.sleep(1 + attempt)
    raise last if last else RuntimeError("unreachable")


def search(term: str, limit: int) -> list[dict]:
    query = urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search",
        "gsrsearch": f"filetype:bitmap {term}", "gsrnamespace": 6, "gsrlimit": limit,
        "prop": "imageinfo", "iiprop": "url|size|extmetadata", "iiurlwidth": THUMB_WIDTH,
    })
    payload = _get_json(f"{API}?{query}")
    rows = []
    for page in (payload.get("query") or {}).get("pages", {}).values():
        info = (page.get("imageinfo") or [{}])[0]
        metadata = info.get("extmetadata") or {}
        width, height = info.get("width") or 0, info.get("height") or 0
        if not info.get("thumburl") or width < 400 or height < 400:
            continue
        if not (0.5 <= width / max(1, height) <= 2.0):
            continue
        licence = (metadata.get("LicenseShortName") or {}).get("value") or ""
        if not licence:
            continue
        rows.append({
            "id": "commons-" + re.sub(r"[^a-z0-9]+", "-", page["title"].lower())[7:80].strip("-"),
            "source": "Wikimedia Commons",
            "source_page": f"https://commons.wikimedia.org/wiki/{urllib.parse.quote(page['title'].replace(' ', '_'))}",
            "image_url": info["thumburl"],
            "title": page["title"].replace("File:", "")[:200],
            "brand": "",
            "category": term,
            "licence": licence,
            "licence_url": (metadata.get("LicenseUrl") or {}).get("value", ""),
            "artist": re.sub(r"<[^>]+>", "", (metadata.get("Artist") or {}).get("value", ""))[:160],
            "last_modified": None,
        })
    return rows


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
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["products", "unrelated"], default="products")
    parser.add_argument("--out", default="/tmp/trustlens-catalogue")
    parser.add_argument("--wanted", type=int, default=40, help="Files per search term.")
    parser.add_argument("--manifest", default="")
    args = parser.parse_args()

    terms = PRODUCT_TERMS if args.mode == "products" else UNRELATED_TERMS
    manifest_path = args.manifest or (
        "datasets/processed/retrieval_catalogue.manifest.json"
        if args.mode == "products"
        else "datasets/processed/retrieval_unrelated.manifest.json"
    )
    os.makedirs(os.path.join(args.out, "images"), exist_ok=True)
    manifest = {"source": "Wikimedia Commons", "items": []}
    if os.path.exists(manifest_path):
        with open(manifest_path, encoding="utf-8") as handle:
            manifest = json.load(handle)
    known = {item["id"] for item in manifest["items"]}
    done_terms = {item["category"] for item in manifest["items"]}

    import time

    for term in terms:
        if term in done_terms:
            continue
        time.sleep(1.0)  # the search API rate-limits bursts
        try:
            rows = [row for row in search(term, args.wanted + 10) if row["id"] not in known][: args.wanted]
        except Exception as exc:  # noqa: BLE001 - the API is public and flaky
            print(f"  {term}: search failed ({exc})", file=sys.stderr)
            continue
        with concurrent.futures.ThreadPoolExecutor(max_workers=20) as pool:
            futures = {
                pool.submit(_download, row["image_url"], os.path.join(args.out, "images", row["id"] + ".jpg")): row
                for row in rows
            }
            for future, row in futures.items():
                if future.result():
                    row["file"] = f"images/{row['id']}.jpg"
                    manifest["items"].append(row)
                    known.add(row["id"])
        with open(manifest_path, "w", encoding="utf-8") as handle:
            json.dump(manifest, handle, indent=1)
            handle.write("\n")
        print(f"{term}: total {len(manifest['items'])}", flush=True)

    print(f"{len(manifest['items'])} files, manifest at {manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
