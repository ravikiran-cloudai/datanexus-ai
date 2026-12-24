"""Synthetic end-to-end Silver tests; never operate on the real Olist files."""
import contextlib
import csv
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from olist_contracts import load_contracts
from clean_olist import run_silver, digest


class SilverTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raw = Path(self.tmp.name) / "raw"
        self.raw.mkdir()
        self.silver = Path(self.tmp.name) / "silver"
        self.entries = load_contracts()
        for entry in self.entries:
            c = entry.contract
            row = {}
            for name, spec in c.columns.items():
                if spec.data_type in {"integer", "decimal"}:
                    row[name] = str(max(1, int(spec.minimum or 0)))
                elif spec.data_type == "timestamp":
                    row[name] = "" if spec.nullable else "2017-01-01 12:00:00"
                else:
                    row[name] = "A"
            if c.table == "orders":
                row["order_status"] = "shipped"
            if c.table == "customers":
                row["customer_zip_code_prefix"] = "00123"
            self.write(c.source_file, list(c.columns), [row])

    def write(self, name, columns, rows):
        with (self.raw / name).open("w", encoding="utf-8", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=columns)
            writer.writeheader()
            writer.writerows(rows)

    def change(self, name, changes, duplicate=False):
        with (self.raw / name).open(newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
            fields = reader.fieldnames
        if duplicate:
            rows.append({**rows[0], **changes})
        else:
            rows[0].update(changes)
        self.write(name, fields, rows)

    def run_batch(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return run_silver(self.raw, self.silver, self.entries)

    def test_clean_batch_and_types(self):
        run = self.run_batch()
        manifest = json.loads((run / "manifest.json").read_text())
        self.assertEqual(manifest["silver_rows"], 9)
        self.assertEqual(len(list(run.glob("*.parquet"))), 9)
        customers = pq.read_table(run / "customers.parquet")
        self.assertEqual(customers["customer_zip_code_prefix"][0].as_py(), "00123")
        items = pq.read_table(run / "order_items.parquet")
        self.assertEqual(items.schema.field("price").type, pa.decimal128(18, 2))
        self.assertTrue(pa.types.is_timestamp(items.schema.field("shipping_limit_date").type))

    def test_four_warnings_and_immutable_source(self):
        self.change("olist_geolocation_dataset.csv", {}, duplicate=True)
        self.change("olist_orders_dataset.csv", {"order_status": "delivered"})
        self.change("olist_products_dataset.csv", {"product_category_name": "unknown"})
        self.change("olist_order_reviews_dataset.csv", {"review_score": "4"}, duplicate=True)
        before = {f.name: digest(f) for f in self.raw.iterdir()}
        run = self.run_batch()
        self.assertEqual(before, {f.name: digest(f) for f in self.raw.iterdir()})
        manifest = json.loads((run / "manifest.json").read_text())
        self.assertEqual(manifest["source_rows"], 11)
        self.assertEqual(manifest["silver_rows"], 10)
        self.assertEqual(manifest["removed_rows"], 1)
        self.assertEqual(pq.read_table(run / "quarantine/geolocation_duplicates.parquet").num_rows, 1)
        orders = pq.read_table(run / "orders.parquet")
        self.assertTrue(orders["_dq_missing_delivery_date"][0].as_py())
        self.assertIsNone(orders["delivery_duration_hours"][0].as_py())
        products = pq.read_table(run / "products.parquet")
        self.assertEqual(products["product_category_display_name"][0].as_py(), "unknown")
        self.assertTrue(products["_dq_missing_category_translation"][0].as_py())
        reviews = pq.read_table(run / "order_reviews.parquet")
        self.assertEqual(reviews["_dq_repeated_review_id"].to_pylist(), [True, True])

    def test_critical_error_no_publish(self):
        self.change("olist_order_items_dataset.csv", {"price": "-1"})
        with self.assertRaises(ValueError):
            self.run_batch()
        self.assertEqual(list((self.silver / "runs").iterdir()), [])

    def test_unreviewed_warning_no_publish(self):
        self.change("olist_geolocation_dataset.csv", {"geolocation_lat": "100"})
        with self.assertRaisesRegex(ValueError, "Unreviewed"):
            self.run_batch()
        self.assertEqual(list((self.silver / "runs").iterdir()), [])

    def test_excess_precision_no_publish(self):
        self.change("olist_order_items_dataset.csv", {"price": "1.001"})
        with self.assertRaisesRegex(ValueError, "precision"):
            self.run_batch()
        self.assertEqual(list((self.silver / "runs").iterdir()), [])


if __name__ == "__main__":
    unittest.main()
