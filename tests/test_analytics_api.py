import os
import unittest

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.main import app
from app.services.analytics import engine


RUN_ID = "20261226T175943Z-0d5f4d4d"


class TestAnalyticsAPI(unittest.TestCase):

    def setUp(self):
        self.client = TestClient(app)

    def tearDown(self):
        self.client.close()

    def test_available_queries(self):

        response = self.client.get(
            "/api/v1/analytics/queries"
        )

        self.assertEqual(response.status_code, 200)

        self.assertIn(
            "delivery_performance",
            response.json()["available_queries"]
        )

    def test_invalid_query(self):

        response = self.client.get(
            "/api/v1/analytics/invalid_query",
            params={"run_id": RUN_ID}
        )

        self.assertEqual(response.status_code, 422)

    def test_invalid_run_id(self):

        response = self.client.get(
            "/api/v1/analytics/delivery_performance",
            params={"run_id": "invalid"}
        )

        self.assertEqual(response.status_code, 422)

    def test_missing_gold_run(self):

        with TemporaryDirectory() as directory:

            with patch.object(
                engine, "GOLD_ROOT", Path(directory)
            ):

                response = self.client.get(
                    "/api/v1/analytics/delivery_performance",
                    params={"run_id": RUN_ID}
                )

        self.assertEqual(response.status_code, 404)

    def test_analytics_success(self):

        result = {
            "status": "PASS",
            "dataset_id": "olist_ecommerce",
            "gold_run_id": RUN_ID,
            "query_name": "delivery_performance",
            "row_count": 1,
            "truncated": False,
            "results": [
                {
                    "customer_state": "AL",
                    "late_delivery_pct": 21.41
                }
            ]
        }

        with TemporaryDirectory() as directory:

            gold_root = Path(directory)

            (gold_root / RUN_ID).mkdir()

            with patch.object(
                engine, "GOLD_ROOT", gold_root
            ), patch.object(
                engine, "run_analytics", return_value=result
            ) as mock_engine:

                response = self.client.get(
                    "/api/v1/analytics/delivery_performance",
                    params={"run_id": RUN_ID}
                )

                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), result)

                mock_engine.assert_called_once_with(
                    query_name="delivery_performance",
                    run_id=RUN_ID
                )

    @unittest.skipUnless(
        os.getenv("RUN_ANALYTICS_INTEGRATION") == "1",
        "Analytics integration test disabled"
    )
    def test_actual_delivery_performance(self):

        response = self.client.get(
            "/api/v1/analytics/delivery_performance",
            params={"run_id": RUN_ID}
        )

        self.assertEqual(response.status_code, 200)

        data = response.json()

        self.assertEqual(data["row_count"], 27)
        self.assertFalse(data["truncated"])

        al = next(
            row for row in data["results"]
            if row["customer_state"] == "AL"
        )

        self.assertAlmostEqual(
            al["late_delivery_pct"],
            21.41,
            places=2
        )


if __name__ == "__main__":
    unittest.main()