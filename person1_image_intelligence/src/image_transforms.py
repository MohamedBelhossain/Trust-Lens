"""The transformations the retrieval benchmark applies to a catalogue photo.

Each function takes a PIL image and returns a new one. They are deliberately plain
and deterministic so a benchmark run can be repeated exactly, and they model what a
listing that reuses someone else's photo actually does to it: downscale and
recompress it, crop it, rotate it slightly, mirror it, desaturate it, or paste it
onto a different background.
"""

from __future__ import annotations

from io import BytesIO

from PIL import Image, ImageOps


def resize_jpeg(image: Image.Image, scale: float = 0.5, quality: int = 70) -> Image.Image:
    """Downscale, then recompress as JPEG."""
    small = image.resize((max(32, int(image.width * scale)), max(32, int(image.height * scale))))
    buffer = BytesIO()
    small.save(buffer, format="JPEG", quality=quality)
    buffer.seek(0)
    return Image.open(buffer).convert("RGB")


def corner_crop(image: Image.Image, keep: float = 0.8) -> Image.Image:
    """Keep the top-left ``keep`` fraction of the image."""
    return image.crop((0, 0, max(16, int(image.width * keep)), max(16, int(image.height * keep))))


def centre_crop(image: Image.Image, keep: float = 0.7) -> Image.Image:
    """Keep the middle ``keep`` fraction, dropping an equal border on every side."""
    margin_x = int(image.width * (1 - keep) / 2)
    margin_y = int(image.height * (1 - keep) / 2)
    return image.crop((margin_x, margin_y, image.width - margin_x, image.height - margin_y))


def rotate(image: Image.Image, degrees: float = 5.0) -> Image.Image:
    """Rotate on an expanded white canvas, as a phone screenshot of a photo would."""
    return image.rotate(degrees, expand=True, fillcolor=(255, 255, 255))


def mirror(image: Image.Image) -> Image.Image:
    return ImageOps.mirror(image)


def grayscale(image: Image.Image) -> Image.Image:
    """Desaturate, keeping three channels so the model sees the same shape."""
    return image.convert("L").convert("RGB")


def composite_background(image: Image.Image, background: Image.Image, scale: float = 0.65) -> Image.Image:
    """Paste the photo at ``scale`` onto another photograph, as a faked listing would."""
    canvas = background.convert("RGB").resize((max(64, image.width), max(64, image.height)))
    inner = image.resize((max(16, int(image.width * scale)), max(16, int(image.height * scale))))
    offset = ((canvas.width - inner.width) // 2, (canvas.height - inner.height) // 2)
    canvas.paste(inner, offset)
    return canvas


TRANSFORMS = {
    "resize": "half size, then JPEG quality 70",
    "corner_crop": "keep the top-left 80% x 80%",
    "centre_crop": "keep the middle 70% x 70%",
    "rotate": "rotate 5 degrees, white fill",
    "mirror": "horizontal mirror",
    "grayscale": "desaturated to luminance, three channels",
    "composite": "pasted at 65% onto a different photograph",
}
