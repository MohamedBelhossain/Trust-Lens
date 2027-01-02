"""Locate a submitted image in the catalogue and in earlier reports.

Two complementary signatures answer two different questions:

* the perceptual hash answers "is this the same picture?" (near-identical
  copies survive resizing, recompression and light edits);
* the MobileNetV2 embedding answers "does this look like the same product?"
  (useful when a scammer crops or recolours a photo).

Neither is proof of fraud. A match means the same picture is in use elsewhere,
which is worth a shopper's attention.
"""

from __future__ import annotations

import logging
from typing import Any

from backend.app.models import AnalysisReport, Product
from backend.app.services.visual_search import VisualModelUnavailable, cosine_similarity, embedding_model_name, extract_feature_vector
from person1_image_intelligence.src.image_hashing import hamming_distance, hash_to_hex, perceptual_hash

logger = logging.getLogger(__name__)

MAX_MATCHES = 12
SAME_IMAGE_MAX_DISTANCE = 6          # bits, out of 64
CLOSE_VISUAL_SIMILARITY = 0.85       # cosine similarity of the embeddings
HASH_LENGTH = 16


def _bits_from_hex(value: str):
    import numpy as np

    return np.array([int(bit) for bit in bin(int(value, 16))[2:].zfill(64)], dtype=bool)


def image_signature(source) -> dict[str, Any]:
    """Return {"hash": 64-bit hex, "bits": ndarray, "embedding": list|None}."""
    if hasattr(source, "seek"):
        source.seek(0)
    import numpy as np

    bits = np.asarray(perceptual_hash(source), dtype=bool).flatten()
    fingerprint = hash_to_hex(bits)
    embedding = None
    try:
        if hasattr(source, "seek"):
            source.seek(0)
        embedding = extract_feature_vector(source)
    except VisualModelUnavailable:
        logger.info("Visual embeddings unavailable; falling back to the perceptual hash only.")
    except ValueError:
        logger.info("The uploaded image could not be embedded; falling back to the perceptual hash only.")
    return {"hash": fingerprint, "bits": bits, "embedding": embedding}


def _similarity(query_embedding, product_embedding) -> float | None:
    if not query_embedding or not product_embedding:
        return None
    try:
        return round(cosine_similarity(query_embedding, product_embedding), 4)
    except (TypeError, ValueError):
        return None


def search_reuse(image, *, user, request=None, limit: int = MAX_MATCHES) -> dict[str, Any]:
    """Compare one uploaded image with the catalogue and the user's earlier reports."""
    signature = image_signature(image)
    bits = signature["bits"]
    embedding = signature["embedding"]

    catalog_matches: list[dict[str, Any]] = []
    compared_products = 0
    active_model = embedding_model_name()
    for product in Product.objects.filter(is_active=True).only(
        "id", "external_id", "title", "category", "price", "currency", "image", "image_hash", "image_embedding", "embedding_model"
    ):
        if not product.image:
            continue
        compared_products += 1
        distance = None
        if product.image_hash and len(product.image_hash) == HASH_LENGTH:
            distance = hamming_distance(bits, _bits_from_hex(product.image_hash))
        # Only compare vectors produced by the same model: dimensions and spaces differ.
        similarity = _similarity(embedding, product.image_embedding) if product.embedding_model == active_model else None
        same_image = distance is not None and distance <= SAME_IMAGE_MAX_DISTANCE
        close_visual = similarity is not None and similarity >= CLOSE_VISUAL_SIMILARITY
        if not (same_image or close_visual):
            continue
        catalog_matches.append(
            {
                "kind": "catalog",
                "product_id": product.external_id,
                "title": product.title or product.external_id,
                "category": product.category,
                "price": float(product.price) if product.price is not None else None,
                "currency": product.currency,
                "image_url": (
                    request.build_absolute_uri(product.image.url)
                    if request is not None and product.image
                    else (product.image.url if product.image else None)
                ),
                "similarity": similarity,
                "hash_distance": distance,
                "same_image": same_image,
            }
        )

    catalog_matches.sort(key=lambda row: (not row["same_image"], -(row["similarity"] or 0), row["hash_distance"] or 99))

    report_matches: list[dict[str, Any]] = []
    earlier = AnalysisReport.objects.filter(performed_by=user).only("id", "report_data", "created_at", "unified_level").order_by("-created_at")[:500]
    for report in earlier:
        evidence = (report.report_data or {}).get("source_evidence") or {}
        stored = evidence.get("image_fingerprint")
        if not isinstance(stored, str) or len(stored) != HASH_LENGTH:
            continue
        distance = hamming_distance(bits, _bits_from_hex(stored))
        if distance <= SAME_IMAGE_MAX_DISTANCE:
            report_matches.append(
                {
                    "kind": "report",
                    "report_id": report.pk,
                    "title": (report.report_data or {}).get("product_title") or f"Earlier review #{report.pk}",
                    "level": report.unified_level,
                    "created_at": report.created_at.isoformat(),
                    "hash_distance": distance,
                    "similarity": round(1 - distance / 64, 4),
                    "same_image": True,
                }
            )

    same_image_count = sum(1 for row in catalog_matches if row["same_image"]) + len(report_matches)
    best = max([row["similarity"] or 0 for row in catalog_matches] + [0.0])
    reuse_count = len(catalog_matches) + len(report_matches)

    if same_image_count:
        sentence = (
            f"This image also appears in {same_image_count} other "
            f"{'listing' if same_image_count == 1 else 'listings'} in TRUSTLENS."
        )
    elif reuse_count:
        sentence = (
            f"No identical copy was found, but {reuse_count} catalogue "
            f"{'product looks' if reuse_count == 1 else 'products look'} visually close to this image."
        )
    else:
        sentence = "This image was not found in the catalogue or in earlier TRUSTLENS reports."

    return {
        "fingerprint": signature["hash"],
        "embedding_used": embedding is not None,
        "products_compared": compared_products,
        "reports_compared": min(len(earlier), 500),
        "matches": (catalog_matches + report_matches)[:limit],
        "match_count": reuse_count,
        "same_image_count": same_image_count,
        "best_similarity": best,
        "sentence": sentence,
        "thresholds": {"same_image_max_hash_distance": SAME_IMAGE_MAX_DISTANCE, "close_visual_similarity": CLOSE_VISUAL_SIMILARITY},
    }
