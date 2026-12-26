import importlib.util
import json
import os
import sys
import tempfile
import unittest

from pathlib import Path
from unittest.mock import Mock, patch

import duckdb


ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(0, str(ROOT / "scripts"))

from gold_olist import digest


spec = importlib.util.spec_from_file_location(
    "gold_lambda_handler",
    ROOT / "lambdas/gold_process/lambda_function.py",
)

gold_lambda = importlib.util.module_from_spec(spec)
spec.loader.exec_module(gold_lambda)


class TestGoldLambda(unittest.TestCase):

    def setUp(self):

        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)

        self.root = Path(temp.name)

        self.run_id = "20261225T211515Z-3bd57462"

        self.silver_bucket = "test-silver"
        self.gold_bucket = "test-gold"

        self.prefix = (
            f"olist_ecommerce/v1/runs/{self.run_id}/"
        )

        self.objects = {}
        self.uploads = []

        self.s3 = Mock()
        self.s3.download_file.side_effect = self.download
        self.s3.upload_file.side_effect = self.upload

        self.create_silver_data()


    def download(self, bucket, key, filename):

        Path(filename).write_bytes(
            self.objects[(bucket, key)]
        )


    def upload(self, filename, bucket, key, ExtraArgs=None):

        self.objects[(bucket, key)] = (
            Path(filename).read_bytes()
        )

        self.uploads.append(key)


    def create_silver_data(self):

        queries = {

            "orders": """
                SELECT *
                FROM (VALUES

                    ('o1', 'c1', 'delivered',
                     TIMESTAMP '2026-01-01',
                     TIMESTAMP '2026-01-05',
                     TIMESTAMP '2026-01-04'),

                    ('o2', 'c2', 'delivered',
                     TIMESTAMP '2026-01-01',
                     TIMESTAMP '2026-01-04 15:00:00',
                     TIMESTAMP '2026-01-04')

                ) AS t(
                    order_id,
                    customer_id,
                    order_status,
                    order_purchase_timestamp,
                    order_delivered_customer_date,
                    order_estimated_delivery_date
                )
            """,

            "customers": """
                SELECT *
                FROM (VALUES
                    ('c1', 'u1', 'SP', '01001'),
                    ('c2', 'u2', 'SP', '01002')
                ) AS t(
                    customer_id,
                    customer_unique_id,
                    customer_state,
                    customer_zip_code_prefix
                )
            """,

            "order_items": """
                SELECT *
                FROM (VALUES

                    ('o1', 1, 'p1', 's1',
                     TIMESTAMP '2026-01-03',
                     10.00, 1.00),

                    ('o1', 2, 'p2', 's1',
                     TIMESTAMP '2026-01-03',
                     20.00, 2.00),

                    ('o2', 1, 'p3', 's2',
                     TIMESTAMP '2026-01-03',
                     5.00, 1.00)

                ) AS t(
                    order_id,
                    order_item_id,
                    product_id,
                    seller_id,
                    shipping_limit_date,
                    price,
                    freight_value
                )
            """,

            "order_payments": """
                SELECT *
                FROM (VALUES
                    ('o1', 15.00),
                    ('o1', 18.00),
                    ('o2', 6.00)
                ) AS t(
                    order_id,
                    payment_value
                )
            """,

            "products": """
                SELECT *
                FROM (VALUES
                    ('p1', 'livros'),
                    ('p2', 'beleza'),
                    ('p3', NULL)
                ) AS t(
                    product_id,
                    product_category_name
                )
            """,

            "category_translation": """
                SELECT
                    'livros' AS product_category_name,
                    'books' AS product_category_name_english
            """,

            "sellers": """
                SELECT *
                FROM (VALUES
                    ('s1', 'sao paulo', 'SP', '01001'),
                    ('s2', 'sao paulo', 'SP', '01002')
                ) AS t(
                    seller_id,
                    seller_city,
                    seller_state,
                    seller_zip_code_prefix
                )
            """,

            "order_reviews": """
                SELECT *
                FROM (VALUES

                    (1, 'r1', 'o1', 5, 'Good', 'Great service',
                     TIMESTAMP '2026-01-06',
                     TIMESTAMP '2026-01-07',
                     TRUE),

                    (2, 'r1', 'o2', 2, NULL, NULL,
                     TIMESTAMP '2026-01-05',
                     TIMESTAMP '2026-01-06',
                     TRUE)

                ) AS t(
                    _source_record_number,
                    review_id,
                    order_id,
                    review_score,
                    review_comment_title,
                    review_comment_message,
                    review_creation_date,
                    review_answer_timestamp,
                    _dq_repeated_review_id
                )
            """,

            "geolocation": """
                SELECT *
                FROM (VALUES

                    ('01001', -23.50, -46.60,
                     'sao paulo', 'SP'),

                    ('01001', -23.60, -46.70,
                     'sao paulo', 'SP'),

                    ('01002', -23.55, -46.65,
                     'sao paulo', 'SP'),

                    ('01002', 95.00, -43.00,
                     'rio de janeiro', 'RJ'),

                    ('invalid', -23.50, -46.60,
                     'sao paulo', 'SP')

                ) AS t(
                    geolocation_zip_code_prefix,
                    geolocation_lat,
                    geolocation_lng,
                    geolocation_city,
                    geolocation_state
                )
            """,
        }

        files = []

        with duckdb.connect() as con:

            for table, query in queries.items():

                path = self.root / f"{table}.parquet"

                relation = con.sql(query)

                count = relation.aggregate(
                    "COUNT(*)"
                ).fetchall()[0][0]

                relation.write_parquet(str(path))

                self.objects[
                    (
                        self.silver_bucket,
                        self.prefix + path.name,
                    )
                ] = path.read_bytes()

                files.append({
                    "file": path.name,
                    "silver_rows": count,
                    "output_sha256": digest(path),
                })

        manifest = {
            "dataset_id": "olist_ecommerce",
            "run_id": self.run_id,
            "status": "PUBLISHED",
            "files": files,
        }

        self.objects[
            (
                self.silver_bucket,
                self.prefix + "manifest.json",
            )
        ] = json.dumps(manifest).encode()


    def invoke(self, status="PASS"):

        event = {
            "status": status,
            "run_id": self.run_id,
            "silver_bucket": self.silver_bucket,
            "silver_prefix": self.prefix,
        }

        with patch.dict(os.environ, {
            "SILVER_BUCKET": self.silver_bucket,
            "GOLD_BUCKET": self.gold_bucket,
        }), patch.object(
            gold_lambda.boto3,
            "client",
            return_value=self.s3,
        ), patch.object(
            gold_lambda,
            "SQL_DIR",
            ROOT / "sql/gold",
        ):

            return gold_lambda.lambda_handler(
                event, None
            )


    def query_gold(self, result, filename, sql):

        key = result["gold_prefix"] + filename

        path = self.root / f"gold_{filename}"

        path.write_bytes(
            self.objects[(self.gold_bucket, key)]
        )

        with duckdb.connect() as con:

            return con.execute(
                sql,
                [str(path)],
            ).fetchall()[0]


    def test_successful_gold_processing(self):

        result = self.invoke()

        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["tables"], 6)

        # Six Parquet files and one manifest
        self.assertEqual(len(self.uploads), 7)

        # Nine input Parquet files and one manifest
        self.assertEqual(
            self.s3.download_file.call_count,
            10,
        )

        self.assertTrue(
            self.uploads[-1].endswith("manifest.json")
        )

        # Validate order grain and monetary totals
        rows = self.query_gold(
            result,
            "fact_orders.parquet",
            """
            SELECT
                COUNT(*),
                COUNT(DISTINCT order_id),
                SUM(item_value),
                SUM(payment_value)
            FROM read_parquet(?)
            """,
        )

        self.assertEqual(rows, (2, 2, 35, 39))

        # Validate order item grain and category fallback
        items = self.query_gold(
            result,
            "fact_order_items.parquet",
            """
            SELECT
                COUNT(*),
                SUM(line_total_value),

                COUNT(*) FILTER (
                    WHERE product_category_display_name = 'books'
                ),

                COUNT(*) FILTER (
                    WHERE product_category_display_name = 'beleza'
                ),

                COUNT(*) FILTER (
                    WHERE product_category_display_name = 'Uncategorized'
                )

            FROM read_parquet(?)
            """,
        )

        self.assertEqual(items, (3, 39, 1, 1, 1))

        # Validate repeated review IDs
        reviews = self.query_gold(
            result,
            "fact_order_reviews.parquet",
            """
            SELECT
                COUNT(*),
                COUNT(DISTINCT source_record_number),
                COUNT(*) FILTER (
                    WHERE repeated_review_id
                ),
                COUNT(*) FILTER (
                    WHERE has_review_comment
                )

            FROM read_parquet(?)
            """,
        )

        self.assertEqual(reviews, (2, 2, 2, 1))

        # Validate geographical aggregation
        geography = self.query_gold(
            result,
            "dim_zip_geolocation.parquet",
            """
            SELECT
                COUNT(*),
                SUM(source_geo_rows),
                SUM(valid_coordinate_rows),
                COUNT(*) FILTER (
                    WHERE state_conflict
                )
            FROM read_parquet(?)
            """,
        )

        self.assertEqual(geography, (2, 4, 3, 1))

        # Validate delivery percentage
        delivery = self.query_gold(
            result,
            "state_delivery_kpis.parquet",
            """
            SELECT
                delivered_orders,
                eligible_deliveries,
                late_deliveries,
                on_time_deliveries,
                late_delivery_pct
            FROM read_parquet(?)
            """,
        )

        self.assertEqual(delivery, (2, 2, 1, 1, 50))

        # Validate Gold manifest
        manifest = json.loads(
            self.objects[
                (
                    self.gold_bucket,
                    result["gold_prefix"] + "manifest.json",
                )
            ]
        )

        self.assertEqual(
            manifest["source_table_count"], 9
        )

        self.assertEqual(
            manifest["gold_table_count"], 6
        )

        self.assertEqual(
            manifest["validation"], "PASS"
        )

        self.assertEqual(
            manifest["validation_summary"][
                "excluded_invalid_zip_rows"
            ],
            1,
        )


    def test_checksum_failure(self):

        self.objects[
            (
                self.silver_bucket,
                self.prefix + "orders.parquet",
            )
        ] = b"corrupted data"

        with self.assertRaisesRegex(
            ValueError,
            "Checksum mismatch",
        ):

            self.invoke()

        self.assertEqual(self.uploads, [])


    def test_failed_silver_execution(self):

        with self.assertRaises(ValueError):

            self.invoke(status="FAIL")

        self.s3.download_file.assert_not_called()

        self.assertEqual(self.uploads, [])


    def test_failed_upload_does_not_publish_manifest(self):

        def fail_upload(
            filename, bucket, key, ExtraArgs=None
        ):

            if key.endswith("fact_order_items.parquet"):

                raise RuntimeError(
                    "Simulated S3 upload failure"
                )

            self.upload(
                filename,
                bucket,
                key,
                ExtraArgs,
            )

        self.s3.upload_file.side_effect = fail_upload

        with self.assertRaisesRegex(
            RuntimeError,
            "Simulated S3 upload failure",
        ):

            self.invoke()

        self.assertFalse(
            any(
                key.endswith("manifest.json")
                for key in self.uploads
            )
        )


if __name__ == "__main__":
    unittest.main()