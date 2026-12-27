"""TRUSTLENS image similarity and reuse detection package."""


def analyze_image(*args, **kwargs):
    """Analyze an image without importing the CLI module during package load."""
    from .main import analyze_image as run_analysis

    return run_analysis(*args, **kwargs)

__all__ = ["analyze_image"]
