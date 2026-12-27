"""Import a small image-backed demo catalogue from Shopify's public benchmark."""
from __future__ import annotations

import hashlib
import io
import json
import time
from decimal import Decimal
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError
from PIL import Image, UnidentifiedImageError

from backend.app.models import Product
from backend.app.services.visual_search import VisualModelUnavailable

DATASET_ROWS_URL = "https://datasets-server.huggingface.co/rows"
IMAGE_LIMIT = 10 * 1024 * 1024


class BaseCommandWithHeaders(BaseCommand):
    def get_json(self, url: str) -> dict:
        request = Request(url, headers={"User-Agent": "TRUSTLENS-CBIR/1.0", "Accept": "application/json"})
        with urlopen(request, timeout=45) as response:
            return json.loads(response.read().decode("utf-8"))

    def get_image(self, url: str) -> bytes:
        request = Request(url, headers={"User-Agent": "TRUSTLENS-CBIR/1.0", "Accept": "image/*"})
        with urlopen(request, timeout=45) as response:
            content_type = response.headers.get_content_type()
            if response.status != 200 or not (content_type.startswith("image/") or content_type in {"application/octet-stream", "binary/octet-stream"}):
                raise ValueError("image endpoint did not return an image")
            body = response.read(IMAGE_LIMIT + 1)
        if len(body) > IMAGE_LIMIT:
            raise ValueError("image exceeded the 10 MB import limit")
        with Image.open(io.BytesIO(body)) as opened:
            opened.verify()
        with Image.open(io.BytesIO(body)) as opened:
            image = opened.convert("RGB")
            output = io.BytesIO()
            image.save(output, format="JPEG", quality=88, optimize=True)
            return output.getvalue()


class Command(BaseCommandWithHeaders):
    help = "Stream a category-diverse sample from Shopify's product catalogue and precompute MobileNetV2 vectors."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=120, help="Maximum products to import (default: 120).")
        parser.add_argument("--max-rows", type=int, default=2500, help="Maximum catalogue rows to inspect (default: 2500).")

    def handle(self, *args, **options):
        limit = options["limit"]
        max_rows = options["max_rows"]
        if not 1 <= limit <= 1000:
            raise CommandError("--limit must be between 1 and 1000.")
        if not limit <= max_rows <= 50000:
            raise CommandError("--max-rows must be at least --limit and no greater than 50000.")

        imported = 0
        skipped = 0
        category_counts: dict[str, int] = {}
        failures = 0
        for offset in range(0, max_rows, 100):
            parameters = urlencode({"dataset": "Shopify/product-catalogue", "config": "default", "split": "train", "offset": offset, "length": min(100, max_rows - offset)})
            try:
                payload = self.get_json(f"{DATASET_ROWS_URL}?{parameters}")
            except (HTTPError, URLError, TimeoutError, json.JSONDecodeError) as exc:
                raise CommandError(f"Could not read the Shopify dataset sample at row {offset}: {exc}") from exc
            if not payload.get("rows"):
                break
            for result in payload["rows"]:
                row = result.get("row", {})
                title = (row.get("product_title") or "").strip()
                category = (row.get("ground_truth_category") or "").strip()
                image_url = (row.get("product_image") or {}).get("src")
                if not title or not category or not image_url:
                    skipped += 1
                    continue
                top_category = category.split(">", 1)[0].strip()
                if category_counts.get(top_category, 0) >= 14:
                    skipped += 1
                    continue
                product_id = f"shopify-{result.get('row_idx', offset)}"
                try:
                    body = self.get_image(image_url)
                    product, created = Product.objects.get_or_create(
                        external_id=product_id,
                        defaults={
                            "title": title[:300], "brand": (row.get("ground_truth_brand") or "")[:180],
                            "category": category[:255], "description": (row.get("product_description") or "")[:12000],
                            "price": _demo_price(product_id), "currency": "USD", "price_is_demo": True,
                            "is_active": True,
                        },
                    )
                    if not created and product.image and product.image_embedding:
                        category_counts[top_category] = category_counts.get(top_category, 0) + 1
                        skipped += 1
                        continue
                    product.title = title[:300]
                    product.brand = (row.get("ground_truth_brand") or "")[:180]
                    product.category = category[:255]
                    product.description = (row.get("product_description") or "")[:12000]
                    product.price = _demo_price(product_id)
                    product.currency = "USD"
                    product.price_is_demo = True
                    product.is_active = True
                    product.image.save(f"{product_id}.jpg", ContentFile(body), save=True)
                    category_counts[top_category] = category_counts.get(top_category, 0) + 1
                    imported += 1
                    self.stdout.write(f"[{imported}/{limit}] {title[:72]}")
                except VisualModelUnavailable as exc:
                    raise CommandError(f"Install the CBIR dependencies and allow the MobileNetV2 weights to load: {exc}") from exc
                except (HTTPError, URLError, TimeoutError, OSError, ValueError, UnidentifiedImageError) as exc:
                    failures += 1
                    self.stderr.write(f"Skipped row {result.get('row_idx')}: {exc}")
                if imported >= limit:
                    break
            if imported >= limit:
                break
            time.sleep(0.15)

        self.stdout.write(self.style.SUCCESS(
            f"Imported {imported} image-backed products; skipped {skipped}; image/import failures {failures}. "
            f"Distinct top-level categories: {len(category_counts)}. Price values are demo-only."
        ))
        if imported == 0:
            raise CommandError("No catalogue products were imported. Check network access and the dataset API.")


def _demo_price(product_id: str) -> Decimal:
    cents = int(hashlib.sha256(product_id.encode()).hexdigest()[:8], 16) % 24000 + 999
    return (Decimal(cents) / Decimal(100)).quantize(Decimal("0.01"))
