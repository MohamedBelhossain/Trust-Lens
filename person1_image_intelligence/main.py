"""Command-line entry point for Person 1 image similarity analysis."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

from .config import SIMILARITY_THRESHOLD
from .src.image_reuse_detector import detect_image_reuse


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Compare a product image with local reference images")
    parser.add_argument("image", type=Path, help="query image path")
    parser.add_argument("references", nargs="*", type=Path, help="reference image paths")
    parser.add_argument("--threshold", type=float, default=SIMILARITY_THRESHOLD)
    parser.add_argument("--output", type=Path, help="optional JSON output path")
    return parser


def analyze_image(image: Any, references=(), *, threshold: float = SIMILARITY_THRESHOLD) -> dict[str, Any]:
    """Callable analysis entry point used by the API and other project modules."""
    return detect_image_reuse(image, references, threshold=threshold)


def main(argv: list[str] | None = None) -> int:
    args = _parser().parse_args(argv)
    result = analyze_image(args.image, args.references, threshold=args.threshold)
    output = json.dumps(result, indent=2)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(output + "\n", encoding="utf-8")
    else:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
