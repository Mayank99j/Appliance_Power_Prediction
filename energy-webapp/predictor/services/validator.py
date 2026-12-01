"""
Validation service for energy-webapp.
Validates uploaded CSV data against the energy prediction contract.
Pure Python, no Django imports.
"""
import io
import re
import difflib
from typing import Dict, Any, List, Optional, Tuple
import pandas as pd
import numpy as np
from predictor.services.config import get_base_columns, get_training_ranges

REQUIRED_BASE_COLUMNS = get_base_columns()
OPTIONAL_TARGET = "Appliances"
DATE_COLUMN = "date"
CONTRACT_COLUMNS = [DATE_COLUMN] + REQUIRED_BASE_COLUMNS + [OPTIONAL_TARGET]

MAX_FILE_SIZE_BYTES = 5 * 1024 * 1024  # 5 MB
MAX_ROW_COUNT = 20000


def _normalize_name(name: str) -> str:
    """Normalize column name: strip, lower, remove spaces and underscores."""
    return re.sub(r"[\s_]+", "", str(name)).lower()


def map_columns(upload_cols: List[str]) -> Tuple[Dict[str, str], List[str], List[str]]:
    """
    Map upload column names to canonical contract column names.
    
    Returns
    -------
    mapped_dict : dict of {canonical_name: original_name}
    missing_required : list of missing canonical names
    extra_cols : list of unmapped upload column names
    """
    norm_to_canonical = {_normalize_name(c): c for c in CONTRACT_COLUMNS}
    mapped = {}
    used_upload_cols = set()

    for col in upload_cols:
        norm = _normalize_name(col)
        if norm in norm_to_canonical:
            canon = norm_to_canonical[norm]
            if canon not in mapped:
                mapped[canon] = col
                used_upload_cols.add(col)

    missing_required = [c for c in [DATE_COLUMN] + REQUIRED_BASE_COLUMNS if c not in mapped]
    extra_cols = [c for c in upload_cols if c not in used_upload_cols]
    return mapped, missing_required, extra_cols


def validate_csv(csv_bytes: bytes, filename: str = "upload.csv") -> Dict[str, Any]:
    """
    Validate raw CSV bytes according to system validation rules.
    
    Returns
    -------
    dict with keys:
        'fatal': list of fatal error messages (HTTP 400 if non-empty)
        'row_errors': list of {'row': int, 'reason': str}
        'warnings': list of warning messages
        'valid_df': pd.DataFrame or None
        'has_actuals': bool
        'rows_in': int
        'rows_predicted': int
        'rows_skipped': int
    """
    result = {
        "fatal": [],
        "row_errors": [],
        "warnings": [],
        "valid_df": None,
        "has_actuals": False,
        "rows_in": 0,
        "rows_predicted": 0,
        "rows_skipped": 0
    }

    # 1. Fatal: No file or empty file
    if not csv_bytes or len(csv_bytes.strip()) == 0:
        result["fatal"].append("No file uploaded or file is completely empty.")
        return result

    # 2. Fatal: File over 5 MB
    if len(csv_bytes) > MAX_FILE_SIZE_BYTES:
        result["fatal"].append(
            f"File size ({len(csv_bytes) / (1024 * 1024):.2f} MB) exceeds maximum allowed size of 5 MB."
        )
        return result

    # 3. Read CSV with encoding fallbacks (handle UTF-8 BOM, utf-8, latin1)
    df = None
    for encoding in ["utf-8-sig", "utf-8", "latin1"]:
        try:
            df = pd.read_csv(io.BytesIO(csv_bytes), encoding=encoding, engine="c")
            break
        except Exception:
            continue

    if df is None:
        result["fatal"].append("Could not parse file as a valid CSV. Please verify file format and encoding.")
        return result

    # 4. Fatal: Header only (0 data rows)
    if len(df) == 0:
        result["fatal"].append("CSV contains a header but no data rows.")
        return result

    # 5. Fatal: Over 20,000 rows
    result["rows_in"] = len(df)
    if len(df) > MAX_ROW_COUNT:
        result["fatal"].append(
            f"CSV contains {len(df):,} rows, exceeding the limit of {MAX_ROW_COUNT:,} rows."
        )
        return result

    # 6. Column mapping and missing required columns
    mapped, missing_required, extra_cols = map_columns(list(df.columns))

    if missing_required:
        hints = []
        for missing in missing_required:
            close = difflib.get_close_matches(missing, extra_cols, n=1, cutoff=0.4)
            if close:
                hints.append(f"Missing required column '{missing}'. Did you mean '{close[0]}'?")
            else:
                hints.append(f"Missing required column '{missing}'.")
        result["fatal"].extend(hints)
        return result

    # Rename mapped columns to canonical contract names
    rename_dict = {orig: canon for canon, orig in mapped.items()}
    df = df.rename(columns=rename_dict)

    if extra_cols:
        result["warnings"].append(
            f"Ignored {len(extra_cols)} extra column(s) not in contract: {', '.join(sorted(extra_cols))}."
        )

    has_actuals = OPTIONAL_TARGET in df.columns
    result["has_actuals"] = has_actuals

    # 7. Date parsing
    raw_dates = df[DATE_COLUMN]
    parsed_dates = pd.to_datetime(raw_dates, errors="coerce")
    if parsed_dates.isna().all():
        result["fatal"].append("The 'date' column could not be parsed into valid timestamps for any row.")
        return result

    # 8. Row-by-row validation
    row_errors = []
    valid_mask = pd.Series(True, index=df.index)

    # Check unparseable dates
    bad_dates = parsed_dates.isna()
    for idx in df[bad_dates].index:
        valid_mask.loc[idx] = False
        row_errors.append({
            "row": int(idx) + 1,
            "reason": f"Unparseable date value: '{raw_dates.iloc[idx]}'"
        })

    # Validate numeric sensor columns
    humidity_cols = [f"RH_{i}" for i in range(1, 10)] + ["RH_out"]
    non_negative_cols = ["lights", "Windspeed", "Visibility"]

    for col in REQUIRED_BASE_COLUMNS:
        series = pd.to_numeric(df[col], errors="coerce")
        nan_or_inf = series.isna() | np.isinf(series)
        for idx in df[nan_or_inf & valid_mask].index:
            valid_mask.loc[idx] = False
            row_errors.append({
                "row": int(idx) + 1,
                "reason": f"Non-numeric or non-finite value in '{col}': '{df.at[idx, col]}'"
            })

        # Physical range checks on remaining valid rows
        if col in humidity_cols:
            out_of_bounds = (series < 0) | (series > 100)
            for idx in df[out_of_bounds & valid_mask].index:
                valid_mask.loc[idx] = False
                row_errors.append({
                    "row": int(idx) + 1,
                    "reason": f"Relative humidity in '{col}' must be between 0 and 100 (got {series.at[idx]})."
                })

        if col in non_negative_cols:
            negatives = series < 0
            for idx in df[negatives & valid_mask].index:
                valid_mask.loc[idx] = False
                row_errors.append({
                    "row": int(idx) + 1,
                    "reason": f"Value in '{col}' cannot be negative (got {series.at[idx]})."
                })

    result["row_errors"] = sorted(row_errors, key=lambda x: x["row"])
    result["rows_skipped"] = int((~valid_mask).sum())
    result["rows_predicted"] = int(valid_mask.sum())

    if valid_mask.sum() == 0:
        result["fatal"].append("All rows contained errors; no valid data remaining to predict.")
        return result

    # Build valid DataFrame
    valid_df = df[valid_mask].copy()
    valid_df[DATE_COLUMN] = parsed_dates[valid_mask]
    for col in REQUIRED_BASE_COLUMNS:
        valid_df[col] = pd.to_numeric(valid_df[col])

    # Validate optional target if present
    if has_actuals:
        actuals_series = pd.to_numeric(valid_df[OPTIONAL_TARGET], errors="coerce")
        invalid_actuals = actuals_series.isna() | (actuals_series < 0)
        if invalid_actuals.any():
            result["warnings"].append(
                f"'Appliances' target contains invalid/negative values in {invalid_actuals.sum()} row(s); metrics will ignore invalid target values."
            )
            # If all actuals are invalid, treat has_actuals as False
            if invalid_actuals.all():
                result["has_actuals"] = False
                valid_df = valid_df.drop(columns=[OPTIONAL_TARGET])
            else:
                valid_df[OPTIONAL_TARGET] = actuals_series

    result["valid_df"] = valid_df

    # 9. Warnings on valid rows
    # a. Training min/max ranges
    training_ranges = get_training_ranges()
    for col in REQUIRED_BASE_COLUMNS:
        if col in training_ranges:
            col_min = training_ranges[col]["min"]
            col_max = training_ranges[col]["max"]
            vals = valid_df[col]
            out_count = int(((vals < col_min) | (vals > col_max)).sum())
            if out_count > 0:
                share_pct = round((out_count / len(valid_df)) * 100, 1)
                result["warnings"].append(
                    f"Warning: {col} outside training range [{col_min}, {col_max}] in {share_pct}% of rows ({out_count} rows)."
                )

    # b. Duplicate timestamps
    dup_mask = valid_df[DATE_COLUMN].duplicated(keep=False)
    dup_count = int(dup_mask.sum())
    if dup_count > 0:
        unique_dups = valid_df.loc[dup_mask, DATE_COLUMN].dt.strftime("%Y-%m-%d %H:%M:%S").unique()
        sample_dups = ", ".join(unique_dups[:3])
        result["warnings"].append(
            f"Found {dup_count} rows with duplicate timestamps (e.g. {sample_dups})."
        )

    # c. Date outside 2016-01-11 to 2016-05-27
    min_date = valid_df[DATE_COLUMN].min()
    max_date = valid_df[DATE_COLUMN].max()
    study_start = pd.Timestamp("2016-01-11 17:00:00")
    study_end = pd.Timestamp("2016-05-27 18:00:00")
    if min_date < study_start or max_date > study_end:
        result["warnings"].append(
            f"Uploaded timestamps span {min_date.strftime('%Y-%m-%d')} to {max_date.strftime('%Y-%m-%d')}, which extends outside the study period (2016-01-11 to 2016-05-27)."
        )

    # d. Over 5000 rows warning
    if len(valid_df) > 5000:
        result["warnings"].append(
            f"Uploaded dataset contains {len(valid_df):,} rows. Feature explanation contributions are calculated for the first 5,000 rows."
        )

    return result
