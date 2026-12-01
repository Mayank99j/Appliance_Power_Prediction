"""
Export assets from energy-prediction-ml into energy-webapp.
This is the ONLY script allowed to read from energy-prediction-ml.
After running this script, energy-webapp can run independently.
"""
import sys
import os
import shutil
import json
import argparse
from pathlib import Path
import joblib
import pandas as pd
import numpy as np
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error

BASE_COLUMNS = [
    "lights",
    "T1", "T2", "T3", "T4", "T5", "T6", "T7", "T8", "T9",
    "RH_1", "RH_2", "RH_3", "RH_4", "RH_5", "RH_6", "RH_7", "RH_8", "RH_9",
    "T_out", "Press_mm_hg", "RH_out", "Windspeed", "Visibility", "Tdewpoint"
]

CONTRACT_COLUMNS = ["date"] + BASE_COLUMNS + ["Appliances"]

FIGURE_FILES = [
    ("02_target_distribution.png", "Right-skewed target distribution showing typical base load around 50 Wh with heavy usage spikes reaching 1080 Wh."),
    ("02_time_patterns.png", "Diurnal energy profile by hour of day and day of week, highlighting morning and evening appliance consumption peaks."),
    ("02_corr_heatmap.png", "Correlation matrix across sensor readings showing strong collinearity among indoor temperature measurements."),
    ("03_baseline_diagnostics.png", "Diagnostic residual plots for baseline linear regression revealing persistent autocorrelation and heteroskedasticity."),
    ("04_harmonics_check.png", "Fourier harmonic analysis comparing continuous trigonometric hour cycles with discrete one-hot encodings."),
    ("05_pca_scree.png", "Scree plot of cumulative explained variance, showing 4 principal components account for over 95% of sensor variance."),
    ("05_kmeans_clusters.png", "K-Means cluster profiles mapping household thermal microclimates across distinct operating states."),
    ("07_model_comparison.png", "Comparison of cross-validation and test RMSE across candidate models under random vs chronological splitting."),
    ("07_leakage_test.png", "Leakage test demonstrating severe performance degradation when moving from random shuffled splits to chronological splits."),
    ("07_final_model_plots.png", "Final Ridge regression diagnostic plots: actual vs predicted timeseries, residual distribution, and hour coefficients.")
]

COLUMN_DEFINITIONS = {
    "date": {
        "meaning": "Timestamp of 10-minute sensor observation window",
        "unit": "YYYY-MM-DD HH:MM:SS",
        "required": True
    },
    "lights": {
        "meaning": "Sub-metered energy consumption of light fixtures throughout the house",
        "unit": "Wh",
        "required": True
    },
    "T1": {"meaning": "Kitchen temperature", "unit": "°C", "required": True},
    "T2": {"meaning": "Living room temperature", "unit": "°C", "required": True},
    "T3": {"meaning": "Laundry room temperature", "unit": "°C", "required": True},
    "T4": {"meaning": "Office room temperature", "unit": "°C", "required": True},
    "T5": {"meaning": "Bathroom temperature", "unit": "°C", "required": True},
    "T6": {"meaning": "Outside building temperature (north side)", "unit": "°C", "required": True},
    "T7": {"meaning": "Ironing room temperature", "unit": "°C", "required": True},
    "T8": {"meaning": "Teenager room temperature", "unit": "°C", "required": True},
    "T9": {"meaning": "Parents room temperature", "unit": "°C", "required": True},
    "RH_1": {"meaning": "Kitchen relative humidity", "unit": "%", "required": True},
    "RH_2": {"meaning": "Living room relative humidity", "unit": "%", "required": True},
    "RH_3": {"meaning": "Laundry room relative humidity", "unit": "%", "required": True},
    "RH_4": {"meaning": "Office room relative humidity", "unit": "%", "required": True},
    "RH_5": {"meaning": "Bathroom relative humidity", "unit": "%", "required": True},
    "RH_6": {"meaning": "Outside building relative humidity (north side)", "unit": "%", "required": True},
    "RH_7": {"meaning": "Ironing room relative humidity", "unit": "%", "required": True},
    "RH_8": {"meaning": "Teenager room relative humidity", "unit": "%", "required": True},
    "RH_9": {"meaning": "Parents room relative humidity", "unit": "%", "required": True},
    "T_out": {"meaning": "Exterior ambient temperature (Chievres weather station)", "unit": "°C", "required": True},
    "Press_mm_hg": {"meaning": "Barometric pressure (Chievres weather station)", "unit": "mm Hg", "required": True},
    "RH_out": {"meaning": "Exterior relative humidity (Chievres weather station)", "unit": "%", "required": True},
    "Windspeed": {"meaning": "Wind speed (Chievres weather station)", "unit": "m/s", "required": True},
    "Visibility": {"meaning": "Visual visibility range (Chievres weather station)", "unit": "km", "required": True},
    "Tdewpoint": {"meaning": "Dew point temperature (Chievres weather station)", "unit": "°C", "required": True},
    "Appliances": {
        "meaning": "Total household appliances energy consumption (actual target)",
        "unit": "Wh",
        "required": False
    }
}


def parse_args():
    parser = argparse.ArgumentParser(description="Export ML assets to webapp")
    parser.add_argument(
        "--ml-root",
        type=str,
        default=str(Path(__file__).resolve().parent.parent.parent / "energy-prediction-ml"),
        help="Path to read-only energy-prediction-ml repository"
    )
    return parser.parse_args()


def main():
    args = parse_args()
    ml_root = Path(args.ml_root).resolve()
    webapp_root = Path(__file__).resolve().parent.parent
    assets_dir = webapp_root / "predictor" / "assets"
    img_dir = webapp_root / "predictor" / "static" / "predictor" / "img"

    assets_dir.mkdir(parents=True, exist_ok=True)
    img_dir.mkdir(parents=True, exist_ok=True)

    print(f"Reading ML artifacts from: {ml_root}")
    print(f"Writing webapp assets to: {assets_dir}")

    # 1. Verify and copy/save final_model.joblib
    model_src = ml_root / "artifacts" / "models" / "07_final_model.joblib"
    if not model_src.exists():
        raise FileNotFoundError(f"Model source not found: {model_src}")

    bundle = joblib.load(model_src)
    assert "name" in bundle and "model" in bundle and "features" in bundle, "Invalid bundle structure"

    # 2. Assert features equal F2_hour_onehot in 04_feature_sets.json
    fsets_src = ml_root / "artifacts" / "tables" / "04_feature_sets.json"
    with open(fsets_src, "r") as f:
        fsets = json.load(f)

    f2_features = fsets["F2_hour_onehot"]
    assert bundle["features"] == f2_features, (
        f"Model features do not match F2_hour_onehot! {bundle['features']} != {f2_features}"
    )
    print(f"Verified 49 features match F2_hour_onehot exactly.")

    # Save final model
    target_model = assets_dir / "final_model.joblib"
    joblib.dump(bundle, target_model)
    print(f"Exported model bundle: {target_model}")

    # 3. Read featured_data.csv and split train/test
    data_src = ml_root / "data" / "processed" / "featured_data.csv"
    df = pd.read_csv(data_src)
    assert len(df) == 19735, f"Expected 19735 rows, got {len(df)}"

    cut = int(len(df) * 0.8)  # 15788
    train_df = df.iloc[:cut].copy()
    test_df = df.iloc[cut:].copy()
    assert len(test_df) == 3947, f"Expected 3947 test rows, got {len(test_df)}"

    # 4. Build sample_test_period.csv (3,947 rows)
    sample_csv_path = assets_dir / "sample_test_period.csv"
    test_contract_df = test_df[CONTRACT_COLUMNS]
    test_contract_df.to_csv(sample_csv_path, index=False)
    print(f"Exported sample test period CSV: {sample_csv_path} ({len(test_contract_df)} rows)")

    # 5. Build template.csv (header + 3 example rows from test window)
    template_csv_path = assets_dir / "template.csv"
    template_df = test_contract_df.iloc[:3]
    template_df.to_csv(template_csv_path, index=False)
    print(f"Exported template CSV: {template_csv_path} (3 rows)")

    # 6. Copy model_comparison.csv
    comp_src = ml_root / "artifacts" / "tables" / "07_model_comparison.csv"
    comp_target = assets_dir / "model_comparison.csv"
    shutil.copy2(comp_src, comp_target)
    print(f"Exported model comparison CSV: {comp_target}")

    # 7. Compute training ranges and training-mean Dummy baseline
    training_ranges = {}
    for col in BASE_COLUMNS:
        training_ranges[col] = {
            "min": round(float(train_df[col].min()), 2),
            "max": round(float(train_df[col].max()), 2)
        }

    train_mean = float(train_df["Appliances"].mean())
    y_test = test_df["Appliances"].values
    dummy_preds = np.full_like(y_test, fill_value=train_mean, dtype=float)

    dummy_r2 = float(r2_score(y_test, dummy_preds))
    dummy_rmse = float(np.sqrt(mean_squared_error(y_test, dummy_preds)))
    dummy_mae = float(mean_absolute_error(y_test, dummy_preds))

    print(f"Training mean Appliances: {train_mean:.2f} Wh")
    print(f"Dummy baseline: R2={dummy_r2:.4f}, RMSE={dummy_rmse:.2f}, MAE={dummy_mae:.2f}")

    # 8. Copy selected figures
    fig_src_dir = ml_root / "artifacts" / "figures"
    figure_metadata = []
    for fname, caption in FIGURE_FILES:
        src_fig = fig_src_dir / fname
        target_fig = img_dir / fname
        if not src_fig.exists():
            raise FileNotFoundError(f"Source figure not found: {src_fig}")
        shutil.copy2(src_fig, target_fig)
        figure_metadata.append({
            "filename": fname,
            "url": f"/static/predictor/img/{fname}",
            "caption": caption
        })
    print(f"Copied {len(figure_metadata)} figures to static/predictor/img/")

    # Build data dictionary combining definitions, ranges, required flag
    data_dictionary = {}
    for col, defn in COLUMN_DEFINITIONS.items():
        entry = {
            "column": col,
            "meaning": defn["meaning"],
            "unit": defn["unit"],
            "required": defn["required"],
            "train_min": training_ranges[col]["min"] if col in training_ranges else None,
            "train_max": training_ranges[col]["max"] if col in training_ranges else None
        }
        data_dictionary[col] = entry

    # 9. Build and write app_config.json
    app_config = {
        "model_name": bundle.get("name", "Ridge + hour one-hot (NB04)"),
        "pipeline_description": "StandardScaler followed by Ridge Regression with alpha=3162.28 fitted on 49 features.",
        "features": bundle["features"],
        "base_columns": BASE_COLUMNS,
        "contract_columns": CONTRACT_COLUMNS,
        "training_ranges": training_ranges,
        "training_mean": train_mean,
        "windows": {
            "train": {
                "start": "2016-01-11 17:00:00",
                "end": "2016-04-30 08:10:00",
                "rows": len(train_df)
            },
            "test": {
                "start": "2016-04-30 08:20:00",
                "end": "2016-05-27 18:00:00",
                "rows": len(test_df)
            },
            "total_rows": len(df),
            "interval": "10-minute"
        },
        "reference_metrics": {
            "model": {
                "name": "Ridge + hour one-hot (NB04)",
                "R2": 0.1436,
                "RMSE": 84.2484,
                "MAE": 48.5922
            },
            "dummy": {
                "name": "Dummy (predict training mean)",
                "R2": round(dummy_r2, 4),
                "RMSE": round(dummy_rmse, 2),
                "MAE": round(dummy_mae, 2)
            }
        },
        "selection_rule": "Selected for lowest 5-fold forward-chaining chronological cross-validation RMSE (94.07 Wh) among models that generalize to future periods without temporal data leakage.",
        "limitations": [
            "Covers 4.5 months only (January 11 to May 27, 2016, single Belgian household).",
            "Test period (May) is substantially warmer than the training window; out-of-range sensor inputs extrapolate linearly.",
            "The lights feature is an internal sub-metered load rather than an exterior environmental input.",
            "Cannot predict individual appliance run spikes (e.g. washing machines or dishwashers), predicting only typical diurnal base load.",
            "Overall R² is ~0.14 on unseen future data; 86% of short-term variance is unobserved."
        ],
        "future_scope": [
            "Incorporate weather forecast horizons and occupant presence sensors.",
            "Train on multiple years of multi-home data to capture annual seasonality.",
            "Hybrid architecture: Ridge for diurnal base load + classification model for discretionary spike detection."
        ],
        "leakage_table": {
            "comment": "Leakage comparison from Notebook 07 showing data leakage in shuffled vs honest chronological splits.",
            "rows": [
                {
                    "model": "Random Forest (base + time)",
                    "random_rows_r2": 0.601,
                    "whole_days_r2": 0.001,
                    "future_r2": -0.559
                },
                {
                    "model": "Ridge (hour one-hot)",
                    "random_rows_r2": 0.227,
                    "whole_days_r2": 0.226,
                    "future_r2": 0.144
                }
            ]
        },
        "workflow_table": [
            {
                "notebook": "01_data_cleaning",
                "title": "Data Ingestion & Cleaning",
                "result": "Verified 19,735 rows with 0 missing values; validated 10-minute regularity and sensor physical ranges."
            },
            {
                "notebook": "02_eda",
                "title": "Exploratory Data Analysis",
                "result": "Revealed strong diurnal/hourly usage patterns, high correlation among room temperatures, and heavy right-skewed spikes."
            },
            {
                "notebook": "03_baseline_models",
                "title": "Baseline Linear Models",
                "result": "Established baseline OLS (test RMSE 91.05 Wh) and demonstrated high residual autocorrelation."
            },
            {
                "notebook": "04_feature_engineering",
                "title": "Feature Engineering & Regularization",
                "result": "Engineered hour one-hot encodings and cyclical features; Ridge + hour one-hot achieved best chrono CV RMSE (94.07 Wh)."
            },
            {
                "notebook": "05_dimensionality_reduction",
                "title": "PCA & Clustering",
                "result": "Extracted 4 principal components capturing 95% variance; confirmed room sensors cluster into thermal zones."
            },
            {
                "notebook": "06_tree_models",
                "title": "Decision Trees & Random Forests",
                "result": "Tree models showed massive overfitting under random split (R² 0.94 -> -0.56 under chronological split)."
            },
            {
                "notebook": "07_model_evaluation",
                "title": "Model Evaluation & Leakage Analysis",
                "result": "Diagnosed severe temporal autocorrelation leakage in shuffled splits; selected Ridge + hour one-hot as robust production model."
            }
        ],
        "figures": figure_metadata,
        "data_dictionary": data_dictionary
    }

    config_target = assets_dir / "app_config.json"
    with open(config_target, "w", encoding="utf-8") as f:
        json.dump(app_config, f, indent=2)
    print(f"Exported app config: {config_target}")

    print("\n[SUCCESS] Asset export completed successfully.")


if __name__ == "__main__":
    main()
