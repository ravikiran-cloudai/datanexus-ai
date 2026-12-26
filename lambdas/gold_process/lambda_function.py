import json
import logging
import os
import re
import tempfile

from pathlib import Path

import boto3

from gold_olist import run_gold, SOURCE_TABLES


logger = logging.getLogger()
logger.setLevel(logging.INFO)

DATASET_PREFIX = "olist_ecommerce/v1/"
SQL_DIR = Path("/var/task/sql/gold")


def lambda_handler(event, context):

    silver_bucket = os.environ["SILVER_BUCKET"]
    gold_bucket = os.environ["GOLD_BUCKET"]

    # Validate Silver execution result
    if event.get("status") != "PASS":
        raise ValueError("Silver processing did not pass")

    silver_run_id = event["run_id"]

    if not re.fullmatch(
        r"\d{8}T\d{6}Z-[0-9a-f]{8}",
        silver_run_id,
    ):
        raise ValueError("Invalid Silver run ID")

    silver_prefix = (
        f"{DATASET_PREFIX}runs/{silver_run_id}/"
    )

    if (
        event.get("silver_bucket") != silver_bucket
        or event.get("silver_prefix") != silver_prefix
    ):
        raise ValueError("Unexpected Silver source")

    s3 = boto3.client("s3")

    logger.info("Starting Gold processing: %s", silver_run_id)

    with tempfile.TemporaryDirectory(prefix="gold-") as temp:

        temp_dir = Path(temp)

        silver_dir = temp_dir / silver_run_id
        gold_root = temp_dir / "gold"

        silver_dir.mkdir()

        # Download Silver manifest
        s3.download_file(
            silver_bucket,
            f"{silver_prefix}manifest.json",
            str(silver_dir / "manifest.json"),
        )

        # Download required Silver Parquet files
        for table in SOURCE_TABLES:

            filename = f"{table}.parquet"

            s3.download_file(
                silver_bucket,
                f"{silver_prefix}{filename}",
                str(silver_dir / filename),
            )

            logger.info("Downloaded: %s", filename)

        # Execute reusable Gold processing logic
        gold_dir = run_gold(
            silver_dir=silver_dir,
            gold_root=gold_root,
            sql_dir=SQL_DIR,
        )

        manifest = json.loads(
            (gold_dir / "manifest.json").read_text(
                encoding="utf-8"
            )
        )

        gold_run_id = manifest["run_id"]

        gold_prefix = (
            f"{DATASET_PREFIX}runs/{gold_run_id}/"
        )

        # Upload Gold Parquet files
        for item in manifest["files"]:

            filename = item["file"]

            s3.upload_file(
                str(gold_dir / filename),
                gold_bucket,
                f"{gold_prefix}{filename}",
            )

            logger.info("Uploaded: %s", filename)

        # Publish manifest last
        s3.upload_file(
            str(gold_dir / "manifest.json"),
            gold_bucket,
            f"{gold_prefix}manifest.json",
            ExtraArgs={"ContentType": "application/json"},
        )

        logger.info("Gold processing completed")

        return {
            "status": "PASS",
            "run_id": gold_run_id,
            "source_silver_run_id": silver_run_id,
            "gold_bucket": gold_bucket,
            "gold_prefix": gold_prefix,
            "tables": len(manifest["files"]),
        }