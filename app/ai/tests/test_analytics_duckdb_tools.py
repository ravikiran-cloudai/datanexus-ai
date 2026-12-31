import json
import unittest

from unittest.mock import patch
from pydantic import ValidationError

from app.ai.tools import analytics_duckdb_tools
from app.ai.tools.registry import ToolRegistry
from app.ai.tools.executor import ToolExecutor


class TestAnalyticsDuckDBTools(unittest.TestCase):

    def setUp(self):

        self.run_id = "20261226T175943Z-0d5f4d4d"

        analytics_patch = patch.object(
            analytics_duckdb_tools,
            "run_analytics"
        )

        self.mock_analytics = analytics_patch.start()

        self.addCleanup(analytics_patch.stop)

        self.registry = ToolRegistry()

        analytics_duckdb_tools.register_analytics_tools(
            self.registry,
            gold_run_id=self.run_id
        )

        self.executor = ToolExecutor(self.registry)

        self.permissions = frozenset({
            "analytics:read"
        })

        self.delivery_row = {
            "customer_state": "RJ",
            "total_orders": 100,
            "delivered_orders": 100,
            "eligible_deliveries": 100,
            "excluded_deliveries": 0,
            "late_deliveries": 10,
            "on_time_deliveries": 90,
            "late_delivery_pct": 10.0
        }

        self.mock_analytics.return_value = {
            "status": "PASS",
            "gold_run_id": self.run_id,
            "truncated": False,
            "results": [self.delivery_row]
        }

    def execute_delivery(self):

        return self.executor.execute(
            "get_delivery_performance",
            '{"customer_state": "RJ"}',
            self.permissions
        )

    def test_delivery_performance(self):

        result = json.loads(self.execute_delivery())

        self.assertEqual(
            result["late_delivery_pct"],
            10.0
        )

        self.assertEqual(
            result["customer_state"],
            "RJ"
        )

        self.mock_analytics.assert_called_once_with(
            query_name="delivery_performance",
            run_id=self.run_id
        )

    def test_missing_state(self):

        self.mock_analytics.return_value["results"] = []

        with self.assertRaises(LookupError):
            self.execute_delivery()

    def test_duplicate_state(self):

        self.mock_analytics.return_value["results"] = [
            self.delivery_row,
            self.delivery_row
        ]

        with self.assertRaises(ValueError):
            self.execute_delivery()

    def test_truncated_delivery(self):

        self.mock_analytics.return_value["truncated"] = True

        with self.assertRaises(ValueError):
            self.execute_delivery()

    def test_seller_performance(self):

        self.mock_analytics.return_value["results"] = [
            {
                "seller_id": f"seller-{i}",
                "total_orders": 100,
                "delivered_orders": 90,
                "delivery_rate_pct": 90.0,
                "seller_rank": i
            }
            for i in range(1, 4)
        ]

        result = self.executor.execute(
            "get_seller_performance",
            '{"limit": 2}',
            self.permissions
        )

        data = json.loads(result)

        self.assertEqual(data["row_count"], 2)
        self.assertEqual(len(data["results"]), 2)

        self.mock_analytics.assert_called_once_with(
            query_name="seller_performance",
            run_id=self.run_id
        )

    def test_invalid_seller_limit(self):

        with self.assertRaises(ValidationError):

            self.executor.execute(
                "get_seller_performance",
                '{"limit": 500}',
                self.permissions
            )

        self.mock_analytics.assert_not_called()

    def test_failed_analytics(self):

        self.mock_analytics.return_value["status"] = "FAIL"

        with self.assertRaises(ValueError):
            self.execute_delivery()


if __name__ == "__main__":
    unittest.main()