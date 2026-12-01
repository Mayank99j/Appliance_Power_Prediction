"""
Parity and numerical verification tests (Gate 3).
Verifies that the webapp prediction pipeline produces identical predictions
and metrics compared to the original model bundle and test window data.
"""
import unittest
from pathlib import Path
import pandas as pd
import numpy as np

from predictor.services.predictor import predict_dataset, get_model_bundle
from predictor.services.explain import compute_explanations
from predictor.services.evaluate import compute_metrics
from predictor.services.validator import validate_csv
from predictor.services.config import ASSETS_DIR


class TestParity(unittest.TestCase):
    """Test suite verifying mathematical parity and reference metric reproduction."""

    @classmethod
    def setUpClass(cls):
        cls.sample_path = ASSETS_DIR / "sample_test_period.csv"
        assert cls.sample_path.exists(), "sample_test_period.csv must exist in assets"

        with open(cls.sample_path, "rb") as f:
            cls.sample_bytes = f.read()

        cls.val_res = validate_csv(cls.sample_bytes, filename="sample_test_period.csv")
        assert len(cls.val_res["fatal"]) == 0, f"Validation fatal errors: {cls.val_res['fatal']}"
        cls.valid_df = cls.val_res["valid_df"]
        assert len(cls.valid_df) == 3947, f"Expected 3947 rows, got {len(cls.valid_df)}"

        cls.pred_res = predict_dataset(cls.valid_df)
        cls.raw_preds = cls.pred_res["raw_predictions"]
        cls.clipped_preds = cls.pred_res["clipped_predictions"]
        cls.bundle = get_model_bundle()

    def test_gate_3b_prediction_parity(self):
        """Raw predictions from webapp pipeline equal model.predict directly with diff < 1e-6."""
        model = self.bundle["model"]
        features_df = self.pred_res["features_df"]

        direct_preds = model.predict(features_df)
        max_abs_diff = float(np.max(np.abs(self.raw_preds - direct_preds)))

        self.assertLess(
            max_abs_diff,
            1e-6,
            f"Prediction parity failed! Max absolute difference: {max_abs_diff}"
        )

    def test_gate_3c_metrics_within_tolerances(self):
        """
        Metrics on clipped predictions must be within stated tolerances:
        R2 within 0.1436 +/- 0.003
        RMSE within 84.25 +/- 0.2
        MAE within 48.59 +/- 0.2
        and not worse than raw-prediction metrics.
        """
        y_true = self.valid_df["Appliances"].values
        raw_metrics = compute_metrics(y_true, self.raw_preds)
        clipped_metrics = compute_metrics(y_true, self.clipped_preds)

        raw_r2 = raw_metrics["model"]["R2"]
        raw_rmse = raw_metrics["model"]["RMSE"]
        raw_mae = raw_metrics["model"]["MAE"]

        clipped_r2 = clipped_metrics["model"]["R2"]
        clipped_rmse = clipped_metrics["model"]["RMSE"]
        clipped_mae = clipped_metrics["model"]["MAE"]

        # Check tolerances
        self.assertAlmostEqual(clipped_r2, 0.1436, delta=0.003, msg="R2 outside tolerance [0.1406, 0.1466]")
        self.assertAlmostEqual(clipped_rmse, 84.25, delta=0.2, msg="RMSE outside tolerance [84.05, 84.45]")
        self.assertAlmostEqual(clipped_mae, 48.59, delta=0.2, msg="MAE outside tolerance [48.39, 48.79]")

        # Clipped metrics should be at least as good as raw
        self.assertGreaterEqual(clipped_r2, raw_r2 - 1e-4)
        self.assertLessEqual(clipped_rmse, raw_rmse + 1e-4)
        self.assertLessEqual(clipped_mae, raw_mae + 1e-4)

    def test_gate_3d_explanation_linear_sum(self):
        """
        For 100 random rows: intercept + sum of group contributions
        equals the raw prediction within 1e-6.
        """
        np.random.seed(42)
        n_rows = len(self.valid_df)
        sample_indices = np.random.choice(n_rows, size=100, replace=False)

        features_df = self.pred_res["features_df"]
        sample_features = features_df.iloc[sample_indices]
        sample_raw_preds = self.raw_preds[sample_indices]

        exp_res = compute_explanations(sample_features, cap=100)
        intercept = self.bundle["model"].named_steps["model"].intercept_
        raw_grouped = exp_res["raw_grouped_contribs"]

        reconstructed_preds = intercept + raw_grouped.sum(axis=1)
        max_diff = float(np.max(np.abs(sample_raw_preds - reconstructed_preds)))

        self.assertLess(
            max_diff,
            1e-6,
            f"Explanation sum failed! Max discrepancy: {max_diff}"
        )


if __name__ == "__main__":
    unittest.main()
