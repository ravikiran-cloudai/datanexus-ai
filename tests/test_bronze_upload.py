"""Bronze upload tests with an in-memory S3; never contact AWS."""
import contextlib
import io
import sys
import tempfile
import unittest
from base64 import b64encode
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from olist_contracts import load_contracts
from bronze_upload import run


class FakeS3:
    def __init__(self, corrupt=False):
        self.objects = {}
        self.puts = 0
        self.corrupt = corrupt

    def get_paginator(self, name):
        assert name == "list_objects_v2"
        return self

    def paginate(self, Bucket, Prefix):
        # One key per page, to prove that every page is read.
        for key in [k for k in self.objects if k.startswith(Prefix)]:
            yield {"Contents": [{"Key": key}]}
        yield {}

    def head_object(self, Bucket, Key, ChecksumMode):
        body = b"corrupt" if self.corrupt else self.objects[Key]
        return {"ChecksumSHA256": b64encode(sha256(body).digest()).decode()}

    def put_object(self, Bucket, Key, Body, ChecksumSHA256, **_):
        self.objects[Key] = Body.read()
        self.puts += 1


class UploadBronzeTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.raw = Path(self.tmp.name)
        self.contracts = [entry.contract for entry in load_contracts()]
        for contract in self.contracts:
            (self.raw / contract.source_file).write_bytes(f"{contract.table}\r\n".encode())
        self.s3 = FakeS3()

    def run_upload(self, upload=True, client=None):
        with contextlib.redirect_stdout(io.StringIO()):
            return run(client or self.s3, "bucket", self.raw, self.contracts, upload=upload)

    def test_preview_uploads_nothing(self):
        self.assertEqual(len(self.run_upload(upload=False)), 9)
        self.assertEqual(self.s3.puts, 0)

    def test_uploads_exact_bytes_under_allowed_prefix(self):
        self.run_upload()
        self.assertEqual(
            set(self.s3.objects),
            {f"olist_ecommerce/v1/{c.source_file}" for c in self.contracts},
        )
        key = "olist_ecommerce/v1/olist_orders_dataset.csv"
        self.assertEqual(self.s3.objects[key], b"orders\r\n")

    def test_second_run_skips_and_only_changed_file_is_sent(self):
        self.run_upload()
        self.assertEqual(self.run_upload(), [])
        (self.raw / "olist_orders_dataset.csv").write_bytes(b"changed")
        self.assertEqual([i["action"] for i in self.run_upload()], ["CHANGED"])
        self.assertEqual(self.s3.puts, 10)

    def test_missing_file_uploads_nothing(self):
        (self.raw / "olist_orders_dataset.csv").unlink()
        with self.assertRaises(FileNotFoundError):
            self.run_upload()
        self.assertEqual(self.s3.puts, 0)

    def test_checksum_mismatch_fails(self):
        with self.assertRaisesRegex(ValueError, "Checksum mismatch"):
            self.run_upload(client=FakeS3(corrupt=True))


if __name__ == "__main__":
    unittest.main()
