import argparse
import hashlib
import json
import shutil
import tempfile
import uuid

from datetime import datetime, timezone
from pathlib import Path

import duckdb


ROOT = Path(__file__).resolve().parents[1]

DATASET_ID = "olist_ecommerce"


# All nine Silver source tables
SOURCE_TABLES = [
    "orders",
    "customers",
    "order_items",
    "order_payments",
    "products",
    "sellers",
    "order_reviews",
    "category_translation",
    "geolocation",
]


# Six Gold analytical tables
GOLD_TABLES = [
    "fact_orders",
    "daily_order_kpis",
    "state_delivery_kpis",
    "fact_order_items",
    "fact_order_reviews",
    "dim_zip_geolocation",
]


def digest(path):
    """Calculate the SHA-256 checksum of a file."""

    with path.open("rb") as file:
        return hashlib.file_digest(
            file, "sha256"
        ).hexdigest()


def require(condition, message):
    """Stop processing when validation fails."""

    if not condition:
        raise ValueError(message)


def scalar(con, sql):
    """Execute SQL and return a single value."""

    return con.sql(sql).fetchall()[0][0]


def validate_gold(con):
    """Perform business-level reconciliation."""

    # 1. Validate order-level grain

    source_orders = scalar(
        con,
        "SELECT COUNT(*) FROM orders",
    )

    fact_rows, unique_orders = con.sql("""
        SELECT
            COUNT(*),
            COUNT(DISTINCT order_id)
        FROM fact_orders
    """).fetchall()[0]

    require(
        source_orders == fact_rows == unique_orders,
        "Fact order count mismatch",
    )

    print("Order grain validation: PASS")


    # 2. Validate item totals in fact_orders

    source_items = con.sql("""
        SELECT
            COUNT(*),
            SUM(price),
            SUM(freight_value)
        FROM order_items
    """).fetchall()[0]

    gold_items = con.sql("""
        SELECT
            COALESCE(SUM(item_count), 0),
            SUM(item_value),
            SUM(freight_value)
        FROM fact_orders
    """).fetchall()[0]

    require(
        source_items == gold_items,
        "Order item reconciliation failed",
    )

    print("Order item reconciliation: PASS")


    # 3. Validate payment totals

    source_payments = con.sql("""
        SELECT
            COUNT(*),
            SUM(payment_value)
        FROM order_payments
    """).fetchall()[0]

    gold_payments = con.sql("""
        SELECT
            COALESCE(SUM(payment_count), 0),
            SUM(payment_value)
        FROM fact_orders
    """).fetchall()[0]

    require(
        source_payments == gold_payments,
        "Payment reconciliation failed",
    )

    print("Payment reconciliation: PASS")


    # 4. Validate daily and state KPI totals

    for table in [
        "daily_order_kpis",
        "state_delivery_kpis",
    ]:

        total = scalar(
            con,
            f"""
            SELECT COALESCE(SUM(total_orders), 0)
            FROM {table}
            """,
        )

        require(
            total == source_orders,
            f"KPI count mismatch: {table}",
        )

    print("KPI reconciliation: PASS")


    # 5. Validate delivery calculations

    invalid_states = scalar(con, """
        SELECT COUNT(*)

        FROM state_delivery_kpis

        WHERE eligible_deliveries + excluded_deliveries
              <> delivered_orders

           OR late_deliveries + on_time_deliveries
              <> eligible_deliveries
    """)

    require(
        invalid_states == 0,
        "Delivery count reconciliation failed",
    )

    print("Delivery reconciliation: PASS")


    # 6. Validate fact_order_items grain

    source_item_count = scalar(
        con,
        "SELECT COUNT(*) FROM order_items",
    )

    item_rows, unique_items = con.sql("""
        SELECT
            COUNT(*),
            COUNT(DISTINCT (order_id, order_item_id))
        FROM fact_order_items
    """).fetchall()[0]

    require(
        source_item_count == item_rows == unique_items,
        "Fact order item grain mismatch",
    )

    null_item_keys = scalar(con, """
        SELECT COUNT(*)
        FROM fact_order_items
        WHERE order_id IS NULL
           OR order_item_id IS NULL
    """)

    require(
        null_item_keys == 0,
        "Null order item keys detected",
    )


    # Validate item-level monetary totals

    source_item_values = con.sql("""
        SELECT
            SUM(price),
            SUM(freight_value),
            SUM(price + freight_value)
        FROM order_items
    """).fetchall()[0]

    gold_item_values = con.sql("""
        SELECT
            SUM(item_value),
            SUM(freight_value),
            SUM(line_total_value)
        FROM fact_order_items
    """).fetchall()[0]

    require(
        source_item_values == gold_item_values,
        "Fact order item monetary mismatch",
    )

    print("Item-level grain and value validation: PASS")


    # 7. Validate review records

    source_reviews = scalar(
        con,
        "SELECT COUNT(*) FROM order_reviews",
    )

    review_rows, unique_review_records = con.sql("""
        SELECT
            COUNT(*),
            COUNT(DISTINCT source_record_number)
        FROM fact_order_reviews
    """).fetchall()[0]

    require(
        source_reviews
        == review_rows
        == unique_review_records,
        "Review record count mismatch",
    )

    print("Review grain validation: PASS")


    # 8. Validate geographical dimension

    source_geo_rows = scalar(
        con,
        "SELECT COUNT(*) FROM geolocation",
    )

    valid_geo_rows, expected_zip_count, valid_coords = (
        con.sql("""
            SELECT
                COUNT(*),

                COUNT(DISTINCT
                    TRIM(geolocation_zip_code_prefix)
                ),

                COUNT(*) FILTER (
                    WHERE geolocation_lat BETWEEN -90 AND 90
                      AND geolocation_lng BETWEEN -180 AND 180
                )

            FROM geolocation

            WHERE regexp_full_match(
                TRIM(geolocation_zip_code_prefix),
                '[0-9]{5}'
            )
        """).fetchall()[0]
    )

    geo_rows, unique_zips, geo_source_rows, geo_coords = (
        con.sql("""
            SELECT
                COUNT(*),
                COUNT(DISTINCT zip_code_prefix),
                COALESCE(SUM(source_geo_rows), 0),
                COALESCE(SUM(valid_coordinate_rows), 0)

            FROM dim_zip_geolocation
        """).fetchall()[0]
    )

    require(
        expected_zip_count == geo_rows == unique_zips,
        "ZIP dimension grain mismatch",
    )

    require(
        valid_geo_rows == geo_source_rows,
        "Geolocation source row reconciliation failed",
    )

    require(
        valid_coords == geo_coords,
        "Geolocation coordinate reconciliation failed",
    )

    excluded_geo_rows = source_geo_rows - valid_geo_rows

    print("Geolocation validation: PASS")
    print(f"Excluded invalid ZIP rows: {excluded_geo_rows}")

    print("Business validation: PASS")

    return {
        "orders": fact_rows,
        "order_items": item_rows,
        "reviews": review_rows,
        "unique_zip_prefixes": geo_rows,
        "excluded_invalid_zip_rows": excluded_geo_rows,
    }


def run_gold(silver_dir, gold_root, sql_dir):
    """Transform Silver data into validated Gold tables."""

    silver_dir = Path(silver_dir)
    gold_root = Path(gold_root)
    sql_dir = Path(sql_dir)


    # 1. Read Silver manifest

    silver_manifest_path = silver_dir / "manifest.json"

    silver_manifest = json.loads(
        silver_manifest_path.read_text(
            encoding="utf-8"
        )
    )

    source_manifest_sha256 = digest(
        silver_manifest_path
    )

    require(
        silver_manifest["status"] == "PUBLISHED"
        and silver_manifest["dataset_id"] == DATASET_ID
        and silver_manifest["run_id"] == silver_dir.name,
        "Invalid Silver manifest",
    )

    source_files = {
        item["file"]: item
        for item in silver_manifest["files"]
    }

    expected_files = {
        f"{table}.parquet"
        for table in SOURCE_TABLES
    }

    require(
        set(source_files) == expected_files
        and len(silver_manifest["files"]) == len(expected_files),
        "Silver manifest does not contain all nine tables",
    )


    # 2. Generate unique Gold run ID

    run_id = (
        datetime.now(timezone.utc).strftime(
            "%Y%m%dT%H%M%SZ"
        )
        + "-"
        + uuid.uuid4().hex[:8]
    )

    print(f"Source Silver run: {silver_manifest['run_id']}")
    print(f"Gold run ID: {run_id}")


    # 3. Prepare output directories

    runs_dir = gold_root / "runs"
    runs_dir.mkdir(parents=True, exist_ok=True)

    final_dir = runs_dir / run_id

    stage = Path(
        tempfile.mkdtemp(
            prefix=".staging-",
            dir=runs_dir,
        )
    )

    duckdb_temp = stage / ".duckdb_tmp"

    try:

        # 4. Connect to DuckDB

        with duckdb.connect(
            config={
                "temp_directory": str(duckdb_temp),
            }
        ) as con:


            # 5. Verify and register all Silver tables

            for table in SOURCE_TABLES:

                filename = f"{table}.parquet"

                path = silver_dir / filename

                metadata = source_files[filename]

                require(
                    digest(path) == metadata["output_sha256"],
                    f"Checksum mismatch: {filename}",
                )

                con.read_parquet(
                    str(path)
                ).create_view(table)

                row_count = scalar(
                    con,
                    f"SELECT COUNT(*) FROM {table}",
                )

                require(
                    row_count == metadata["silver_rows"],
                    f"Row count mismatch: {filename}",
                )

                print(
                    f"Input verified: {filename} "
                    f"({row_count:,} rows)"
                )


            # 6. Execute all Gold transformations

            for table in GOLD_TABLES:

                sql = (
                    sql_dir / f"{table}.sql"
                ).read_text(
                    encoding="utf-8"
                )

                con.execute(
                    f"CREATE TEMP TABLE {table} AS "
                    + sql
                )

                print(f"Created Gold table: {table}")


            # 7. Validate Gold business data

            validation_summary = validate_gold(con)


            # 8. Export all Gold tables

            results = []

            for table in GOLD_TABLES:

                path = stage / f"{table}.parquet"

                count = scalar(
                    con,
                    f"SELECT COUNT(*) FROM {table}",
                )

                con.table(table).write_parquet(
                    str(path),
                    compression="snappy",
                )

                exported_count = con.execute("""
                    SELECT COUNT(*)
                    FROM read_parquet(?)
                """, [str(path)]).fetchall()[0][0]

                require(
                    count == exported_count,
                    f"Export row count mismatch: {table}",
                )

                results.append({
                    "table": table,
                    "file": path.name,
                    "rows": count,
                    "sha256": digest(path),
                    "bytes": path.stat().st_size,
                    "sql_sha256": digest(
                        sql_dir / f"{table}.sql"
                    ),
                })

                print(
                    f"Exported: {path.name} "
                    f"({count:,} rows)"
                )


        # Remove DuckDB temporary spill files
        shutil.rmtree(
            duckdb_temp,
            ignore_errors=True,
        )


        # 9. Generate Gold manifest

        manifest = {
            "dataset_id": DATASET_ID,
            "layer": "gold",
            "run_id": run_id,
            "source_silver_run_id": silver_manifest["run_id"],
            "source_manifest_sha256": source_manifest_sha256,
            "created_at_utc": datetime.now(
                timezone.utc
            ).isoformat(),
            "status": "PUBLISHED",
            "validation": "PASS",
            "duckdb_version": duckdb.__version__,
            "source_table_count": len(SOURCE_TABLES),
            "gold_table_count": len(GOLD_TABLES),
            "validation_summary": validation_summary,
            "files": results,
        }

        (stage / "manifest.json").write_text(
            json.dumps(manifest, indent=2),
            encoding="utf-8",
        )


        # 10. Publish completed Gold run

        stage.rename(final_dir)

        print(f"Gold run published: {final_dir}")

        return final_dir

    finally:

        if stage.exists():
            shutil.rmtree(stage)


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--run-id",
        required=True,
        help="Source Silver processing run ID",
    )

    args = parser.parse_args()

    processed = (
        ROOT / "data/processed/olist_ecommerce"
    )

    run_gold(
        silver_dir=processed / "silver/runs" / args.run_id,
        gold_root=processed / "gold",
        sql_dir=ROOT / "sql/gold",
    )


if __name__ == "__main__":
    main()