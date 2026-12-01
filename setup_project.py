import json
from pathlib import Path

ROOT = Path("energy-prediction-ml")

folders = [
    "data/raw", "data/processed",
    "notebooks",
    "artifacts/figures", "artifacts/tables", "artifacts/models",
    "src", "reports",
]

notebooks = [
    "01_audit_and_cleaning",
    "02_eda_and_preprocessing",
    "03_baseline_linear_regression",
    "04_feature_engineering_and_regularization",
    "05_kmeans_and_pca",
    "06_tree_models_and_tuning",
    "07_model_comparison_and_final_model",
]

setup_cell = (
    "import sys\n"
    "sys.path.append('..')\n"
    "import pandas as pd, numpy as np\n"
    "import matplotlib.pyplot as plt, seaborn as sns\n"
    "from src.config import *\n"
)

def make_notebook(title):
    return {
        "cells": [
            {"cell_type": "markdown", "metadata": {}, "source": [f"# {title}"]},
            {"cell_type": "code", "execution_count": None, "metadata": {},
             "outputs": [], "source": [setup_cell]},
        ],
        "metadata": {"kernelspec": {"display_name": "Python 3",
                                    "language": "python", "name": "python3"}},
        "nbformat": 4, "nbformat_minor": 5,
    }

config = '''from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

RAW_DATA       = ROOT / "data" / "raw" / "energydata_complete.csv"
CLEAN_DATA     = ROOT / "data" / "processed" / "cleaned_data.csv"
FEATURED_DATA  = ROOT / "data" / "processed" / "featured_data.csv"

FIG_DIR   = ROOT / "artifacts" / "figures"
TABLE_DIR = ROOT / "artifacts" / "tables"
MODEL_DIR = ROOT / "artifacts" / "models"

RANDOM_STATE = 42
TARGET = "Appliances"
'''

requirements = """numpy
pandas
matplotlib
seaborn
scikit-learn
scipy
statsmodels
joblib
jupyter
ipykernel
"""

gitignore = """venv/
.venv/
__pycache__/
.ipynb_checkpoints/
.DS_Store
"""

readme = """# Predicting Household Appliance Energy Consumption

## Setup
1. Create and activate a virtual environment
2. pip install -r requirements.txt
3. Place energydata_complete.csv in data/raw/
4. Run notebooks in order (01 to 07)

## Dataset
UCI Appliances Energy Prediction dataset (19,735 rows, 10-minute interval).
"""

for f in folders:
    (ROOT / f).mkdir(parents=True, exist_ok=True)

for nb in notebooks:
    path = ROOT / "notebooks" / f"{nb}.ipynb"
    if not path.exists():
        path.write_text(json.dumps(make_notebook(nb.replace("_", " ").title()), indent=1))

(ROOT / "src" / "__init__.py").write_text("")
(ROOT / "src" / "config.py").write_text(config)
(ROOT / "requirements.txt").write_text(requirements)
(ROOT / ".gitignore").write_text(gitignore)
(ROOT / "README.md").write_text(readme)

for keep in ["data/raw", "data/processed", "artifacts/figures",
             "artifacts/tables", "artifacts/models", "reports"]:
    (ROOT / keep / ".gitkeep").touch()

print("Project created at:", ROOT.resolve())