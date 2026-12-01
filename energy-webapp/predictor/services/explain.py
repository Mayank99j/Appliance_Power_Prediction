"""
Model explanation service for energy-webapp.
Computes linear feature contributions with hour dummies grouped into 'Time of day'.
Pure Python, no Django imports.
"""
from typing import Dict, Any, List
import numpy as np
import pandas as pd

from predictor.services.predictor import get_model_bundle
from predictor.services.config import get_base_columns

EXPLANATION_ROW_CAP = 5000


def get_feature_groups() -> List[str]:
    """
    Return group names for explanations:
    25 base columns, 'Time of day' (merging h_1..h_23), and 'is_weekend'.
    """
    return get_base_columns() + ["Time of day", "is_weekend"]


def compute_explanations(
    features_df: pd.DataFrame,
    cap: int = EXPLANATION_ROW_CAP
) -> Dict[str, Any]:
    """
    Compute per-row linear feature contributions.
    
    Contribution of feature j = coef_j * ((x_j - scaler.mean_j) / scaler.scale_j).
    Hour dummies h_1..h_23 are merged into 'Time of day'.
    
    Parameters
    ----------
    features_df : pd.DataFrame
        DataFrame with 49 features in bundle order.
    cap : int, default 5000
        Maximum number of rows to compute explanations for.
        
    Returns
    -------
    dict with keys:
        'group_names': list of 27 group names
        'intercept': float rounded to 0.1
        'rows': list of lists containing float contributions rounded to 0.1
    """
    bundle = get_model_bundle()
    if bundle is None:
        raise RuntimeError("Model bundle not found.")
        
    pipeline = bundle["model"]
    scaler = pipeline.named_steps["scaler"]
    ridge = pipeline.named_steps["model"]
    
    mean = scaler.mean_
    scale = scaler.scale_
    coef = ridge.coef_
    intercept = float(ridge.intercept_)
    
    # Cap rows if necessary
    sub_df = features_df.iloc[:cap]
    X_vals = sub_df.values  # shape: (N, 49)
    
    # Scaled inputs: (x_j - mean_j) / scale_j
    X_scaled = (X_vals - mean) / scale
    
    # Feature contributions: coef_j * x_scaled_j
    raw_contribs = X_scaled * coef  # shape: (N, 49)
    
    # Grouping:
    # 0..24: base 25 columns
    # 25..47: hour dummies h_1..h_23 -> sum into "Time of day"
    # 48: is_weekend
    base_contribs = raw_contribs[:, :25]
    time_of_day_contrib = raw_contribs[:, 25:48].sum(axis=1, keepdims=True)
    weekend_contrib = raw_contribs[:, 48:49]
    
    grouped_contribs = np.hstack([base_contribs, time_of_day_contrib, weekend_contrib])
    
    # Round contributions to 0.1
    rounded_rows = np.round(grouped_contribs, 1).tolist()
    group_names = get_feature_groups()
    
    return {
        "group_names": group_names,
        "intercept": round(intercept, 1),
        "rows": rounded_rows,
        "raw_grouped_contribs": grouped_contribs  # for parity / validation checks
    }
