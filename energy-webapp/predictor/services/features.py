"""
Feature engineering service for energy-webapp.
Transforms input DataFrame into the exact 49-feature DataFrame required by the model.
Pure Python, no Django imports.
"""
import pandas as pd
from predictor.services.config import get_features


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Construct model features from a validated DataFrame.
    
    Parameters
    ----------
    df : pd.DataFrame
        DataFrame containing 'date' (pd.Timestamp) and the 25 base sensor columns.
        
    Returns
    -------
    pd.DataFrame
        DataFrame with 49 columns ordered exactly according to the model feature list:
        25 base columns, followed by h_1..h_23, followed by is_weekend.
    """
    features_order = get_features()
    
    # Create a working copy
    result_df = df.copy()
    
    # Derive hour and weekend indicators from 'date'
    dt = pd.to_datetime(result_df["date"])
    hours = dt.dt.hour
    
    # Generate all 23 hour dummy columns (h_0 dropped as baseline)
    for h in range(1, 24):
        col_name = f"h_{h}"
        result_df[col_name] = (hours == h).astype(int)
        
    # Generate is_weekend (1 if Saturday or Sunday, else 0)
    result_df["is_weekend"] = (dt.dt.day_of_week >= 5).astype(int)
    
    # Select columns in exact model feature order
    return result_df[features_order]
