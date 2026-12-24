"""Concept 08: validate, transform and publish a versioned Olist Silver batch."""
import json
import shutil
from datetime import datetime, timezone
from decimal import Decimal
from hashlib import sha256
from uuid import uuid4

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from olist_contracts import ROOT, DATASET_ID, load_contracts
from validate_olist import run_validation

RAW = ROOT / "data" / "raw" / DATASET_ID
SILVER = ROOT / "data" / "processed" / DATASET_ID / "silver"
MONEY = {"price", "freight_value", "payment_value"}
MONEY_TYPE = pd.ArrowDtype(pa.decimal128(18, 2))

# Only explicitly reviewed warning types may proceed to Silver.
ALLOWED_WARNINGS = {
    ("geolocation", "duplicate_full_rows"),
    ("orders", "delivered_without_valid_date"),
    ("orders", "delivery_before_purchase"),
    ("products", "invalid_foreign_key:product_category_name"),
    ("order_reviews", "repeated_review_ids"),
}


def digest(path):
    """Hash a file in bounded chunks."""
    h = sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_source(path):
    df = pd.read_csv(path, dtype="string", keep_default_na=False,
                     encoding="utf-8-sig", on_bad_lines="error")
    for col in df.columns:
        df[col] = df[col].str.strip().replace("", pd.NA)
    return df


def money_series(values):
    """Exact cents: reject excess precision rather than silently rounding."""
    output = []
    for value in values:
        if pd.isna(value):
            output.append(None)
            continue
        number = Decimal(value)
        if not number.is_finite() or number != number.quantize(Decimal("0.01")):
            raise ValueError(f"Unsupported monetary precision: {value}")
        output.append(number)
    return pd.Series(output, index=values.index, dtype=MONEY_TYPE)


def convert_types(df, contract):
    for col, spec in contract.columns.items():
        values = df[col]
        if spec.data_type == "timestamp":
            df[col] = pd.to_datetime(values, format=spec.timestamp_format,
                                     errors="raise")
        elif spec.data_type == "integer":
            df[col] = pd.to_numeric(values, errors="raise").astype("Int64")
        elif spec.data_type == "decimal":
            if col in MONEY:
                df[col] = money_series(values)
            else:
                df[col] = pd.to_numeric(values, errors="raise").astype("Float64")
        # Contracted strings and uncontracted fields remain strings.
    return df


def transform(contract, df, category_labels):
    table = contract.table
    if any(c.startswith(("_dq_", "_source_")) for c in df.columns):
        raise ValueError("Reserved Silver metadata column in source")
    # Count duplicates before adding lineage metadata.
    duplicate = df.duplicated() if table == "geolocation" else None
    df["_source_record_number"] = pd.Series(
        range(1, len(df) + 1), index=df.index, dtype="Int64")
    removed = None
    if duplicate is not None:
        removed = df.loc[duplicate].copy()
        df = df.loc[~duplicate].copy()
    df = convert_types(df, contract)

    if table == "orders":
        delivered = df["order_status"].eq("delivered")
        purchase = df["order_purchase_timestamp"]
        delivery = df["order_delivered_customer_date"]
        df["_dq_missing_delivery_date"] = (delivered & delivery.isna()).fillna(False)
        df["_dq_delivery_before_purchase"] = (delivery < purchase).fillna(False)
        valid = (delivered & delivery.notna() & purchase.notna()
                 & ~df["_dq_delivery_before_purchase"])
        df["delivery_duration_hours"] = (
            (delivery - purchase).dt.total_seconds().div(3600)
            .where(valid).astype("Float64"))
    elif table == "products":
        category = df["product_category_name"]
        translated = category.map(category_labels).astype("string")
        df["_dq_missing_category_translation"] = category.notna() & translated.isna()
        df["product_category_display_name"] = translated.fillna(category).fillna("Uncategorized")
    elif table == "order_reviews":
        df["_dq_repeated_review_id"] = df["review_id"].duplicated(keep=False)
    return df, removed


def write_parquet(df, path):
    df.to_parquet(path, engine="pyarrow", compression="snappy", index=False)
    metadata = pq.ParquetFile(path).metadata
    if metadata.num_rows != len(df):
        raise ValueError(f"Parquet row-count mismatch: {path.name}")


def run_silver(raw_dir=RAW, silver_root=SILVER, entries=None):
    """Publish a complete run only after validation and output checks."""
    entries = load_contracts() if entries is None else entries
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid4().hex[:8]
    silver_root.mkdir(parents=True, exist_ok=True)
    runs = silver_root / "runs"
    runs.mkdir(exist_ok=True)
    stage = silver_root / (".staging-" + run_id)
    stage.mkdir()
    final = runs / run_id

    try:
        hashes = {e.contract.table: digest(raw_dir / e.contract.source_file) for e in entries}
        report = run_validation(entries, raw_dir, stage / "validation_report.json")
        if report["status"] == "BLOCKED":
            raise ValueError("Critical source validation errors; Silver not published")
        for result in report["files"]:
            for finding in result["issues"]:
                if (result["table"], finding["rule"]) not in ALLOWED_WARNINGS:
                    raise ValueError(f"Unreviewed quality issue: {result['table']}: {finding['rule']}")

        references = {f["table"]: f for f in report["files"]}
        category_labels = {}
        results = []
        for entry in entries:
            c = entry.contract
            df = read_source(raw_dir / c.source_file)
            source_rows = len(df)
            if source_rows != references[c.table]["rows"]:
                raise ValueError(f"Source row count changed: {c.table}")
            source_columns = list(df.columns)
            clean, removed = transform(c, df, category_labels)
            if c.table == "category_translation":
                category_labels = dict(zip(clean["product_category_name"],
                                           clean["product_category_name_english"]))
            removed_rows = 0 if removed is None else len(removed)
            if source_rows != len(clean) + removed_rows:
                raise ValueError(f"Row reconciliation failed: {c.table}")
            flags = {col: int(clean[col].sum()) for col in clean if col.startswith("_dq_")}
            expected = {issue["rule"]: issue["count"] for issue in references[c.table]["issues"]}
            observed = {
                "duplicate_full_rows": removed_rows,
                "delivered_without_valid_date": flags.get("_dq_missing_delivery_date", 0),
                "delivery_before_purchase": flags.get("_dq_delivery_before_purchase", 0),
                "invalid_foreign_key:product_category_name": flags.get("_dq_missing_category_translation", 0),
                "repeated_review_ids": flags.get("_dq_repeated_review_id", 0),
            }
            for rule, count in observed.items():
                if count != expected.get(rule, 0):
                    raise ValueError(f"Validation/cleaning count mismatch: {c.table}: {rule}")
            filename = f"{c.table}.parquet"
            write_parquet(clean, stage / filename)
            if removed_rows:
                quarantine = stage / "quarantine"
                quarantine.mkdir(exist_ok=True)
                write_parquet(removed, quarantine / f"{c.table}_duplicates.parquet")
            results.append({
                "table": c.table, "file": filename, "source_file": c.source_file,
                "source_rows": source_rows, "silver_rows": len(clean),
                "removed_rows": removed_rows, "quality_flags": flags,
                "source_sha256": hashes[c.table], "contract_sha256": entry.fingerprint,
                "contract_version": c.version, "output_sha256": digest(stage / filename),
                "uncontracted_string_columns": sorted(set(source_columns) - set(c.columns)),
                "parquet_bytes": (stage / filename).stat().st_size,
            })
            print(f"{c.table}: {source_rows:,} -> {len(clean):,}; removed={removed_rows:,}; flags={flags}")

        for e in entries:
            if digest(raw_dir / e.contract.source_file) != hashes[e.contract.table]:
                raise ValueError("Source changed during processing; retry with immutable input")
        manifest = {
            "dataset_id": DATASET_ID, "run_id": run_id,
            "created_at_utc": datetime.now(timezone.utc).isoformat(),
            "status": "PUBLISHED", "raw_validation_status": report["status"],
            "source_rows": sum(r["source_rows"] for r in results),
            "silver_rows": sum(r["silver_rows"] for r in results),
            "removed_rows": sum(r["removed_rows"] for r in results),
            "files": results,
        }
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        stage.rename(final)
        print(f"Silver run published: {final}")
        print(f"Source={manifest['source_rows']:,}; Silver={manifest['silver_rows']:,}; removed={manifest['removed_rows']:,}")
        return final
    except Exception:
        # Preserve a completed validation report, but never publish a partial batch.
        if (stage / "validation_report.json").exists():
            failed = silver_root / "failed"
            failed.mkdir(exist_ok=True)
            shutil.copyfile(stage / "validation_report.json", failed / f"{run_id}.json")
        shutil.rmtree(stage, ignore_errors=True)
        raise


def main():
    try:
        run_silver()
    except Exception as error:
        print(f"Silver processing failed: {error}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
