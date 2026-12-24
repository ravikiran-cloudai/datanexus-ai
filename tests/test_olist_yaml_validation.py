"""Synthetic contract and validation tests; never read the real raw data."""
import contextlib
import csv
import io
import json
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from olist_contracts import CONTRACT_DIR, load_contracts
from validate_olist import run_validation


class ContractValidationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.contracts = self.root / "contracts"
        shutil.copytree(CONTRACT_DIR, self.contracts)
        self.raw = self.root / "raw"
        self.raw.mkdir()
        self.report = self.root / "report.json"
        self.entries = load_contracts(self.contracts)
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
            if c.table == "order_reviews":
                row["review_comment_message"] = ""
            self.write_rows(c.source_file, list(c.columns), [row])

    def tearDown(self):
        self.tmp.cleanup()

    def write_rows(self, filename, columns, rows):
        with (self.raw / filename).open("w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=columns)
            w.writeheader()
            w.writerows(rows)

    def read_rows(self, filename):
        with (self.raw / filename).open(newline="", encoding="utf-8") as f:
            r = csv.DictReader(f)
            return r.fieldnames, list(r)

    def validate(self):
        with contextlib.redirect_stdout(io.StringIO()):
            return run_validation(self.entries, self.raw, self.report)

    def rules(self, report):
        return [x["rule"] for f in report["files"] for x in f["issues"]]

    def test_valid_dataset_and_optional_comment(self):
        report = self.validate()
        self.assertEqual(report["status"], "PASS")
        self.assertEqual(len(report["files"]), 9)
        self.assertEqual(json.loads(self.report.read_text())["status"], "PASS")
        for file in report["files"]:
            self.assertEqual(file["contract_version"], "1.0.0")
            self.assertEqual(len(file["contract_sha256"]), 64)

    def test_orphan_and_negative_price_block(self):
        name = "olist_order_items_dataset.csv"
        columns, rows = self.read_rows(name)
        rows[0]["seller_id"] = "missing"
        rows[0]["price"] = "-5"
        self.write_rows(name, columns, rows)
        report = self.validate()
        self.assertEqual(report["status"], "BLOCKED")
        self.assertIn("invalid_foreign_key:seller_id", self.rules(report))
        self.assertIn("invalid_number:price", self.rules(report))

    def test_delivered_without_date_warns(self):
        name = "olist_orders_dataset.csv"
        columns, rows = self.read_rows(name)
        rows[0]["order_status"] = "delivered"
        self.write_rows(name, columns, rows)
        report = self.validate()
        self.assertEqual(report["status"], "PASS_WITH_WARNINGS")
        self.assertIn("delivered_without_valid_date", self.rules(report))

    def test_missing_parent_blocks(self):
        (self.raw / "olist_customers_dataset.csv").unlink()
        report = self.validate()
        self.assertEqual(report["status"], "BLOCKED")
        self.assertIn("parent_unavailable:customers", self.rules(report))

    def test_duplicate_yaml_key_rejected(self):
        path = self.contracts / "orders.yaml"
        with path.open("a", encoding="utf-8") as f:
            f.write("\nversion: '2.0.0'\n")
        with self.assertRaises(ValueError):
            load_contracts(self.contracts)

    def test_unknown_contract_field_rejected(self):
        path = self.contracts / "orders.yaml"
        with path.open("a", encoding="utf-8") as f:
            f.write("\nunknown_field: true\n")
        with self.assertRaises(ValueError):
            load_contracts(self.contracts)

    def test_missing_expected_contract_rejected(self):
        (self.contracts / "orders.yaml").unlink()
        with self.assertRaises(ValueError):
            load_contracts(self.contracts)


if __name__ == "__main__":
    unittest.main()
