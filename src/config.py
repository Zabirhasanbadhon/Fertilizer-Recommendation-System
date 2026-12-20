"""Central configuration for the Fertilizer Recommendation System.

All paths are built with ``pathlib`` relative to the project root, so the
project works on any machine (Windows, macOS, Linux) without edits.

DATASET PATH CONFIGURATION
--------------------------
By default the dataset is expected at ``dataset/fertilizer_dataset.csv``.
To use a different file, either rename/move your CSV to that location or set
the environment variable ``FERTILIZER_DATASET_PATH`` before starting the app
(PowerShell example: ``$env:FERTILIZER_DATASET_PATH = "D:\\data\\my.csv"``).
"""
from __future__ import annotations

import os
from pathlib import Path

APP_NAME = "🌱 Fertilizer Recommendation System"
APP_VERSION = "1.0.0"

BASE_DIR = Path(__file__).resolve().parent.parent

DATASET_DIR = BASE_DIR / "dataset"
DATASET_PATH = Path(
    os.environ.get("FERTILIZER_DATASET_PATH", DATASET_DIR / "fertilizer_dataset.csv")
)
MODELS_DIR = BASE_DIR / "models"
MODEL_PATH = MODELS_DIR / "fertilizer_model.pkl"
METRICS_PATH = MODELS_DIR / "model_metrics.json"
DATABASE_DIR = BASE_DIR / "database"
DB_PATH = DATABASE_DIR / "fertilizer_history.db"
REPORTS_DIR = BASE_DIR / "reports"
LOGS_DIR = BASE_DIR / "logs"
LOG_PATH = LOGS_DIR / "app.log"
ASSETS_DIR = BASE_DIR / "assets"
ICON_PATH = ASSETS_DIR / "icon.png"

RANDOM_STATE = 42
TEST_SIZE = 0.2
MIN_DATASET_ROWS = 20

# Canonical column names used everywhere in the code base.
NUMERIC_FEATURES = ["Temperature", "Humidity", "Moisture", "Nitrogen", "Phosphorus", "Potassium"]
CATEGORICAL_FEATURES = ["Soil Type", "Crop Type"]
FEATURES = NUMERIC_FEATURES + CATEGORICAL_FEATURES
TARGET = "Fertilizer Name"
REQUIRED_COLUMNS = FEATURES + [TARGET]

# Different public copies of the dataset spell columns differently (the Kaggle
# file uses "Temparature" and "Phosphorous").  Keys are canonical names; values
# are accepted spellings (matched ignoring case, spaces and punctuation).
COLUMN_ALIASES = {
    "Temperature": ["Temperature", "Temparature", "Temp"],
    "Humidity": ["Humidity"],
    "Moisture": ["Moisture", "Soil Moisture"],
    "Soil Type": ["Soil Type", "Soil_Type", "Soil"],
    "Crop Type": ["Crop Type", "Crop_Type", "Crop"],
    "Nitrogen": ["Nitrogen", "N"],
    "Phosphorus": ["Phosphorus", "Phosphorous", "P"],
    "Potassium": ["Potassium", "K"],
    "Fertilizer Name": ["Fertilizer Name", "Fertilizer", "Fertiliser", "Fertilizer_Name"],
}

FIELD_LABELS = {
    "Temperature": "Temperature",
    "Humidity": "Humidity",
    "Moisture": "Soil moisture",
    "Soil Type": "Soil type",
    "Crop Type": "Crop type",
    "Nitrogen": "Nitrogen (N)",
    "Phosphorus": "Phosphorus (P)",
    "Potassium": "Potassium (K)",
}

# The dataset does not document NPK units, so we do not invent any.
FIELD_UNITS = {
    "Temperature": "°C",
    "Humidity": "%",
    "Moisture": "%",
    "Nitrogen": "dataset units",
    "Phosphorus": "dataset units",
    "Potassium": "dataset units",
}

# Hard physical limits (percentages cannot be negative or above 100).
PHYSICAL_LIMITS = {"Humidity": (0.0, 100.0), "Moisture": (0.0, 100.0)}

DISCLAIMER = (
    "This application is an agricultural decision-support tool. Its output is a "
    "machine-learning prediction learned from a public dataset; it is not a "
    "guarantee of crop yield or fertilizer effectiveness and it does not give "
    "application rates. Always verify recommendations against local soil-test "
    "results and qualified agricultural guidance (for example your local "
    "Department of Agricultural Extension office)."
)
