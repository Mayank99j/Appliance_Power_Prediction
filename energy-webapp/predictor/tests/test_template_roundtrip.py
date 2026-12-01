"""
Round-trip test for template download and prediction (Gate 4).
Downloads template.csv via GET /api/template/ and uploads it back to POST /api/predict/.
"""
from django.test import TestCase, Client
from django.core.files.uploadedfile import SimpleUploadedFile


class TestTemplateRoundtrip(TestCase):
    """Verify template round-trip from download to prediction."""

    def test_template_download_and_upload_roundtrip(self):
        """The downloaded template must upload without any errors."""
        client = Client(enforce_csrf_checks=True)

        # 1. Access / to obtain CSRF cookie
        index_resp = client.get("/")
        self.assertEqual(index_resp.status_code, 200)
        csrf_token = index_resp.cookies["csrftoken"].value

        # 2. Download template.csv
        template_resp = client.get("/api/template/")
        self.assertEqual(template_resp.status_code, 200)
        template_bytes = template_resp.content
        self.assertGreater(len(template_bytes), 0)

        # 3. Upload downloaded template.csv to /api/predict/
        uploaded_file = SimpleUploadedFile("template.csv", template_bytes, content_type="text/csv")
        predict_resp = client.post(
            "/api/predict/",
            {"file": uploaded_file},
            HTTP_X_CSRFTOKEN=csrf_token
        )

        self.assertEqual(predict_resp.status_code, 200)
        data = predict_resp.json()
        self.assertTrue(data["ok"])

        # 4. Check validation and predictions
        val = data["validation"]
        self.assertTrue(val["passed"])
        self.assertEqual(len(val["row_errors"]), 0)
        self.assertEqual(val["rows_predicted"], 3)
        self.assertEqual(val["rows_skipped"], 0)

        # Check 3 predictions exist
        self.assertEqual(len(data["predictions"]), 3)
        for pred in data["predictions"]:
            self.assertIn("row", pred)
            self.assertIn("date", pred)
            self.assertIn("predicted_wh", pred)
            self.assertGreaterEqual(pred["predicted_wh"], 0.0)
