import hashlib
import json
from pathlib import Path
from datetime import datetime, timezone
from contextlib import closing

import boto3

ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / "data/raw/olist_ecommerce"
OUTPUT = ROOT / "data/processed/olist_ecommerce"

BUCKET = "datanexus-ai-lake-bronze-dev"
PREFIX = "olist_ecommerce/v1/"

s3 = boto3.client("s3", region_name="ca-central-1")


def calculate_sha256(stream):
    sha256 = hashlib.sha256()

    while chunk := stream.read(1024 * 1024):
        sha256.update(chunk)

    return sha256.hexdigest()


files = sorted(SOURCE.glob("*.csv"))

if len(files) != 9:
    raise SystemExit("Expected exactly 9 CSV files")

records = []

for file in files:

    # Calculate local file checksum
    with file.open("rb") as stream:
        local_hash = calculate_sha256(stream)

    # Calculate S3 object checksum
    response = s3.get_object(
        Bucket=BUCKET,
        Key=PREFIX + file.name
    )

    with closing(response["Body"]) as stream:
        remote_hash = calculate_sha256(stream)

    status = (
        "PASS"
        if local_hash == remote_hash
        else "FAIL"
    )

    records.append({
        "filename": file.name,
        "size_bytes": file.stat().st_size,
        "local_sha256": local_hash,
        "s3_sha256": remote_hash,
        "s3_uri": f"s3://{BUCKET}/{PREFIX}{file.name}",
        "s3_version_id": response.get("VersionId"),
        "status": status
    })

    print(f"{status}: {file.name}")


passed = all(
    record["status"] == "PASS"
    for record in records
)

manifest = {
    "dataset": "olist_ecommerce",
    "version": "v1",
    "layer": "bronze",
    "verified_at": datetime.now(timezone.utc).isoformat(),
    "file_count": len(records),
    "status": "PASS" if passed else "FAIL",
    "files": records
}

OUTPUT.mkdir(parents=True, exist_ok=True)

manifest_path = OUTPUT / "bronze_manifest.json"

manifest_path.write_text(
    json.dumps(manifest, indent=2),
    encoding="utf-8"
)

print(f"\nManifest created: {manifest_path}")
print(f"Validation: {manifest['status']}")

raise SystemExit(0 if passed else 1)