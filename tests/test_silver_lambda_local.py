import csv
import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from clean_olist import digest
from olist_contracts import load_contracts
from lambda_function import lambda_handler


class SilverLambdaTests(unittest.TestCase):

    def setUp(self):

        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)

        self.bronze = Path(self.temp.name) / "bronze"
        self.silver = Path(self.temp.name) / "silver"

        self.bronze.mkdir()
        self.silver.mkdir()

        self.hashes = {}
        self.uploaded = []

        # Generate small synthetic CSV fixtures

        for entry in load_contracts():

            contract = entry.contract
            row = {}

            for name, spec in contract.columns.items():

                if spec.data_type in {"integer", "decimal"}:
                    row[name] = str(max(1, int(spec.minimum or 0)))

                elif spec.data_type == "timestamp":
                    row[name] = (
                        "" if spec.nullable
                        else "2017-01-01 12:00:00"
                    )

                else:
                    row[name] = "A"

            if contract.table == "orders":
                row["order_status"] = "shipped"

            path = self.bronze / contract.source_file

            with path.open("w", newline="", encoding="utf-8") as file:

                writer = csv.DictWriter(
                    file,
                    fieldnames=list(contract.columns)
                )

                writer.writeheader()
                writer.writerow(row)

            self.hashes[path.name] = digest(path)

        # Simulate the S3 client

        self.s3 = Mock()

        self.s3.download_file.side_effect = (
            self.download_file
        )

        self.s3.upload_file.side_effect = (
            self.upload_file
        )

    def download_file(self, bucket, key, destination):

        source = self.bronze / Path(key).name

        shutil.copyfile(source, destination)

    def upload_file(self, source, bucket, key):

        destination = self.silver / key
        destination.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        shutil.copyfile(source, destination)
        self.uploaded.append(key)

    @patch.dict("os.environ", {
        "BRONZE_BUCKET": "mock-bronze",
        "SILVER_BUCKET": "mock-silver"
    })
    def test_successful_processing(self):

        with patch(
            "lambda_function.boto3.client",
            return_value=self.s3
        ):

            result = lambda_handler(
                {"source_sha256": self.hashes},
                None
            )

        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["silver_rows"], 9)

        # Verify that manifest is uploaded last

        self.assertTrue(
            self.uploaded[-1].endswith("manifest.json")
        )

        self.assertEqual(
            len(list(self.silver.rglob("*.parquet"))),
            9
        )

    @patch.dict("os.environ", {
        "BRONZE_BUCKET": "mock-bronze",
        "SILVER_BUCKET": "mock-silver"
    })
    def test_checksum_failure(self):

        filename = next(iter(self.hashes))
        self.hashes[filename] = "invalid-checksum"

        with patch(
            "lambda_function.boto3.client",
            return_value=self.s3
        ):

            with self.assertRaises(ValueError):

                lambda_handler(
                    {"source_sha256": self.hashes},
                    None
                )

        # No output should be published

        self.assertEqual(len(self.uploaded), 0)


if __name__ == "__main__":
    unittest.main()