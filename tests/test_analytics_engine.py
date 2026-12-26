import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import duckdb

from app.services.analytics import engine


class TestAnalyticsEngine(unittest.TestCase):

    def setUp(self):

        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)

        self.root = Path(self.temp_dir.name)

        self.run_id = "20261226T000000Z-aaaaaaaa"

        self.gold_dir = self.root / self.run_id
        self.gold_dir.mkdir()

        patcher = patch.object(
            engine, "GOLD_ROOT", self.root
        )

        patcher.start()
        self.addCleanup(patcher.stop)

        self.manifest = {
            "dataset_id": "olist_ecommerce",
            "layer": "gold",
            "run_id": self.run_id,
            "status": "PUBLISHED",
            "validation": "PASS",
            "gold_table_count": 6
        }

        self.write_manifest()

        self.create_test_data()

    def write_manifest(self):

        (self.gold_dir / "manifest.json").write_text(
            json.dumps(self.manifest),
            encoding="utf-8"
        )

    def create_test_data(self):

        con = duckdb.connect()

        try:

            # Three orders
            con.sql("""
                SELECT * FROM (
                    VALUES
                        ('O1', 'delivered'),
                        ('O2', 'canceled'),
                        ('O3', 'delivered')
                ) AS t(order_id, order_status)
            """).write_parquet(
                str(self.gold_dir / "fact_orders.parquet")
            )

            # O1 contains multiple items from seller A
            con.sql("""
                SELECT * FROM (
                    VALUES
                        ('A', 'O1'),
                        ('A', 'O1'),
                        ('A', 'O2'),
                        ('B', 'O1'),
                        ('B', 'O3')
                ) AS t(seller_id, order_id)
            """).write_parquet(
                str(
                    self.gold_dir
                    / "fact_order_items.parquet"
                )
            )

            # Monthly delivered GMV doubles
            con.sql("""
                SELECT * FROM (
                    VALUES
                        (DATE '2018-01-01', 1, 1, 100, 100),
                        (DATE '2018-02-01', 1, 1, 200, 200)
                ) AS t(
                    order_date,
                    total_orders,
                    delivered_orders,
                    total_ordered_gmv,
                    delivered_gmv
                )
            """).write_parquet(
                str(
                    self.gold_dir
                    / "daily_order_kpis.parquet"
                )
            )

            # Placeholder tables for other views.
            # These tests query only sellers and monthly KPIs.
            for table in (
                "fact_order_reviews",
                "dim_zip_geolocation",
                "state_delivery_kpis"
            ):

                con.sql("""
                    SELECT 1 AS placeholder
                """).write_parquet(
                    str(self.gold_dir / f"{table}.parquet")
                )

        finally:
            con.close()

    def test_seller_performance(self):

        result = engine.run_analytics(
            "seller_performance",
            self.run_id
        )

        self.assertEqual(result["status"], "PASS")

        rows = result["results"]

        self.assertEqual(len(rows), 2)

        self.assertEqual(rows[0]["seller_id"], "B")
        self.assertEqual(rows[0]["delivered_orders"], 2)

        self.assertEqual(rows[1]["seller_id"], "A")
        self.assertEqual(rows[1]["total_orders"], 2)
        self.assertEqual(rows[1]["delivery_rate_pct"], 50.0)

    def test_monthly_growth(self):

        result = engine.run_analytics(
            "monthly_sales",
            self.run_id
        )

        rows = result["results"]

        self.assertIsNone(rows[0]["monthly_growth_pct"])
        self.assertEqual(rows[1]["monthly_growth_pct"], 100.0)

    def test_invalid_query(self):

        with self.assertRaises(ValueError):

            engine.run_analytics(
                "delete_orders",
                self.run_id
            )

    def test_invalid_run_id(self):

        with self.assertRaises(ValueError):

            engine.run_analytics(
                "seller_performance",
                "../invalid"
            )

    def test_invalid_manifest(self):

        self.manifest["status"] = "FAILED"
        self.write_manifest()

        with self.assertRaises(ValueError):

            engine.run_analytics(
                "seller_performance",
                self.run_id
            )

    def test_result_limit(self):

        with patch.object(engine, "MAX_ROWS", 1):

            result = engine.run_analytics(
                "seller_performance",
                self.run_id
            )

        self.assertEqual(result["row_count"], 1)
        self.assertTrue(result["truncated"])


if __name__ == "__main__":
    unittest.main()