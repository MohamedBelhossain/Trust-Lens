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

import numpy as np
from typing import Any

from django.db.models import Count, Max

from backend.app.models import AnalysisReport, Product
from backend.app.services.visual_search import VisualModelUnavailable, cosine_similarity, embedding_model_name, extract_feature_vector
from person1_image_intelligence.src.image_hashing import hamming_distance, hash_to_hex, perceptual_hash
from person1_image_intelligence.src.tile_hashing import tile_distance_matrix, tile_hashes

logger = logging.getLogger(__name__)

MAX_MATCHES = 12
SAME_IMAGE_MAX_DISTANCE = 6          # bits, out of 64
CLOSE_VISUAL_SIMILARITY = 0.85       # cosine similarity of the embeddings
#: A crop breaks the whole-image hash but not the embedding. When the embedding is
#: this close and the local tiles agree, the picture is the same photo, cropped.
#: A hash match on a nearly blank or generic picture (a placeholder, a plain pack
#: shot) says nothing: two unrelated products can share it. A hash match therefore
#: also needs some visual agreement before it is called the same image.
SAME_IMAGE_MIN_SIMILARITY = 0.60
CROPPED_COPY_SIMILARITY = 0.90
CROPPED_COPY_MAX_TILE_DISTANCE = 12
#: Measured on a 288-product catalogue of real photographs: an unrelated photograph
#: peaks at 0.43 against it, so 0.55 keeps unrelated uploads out of the results while
#: leaving room for a cropped or recompressed copy of a catalogue photo (0.69-0.97).
#: The ranking, not the cut, decides the order.
RETRIEVAL_FLOOR = 0.55
HASH_LENGTH = 16
MISSING_HASH = 0xFFFFFFFFFFFFFFFF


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
    tiles = tile_hashes(source) if embedding is not None else None
    centre = None
    if embedding is not None:
        from io import BytesIO

        from PIL import Image

        from person1_image_intelligence.src.image_transforms import centre_crop

        try:
            source.seek(0)
            with Image.open(source) as opened:
                cropped = centre_crop(opened.convert("RGB"), 0.7)
            buffer = BytesIO()
            cropped.save(buffer, format="PNG")
            buffer.seek(0)
            centre = extract_feature_vector(buffer)
        except Exception:  # noqa: BLE001 - a broken image is handled by the caller
            centre = None
    return {"hash": fingerprint, "bits": bits, "embedding": embedding, "centre": centre, "tiles": tiles}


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
    active_model = embedding_model_name()
    rows, matrix, centre_matrix, hashes, catalogue_tiles = _catalogue_vectors(active_model)

    catalog_matches: list[dict[str, Any]] = []
    if rows and embedding is not None:
        query = np.asarray(embedding, dtype=np.float32)
        # One BLAS call for the whole catalogue instead of a Python loop per product.
        # Two views of the photo: the whole frame and its middle 70%. Averaging them
        # keeps an ordinary copy exact and recovers a photo pasted onto a foreign
        # background, which the whole frame alone gets wrong.
        scores = matrix @ query
        if signature.get("centre") is not None:
            scores = (scores + centre_matrix @ np.asarray(signature["centre"], dtype=np.float32)) / 2
        if hashes is not None:
            distances = _hash_distances(bits, hashes)
        else:
            distances = np.full(len(rows), 64, dtype=np.int16)
        same = (distances <= SAME_IMAGE_MAX_DISTANCE) & (scores >= SAME_IMAGE_MIN_SIMILARITY)
        close = scores >= CLOSE_VISUAL_SIMILARITY
        tile_distances = (
            tile_distance_matrix(signature["tiles"], catalogue_tiles)
            if signature.get("tiles")
            else np.full(len(rows), 64, dtype=np.int16)
        )
        # A cropped copy: strong visual agreement plus local tiles that still line up.
        cropped_copy = (scores >= CROPPED_COPY_SIMILARITY) & (tile_distances <= CROPPED_COPY_MAX_TILE_DISTANCE)
        same = same | cropped_copy
        candidates = np.flatnonzero(same | close | (scores >= RETRIEVAL_FLOOR))
        for index in candidates:
            row = rows[index]
            distance = int(distances[index]) if row["image_hash"] else None
            catalog_matches.append(
                {
                    "kind": "catalog",
                    "product_id": row["external_id"],
                    "title": row["title"] or row["external_id"],
                    "category": row["category"],
                    "price": row["price"],
                    "currency": row["currency"],
                    "image_url": row["image_url"],
                    "similarity": round(float(scores[index]), 4),
                    "hash_distance": distance,
                    "tile_distance": int(tile_distances[index]),
                    "same_image": bool(same[index]),
                    "match_reason": (
                        "identical perceptual hash" if bool(same[index]) and distance is not None and distance <= SAME_IMAGE_MAX_DISTANCE
                        else "cropped or edited copy" if bool(same[index])
                        else "visually similar product"
                    ),
                }
            )

    # The embedding ranks: it survives cropping, rotation and recompression, where the
    # whole-image hash collapses. The hash only decides the "same image" label.
    catalog_matches.sort(key=lambda item: (not item["same_image"], -(item["similarity"] or 0), item["tile_distance"], item["hash_distance"] or 99))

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
        "cropped_copy_matches": int(sum(1 for row in catalog_matches if row["match_reason"] == "cropped or edited copy")),
        "embedding_used": embedding is not None,
        "products_compared": len(rows),
        "reports_compared": min(len(earlier), 500),
        "matches": (catalog_matches + report_matches)[:limit],
        "match_count": reuse_count,
        "same_image_count": same_image_count,
        "best_similarity": best,
        "sentence": sentence,
        "thresholds": {"same_image_max_hash_distance": SAME_IMAGE_MAX_DISTANCE, "close_visual_similarity": CLOSE_VISUAL_SIMILARITY},
    }

_CACHE: dict[tuple[str, int, str], tuple[list[dict[str, Any]], np.ndarray, np.ndarray, np.ndarray | None, list[list[str]]]] = {}


def _catalogue_vectors(model_name: str):
    """Return (rows, L2-normalised matrix, 64-bit hashes) for one embedding model.

    The matrix is rebuilt only when the catalogue changes (count or last update),
    so a search costs one matrix multiply instead of one Python iteration per product.
    """
    latest = Product.objects.filter(is_active=True).aggregate(count=Count("id"), updated=Max("updated_at"))
    key = (model_name, int(latest["count"] or 0), str(latest["updated"] or ""))
    cached = _CACHE.get(key)
    if cached is not None:
        return cached

    rows: list[dict[str, Any]] = []
    vectors: list[list[float]] = []
    hash_values: list[int] = []
    tile_banks: list[list[str]] = []
    centre_vectors: list[list[float]] = []
    for product in Product.objects.filter(is_active=True, embedding_model=model_name).exclude(image_embedding=None).only(
        "external_id", "title", "category", "price", "currency", "image", "image_hash", "image_embedding", "image_embedding_centre", "tile_hashes"
    ).iterator(chunk_size=500):
        if not product.image_embedding:
            continue
        rows.append({
            "external_id": product.external_id,
            "title": product.title,
            "category": product.category,
            "price": float(product.price) if product.price is not None else None,
            "currency": product.currency,
            "image_url": product.image.url if product.image else None,
            "image_hash": product.image_hash,
        })
        vectors.append(product.image_embedding)
        centre_vectors.append(product.image_embedding_centre or product.image_embedding)
        tile_banks.append(product.tile_hashes or [])
        hash_values.append(
            int(product.image_hash, 16)
            if product.image_hash and len(product.image_hash) == HASH_LENGTH
            else MISSING_HASH
        )

    if not rows:
        result = ([], np.zeros((0, 0), dtype=np.float32), np.zeros((0, 0), dtype=np.float32), None, [])
        _CACHE.clear()
        _CACHE[key] = result
        return result

    matrix = np.asarray(vectors, dtype=np.float32)
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    matrix = matrix / np.where(norms == 0, 1, norms)
    centre_matrix = np.asarray(centre_vectors, dtype=np.float32)
    centre_norms = np.linalg.norm(centre_matrix, axis=1, keepdims=True)
    centre_matrix = centre_matrix / np.where(centre_norms == 0, 1, centre_norms)
    hashes = np.asarray(hash_values, dtype=np.uint64)
    result = (rows, matrix, centre_matrix, hashes, tile_banks)
    _CACHE.clear()
    _CACHE[key] = result
    return result


def _hash_distances(bits, hashes: np.ndarray) -> np.ndarray:
    """Hamming distance between one 64-bit query hash and a vector of stored hashes."""
    packed = np.packbits(np.asarray(bits, dtype=bool).astype("uint8")).tobytes()
    query = np.uint64(int.from_bytes(packed, "big"))
    stored = hashes.astype(np.uint64)
    xor = np.bitwise_xor(stored, np.uint64(query))
    if hasattr(np, "bitwise_count"):
        distances = np.bitwise_count(xor)
    else:  # numpy < 2.0
        distances = np.unpackbits(xor.view(np.uint8).reshape(-1, 8), axis=1).sum(axis=1)
    distances = np.asarray(distances, dtype=np.int16)
    distances[hashes == np.uint64(MISSING_HASH)] = 64  # no hash stored: never "the same image"
    return distances
