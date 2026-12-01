import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from src.config import PREPROCESSED_DATA, TARGET, TEST_SIZE, RANDOM_STATE


def load_preprocessed():
    df = pd.read_csv(PREPROCESSED_DATA, parse_dates=["date"])
    return df.sort_values("date").reset_index(drop=True)


def random_split(df, features):
    """Course-standard shuffled split. Returns X_train, X_test, y_train, y_test."""
    return train_test_split(df[features], df[TARGET],
                            test_size=TEST_SIZE, random_state=RANDOM_STATE, shuffle=True)


def chrono_split(df, features):
    """Honest split: first 80% of time = train, last 20% = test."""
    cut = int(len(df) * (1 - TEST_SIZE))
    tr, te = df.iloc[:cut], df.iloc[cut:]
    return tr[features], te[features], tr[TARGET], te[TARGET]


def metrics(y_true, y_pred):
    mse = mean_squared_error(y_true, y_pred)
    return {"MSE": mse, "RMSE": np.sqrt(mse),
            "MAE": mean_absolute_error(y_true, y_pred),
            "R2": r2_score(y_true, y_pred)}

import json
from sklearn.model_selection import KFold, TimeSeriesSplit
from src.config import FEATURED_DATA, TABLE_DIR


def load_featured():
    df = pd.read_csv(FEATURED_DATA, parse_dates=["date"])
    return df.sort_values("date").reset_index(drop=True)


def load_feature_sets():
    with open(TABLE_DIR / "04_feature_sets.json") as f:
        return json.load(f)


def get_cv(split_name, n_splits=5):
    """CV scheme matching the split: shuffled for random, forward-chaining for chrono."""
    if split_name == "random":
        return KFold(n_splits, shuffle=True, random_state=RANDOM_STATE)
    return TimeSeriesSplit(n_splits)