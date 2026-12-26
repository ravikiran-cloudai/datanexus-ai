import argparse
import json
from pathlib import Path

import duckdb


ROOT_DIR = Path(__file__).resolve().parents[1]

GOLD_TABLES = (
    "fact_orders",
    "fact_order_items",
    "fact_order_reviews",
    "dim_zip_geolocation",
    "daily_order_kpis",
    "state_delivery_kpis",
)


def register_gold_views(con, gold_dir):

    manifest = json.loads(
        (gold_dir / "manifest.json").read_text(
            encoding="utf-8"
        )
    )

    if (
        manifest["status"] != "PUBLISHED"
        or manifest["validation"] != "PASS"
        or manifest["run_id"] != gold_dir.name
    ):
        raise ValueError("Invalid Gold manifest")

    for table in GOLD_TABLES:

        parquet_file = gold_dir / f"{table}.parquet"

        if not parquet_file.is_file():
            raise FileNotFoundError(parquet_file)

        con.read_parquet(
            str(parquet_file)
        ).create_view(table)

        print(f"Registered: {table}")


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument("--run-id", required=True)

    args = parser.parse_args()

    gold_dir = (
        ROOT_DIR
        / "data"
        / "processed"
        / "olist_ecommerce"
        / "gold"
        / "runs"
        / args.run_id
    )

    con = duckdb.connect()

    try:
        register_gold_views(con, gold_dir)

        con.sql("SHOW TABLES").show()

        con.sql("""
            SELECT
                order_status,
                COUNT(*) AS total_orders
            FROM fact_orders
            GROUP BY order_status
            ORDER BY total_orders DESC
        """).show()

        analytics_queries = [
            "seller_performance",
            "delivery_performance",
            "monthly_sales",
            "product_performance",
            "customer_satisfaction",
        ]

        for query_name in analytics_queries:

            sql_file = (
                ROOT_DIR
                / "sql"
                / "analytics"
                / f"{query_name}.sql"
            )

            sql = sql_file.read_text(encoding="utf-8")

            print(f"\n{'=' * 60}")
            print(query_name.upper())
            print(f"{'=' * 60}")

            print(con.sql(sql).df().to_string(index=False))

    finally:
        con.close()


if __name__ == "__main__":
    main()