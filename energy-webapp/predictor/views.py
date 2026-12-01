"""
HTTP views for the predictor app (thin HTTP layer only).
All domain logic is delegated to predictor.services.*.
"""
import sys
import logging
from pathlib import Path
from typing import Dict, Any

from django.shortcuts import render
from django.http import JsonResponse, HttpResponse, FileResponse, HttpRequest
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import ensure_csrf_cookie

import django
import sklearn
import pandas as pd
import numpy as np

from predictor.services.config import get_app_config, ASSETS_DIR
from predictor.services.predictor import get_model_bundle, predict_dataset
from predictor.services.validator import validate_csv
from predictor.services.explain import compute_explanations
from predictor.services.evaluate import compute_metrics
from predictor.services.charts import compute_chart_data

logger = logging.getLogger("predictor")


@ensure_csrf_cookie
def index(request: HttpRequest) -> HttpResponse:
    """Serve the single-page application UI with CSRF cookie set."""
    return render(request, "predictor/index.html")


@require_http_methods(["GET"])
def api_health(request: HttpRequest) -> JsonResponse:
    """
    Health check endpoint.
    Returns model load status, model name, feature count, and library versions.
    """
    try:
        bundle = get_model_bundle()
        loaded = bundle is not None
        model_name = bundle.get("name", "Unknown") if bundle else None
        n_features = len(bundle.get("features", [])) if bundle else 0

        return JsonResponse({
            "ok": True,
            "model_loaded": loaded,
            "model_name": model_name,
            "n_features": n_features,
            "versions": {
                "python": sys.version.split()[0],
                "django": django.__version__,
                "scikit-learn": sklearn.__version__,
                "pandas": pd.__version__,
                "numpy": np.__version__
            }
        })
    except Exception as exc:
        logger.exception("Health check failed: %s", exc)
        return JsonResponse({
            "ok": False,
            "model_loaded": False,
            "error": "Failed to determine health status."
        }, status=500)


@require_http_methods(["GET"])
def api_meta(request: HttpRequest) -> JsonResponse:
    """
    Model card, data dictionary, training ranges, reference metrics, and limitations.
    """
    try:
        config = get_app_config()
        return JsonResponse({
            "ok": True,
            "model_card": {
                "model_name": config["model_name"],
                "pipeline_description": config["pipeline_description"],
                "selection_rule": config["selection_rule"],
                "features_count": len(config["features"]),
                "base_columns_count": len(config["base_columns"]),
                "features": config["features"],
                "base_columns": config["base_columns"]
            },
            "data_dictionary": config["data_dictionary"],
            "training_ranges": config["training_ranges"],
            "training_mean": config["training_mean"],
            "reference_metrics": config["reference_metrics"],
            "windows": config["windows"],
            "limitations": config["limitations"],
            "future_scope": config["future_scope"]
        })
    except Exception as exc:
        logger.exception("Failed to retrieve metadata: %s", exc)
        return JsonResponse({
            "ok": False,
            "errors": ["Failed to load application metadata."]
        }, status=500)


@require_http_methods(["GET"])
def api_template(request: HttpRequest) -> HttpResponse:
    """Download template.csv (header + 3 example rows)."""
    template_path = ASSETS_DIR / "template.csv"
    if not template_path.exists():
        return JsonResponse({"ok": False, "errors": ["Template CSV file not found on server."]}, status=404)
    response = HttpResponse(template_path.read_bytes(), content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="template.csv"'
    return response


@require_http_methods(["GET"])
def api_sample(request: HttpRequest) -> HttpResponse:
    """Download sample_test_period.csv (full 3,947-row test window with actuals)."""
    sample_path = ASSETS_DIR / "sample_test_period.csv"
    if not sample_path.exists():
        return JsonResponse({"ok": False, "errors": ["Sample CSV file not found on server."]}, status=404)
    response = HttpResponse(sample_path.read_bytes(), content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="sample_test_period.csv"'
    return response


@require_http_methods(["GET"])
def api_comparison(request: HttpRequest) -> JsonResponse:
    """Return model comparison table, leakage analysis table, and notebook workflow."""
    try:
        config = get_app_config()
        comp_csv_path = ASSETS_DIR / "model_comparison.csv"
        comparison_records = []
        if comp_csv_path.exists():
            comp_df = pd.read_csv(comp_csv_path)
            comparison_records = comp_df.to_dict(orient="records")

        return JsonResponse({
            "ok": True,
            "models": comparison_records,
            "leakage": config["leakage_table"],
            "workflow": config["workflow_table"],
            "figures": config["figures"]
        })
    except Exception as exc:
        logger.exception("Failed to load comparison data: %s", exc)
        return JsonResponse({
            "ok": False,
            "errors": ["Failed to load model comparison table."]
        }, status=500)


@require_http_methods(["POST"])
def api_predict(request: HttpRequest) -> JsonResponse:
    """
    Predict appliance energy consumption from uploaded CSV file.
    Expects multipart form-data with field 'file'.
    Returns validation summary, predictions, chart data, explanations, and optional metrics.
    """
    if "file" not in request.FILES:
        return JsonResponse({
            "ok": False,
            "errors": ["No file uploaded. Please upload a CSV file with form field 'file'."]
        }, status=400)

    uploaded_file = request.FILES["file"]

    # Limit check (5 MB)
    if uploaded_file.size > 5 * 1024 * 1024:
        return JsonResponse({
            "ok": False,
            "errors": [f"File size ({uploaded_file.size / (1024 * 1024):.2f} MB) exceeds maximum allowed limit of 5 MB."]
        }, status=400)

    # Basic filename validation
    if not uploaded_file.name.lower().endswith(".csv") and not uploaded_file.content_type.startswith("text/"):
        return JsonResponse({
            "ok": False,
            "errors": ["Uploaded file is not a CSV. Please upload a file with .csv extension."]
        }, status=400)

    try:
        csv_bytes = uploaded_file.read()
    except Exception as exc:
        logger.warning("Error reading uploaded file bytes: %s", exc)
        return JsonResponse({
            "ok": False,
            "errors": ["Failed to read uploaded file contents."]
        }, status=400)

    # Run validation rules
    val_res = validate_csv(csv_bytes, filename=uploaded_file.name)
    if val_res["fatal"]:
        return JsonResponse({
            "ok": False,
            "errors": val_res["fatal"]
        }, status=400)

    valid_df = val_res["valid_df"]
    if valid_df is None or len(valid_df) == 0:
        return JsonResponse({
            "ok": False,
            "errors": ["No valid data rows found in uploaded CSV."]
        }, status=400)

    try:
        # 1. Predictions & Summary
        pred_res = predict_dataset(
            valid_df,
            rows_in=val_res["rows_in"],
            rows_skipped=val_res["rows_skipped"]
        )

        # 2. Charts (downsampled to <= 2000 points)
        charts_data = compute_chart_data(valid_df, pred_res["clipped_predictions"])

        # 3. Explanations (grouped into 27 groups, capped at first 5000 rows)
        exp_data = compute_explanations(pred_res["features_df"])

        # Assemble response
        response_payload: Dict[str, Any] = {
            "ok": True,
            "validation": {
                "passed": True,
                "rows_in": val_res["rows_in"],
                "rows_predicted": val_res["rows_predicted"],
                "rows_skipped": val_res["rows_skipped"],
                "row_errors": val_res["row_errors"],
                "warnings": val_res["warnings"],
                "has_actuals": val_res["has_actuals"]
            },
            "summary": pred_res["summary"],
            "predictions": pred_res["predictions"],
            "charts": charts_data,
            "explanations": {
                "group_names": exp_data["group_names"],
                "intercept": exp_data["intercept"],
                "rows": exp_data["rows"]
            }
        }

        # 4. Optional accuracy metrics if actuals are available
        if val_res["has_actuals"]:
            metrics_data = compute_metrics(
                valid_df["Appliances"].values,
                pred_res["clipped_predictions"]
            )
            response_payload["metrics"] = metrics_data

        return JsonResponse(response_payload)

    except Exception as exc:
        logger.exception("Unexpected error during prediction pipeline: %s", exc)
        return JsonResponse({
            "ok": False,
            "errors": ["An internal server error occurred while computing predictions. Please check server logs."]
        }, status=500)
