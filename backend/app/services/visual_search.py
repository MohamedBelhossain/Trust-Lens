"""Pretrained MobileNetV2 image embeddings and catalog ranking."""
from __future__ import annotations

import os
import threading
from functools import lru_cache
from pathlib import Path
from typing import BinaryIO

import numpy as np
from PIL import Image, ImageOps


class VisualModelUnavailable(RuntimeError):
    """Raised when the pretrained feature extractor cannot be loaded."""


#: Embedding models this project can produce. The default is chosen by
#: notebooks/compare_embedding_models.ipynb; see docs/REPORT.md for the numbers.
EMBEDDING_MODELS = {
    "mobilenet_v2": {"dimensions": 1280, "input": 224},
    "resnet50": {"dimensions": 2048, "input": 224},
}
DEFAULT_EMBEDDING_MODEL = os.getenv("TRUSTLENS_EMBEDDING_MODEL", "mobilenet_v2")


def embedding_model_name(name: str | None = None) -> str:
    chosen = (name or DEFAULT_EMBEDDING_MODEL or "mobilenet_v2").strip().lower()
    if chosen not in EMBEDDING_MODELS:
        raise ValueError(f"Unknown embedding model: {chosen}")
    return chosen


#: One inference at a time per process. PyTorch already uses every core inside one
#: forward pass, so letting several uploads run their own pass at once multiplies the
#: memory and makes each one slower: measured with four concurrent uploads, peak RSS
#: went from 128 MB to 498 MB against a 500 MB ceiling and each search took 850 ms
#: instead of 50 ms. Serialising the forward pass keeps the process inside its budget.
_INFERENCE_LOCK = threading.Semaphore(1)


@lru_cache(maxsize=2)
def _model_and_transform(model_name: str = "mobilenet_v2"):
    """Load a pretrained backbone with its own preprocessing, once per process."""
    try:
        import torch
        from torch import nn
    except Exception as exc:
        raise VisualModelUnavailable("Install the CBIR requirements (torch and torchvision) to enable visual search.") from exc
    try:
        if model_name == "resnet50":
            from torchvision.models import ResNet50_Weights, resnet50

            weights = ResNet50_Weights.DEFAULT
            model = resnet50(weights=weights)
            model.fc = nn.Identity()  # 2,048-D pooled features, no ImageNet class head.
            transform = weights.transforms()  # 224x224 resize, crop and ImageNet normalisation
        else:
            from torchvision.models import MobileNet_V2_Weights, mobilenet_v2

            weights = MobileNet_V2_Weights.DEFAULT
            model = mobilenet_v2(weights=weights)
            model.classifier = nn.Identity()  # 1,280-D penultimate feature vector, no ImageNet class head.
            transform = weights.transforms()
        model.eval()
        # One intra-op thread: a forward pass on one image is small, and letting every
        # upload fan out over all cores costs more memory per request than it saves in
        # time once two uploads overlap.
        try:
            torch.set_num_threads(1)
        except Exception:  # pragma: no cover - older torch builds
            pass
        return torch, model, transform
    except Exception as exc:
        raise VisualModelUnavailable(
            f"The pretrained {model_name} weights could not be loaded. Check the model cache or network access."
        ) from exc


def extract_feature_vector(source: str | Path | BinaryIO, model_name: str | None = None) -> list[float]:
    """Decode, normalise and embed one image with the selected pretrained CNN."""
    chosen = embedding_model_name(model_name)
    torch, model, transform = _model_and_transform(chosen)
    try:
        if hasattr(source, "seek"):
            source.seek(0)
        with Image.open(source) as opened:
            image = ImageOps.exif_transpose(opened).convert("RGB")
            image.load()
            if image.width * image.height > 40_000_000:
                raise ValueError("Image dimensions are too large; use an image below 40 megapixels.")
        tensor = transform(image).unsqueeze(0)
        with _INFERENCE_LOCK, torch.inference_mode():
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
