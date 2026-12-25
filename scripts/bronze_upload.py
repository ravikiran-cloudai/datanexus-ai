"""Upload the raw Olist CSV files, unchanged, to the bronze S3 bucket.

Preview (default):  python scripts/bronze_upload.py
Upload:             python scripts/bronze_upload.py --upload
"""
import argparse
from base64 import b64encode
from hashlib import file_digest

import boto3
import yaml
from botocore.exceptions import BotoCoreError, ClientError

from olist_contracts import ROOT, DATASET_ID, load_contracts

RAW = ROOT / "data" / "raw" / DATASET_ID
BUCKET = "datanexus-ai-lake-bronze-dev"
DATASET_VERSION = "v1"  # use a new version for a new release of the source data
PREFIX = f"{DATASET_ID}/{DATASET_VERSION}/"


def sha256_base64(path):
    """Return the checksum in the base64 form S3 uses."""
    with path.open("rb") as source:
        return b64encode(file_digest(source, "sha256").digest()).decode("ascii")


def list_keys(client, bucket):
    """List existing objects. A HEAD on a missing key would return 403 here,
    because the ingestion policy only allows listing by prefix."""
    pages = client.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix=PREFIX)
    return {item["Key"] for page in pages for item in page.get("Contents", [])}


def remote_checksum(client, bucket, key):
    response = client.head_object(Bucket=bucket, Key=key, ChecksumMode="ENABLED")
    return response.get("ChecksumSHA256")


def plan_uploads(client, bucket, raw_dir, contracts):
    """Compare local files with S3 and decide what to do with each one."""
    missing = [c.source_file for c in contracts if not (raw_dir / c.source_file).is_file()]
    if missing:
        raise FileNotFoundError(f"Missing source files: {', '.join(missing)}")

    existing = list_keys(client, bucket)
    plan = []
    for contract in contracts:
        path = raw_dir / contract.source_file
        key = f"{PREFIX}{path.name}"
        checksum = sha256_base64(path)
        if key not in existing:
            action = "NEW"
        elif remote_checksum(client, bucket, key) == checksum:
            action = "UNCHANGED"
        else:
            action = "CHANGED"
        plan.append({"table": contract.table, "path": path, "key": key,
                     "checksum": checksum, "action": action})
    return plan


def upload_file(client, bucket, item):
    """S3 rejects the upload if the received bytes do not match the checksum."""
    with item["path"].open("rb") as body:
        client.put_object(
            Bucket=bucket, Key=item["key"], Body=body, ContentType="text/csv",
            ChecksumSHA256=item["checksum"],
            Metadata={"dataset-id": DATASET_ID, "table": item["table"]},
        )
    if remote_checksum(client, bucket, item["key"]) != item["checksum"]:
        raise ValueError(f"Checksum mismatch after upload: {item['key']}")


def run(client, bucket, raw_dir, contracts, upload=False):
    plan = plan_uploads(client, bucket, raw_dir, contracts)
    for item in plan:
        size_mb = item["path"].stat().st_size / 1_000_000
        print(f"{item['action']:<10}{size_mb:>8.2f} MB  s3://{bucket}/{item['key']}")

    pending = [item for item in plan if item["action"] != "UNCHANGED"]
    if not upload:
        print(f"Preview only: {len(pending)} to upload, {len(plan) - len(pending)} unchanged. "
              "Add --upload to upload.")
        return pending

    for item in pending:
        upload_file(client, bucket, item)
        print(f"Uploaded and verified: {item['key']}")
    print(f"Done: {len(pending)} uploaded, {len(plan) - len(pending)} unchanged.")
    return pending


def main():
    parser = argparse.ArgumentParser(description="Upload raw Olist CSV files to bronze.")
    parser.add_argument("--upload", action="store_true", help="upload files (default: preview)")
    parser.add_argument("--bucket", default=BUCKET)
    args = parser.parse_args()
    try:
        contracts = [entry.contract for entry in load_contracts()]
        run(boto3.client("s3"), args.bucket, RAW, contracts, upload=args.upload)
    except (OSError, ValueError, yaml.YAMLError, BotoCoreError, ClientError) as error:
        print(f"Bronze upload failed: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
