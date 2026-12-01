from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

RAW_DATA       = ROOT / "data" / "raw" / "energydata_complete.csv"
CLEAN_DATA     = ROOT / "data" / "processed" / "cleaned_data.csv"
FEATURED_DATA  = ROOT / "data" / "processed" / "featured_data.csv"

FIG_DIR   = ROOT / "artifacts" / "figures"
TABLE_DIR = ROOT / "artifacts" / "tables"
MODEL_DIR = ROOT / "artifacts" / "models"

RANDOM_STATE = 42
TARGET = "Appliances"
PREPROCESSED_DATA = ROOT / "data" / "processed" / "preprocessed_data.csv"
TEST_SIZE = 0.2

BASE_FEATURES = (
    ["lights"]
    + [f"T{i}" for i in range(1, 10)]
    + [f"RH_{i}" for i in range(1, 10)]
    + ["T_out", "Press_mm_hg", "RH_out", "Windspeed", "Visibility", "Tdewpoint"]
)  # 25 original features