"""
Chart generation and downsampling service for energy-webapp.
Downsamples series to <= 2000 points while preserving local extremes.
Pure Python, no Django imports.
"""
from typing import Dict, Any, List, Optional
import numpy as np
import pandas as pd

MAX_CHART_POINTS = 2000


def downsample_series(
    dates: np.ndarray,
    predicted: np.ndarray,
    actual: Optional[np.ndarray] = None,
    max_points: int = MAX_CHART_POINTS
) -> Dict[str, Any]:
    """
    Downsample timeseries to at most `max_points`, preserving local minima and maxima.
    """
    n = len(dates)
    if n <= max_points:
        return {
            "dates": [str(d) for d in dates],
            "predicted": [round(float(p), 1) for p in predicted],
            "actual": [round(float(a), 1) if a is not None and not np.isnan(a) else None for a in actual] if actual is not None else None
        }

    # Min-max bucket downsampler
    # Keep first and last point; divide middle into buckets and pick min & max index
    indices = {0, n - 1}
    num_buckets = (max_points - 2) // 2
    bucket_size = (n - 2) / num_buckets

    for b in range(num_buckets):
        start_idx = int(1 + b * bucket_size)
        end_idx = int(1 + (b + 1) * bucket_size)
        end_idx = min(end_idx, n - 1)
        if start_idx >= end_idx:
            continue
            
        bucket_preds = predicted[start_idx:end_idx]
        min_local = start_idx + int(np.argmin(bucket_preds))
        max_local = start_idx + int(np.argmax(bucket_preds))
        
        indices.add(min_local)
        indices.add(max_local)
        
        # If actual is provided, also capture extreme actual spikes
        if actual is not None:
            bucket_actuals = actual[start_idx:end_idx]
            if len(bucket_actuals) > 0 and not np.all(np.isnan(bucket_actuals)):
                valid_act = np.nan_to_num(bucket_actuals, nan=0.0)
                indices.add(start_idx + int(np.argmax(valid_act)))

    sorted_indices = sorted(indices)
    sampled_dates = [str(dates[i]) for i in sorted_indices]
    sampled_pred = [round(float(predicted[i]), 1) for i in sorted_indices]
    sampled_act = None
    if actual is not None:
        sampled_act = [
            round(float(actual[i]), 1) if not np.isnan(actual[i]) else None
            for i in sorted_indices
        ]

    return {
        "dates": sampled_dates,
        "predicted": sampled_pred,
        "actual": sampled_act
    }


def compute_hourly_profile(
    dates: pd.Series,
    predicted: np.ndarray,
    actual: Optional[np.ndarray] = None
) -> Dict[str, Any]:
    """Compute average energy consumption for each hour of the day (0-23)."""
    df_temp = pd.DataFrame({
        "hour": pd.to_datetime(dates).dt.hour,
        "pred": predicted
    })
    has_act = actual is not None
    if has_act:
        df_temp["act"] = actual

    hourly_pred = df_temp.groupby("hour")["pred"].mean().reindex(range(24), fill_value=0.0)
    
    result = {
        "hours": list(range(24)),
        "labels": [f"{h}h" for h in range(24)],
        "predicted": [round(float(v), 1) for v in hourly_pred.values],
        "actual": None
    }
    
    if has_act:
        hourly_act = df_temp.groupby("hour")["act"].mean().reindex(range(24), fill_value=0.0)
        result["actual"] = [round(float(v), 1) for v in hourly_act.values]

    return result


def compute_histogram(values: np.ndarray, n_bins: int = 20) -> Dict[str, Any]:
    """Compute histogram bin edges, labels, and counts."""
    clean_vals = values[np.isfinite(values)]
    if len(clean_vals) == 0:
        return {"bin_edges": [], "labels": [], "counts": []}

    counts, bin_edges = np.histogram(clean_vals, bins=n_bins)
    labels = [
        f"{round(float(bin_edges[i]), 1)}-{round(float(bin_edges[i+1]), 1)}"
        for i in range(len(counts))
    ]
    return {
        "bin_edges": [round(float(b), 1) for b in bin_edges],
        "labels": labels,
        "counts": [int(c) for c in counts]
    }


def compute_chart_data(
    valid_df: pd.DataFrame,
    clipped_preds: np.ndarray
) -> Dict[str, Any]:
    """
    Generate all chart datasets required by the client.
    
    Returns
    -------
    dict containing:
        'timeseries': downsampled dates, predicted, and optional actual
        'hourly_profile': 24-hour mean profile
        'prediction_histogram': distribution of predictions
        'scatter': (optional) downsampled actual vs predicted points
        'residual_histogram': (optional) distribution of residuals
    """
    dates_str = valid_df["date"].dt.strftime("%Y-%m-%d %H:%M:%S").values
    has_actuals = "Appliances" in valid_df.columns
    actuals = valid_df["Appliances"].values if has_actuals else None

    # 1. Timeseries (downsampled <= 2000 points)
    timeseries = downsample_series(dates_str, clipped_preds, actuals, max_points=MAX_CHART_POINTS)

    # 2. Hourly Profile (0..23)
    hourly_profile = compute_hourly_profile(valid_df["date"], clipped_preds, actuals)

    # 3. Prediction Histogram
    pred_histogram = compute_histogram(clipped_preds, n_bins=20)

    result = {
        "timeseries": timeseries,
        "hourly_profile": hourly_profile,
        "prediction_histogram": pred_histogram,
        "scatter": None,
        "residual_histogram": None
    }

    # 4. Actuals-dependent charts
    if has_actuals and actuals is not None:
        valid_act_mask = np.isfinite(actuals)
        act_clean = actuals[valid_act_mask]
        pred_clean = clipped_preds[valid_act_mask]

        # Scatter downsampling (up to 1000 points)
        n_act = len(act_clean)
        if n_act <= 1000:
            scatter_indices = np.arange(n_act)
        else:
            scatter_indices = np.linspace(0, n_act - 1, 1000, dtype=int)
            
        result["scatter"] = [
            {"actual": round(float(act_clean[i]), 1), "predicted": round(float(pred_clean[i]), 1)}
            for i in scatter_indices
        ]

        # Residuals: actual - predicted
        residuals = act_clean - pred_clean
        result["residual_histogram"] = compute_histogram(residuals, n_bins=25)

    return result
