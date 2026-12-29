"""Offline tests for the dashboard; no server or experiment execution."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from src.presenter import dashboard


class DashboardTests(unittest.TestCase):
    def test_prediction_path_is_repository_relative(self):
        root = Path(dashboard.__file__).resolve().parents[2]
        self.assertEqual(dashboard.PREDICTIONS_PATH, root / "data/traces/predictions.csv")

    def test_missing_prediction_file_shows_demo_instruction(self):
        with tempfile.TemporaryDirectory() as tmp:
            with patch.object(dashboard, "PREDICTIONS_PATH", Path(tmp) / "missing.csv"):
                response = dashboard.home()
            self.assertEqual(response.status_code, 200)
            self.assertIn(b"make demo", response.body)

    def test_valid_prediction_and_malformed_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "predictions.csv"
            with patch.object(dashboard, "PREDICTIONS_PATH", path):
                path.write_text("t,score,label\n1,0.7,1\n")
                response = dashboard.home()
                self.assertEqual(response.status_code, 200)
                self.assertIn(b"0.700", response.body)
                for content in ("", "wrong,columns\n", "t,score,label\n1,bad,1\n"):
                    path.write_text(content)
                    response = dashboard.home()
                    self.assertEqual(response.status_code, 503)
                    self.assertIn(b"Predictions unavailable", response.body)
