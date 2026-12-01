"""
Evaluation service for energy-webapp.
Computes R², RMSE, and MAE for model and Dummy baseline against actual target values.
Pure Python, no Django imports.
"""
from typing import Dict, Any, Optional
import numpy as np
from sklearn.metrics import r2_score, mean_squared_error, mean_absolute_error
from predictor.services.config import get_training_mean


def compute_metrics(
    y_true: np.ndarray,
    y_pred: np.ndarray,
    training_mean: Optional[float] = None
) -> Dict[str, Dict[str, float]]:
    """
    Compute accuracy metrics on valid rows with actuals.
    
    Parameters
    ----------
    y_true : np.ndarray
        Ground-truth actual appliance energy (Wh).
    y_pred : np.ndarray
        Model predictions (clipped at 0, Wh).
    training_mean : float, optional
        Pre-computed training target mean for dummy baseline.
        If None, retrieved from config.
        
    Returns
    -------
    dict with 'model' and 'dummy' metrics: R2, RMSE, MAE.
    """
    if len(y_true) == 0:
        raise ValueError("Cannot compute metrics on empty target array.")
        
    # Mask out any NaN / non-finite actuals
    valid_mask = np.isfinite(y_true) & np.isfinite(y_pred)
    y_t = y_true[valid_mask]
    y_p = y_pred[valid_mask]
    
    if len(y_t) < 2:
        raise ValueError("At least 2 valid points required to compute metrics.")
        
    if training_mean is None:
        training_mean = get_training_mean()
        
    # Model metrics
    model_r2 = float(r2_score(y_t, y_p))
    model_rmse = float(np.sqrt(mean_squared_error(y_t, y_p)))
    model_mae = float(mean_absolute_error(y_t, y_p))
    
    # Dummy baseline: always predicts the training mean
    dummy_preds = np.full_like(y_t, fill_value=training_mean, dtype=float)
    dummy_r2 = float(r2_score(y_t, dummy_preds))
    dummy_rmse = float(np.sqrt(mean_squared_error(y_t, dummy_preds)))
    dummy_mae = float(mean_absolute_error(y_t, dummy_preds))
    
    return {
        "model": {
            "R2": round(model_r2, 4),
            "RMSE": round(model_rmse, 2),
            "MAE": round(model_mae, 2)
        },
        "dummy": {
            "R2": round(dummy_r2, 4),
            "RMSE": round(dummy_rmse, 2),
            "MAE": round(dummy_mae, 2)
        }
    }
