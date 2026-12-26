import json
import re
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

import duckdb


ROOT_DIR = Path(__file__).resolve().parents[3]

SQL_DIR = ROOT_DIR / "sql" / "analytics"

GOLD_ROOT = (
    ROOT_DIR
    / "data"
    / "processed"
    / "olist_ecommerce"
    / "gold"
    / "runs"
)

GOLD_TABLES = (
    "fact_orders",
    "fact_order_items",
    "fact_order_reviews",
    "dim_zip_geolocation",
    "daily_order_kpis",
    "state_delivery_kpis",
)

ALLOWED_QUERIES = (
    "seller_performance",
    "delivery_performance",
    "monthly_sales",
    "product_performance",
    "customer_satisfaction",
)

MAX_ROWS = 100


def register_gold_views(con, gold_dir):

    manifest = json.loads(
        (gold_dir / "manifest.json").read_text(
            encoding="utf-8"
        )
    )

    if (
        manifest["dataset_id"] != "olist_ecommerce"
        or manifest["layer"] != "gold"
        or manifest["status"] != "PUBLISHED"
        or manifest["validation"] != "PASS"
        or manifest["run_id"] != gold_dir.name
        or manifest["gold_table_count"] != len(GOLD_TABLES)
    ):
        raise ValueError("Invalid Gold manifest")

    for table in GOLD_TABLES:

        parquet_file = gold_dir / f"{table}.parquet"

        if not parquet_file.is_file():
            raise FileNotFoundError(parquet_file)

        con.read_parquet(
            str(parquet_file)
        ).create_view(table)


def json_value(value):

    if isinstance(value, Decimal):
        return str(value)

    if isinstance(value, (date, datetime)):
        return value.isoformat()

    return value


def run_analytics(query_name, run_id):

    if query_name not in ALLOWED_QUERIES:
        raise ValueError("Unsupported analytics query")

    if not re.fullmatch(
        r"\d{8}T\d{6}Z-[0-9a-f]{8}",
        run_id
    ):
        raise ValueError("Invalid Gold run ID")

    gold_dir = GOLD_ROOT / run_id

    sql_file = SQL_DIR / f"{query_name}.sql"

    sql = sql_file.read_text(encoding="utf-8")

    con = duckdb.connect(":memory:")

    try:
        register_gold_views(con, gold_dir)

        cursor = con.execute(sql)

        columns = [
            col[0] for col in cursor.description
        ]

        records = cursor.fetchmany(MAX_ROWS + 1)

        truncated = len(records) > MAX_ROWS

        rows = [
            {
                column: json_value(value)
                for column, value in zip(columns, record)
            }
            for record in records[:MAX_ROWS]
        ]

        return {
            "status": "PASS",
            "dataset_id": "olist_ecommerce",
            "gold_run_id": run_id,
            "query_name": query_name,
            "row_count": len(rows),
            "truncated": truncated,
            "results": rows
        }

    finally:
        con.close()