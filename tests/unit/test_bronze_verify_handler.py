import sys
from pathlib import Path

import pytest


LAMBDA_DIR = (
    Path(__file__).resolve().parents[2]
    / "lambdas"
    / "bronze_verify"
)

sys.path.insert(0, str(LAMBDA_DIR))

from lambda_function import lambda_handler


def test_missing_bronze_bucket(monkeypatch):
    monkeypatch.delenv("BRONZE_BUCKET", raising=False)

    with pytest.raises(KeyError, match="BRONZE_BUCKET"):
        lambda_handler({}, None)