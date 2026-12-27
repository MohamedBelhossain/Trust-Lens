"""Pretrained MobileNetV2 image embeddings and catalog ranking."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import BinaryIO

import numpy as np
from PIL import Image, ImageOps


class VisualModelUnavailable(RuntimeError):
    """Raised when the pretrained feature extractor cannot be loaded."""


@lru_cache(maxsize=1)
def _model_and_transform():
    try:
        import torch
        from torch import nn
        from torchvision.models import MobileNet_V2_Weights, mobilenet_v2
    except Exception as exc:
        raise VisualModelUnavailable("Install the CBIR requirements (torch and torchvision) to enable visual search.") from exc
    try:
        weights = MobileNet_V2_Weights.DEFAULT
        model = mobilenet_v2(weights=weights)
        model.classifier = nn.Identity()  # 1,280-D penultimate feature vector, no ImageNet class head.
        model.eval()
        return torch, model, weights.transforms()
    except Exception as exc:
        raise VisualModelUnavailable("The pretrained MobileNetV2 weights could not be loaded. Check the model cache or network access.") from exc


def extract_feature_vector(source: str | Path | BinaryIO) -> list[float]:
    """Decode, normalize and embed one image with pretrained MobileNetV2."""
    torch, model, transform = _model_and_transform()
    try:
        if hasattr(source, "seek"):
            source.seek(0)
        with Image.open(source) as opened:
            image = ImageOps.exif_transpose(opened).convert("RGB")
            image.load()
            if image.width * image.height > 40_000_000:
                raise ValueError("Image dimensions are too large; use an image below 40 megapixels.")
        tensor = transform(image).unsqueeze(0)
        with torch.inference_mode():
            vector = model(tensor).squeeze(0).float().cpu().numpy()
        norm = float(np.linalg.norm(vector))
        if not np.isfinite(norm) or norm == 0:
            raise ValueError("The image did not produce a usable visual feature vector.")
        return (vector / norm).astype(np.float32).tolist()
    except (OSError, Image.DecompressionBombError, ValueError) as exc:
        raise ValueError("Upload a readable product image.") from exc


def cosine_similarity(first: list[float], second: list[float]) -> float:
    left = np.asarray(first, dtype=np.float32)
    right = np.asarray(second, dtype=np.float32)
    if left.shape != right.shape or left.ndim != 1 or not left.size:
        raise ValueError("Catalog and query feature vectors do not match.")
    return float(np.clip(np.dot(left, right), -1.0, 1.0))


def clear_visual_model_cache() -> None:
    _model_and_transform.cache_clear()
