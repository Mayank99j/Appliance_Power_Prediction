"""
Prediction service for energy-webapp.
Loads the trained model pipeline and computes appliance energy predictions.
Pure Python, no Django imports.
"""
from pathlib import Path
from typing import Dict, Any, List, Optional
import numpy as np
import pandas as pd
import joblib

from predictor.services.features import build_features
from predictor.services.config import get_reference_metrics

_MODEL_BUNDLE = None
ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"
MODEL_PATH = ASSETS_DIR / "final_model.joblib"


def get_model_bundle() -> Optional[Dict[str, Any]]:
    """Load and return the ML model bundle (cached)."""
    global _MODEL_BUNDLE
    if _MODEL_BUNDLE is None and MODEL_PATH.exists():
        _MODEL_BUNDLE = joblib.load(MODEL_PATH)
    return _MODEL_BUNDLE


def predict_dataset(
    valid_df: pd.DataFrame,
    rows_in: Optional[int] = None,
    rows_skipped: Optional[int] = None
) -> Dict[str, Any]:
    """
    Generate predictions, summary statistics, and formatted predictions list.
    
    Parameters
    ----------
    valid_df : pd.DataFrame
        Validated rows containing 'date', 25 base columns, and optional 'Appliances'.
    rows_in : int, optional
        Total rows originally submitted in the upload.
    rows_skipped : int, optional
        Number of rows skipped due to errors.
        
    Returns
    -------
    dict with keys:
        'summary': dict with summary metrics
        'predictions': list of row-level prediction dicts
        'raw_predictions': np.ndarray of unclipped predictions
        'clipped_predictions': np.ndarray of predictions clipped at 0
        'features_df': pd.DataFrame with 49 features passed to model
    """
    bundle = get_model_bundle()
    if bundle is None:
        raise RuntimeError("Model bundle not found or could not be loaded.")
        
    model = bundle["model"]
    features_df = build_features(valid_df)
    
    # Run scikit-learn pipeline prediction (StandardScaler -> Ridge)
    raw_preds = model.predict(features_df)
    clipped_preds = np.clip(raw_preds, 0, None)
    clipped_count = int(np.sum(raw_preds < 0))
    
    total_in = rows_in if rows_in is not None else len(valid_df)
    skipped = rows_skipped if rows_skipped is not None else (total_in - len(valid_df))
    has_actuals = "Appliances" in valid_df.columns
    
    ref_metrics = get_reference_metrics()
    typical_error_band = round(float(ref_metrics["model"]["MAE"]), 1)
    
    summary = {
        "rows_in": total_in,
        "rows_predicted": len(valid_df),
        "rows_skipped": skipped,
        "mean": round(float(np.mean(clipped_preds)), 1),
        "median": round(float(np.median(clipped_preds)), 1),
        "peak": round(float(np.max(clipped_preds)), 1),
        "clipped": clipped_count,
        "error_band": typical_error_band,
        "has_actuals": has_actuals
    }
    
    # Format per-row predictions
    predictions_list: List[Dict[str, Any]] = []
    dates_str = valid_df["date"].dt.strftime("%Y-%m-%d %H:%M:%S").values
    actuals = valid_df["Appliances"].values if has_actuals else None
    
    # Track 1-based original index if available
    row_indices = valid_df.index.values + 1
    
    for i in range(len(valid_df)):
        item: Dict[str, Any] = {
            "row": int(row_indices[i]),
            "date": str(dates_str[i]),
            "predicted_wh": round(float(clipped_preds[i]), 1)
        }
        if has_actuals and actuals is not None:
            act_val = float(actuals[i])
            if not np.isnan(act_val):
                item["actual_wh"] = round(act_val, 1)
                item["error"] = round(float(clipped_preds[i] - act_val), 1)
            else:
                item["actual_wh"] = None
                item["error"] = None
        predictions_list.append(item)
        
    return {
        "summary": summary,
        "predictions": predictions_list,
        "raw_predictions": raw_preds,
        "clipped_predictions": clipped_preds,
        "features_df": features_df
    }
