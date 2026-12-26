import argparse
from pathlib import Path

import duckdb


ROOT = Path(__file__).resolve().parents[1]

parser = argparse.ArgumentParser()
parser.add_argument("--run-id", required=True)
args = parser.parse_args()

SILVER_DIR = (
    ROOT
    / "data/processed/olist_ecommerce/silver/runs"
    / args.run_id
)

SQL_FILE = ROOT / "sql/gold/fact_orders.sql"

con = duckdb.connect()

try:
    # Register Silver Parquet files as DuckDB views
    tables = [
        "orders",
        "customers",
        "order_items",
        "order_payments",
    ]

    for table in tables:
        parquet_file = SILVER_DIR / f"{table}.parquet"

        con.read_parquet(str(parquet_file)).create_view(table)

        print(f"Registered: {table}")

    # Read and execute the Gold SQL transformation
    sql = SQL_FILE.read_text(encoding="utf-8")

    con.execute("CREATE TEMP TABLE fact_orders AS " + sql)

    # # Display sample records
    # con.sql("""
    #     SELECT * FROM fact_orders 
    #     LIMIT 5
    # """).show()

    # # Validate the fact table grain
    # con.sql("""
    #     SELECT
    #         COUNT(*) AS total_rows,
    #         COUNT(DISTINCT order_id) AS unique_orders
    #     FROM fact_orders
    # """).show()

    # Generate daily business KPIs

    daily_sql = (
        ROOT / "sql/gold/daily_order_kpis.sql"
    ).read_text(encoding="utf-8")

    con.execute(
        "CREATE TEMP TABLE daily_order_kpis AS "
        + daily_sql
    )

    print("\nDaily Order KPIs:")

    con.sql("""
        SELECT *
        FROM daily_order_kpis
        ORDER BY order_date DESC
        LIMIT 10
    """).show()


    # Generate state delivery KPIs
    state_sql = (
        ROOT / "sql/gold/state_delivery_kpis.sql"
    ).read_text(encoding="utf-8")

    con.execute(
        "CREATE TEMP TABLE state_delivery_kpis AS "
        + state_sql
    )

    print("\nState Delivery KPIs:")

    con.sql("""
        SELECT *
        FROM state_delivery_kpis
        ORDER BY late_delivery_pct DESC NULLS LAST
    """).show()


finally:
    con.close()