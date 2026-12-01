"""
Tests for feature engineering service (predictor.services.features).
"""
import unittest
import pandas as pd
import numpy as np

from predictor.services.features import build_features
from predictor.services.config import get_features, get_base_columns


class TestFeatures(unittest.TestCase):
    """Test suite for feature construction and column ordering."""

    def setUp(self):
        self.expected_features = get_features()
        self.base_columns = get_base_columns()

    def test_five_row_upload_produces_exact_49_features(self):
        """A 5-row upload must produce 49 columns in exact bundle['features'] order."""
        # Create a 5-row DataFrame with identical hour (hour 14, Saturday)
        data = {
            "date": pd.date_range("2016-05-01 14:00:00", periods=5, freq="10min")
        }
        for col in self.base_columns:
            data[col] = np.random.uniform(10.0, 30.0, size=5)

        df = pd.DataFrame(data)
        features_df = build_features(df)

        self.assertEqual(features_df.shape, (5, 49))
        self.assertListEqual(list(features_df.columns), self.expected_features)

        # Check all 23 hour columns are present
        for h in range(1, 24):
            self.assertIn(f"h_{h}", features_df.columns)
            if h == 14:
                self.assertTrue((features_df[f"h_{h}"] == 1).all())
            else:
                self.assertTrue((features_df[f"h_{h}"] == 0).all())

        # May 1, 2016 was a Sunday (dayofweek = 6), so is_weekend must be 1
        self.assertTrue((features_df["is_weekend"] == 1).all())

    def test_weekday_and_different_hours(self):
        """Verify weekday (is_weekend == 0) and multiple hours."""
        # May 2, 2016 was a Monday (dayofweek = 0)
        data = {
            "date": [
                pd.Timestamp("2016-05-02 00:00:00"),  # hour 0 (all dummies 0)
                pd.Timestamp("2016-05-02 01:10:00"),  # hour 1
                pd.Timestamp("2016-05-02 23:50:00"),  # hour 23
            ]
        }
        for col in self.base_columns:
            data[col] = [1.0, 2.0, 3.0]

        df = pd.DataFrame(data)
        features_df = build_features(df)

        self.assertEqual(features_df.shape, (3, 49))
        self.assertTrue((features_df["is_weekend"] == 0).all())

        # Row 0: hour 0 -> baseline dropped, all h_1..h_23 must be 0
        for h in range(1, 24):
            self.assertEqual(features_df.loc[0, f"h_{h}"], 0)

        # Row 1: hour 1 -> h_1 = 1, others 0
        self.assertEqual(features_df.loc[1, "h_1"], 1)
        self.assertEqual(features_df.loc[1, "h_2"], 0)

        # Row 2: hour 23 -> h_23 = 1, others 0
        self.assertEqual(features_df.loc[2, "h_23"], 1)
        self.assertEqual(features_df.loc[2, "h_22"], 0)


if __name__ == "__main__":
    unittest.main()
