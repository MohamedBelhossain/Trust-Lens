"""Safe image loading and normalization helpers."""

from __future__ import annotations

import warnings
from pathlib import Path
from typing import BinaryIO

from PIL import Image, ImageOps, UnidentifiedImageError

ImageSource = str | Path | Image.Image | BinaryIO


def load_image(source: ImageSource) -> Image.Image:
    """Open a path, file object, or Pillow image and return an RGB copy.

    The copy detaches it from any open file handle. EXIF orientation is applied
    before conversion so camera images compare as they are normally displayed.
    """
    try:
        if not isinstance(source, (str, Path, Image.Image)) and hasattr(source, "seek"):
            source.seek(0)
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            image = source.copy() if isinstance(source, Image.Image) else Image.open(source)
        image = ImageOps.exif_transpose(image)
        image.load()
        if image.width < 1 or image.height < 1:
            raise ValueError("Image dimensions must be positive.")
        return image.convert("RGB")
    except (UnidentifiedImageError, OSError, Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise ValueError("Could not read a valid image.") from exc


def preprocess_image(source: ImageSource, *, size: int = 256) -> Image.Image:
    """Load and center-crop an image to a consistent square RGB image."""
    if size < 1:
        raise ValueError("size must be positive")
    return ImageOps.fit(load_image(source), (size, size), method=Image.Resampling.LANCZOS)
