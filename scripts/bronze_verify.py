from pathlib import Path

import boto3

BUCKET = "datanexus-ai-lake-bronze-dev"
PREFIX = "olist_ecommerce/v1/"

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/raw/olist_ecommerce"

s3 = boto3.client("s3", region_name="ca-central-1")

# Local filenames and sizes
local_files = {
    file.name: file.stat().st_size
    for file in SOURCE.glob("*.csv")
}

# S3 filenames and sizes
remote_files = {}

paginator = s3.get_paginator("list_objects_v2")

for page in paginator.paginate(
    Bucket=BUCKET,
    Prefix=PREFIX
):
    for obj in page.get("Contents", []):
        name = obj["Key"][len(PREFIX):]

        if name:
            remote_files[name] = obj["Size"]

# Compare local and S3 files
passed = (
    len(local_files) == 9
    and local_files == remote_files
)

for name, size in sorted(local_files.items()):
    status = (
        "PASS"
        if remote_files.get(name) == size
        else "FAIL"
    )

    print(f"{status}: {name}")

print(f"\nLocal files: {len(local_files)}")
print(f"S3 files: {len(remote_files)}")
print(f"Validation: {'PASS' if passed else 'FAIL'}")

raise SystemExit(0 if passed else 1)