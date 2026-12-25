import json
import logging
import os
from pathlib import Path
from tempfile import TemporaryDirectory

import boto3

from clean_olist import run_silver, digest
from olist_contracts import load_contracts


logger = logging.getLogger()
logger.setLevel(logging.INFO)

DATASET_PREFIX = "olist_ecommerce/v1/"


def lambda_handler(event, context):

    bronze_bucket = os.environ["BRONZE_BUCKET"]
    silver_bucket = os.environ["SILVER_BUCKET"]

    s3 = boto3.client("s3")

    entries = load_contracts()

    expected_hashes = event["source_sha256"]

    logger.info("Starting Silver processing")

    with TemporaryDirectory(dir="/tmp") as temp:

        raw_dir = Path(temp) / "raw"
        silver_root = Path(temp) / "silver"

        raw_dir.mkdir()

        # Step 1: Download Bronze files

        for entry in entries:

            filename = entry.contract.source_file

            local_file = raw_dir / filename

            s3.download_file(
                bronze_bucket,
                DATASET_PREFIX + filename,
                str(local_file)
            )

            # Step 2: Verify downloaded content

            if digest(local_file) != expected_hashes[filename]:
                raise ValueError(
                    f"Source checksum mismatch: {filename}"
                )

            logger.info("Verified: %s", filename)

        # Step 3: Execute existing transformation logic

        run_dir = run_silver(
            raw_dir=raw_dir,
            silver_root=silver_root,
            entries=entries
        )

        manifest_path = run_dir / "manifest.json"

        manifest = json.loads(
            manifest_path.read_text(encoding="utf-8")
        )

        output_prefix = (
            DATASET_PREFIX
            + "runs/"
            + manifest["run_id"]
            + "/"
        )

        # Step 4: Upload processed files

        for file in sorted(run_dir.rglob("*")):

            if not file.is_file():
                continue

            if file == manifest_path:
                continue

            relative_path = file.relative_to(
                run_dir
            ).as_posix()

            s3.upload_file(
                str(file),
                silver_bucket,
                output_prefix + relative_path
            )

            logger.info("Uploaded: %s", relative_path)

        # Step 5: Publish manifest last

        s3.upload_file(
            str(manifest_path),
            silver_bucket,
            output_prefix + "manifest.json"
        )

        logger.info("Silver processing completed")

        return {
            "status": "PASS",
            "run_id": manifest["run_id"],
            "silver_bucket": silver_bucket,
            "silver_prefix": output_prefix,
            "source_rows": manifest["source_rows"],
            "silver_rows": manifest["silver_rows"],
            "removed_rows": manifest["removed_rows"]
        }