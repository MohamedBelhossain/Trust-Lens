"""Default paths and reproducibility settings for the Person 2 module."""

from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
DATA_DIR = PACKAGE_DIR / "data"
MODEL_DIR = PACKAGE_DIR / "models"
REPORT_DIR = PACKAGE_DIR / "reports"
RANDOM_STATE = 42
DEFAULT_MODEL_PATH = MODEL_DIR / "fraud_classifier_v1.joblib"
DEFAULT_PRICE_MODEL_PATH = MODEL_DIR / "price_anomaly_v1.joblib"
