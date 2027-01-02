"""Populate a small demo catalogue from the public DummyJSON sample API.

The catalogue exists so image-reuse search has something real to search. Each
product image is downloaded once, then its perceptual hash and MobileNetV2
embedding are computed by ``Product.save`` and stored, so a search never
re-reads the catalogue images.

Images come from the DummyJSON sample API (https://dummyjson.com), which is a
public demo dataset. They are demonstration photos, not real shop listings.
"""

from __future__ import annotations

import json
from urllib.error import URLError
from urllib.request import Request, urlopen

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand, CommandError

from backend.app.models import Product

API_ROOT = "https://dummyjson.com/products"
DEFAULT_CATEGORIES = "smartphones,laptops,tablets,fragrances,beauty,furniture,home-decoration,sunglasses"
USER_AGENT = "TRUSTLENS-demo-catalog/1.0"


def _get_json(url: str) -> dict:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=20) as response:  # noqa: S310 - fixed public API
        return json.loads(response.read().decode("utf-8"))


def _get_bytes(url: str) -> bytes:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=30) as response:  # noqa: S310 - image host of the same API
        return response.read()


class Command(BaseCommand):
    help = "Seed a demo catalogue (products plus images) from the public DummyJSON sample API."

    def add_arguments(self, parser):
        parser.add_argument("--categories", default=DEFAULT_CATEGORIES, help="Comma-separated DummyJSON categories.")
        parser.add_argument("--per-category", type=int, default=3, help="Products to take from each category.")

    def handle(self, *args, **options):
        categories = [name.strip() for name in options["categories"].split(",") if name.strip()]
        per_category = max(1, options["per_category"])
        created = 0
        for category in categories:
            try:
                payload = _get_json(f"{API_ROOT}/category/{category}?limit={per_category}")
            except (URLError, ValueError) as exc:
                raise CommandError(f"Could not read the {category} category: {exc}") from exc
            for item in payload.get("products", [])[:per_category]:
                external_id = f"demo-{item['id']}"
                product, is_new = Product.objects.get_or_create(
                    external_id=external_id,
                    defaults={
                        "title": item.get("title", "")[:300],
                        "category": category.replace("-", " ").title(),
                        "brand": (item.get("brand") or "")[:180],
                        "description": (item.get("description") or "")[:2000],
                        "price": item.get("price"),
                        "currency": "USD",
                        "price_is_demo": True,
                    },
                )
                if not is_new and product.image:
                    continue
                thumbnail = item.get("thumbnail") or (item.get("images") or [None])[0]
                if not thumbnail:
                    continue
                try:
                    blob = _get_bytes(thumbnail)
                except URLError as exc:
                    self.stderr.write(f"Skipping {external_id}: image download failed ({exc})")
                    continue
                product.image.save(f"{external_id}.webp", ContentFile(blob), save=False)
                product.save()
                created += 1
                self.stdout.write(f"{'added' if is_new else 'updated'} {external_id} {product.title} [{category}]")
        self.stdout.write(self.style.SUCCESS(f"{created} catalogue product(s) with stored visual signatures."))
