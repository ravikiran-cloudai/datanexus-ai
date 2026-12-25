import json
import logging
import os

import boto3

from verification import verify_bronze

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def lambda_handler(event, context):

    bucket = os.environ["BRONZE_BUCKET"]

    prefix = "olist_ecommerce/v1/"

    manifest_key = (
        "_metadata/olist_ecommerce/v1/bronze_manifest.json"
    )

    s3 = boto3.client("s3")

    logger.info("Starting Bronze verification")

    try:
        result = verify_bronze(
            s3,
            bucket,
            prefix,
            manifest_key
        )

        logger.info(json.dumps(result))

        return result

    except Exception:
        logger.exception("Bronze verification failed")
        raise