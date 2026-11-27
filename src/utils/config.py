
from pathlib import Path

# Project root directory
BASE_DIR = Path(__file__).resolve().parents[2]

# Dataset directories
DATA_DIR = BASE_DIR / "data"
RAW_DATA_DIR = DATA_DIR / "raw"
PROCESSED_DATA_DIR = DATA_DIR / "processed"

# Original dataset
DATASET_PATH = RAW_DATA_DIR / "df_final.csv"
DESCRIPTION_PATH = RAW_DATA_DIR / "power.txt"

# Output directories
MODEL_DIR = BASE_DIR / "models"
OUTPUT_DIR = BASE_DIR / "outputs"

# Create required directories if missing
for directory in [
    PROCESSED_DATA_DIR,
    MODEL_DIR,
    OUTPUT_DIR
]:
    directory.mkdir(parents=True, exist_ok=True)

PROJECT_NAME = "AI-Powered Smart Energy Forecasting and Optimization Platform"

TARGET_COLUMN = "POWER_DEMAND"
DATE_COLUMN = "DATE"
