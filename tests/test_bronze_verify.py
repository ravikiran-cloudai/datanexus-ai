import hashlib
import io
import json
import unittest
from unittest.mock import MagicMock

from botocore.exceptions import ClientError

from lambdas.bronze_verify.verification import (
    EXPECTED_FILES,
    verify_bronze
)


class TestBronzeVerification(unittest.TestCase):

    def setUp(self):

        self.bucket = "test-bronze-bucket"
        self.prefix = "olist_ecommerce/v1/"
        self.manifest_key = "_metadata/bronze_manifest.json"

        # Generate sample CSV contents
        self.payloads = {
            name: b"id,value\n1,test\n"
            for name in EXPECTED_FILES
        }

        self.versions = {
            name: "version-1"
            for name in EXPECTED_FILES
        }

        # Generate a test manifest
        self.manifest = {
            "dataset": "olist_ecommerce",
            "version": "v1",
            "status": "PASS",
            "files": [
                {
                    "filename": name,
                    "size_bytes": len(content),
                    "local_sha256": hashlib.sha256(
                        content
                    ).hexdigest(),
                    "s3_version_id": "version-1"
                }
                for name, content in self.payloads.items()
            ]
        }

        self.contents = [
            {
                "Key": self.prefix + name,
                "Size": len(content)
            }
            for name, content in self.payloads.items()
        ]

        # Create a mock S3 client
        self.s3 = MagicMock()

        self.s3.get_paginator.return_value.paginate.return_value = [
            {"Contents": self.contents}
        ]

        self.s3.get_object.side_effect = self.mock_get_object

    def mock_get_object(self, Bucket, Key):

        self.assertEqual(Bucket, self.bucket)

        if Key == self.manifest_key:
            return {
                "Body": io.BytesIO(
                    json.dumps(self.manifest).encode()
                )
            }

        filename = Key[len(self.prefix):]

        return {
            "Body": io.BytesIO(self.payloads[filename]),
            "VersionId": self.versions[filename]
        }

    def verify(self):

        return verify_bronze(
            self.s3,
            self.bucket,
            self.prefix,
            self.manifest_key
        )

    def test_successful_verification(self):

        result = self.verify()

        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["verified_count"], 9)

        self.assertEqual(
            result["source_sha256"],
            {
                record["filename"]: record["local_sha256"]
                for record in self.manifest["files"]
            }
        )

    def test_missing_file(self):

        self.contents.pop()

        with self.assertRaisesRegex(ValueError, "missing files"):
            self.verify()

    def test_unexpected_file(self):

        self.contents.append({
            "Key": self.prefix + "unexpected.csv",
            "Size": 10
        })

        with self.assertRaisesRegex(ValueError, "Unexpected"):
            self.verify()

    def test_size_mismatch(self):

        self.contents[0]["Size"] += 1

        with self.assertRaisesRegex(ValueError, "Size mismatch"):
            self.verify()

    def test_checksum_mismatch(self):

        filename = next(iter(self.payloads))

        self.payloads[filename] = (
            b"X" * len(self.payloads[filename])
        )

        with self.assertRaisesRegex(ValueError, "Checksum mismatch"):
            self.verify()

    def test_version_mismatch(self):

        filename = next(iter(self.versions))

        self.versions[filename] = "version-2"

        with self.assertRaisesRegex(ValueError, "Version mismatch"):
            self.verify()

    def test_invalid_manifest(self):

        self.manifest["status"] = "FAIL"

        with self.assertRaisesRegex(ValueError, "Invalid Bronze manifest"):
            self.verify()

    def test_manifest_not_found(self):

        self.s3.get_object.side_effect = ClientError(
            {"Error": {"Code": "NoSuchKey", "Message": "Not found"}},
            "GetObject"
        )

        with self.assertRaisesRegex(ClientError, "NoSuchKey"):
            self.verify()

    def test_access_denied(self):

        # The manifest can be read, but the source files cannot
        def deny_source_files(Bucket, Key):

            if Key == self.manifest_key:
                return self.mock_get_object(Bucket, Key)

            raise ClientError(
                {"Error": {"Code": "AccessDenied", "Message": "Denied"}},
                "GetObject"
            )

        self.s3.get_object.side_effect = deny_source_files

        with self.assertRaisesRegex(ClientError, "AccessDenied"):
            self.verify()


if __name__ == "__main__":
    unittest.main()