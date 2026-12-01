"""
Tests for CSV validation service (predictor.services.validator).
"""
import unittest
import io
import pandas as pd
from predictor.services.validator import validate_csv
from predictor.services.config import get_contract_columns, get_base_columns


class TestValidator(unittest.TestCase):
    """Test suite covering all FATAL, ROW ERROR, and WARNING validation rules."""

    def setUp(self):
        # Build a valid 5-row CSV payload as baseline
        self.base_cols = get_base_columns()
        self.contract_cols = get_contract_columns()
        data = {
            "date": [f"2016-05-01 1{i}:00:00" for i in range(5)]
        }
        for col in self.base_cols:
            if col == "lights":
                data[col] = [10, 20, 0, 10, 0]
            elif col.startswith("RH"):
                data[col] = [50.0, 55.0, 48.0, 52.0, 51.0]
            elif col == "Press_mm_hg":
                data[col] = [750.0, 755.0, 760.0, 752.0, 748.0]
            else:
                data[col] = [20.0, 21.0, 19.5, 20.5, 22.0]
        data["Appliances"] = [100, 120, 80, 90, 110]
        self.valid_df = pd.DataFrame(data)

    def _df_to_bytes(self, df: pd.DataFrame, encoding: str = "utf-8") -> bytes:
        buf = io.StringIO()
        df.to_csv(buf, index=False)
        return buf.getvalue().encode(encoding)

    def test_valid_csv_passes_cleanly(self):
        """A valid CSV should have no fatal errors and no row errors."""
        csv_bytes = self._df_to_bytes(self.valid_df)
        res = validate_csv(csv_bytes)
        self.assertEqual(len(res["fatal"]), 0)
        self.assertEqual(len(res["row_errors"]), 0)
        self.assertEqual(res["rows_predicted"], 5)
        self.assertEqual(res["rows_skipped"], 0)
        self.assertTrue(res["has_actuals"])

    def test_missing_column_with_typo_hint(self):
        """Typo 'Temp_out' instead of 'T_out' should produce a fatal error with 'did you mean' hint."""
        df = self.valid_df.rename(columns={"T_out": "Temp_out"})
        res = validate_csv(self._df_to_bytes(df))
        self.assertGreater(len(res["fatal"]), 0)
        fatal_msg = " ".join(res["fatal"])
        self.assertIn("Missing required column 'T_out'", fatal_msg)
        self.assertIn("Did you mean 'Temp_out'", fatal_msg)

    def test_shuffled_column_order(self):
        """Column order should be completely free; predictions still work."""
        shuffled_cols = list(self.valid_df.columns)
        shuffled_cols.reverse()
        shuffled_df = self.valid_df[shuffled_cols]
        res = validate_csv(self._df_to_bytes(shuffled_df))
        self.assertEqual(len(res["fatal"]), 0)
        self.assertEqual(res["rows_predicted"], 5)

    def test_extra_column_ignored_with_warning(self):
        """Extra columns like 'rv1' and 'rv2' should be ignored with a warning."""
        df = self.valid_df.copy()
        df["rv1"] = [1.1, 2.2, 3.3, 4.4, 5.5]
        df["rv2"] = [9.9, 8.8, 7.7, 6.6, 5.5]
        res = validate_csv(self._df_to_bytes(df))
        self.assertEqual(len(res["fatal"]), 0)
        self.assertEqual(res["rows_predicted"], 5)
        warning_msg = " ".join(res["warnings"])
        self.assertIn("Ignored 2 extra column(s)", warning_msg)
        self.assertIn("rv1", warning_msg)

    def test_three_corrupted_rows_skipped_and_listed(self):
        """3 corrupted rows should be skipped, listed, and other rows predicted."""
        # Create 8 rows total, corrupt rows 2, 4, 7 (1-indexed: 2, 4, 7)
        rows = []
        for i in range(8):
            row = dict(self.valid_df.iloc[i % 5])
            row["date"] = f"2016-05-01 1{i}:00:00"
            rows.append(row)
        # Corrupt row 1 (0-indexed, so 2nd row): bad date
        rows[1]["date"] = "invalid-date-string"
        # Corrupt row 3 (4th row): string in temperature T1
        rows[3]["T1"] = "corrupt"
        # Corrupt row 6 (7th row): negative lights
        rows[6]["lights"] = -50
        df = pd.DataFrame(rows)

        res = validate_csv(self._df_to_bytes(df))
        self.assertEqual(len(res["fatal"]), 0)
        self.assertEqual(res["rows_skipped"], 3)
        self.assertEqual(res["rows_predicted"], 5)
        err_rows = [e["row"] for e in res["row_errors"]]
        self.assertEqual(err_rows, [2, 4, 7])

    def test_humidity_above_100_skipped_as_row_error(self):
        """Humidity RH_1 = 150 must be skipped as a row error."""
        df = self.valid_df.copy()
        df.at[2, "RH_1"] = 150.0
        res = validate_csv(self._df_to_bytes(df))
        self.assertEqual(len(res["fatal"]), 0)
        self.assertEqual(res["rows_skipped"], 1)
        self.assertEqual(res["row_errors"][0]["row"], 3)
        self.assertIn("Relative humidity", res["row_errors"][0]["reason"])

    def test_out_of_training_range_warning_with_row_share(self):
        """T_out = 60 is within physical limits but outside training range; triggers warning with share."""
        df = self.valid_df.copy()
        # Set T_out = 60 on 2 out of 5 rows (40%)
        df.at[0, "T_out"] = 60.0
        df.at[1, "T_out"] = 60.0
        res = validate_csv(self._df_to_bytes(df))
        self.assertEqual(len(res["fatal"]), 0)
        self.assertEqual(res["rows_predicted"], 5)
        warning_msg = " ".join(res["warnings"])
        self.assertIn("Warning: T_out outside training range", warning_msg)
        self.assertIn("40.0%", warning_msg)

    def test_empty_file_fatal(self):
        """Empty file or 0-byte input must return fatal error."""
        res = validate_csv(b"")
        self.assertGreater(len(res["fatal"]), 0)

    def test_header_only_fatal(self):
        """CSV with header only and 0 data rows must return fatal error."""
        header_csv = ",".join(self.valid_df.columns) + "\n"
        res = validate_csv(header_csv.encode("utf-8"))
        self.assertGreater(len(res["fatal"]), 0)
        self.assertIn("no data rows", res["fatal"][0])

    def test_utf8_bom_handled(self):
        """CSV encoded with UTF-8 BOM must parse seamlessly."""
        csv_bytes = self._df_to_bytes(self.valid_df, encoding="utf-8-sig")
        res = validate_csv(csv_bytes)
        self.assertEqual(len(res["fatal"]), 0)
        self.assertEqual(res["rows_predicted"], 5)

    def test_duplicate_timestamps_warning(self):
        """Duplicate dates should trigger a duplicate timestamp warning."""
        df = self.valid_df.copy()
        df.at[1, "date"] = df.at[0, "date"]  # duplicate
        res = validate_csv(self._df_to_bytes(df))
        self.assertEqual(len(res["fatal"]), 0)
        self.assertTrue(any("duplicate timestamps" in w for w in res["warnings"]))

    def test_no_appliances_column(self):
        """Upload without Appliances column should succeed with has_actuals=False."""
        df = self.valid_df.drop(columns=["Appliances"])
        res = validate_csv(self._df_to_bytes(df))
        self.assertEqual(len(res["fatal"]), 0)
        self.assertFalse(res["has_actuals"])
        self.assertEqual(res["rows_predicted"], 5)

    def test_non_numeric_date_entirely_fatal(self):
        """If all date values are unparseable, fatal error."""
        df = self.valid_df.copy()
        df["date"] = ["bad_date_1", "bad_date_2", "bad_date_3", "bad_date_4", "bad_date_5"]
        res = validate_csv(self._df_to_bytes(df))
        self.assertGreater(len(res["fatal"]), 0)
        self.assertIn("could not be parsed", res["fatal"][0])


if __name__ == "__main__":
    unittest.main()
