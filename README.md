# Appliance Power Prediction

Appliance Power Prediction: predicting household appliance energy use (Wh per 10 minutes) from sensor, weather and time data. This is my Machine Learning course project, framed as a regression task, with seven Jupyter notebooks and a standalone Django web application.

## Key Results

The final model is a Ridge regression pipeline (`StandardScaler` + `Ridge`, `alpha = 3162.28`) using 49 inputs (25 sensor/weather columns, 23 hour-of-day columns `h_1` to `h_23`, and `is_weekend`), trained on the first 15,788 rows and evaluated on the time-ordered test set (the last 3,947 rows, 30 Apr to 27 May 2016).

| Model | Inputs | Test R² | Test RMSE (Wh) | Test MAE (Wh) |
| --- | --- | --- | --- | --- |
| Ridge regression (final model) | 49 | 0.144 | 84.25 | 48.59 |
| Dummy (predict training mean) | 0 | 0.000 | 91.05 | 52.68 |

A tuned random forest scored R² 0.601 on a random split of rows, 0.001 when whole days were held out, and -0.559 on the later period. Ridge scored 0.227, 0.226, and 0.144 on the same three tests. Because a random split gives a misleading score on this time series, I selected the final model using a rule fixed beforehand: lowest time-ordered cross-validation RMSE on the training rows only (94.07 Wh vs 95.36 Wh for the tuned random forest). Honestly, the model explains about 14% of the variation on unseen later data, follows the typical daily load, and does not predict short spikes.

## Figures

![Time patterns of appliance energy consumption](energy-prediction-ml/artifacts/figures/02_time_patterns.png)
*Time of day is the strongest signal, with morning and evening peaks and lower night usage.*

![PCA scree and cumulative variance plot](energy-prediction-ml/artifacts/figures/05_pca_scree.png)
*PCA scree and cumulative variance plot showing that 11 principal components retain 95% of sensor variance.*

![Model comparison on random and chronological splits](energy-prediction-ml/artifacts/figures/07_model_comparison.png)
*Comparison of test R² across all models under random and time-ordered (chronological) splits.*

![Leakage test across three splitting methods](energy-prediction-ml/artifacts/figures/07_leakage_test.png)
*Leakage test comparing tuned Random Forest and Ridge across random rows, whole days held out, and future time-ordered rows.*

## Repository Structure

```text
.
├── .gitignore
├── README.md
├── setup_project.py
├── energy-prediction-ml/
│   ├── .gitignore
│   ├── README.md
│   ├── requirements.txt
│   ├── artifacts/        # Saved figures, metric CSV tables, and trained .joblib models
│   ├── data/             # Raw UCI dataset and cleaned/featured CSV splits
│   ├── notebooks/        # Seven ordered Jupyter notebooks (01 to 07)
│   ├── reports/          # Reports directory placeholder
│   └── src/              # Shared path configuration and helper functions
└── energy-webapp/
    ├── .env.example
    ├── .gitignore
    ├── HANDOFF.md
    ├── PROGRESS.md
    ├── README.md
    ├── VALIDATION_LOG.md
    ├── manage.py
    ├── pytest.ini
    ├── requirements.txt
    ├── requirements-dev.txt
    ├── predictor/        # Django app for validation, feature transform, prediction, UI, and tests
    ├── scripts/          # PowerShell scripts to setup, start, stop, and test the web app
    ├── tools/            # Asset exporter (reads ML folder) and browser verification suite
    └── webapp/           # Django settings, root URLs, WSGI, and ASGI entrypoints
```

## Notebooks

| # | Notebook | Purpose | Main Result |
| --- | --- | --- | --- |
| 01 | [01_audit_and_cleaning.ipynb](energy-prediction-ml/notebooks/01_audit_and_cleaning.ipynb) | Audit and cleaning | Data is clean (19,735 rows, 0 missing values); `rv1` and `rv2` are identical. |
| 02 | [02_eda_and_preprocessing.ipynb](energy-prediction-ml/notebooks/02_eda_and_preprocessing.ipynb) | EDA and preprocessing | Time of day is the strongest signal; `month` dropped. |
| 03 | [03_baseline_linear_regression.ipynb](energy-prediction-ml/notebooks/03_baseline_linear_regression.ipynb) | Baseline linear regression | OLS R² 0.169 (random), 0.092 (time-ordered). |
| 04 | [04_feature_engineering_and_regularization.ipynb](energy-prediction-ml/notebooks/04_feature_engineering_and_regularization.ipynb) | Feature engineering and regularisation | Ridge with hour columns R² 0.228 (random), 0.144 (time-ordered). |
| 05 | [05_kmeans_and_pca.ipynb](energy-prediction-ml/notebooks/05_kmeans_and_pca.ipynb) | K-Means and PCA | 11 components keep 95% variance; clusters correspond to weather types. |
| 06 | [06_tree_models_and_tuning.ipynb](energy-prediction-ml/notebooks/06_tree_models_and_tuning.ipynb) | Tree models and tuning | `GridSearchCV`; tuned random forest R² 0.601 (random), -0.559 (time-ordered). |
| 07 | [07_model_comparison_and_final_model.ipynb](energy-prediction-ml/notebooks/07_model_comparison_and_final_model.ipynb) | Model comparison and final model | Leakage test, model selection by time-ordered CV RMSE, saved final model. |

## Dataset

This project uses the UCI Appliances Energy Prediction dataset: 19,735 rows and 29 columns recorded at 10-minute intervals from `2016-01-11 17:00` to `2016-05-27 18:00` in one house in Belgium, with target `Appliances` in Wh. The raw CSV is included at [`energy-prediction-ml/data/raw/energydata_complete.csv`](energy-prediction-ml/data/raw/energydata_complete.csv). Note that the random columns `rv1` and `rv2` are identical in the copy I used.

Citation: Candanedo, L. M., Feldheim, V. and Deramaix, D. (2017). Data driven prediction models of energy use of appliances in a low-energy house. *Energy and Buildings*, 140, 81-97.

## How to Run the Notebooks

Run these commands in Windows PowerShell from `energy-prediction-ml`:

```powershell
cd energy-prediction-ml
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Then open and run the notebooks in order (`01` to `07`) in VS Code or Jupyter (`jupyter notebook`). Note: results were produced with Python 3.14.7, scikit-learn 1.9.1, pandas 3.1.1, numpy 2.5.5, scipy 1.18.1, and joblib 1.6.0; the saved `.joblib` models need the same scikit-learn version to load.

## How to Run the Web App

Keep `energy-prediction-ml` and `energy-webapp` side by side in the same parent folder because `tools\export_assets.py` reads the trained model and artifacts from `..\energy-prediction-ml`. Detailed instructions are in [energy-webapp/README.md](energy-webapp/README.md) and [energy-webapp/HANDOFF.md](energy-webapp/HANDOFF.md).

Run these commands in Windows PowerShell from `energy-webapp`:

```powershell
cd energy-webapp

# 1. Automated setup (creates venv, installs packages, exports assets, collects static files)
powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1

# 2. Create .env from .env.example if missing (required when DEBUG=False)
if (-not (Test-Path ".env")) { Copy-Item ".env.example" ".env" }

# 3. Run the automated test suite (Django test runner + pytest)
powershell -ExecutionPolicy Bypass -File .\scripts\test.ps1

# 4. Start background production server (Waitress)
powershell -ExecutionPolicy Bypass -File .\scripts\start.ps1
```

Open `http://127.0.0.1:8000/` in a browser. To stop the server:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\stop.ps1
```

## Web App Summary

The Django application accepts an uploaded CSV file, validates column names and physical sensor bounds (offering column typo hints and skipping invalid rows safely), computes the 49 features, runs Ridge inference, renders interactive diagnostic charts, compares accuracy against the Dummy baseline when actual `Appliances` values are present, shows per-row feature explanations, lets you download results as CSV, and provides template and sample CSV downloads.

- **Tech stack:** Python 3.14.7, Django 6.1.3, plain HTML/CSS/JavaScript, Chart.js 4.4.1, WhiteNoise 6.12.0, and Waitress 3.0.2.
- **Notebook parity:** Predictions match the notebooks exactly (`max_diff = 0.0`, reproducing R² 0.1436, RMSE 84.25 Wh, and MAE 48.59 Wh on `sample_test_period.csv`).

## About `setup_project.py`

[`setup_project.py`](setup_project.py) is the script I used at the start to create the folder skeleton of `energy-prediction-ml`; it does not need to be run again.

## Limitations

- Covers 4.5 months of readings from a single house.
- The test period (late April to May 2016) is warmer than the training period.
- Evaluated on a single time-ordered test window.
- `lights` is a separate sub-meter in the same house rather than an external weather variable.
- Short appliance run spikes are not predicted; the model tracks typical daily base load.
- Boosting models (such as GradientBoosting and XGBoost) were not tested.

## Author and Course

Mayank (GitHub: [Mayank99j](https://github.com/Mayank99j)), Machine Learning course project.
