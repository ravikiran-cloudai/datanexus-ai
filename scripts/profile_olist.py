
import csv
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

RAW_DIR = PROJECT_ROOT / "data" / "raw" / "olist_ecommerce"

REPORT_PATH = PROJECT_ROOT / "data" / "processed" / "olist_ecommerce" / "profile.json"

EXPECTED_FILES = (
    "olist_customers_dataset.csv",
    "olist_geolocation_dataset.csv",
    "olist_order_items_dataset.csv",
    "olist_order_payments_dataset.csv",
    "olist_order_reviews_dataset.csv",
    "olist_orders_dataset.csv",
    "olist_products_dataset.csv",
    "olist_sellers_dataset.csv",
    "product_category_name_translation.csv",
)


def profile_csv(path):

    # Generate a fingerprint of the original file
    with path.open("rb") as source:
        checksum = hashlib.file_digest(
            source, "sha256"
        ).hexdigest()

    row_count = 0
    malformed_rows = 0

    # Read the CSV one record at a time
    with path.open("r", encoding="utf-8-sig", newline="") as source:

        reader = csv.reader(source, strict=True)
        columns = next(reader, None)

        # Validate CSV headers
        if (
            not columns
            or any(not c.strip() for c in columns)
            or len(set(columns)) != len(columns)
        ):
            raise ValueError(
                f"Invalid CSV header: {path.name}"
            )

        blank_counts = dict.fromkeys(columns, 0)

        for row in reader:
            row_count += 1

            # Check the number of fields
            if len(row) != len(columns):
                malformed_rows += 1
                continue

            # Count empty and whitespace-only values
            for column, value in zip(columns, row):
                if not value.strip():
                    blank_counts[column] += 1

    return {
        "file": path.name,
        "size_bytes": path.stat().st_size,
        "sha256": checksum,
        "row_count": row_count,
        "valid_width_rows": row_count - malformed_rows,
        "column_count": len(columns),
        "columns": columns,
        "malformed_width_rows": malformed_rows,
        "blank_values_by_column": blank_counts,
    }


def main():

    missing_files = [
        name for name in EXPECTED_FILES
        if not (RAW_DIR / name).is_file()
    ]

    if missing_files:
        print("Missing files:", ", ".join(missing_files))
        return 1

    profiles = []

    for name in EXPECTED_FILES:

        path = RAW_DIR / name

        try:
            profile = profile_csv(path)

        except (OSError, UnicodeError, csv.Error, ValueError) as error:
            print(
                f"Profiling failed for {name}: "
                f"{type(error).__name__}"
            )
            return 1

        profiles.append(profile)

        print(
            f"{name}: "
            f"{profile['row_count']:,} rows, "
            f"{profile['column_count']} columns, "
            f"{profile['malformed_width_rows']} malformed rows"
        )

    passed = all(
        p["row_count"] > 0
        and p["malformed_width_rows"] == 0
        for p in profiles
    )

    report = {
        "dataset_id": "olist_ecommerce",
        "profiled_at_utc": datetime.now(timezone.utc).isoformat(),
        "file_count": len(profiles),
        "basic_structure_passed": passed,
        "files": profiles,
    }

    REPORT_PATH.parent.mkdir(
        parents=True, exist_ok=True
    )

    REPORT_PATH.write_text(
        json.dumps(
            report, indent=2, ensure_ascii=False
        ),
        encoding="utf-8"
    )

    print(f"Report created: {REPORT_PATH}")
    print(f"Basic structure check passed: {passed}")

    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
