"""
Configuration service for energy-webapp.
Loads predictor/assets/app_config.json once and provides helper accessors.
Pure Python, no Django imports.
"""
from pathlib import Path
import json

_APP_CONFIG = None
ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
CONFIG_PATH = ASSETS_DIR / "app_config.json"


def get_app_config():
    """Load and return app_config.json (cached in memory)."""
    global _APP_CONFIG
    if _APP_CONFIG is None:
        if not CONFIG_PATH.exists():
            raise FileNotFoundError(f"Configuration file not found: {CONFIG_PATH}")
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            _APP_CONFIG = json.load(f)
    return _APP_CONFIG


def get_features():
    """Return the list of 49 model feature names."""
    return get_app_config()["features"]


def get_base_columns():
    """Return the 25 base sensor and weather column names."""
    return get_app_config()["base_columns"]


def get_contract_columns():
    """Return contract column names (date, 25 base columns, Appliances)."""
    return get_app_config()["contract_columns"]


def get_training_ranges():
    """Return training min and max for base columns."""
    return get_app_config()["training_ranges"]


def get_training_mean():
    """Return the training set target mean for Appliances."""
    return float(get_app_config()["training_mean"])


def get_reference_metrics():
    """Return reference model and dummy metrics."""
    return get_app_config()["reference_metrics"]
