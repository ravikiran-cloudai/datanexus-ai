import argparse
import hashlib
import json
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from app.db_pg.models import Base
from app.db_pg.session import engine


BATCH_SIZE = 1000

TABLE_CONFIG = {
    "orders": {
        "file": "fact_orders.parquet",
        "columns": [
            "order_id",
            "customer_id",
            "customer_unique_id",
            "customer_state",
            "order_status",
            "order_purchase_timestamp",
            "order_delivered_customer_date",
            "order_estimated_delivery_date",
        ],
        "keys": ["order_id"],
    },
    "order_items": {
        "file": "fact_order_items.parquet",
        "columns": [
            "order_id",
            "order_item_id",
            "product_id",
            "seller_id",
            "item_value",
            "freight_value",
        ],
        "keys": ["order_id", "order_item_id"],
    },
}


def calculate_sha256(path):

    with path.open("rb") as file:
        return hashlib.file_digest(
            file, "sha256"
        ).hexdigest()


def load_manifest(gold_dir):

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
    ):
        raise ValueError("Invalid Gold manifest")

    return manifest


def validate_source(gold_dir, manifest):

    datasets = {}

    records = {
        record["file"]: record
        for record in manifest["files"]
    }

    for table_name, config in TABLE_CONFIG.items():

        filename = config["file"]
        path = gold_dir / filename

        if calculate_sha256(path) != records[filename]["sha256"]:
            raise ValueError(f"Checksum mismatch: {filename}")

        data = pq.read_table(
            path,
            columns=config["columns"]
        )

        if data.num_rows != records[filename]["rows"]:
            raise ValueError(f"Row count mismatch: {filename}")

        # Gold stores nanoseconds, PostgreSQL stores microseconds
        for index, field in enumerate(data.schema):

            if pa.types.is_timestamp(field.type):

                data = data.set_column(
                    index,
                    field.name,
                    data.column(index).cast(
                        pa.timestamp("us"),
                        safe=True
                    )
                )

        target = Base.metadata.tables[table_name]

        for column in config["columns"]:

            if (
                not target.c[column].nullable
                and data[column].null_count > 0
            ):
                raise ValueError(
                    f"Unexpected nulls: {table_name}.{column}"
                )

        keys = list(zip(*[
            data[column].to_pylist()
            for column in config["keys"]
        ]))

        if len(set(keys)) != data.num_rows:
            raise ValueError(
                f"Duplicate primary keys: {table_name}"
            )

        datasets[table_name] = data

        print(f"PASS: {filename} — {data.num_rows} rows")

    order_ids = set(
        datasets["orders"]["order_id"].to_pylist()
    )

    item_order_ids = set(
        datasets["order_items"]["order_id"].to_pylist()
    )

    if not item_order_ids.issubset(order_ids):
        raise ValueError("Orphan order items detected")

    print("PASS: Referential integrity")

    return datasets


def bulk_upsert(connection, table_name, data, run_id):

    table = Base.metadata.tables[table_name]
    keys = TABLE_CONFIG[table_name]["keys"]

    for batch in data.to_batches(
        max_chunksize=BATCH_SIZE
    ):

        rows = batch.to_pylist()

        if table_name == "orders":
            for row in rows:
                row["source_gold_run_id"] = run_id

        statement = insert(table).values(rows)

        statement = statement.on_conflict_do_update(
            index_elements=keys,
            set_={
                column: statement.excluded[column]
                for column in rows[0]
                if column not in keys
            }
        )

        connection.execute(statement)

    print(f"Processed: {table_name} — {data.num_rows} rows")


def load_database(datasets, run_id):

    with engine.begin() as connection:

        # Parent table first
        bulk_upsert(
            connection,
            "orders",
            datasets["orders"],
            run_id
        )

        # Child table second
        bulk_upsert(
            connection,
            "order_items",
            datasets["order_items"],
            run_id
        )

        for table_name, data in datasets.items():

            table = Base.metadata.tables[table_name]

            actual = connection.execute(
                select(func.count()).select_from(table)
            ).scalar_one()

            expected = data.num_rows

            if actual != expected:
                raise ValueError(
                    f"{table_name}: "
                    f"expected {expected}, found {actual}"
                )

            print(
                f"PASS: {table_name} "
                f"reconciliation — {actual}"
            )


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--gold-dir",
        type=Path,
        required=True
    )

    parser.add_argument(
        "--apply",
        action="store_true"
    )

    args = parser.parse_args()

    try:

        manifest = load_manifest(args.gold_dir)

        datasets = validate_source(
            args.gold_dir,
            manifest
        )

        if not args.apply:
            print("DRY RUN: No database writes performed")
            return

        load_database(
            datasets,
            manifest["run_id"]
        )

        print("PostgreSQL data loading: SUCCESS")

    finally:
        engine.dispose()


if __name__ == "__main__":
    main()