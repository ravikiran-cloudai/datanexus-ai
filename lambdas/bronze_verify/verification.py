import hashlib
import json
from contextlib import closing

EXPECTED_FILES = {
    "olist_customers_dataset.csv",
    "olist_geolocation_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv",
    "olist_order_reviews_dataset.csv",
    "olist_orders_dataset.csv",
    "olist_products_dataset.csv",
    "olist_sellers_dataset.csv",
    "product_category_name_translation.csv"
}


def calculate_sha256(stream):
    sha256 = hashlib.sha256()

    while chunk := stream.read(1024 * 1024):
        sha256.update(chunk)

    return sha256.hexdigest()


def verify_bronze(s3, bucket, prefix, manifest_key):

    response = s3.get_object(
        Bucket=bucket,
        Key=manifest_key
    )

    with closing(response["Body"]) as stream:
        manifest = json.load(stream)

    records = manifest["files"]

    if (
        manifest["dataset"] != "olist_ecommerce"
        or manifest["version"] != "v1"
        or manifest["status"] != "PASS"
        or len(records) != 9
        or {r["filename"] for r in records} != EXPECTED_FILES
    ):
        raise ValueError("Invalid Bronze manifest")

    # List actual source objects
    remote_files = {}

    paginator = s3.get_paginator("list_objects_v2")

    for page in paginator.paginate(
        Bucket=bucket,
        Prefix=prefix
    ):
        for obj in page.get("Contents", []):
            name = obj["Key"][len(prefix):]

            if name:
                remote_files[name] = obj["Size"]

    if set(remote_files) != EXPECTED_FILES:
        raise ValueError("Unexpected or missing files")

    verified = []

    # The Silver Lambda uses these to check its downloads
    source_sha256 = {}

    # Verify each source object
    for record in records:

        filename = record["filename"]

        if remote_files[filename] != record["size_bytes"]:
            raise ValueError(f"Size mismatch: {filename}")

        response = s3.get_object(
            Bucket=bucket,
            Key=prefix + filename
        )

        with closing(response["Body"]) as stream:
            checksum = calculate_sha256(stream)

        if checksum != record["local_sha256"]:
            raise ValueError(f"Checksum mismatch: {filename}")

        expected_version = record.get("s3_version_id")
        actual_version = response.get("VersionId")

        if expected_version and expected_version != actual_version:
            raise ValueError(f"Version mismatch: {filename}")

        verified.append({
            "filename": filename,
            "version_id": actual_version
        })

        source_sha256[filename] = checksum

    return {
        "dataset": "olist_ecommerce",
        "version": "v1",
        "status": "PASS",
        "verified_count": len(verified),
        "files": verified,
        "source_sha256": source_sha256
    }