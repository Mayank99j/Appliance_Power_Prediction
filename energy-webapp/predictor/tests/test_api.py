"""
API integration tests for Django endpoints (Gate 4).
Uses Django's test client.
"""
import io
import time
import json
from pathlib import Path
from django.test import TestCase, Client
from django.core.files.uploadedfile import SimpleUploadedFile

from predictor.services.config import ASSETS_DIR


class TestApiEndpoints(TestCase):
    """Test suite for all API endpoints, methods, limits, and CSRF protection."""

    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        # Fetch / to obtain a CSRF cookie
        get_resp = self.client.get("/")
        self.csrf_token = get_resp.cookies["csrftoken"].value

    def _post_file(self, url: str, filename: str, content: bytes, content_type: str = "text/csv"):
        """Helper to POST a file with valid CSRF token."""
        uploaded = SimpleUploadedFile(filename, content, content_type=content_type)
        return self.client.post(
            url,
            {"file": uploaded},
            HTTP_X_CSRFTOKEN=self.csrf_token
        )

    def test_get_index_sets_csrf_cookie(self):
        """GET / returns HTTP 200 and sets csrftoken cookie."""
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("csrftoken", resp.cookies)

    def test_api_health(self):
        """GET /api/health/ returns status 200 and health shape."""
        resp = self.client.get("/api/health/")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data.get("ok"))
        self.assertTrue(data.get("model_loaded"))
        self.assertEqual(data.get("model_name"), "Ridge + hour one-hot (NB04)")
        self.assertEqual(data.get("n_features"), 49)
        self.assertIn("python", data["versions"])
        self.assertIn("django", data["versions"])
        self.assertIn("scikit-learn", data["versions"])
        self.assertIn("pandas", data["versions"])
        self.assertIn("numpy", data["versions"])

    def test_api_meta(self):
        """GET /api/meta/ returns 200 and metadata structure."""
        resp = self.client.get("/api/meta/")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data.get("ok"))
        self.assertIn("model_card", data)
        self.assertIn("data_dictionary", data)
        self.assertIn("training_ranges", data)
        self.assertIn("reference_metrics", data)
        self.assertIn("windows", data)
        self.assertIn("limitations", data)
        self.assertIn("future_scope", data)

    def test_api_template_download(self):
        """GET /api/template/ downloads as CSV attachment."""
        resp = self.client.get("/api/template/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("text/csv", resp["Content-Type"])
        self.assertIn("attachment", resp["Content-Disposition"])
        self.assertIn("template.csv", resp["Content-Disposition"])
        lines = resp.content.decode("utf-8").strip().splitlines()
        # Header + 3 data rows = 4 lines
        self.assertEqual(len(lines), 4)

    def test_api_sample_download(self):
        """GET /api/sample/ downloads sample_test_period.csv."""
        resp = self.client.get("/api/sample/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("text/csv", resp["Content-Type"])
        self.assertIn("sample_test_period.csv", resp["Content-Disposition"])
        lines = resp.content.decode("utf-8").strip().splitlines()
        self.assertEqual(len(lines), 3948)  # header + 3947 data rows

    def test_api_comparison(self):
        """GET /api/comparison/ returns models, leakage, workflow, and figures."""
        resp = self.client.get("/api/comparison/")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data.get("ok"))
        self.assertIn("models", data)
        self.assertIn("leakage", data)
        self.assertIn("workflow", data)
        self.assertIn("figures", data)

    def test_post_predict_without_csrf_is_rejected(self):
        """POST /api/predict/ without CSRF token must return 403 Forbidden."""
        client_no_csrf = Client(enforce_csrf_checks=True)
        uploaded = SimpleUploadedFile("test.csv", b"dummy content", content_type="text/csv")
        resp = client_no_csrf.post("/api/predict/", {"file": uploaded})
        self.assertEqual(resp.status_code, 403)

    def test_get_predict_method_not_allowed(self):
        """GET /api/predict/ returns 405 Method Not Allowed."""
        resp = self.client.get("/api/predict/")
        self.assertEqual(resp.status_code, 405)

    def test_post_predict_no_file(self):
        """POST /api/predict/ with no file returns 400 Bad Request."""
        resp = self.client.post("/api/predict/", {}, HTTP_X_CSRFTOKEN=self.csrf_token)
        self.assertEqual(resp.status_code, 400)
        data = resp.json()
        self.assertFalse(data["ok"])
        self.assertIn("No file uploaded", data["errors"][0])

    def test_post_predict_non_csv_rejected(self):
        """Non-CSV file (e.g. image.png) is rejected cleanly with 400, no 500."""
        resp = self._post_file(
            "/api/predict/",
            "photo.png",
            b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR",
            content_type="image/png"
        )
        self.assertEqual(resp.status_code, 400)
        data = resp.json()
        self.assertFalse(data["ok"])

    def test_post_predict_file_over_5mb_rejected(self):
        """File over 5 MB (6 MB) is rejected cleanly with 400, no 500."""
        six_mb_content = b"a" * (6 * 1024 * 1024)
        resp = self._post_file("/api/predict/", "large.csv", six_mb_content)
        self.assertEqual(resp.status_code, 400)
        data = resp.json()
        self.assertFalse(data["ok"])
        self.assertIn("5 MB", data["errors"][0])

    def test_post_predict_sample_file_parity_metrics_and_speed(self):
        """
        Uploading sample_test_period.csv:
        - Returns 200
        - Metrics match Gate 3c
        - Explanations returned
        - Response size < 3 MB
        - Predict time < 5 seconds
        """
        sample_path = ASSETS_DIR / "sample_test_period.csv"
        with open(sample_path, "rb") as f:
            sample_bytes = f.read()

        t0 = time.time()
        resp = self._post_file("/api/predict/", "sample_test_period.csv", sample_bytes)
        elapsed = time.time() - t0

        self.assertEqual(resp.status_code, 200)
        # Check speed: must predict in under 5 seconds
        self.assertLess(elapsed, 5.0, f"Prediction took {elapsed:.2f}s, expected < 5s")

        # Check response size: must be under 3 MB
        raw_content = resp.content
        size_mb = len(raw_content) / (1024 * 1024)
        self.assertLess(size_mb, 3.0, f"Response size {size_mb:.2f} MB exceeds 3 MB limit")

        data = resp.json()
        self.assertTrue(data["ok"])
        self.assertEqual(data["summary"]["rows_predicted"], 3947)

        # Check metrics match Gate 3c
        self.assertIn("metrics", data)
        model_metrics = data["metrics"]["model"]
        self.assertAlmostEqual(model_metrics["R2"], 0.1436, delta=0.003)
        self.assertAlmostEqual(model_metrics["RMSE"], 84.25, delta=0.2)
        self.assertAlmostEqual(model_metrics["MAE"], 48.59, delta=0.2)

        # Check charts and explanations
        self.assertIn("timeseries", data["charts"])
        self.assertIn("hourly_profile", data["charts"])
        self.assertIn("prediction_histogram", data["charts"])
        self.assertIn("scatter", data["charts"])
        self.assertIn("residual_histogram", data["charts"])
        self.assertEqual(len(data["explanations"]["group_names"]), 27)

    def test_post_predict_without_appliances_omits_metrics(self):
        """Upload without Appliances returns predictions but NO metrics key."""
        sample_path = ASSETS_DIR / "sample_test_period.csv"
        with open(sample_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        # Drop Appliances column (last column)
        clean_lines = []
        for line in lines[:20]:
            parts = line.strip().split(",")
            clean_lines.append(",".join(parts[:-1]) + "\n")
        csv_bytes = "".join(clean_lines).encode("utf-8")

        resp = self._post_file("/api/predict/", "no_actuals.csv", csv_bytes)
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertTrue(data["ok"])
        self.assertFalse(data["summary"]["has_actuals"])
        self.assertNotIn("metrics", data)
        self.assertIsNone(data["charts"]["scatter"])
        self.assertIsNone(data["charts"]["residual_histogram"])
