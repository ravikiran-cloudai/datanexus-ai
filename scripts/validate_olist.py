"""Read-only data-quality checks driven by validated YAML contracts."""
import json
from datetime import datetime, timezone

import pandas as pd
import yaml

from olist_contracts import ROOT, DATASET_ID, load_contracts

RAW = ROOT / "data" / "raw" / DATASET_ID
REPORT = ROOT / "data" / "processed" / DATASET_ID / "validation_report.json"


def issue(result, rule, count, severity="ERROR"):
    count = int(count)
    if count:
        result["issues"].append({"rule": rule, "count": count, "severity": severity})


def validate_file(entry, raw_dir, lookups):
    contract = entry.contract
    result = {
        "table": contract.table, "file": contract.source_file,
        "contract_version": contract.version,
        "contract_sha256": entry.fingerprint,
        "contract_status": contract.status,
        "rows": None, "issues": [],
    }

    try:
        df = pd.read_csv(
            raw_dir / contract.source_file, dtype="string",
            keep_default_na=False, encoding="utf-8-sig", on_bad_lines="error",
        )
    except (OSError, UnicodeError, ValueError) as error:
        issue(result, f"read_failure:{type(error).__name__}", 1)
        return result

    result["rows"] = len(df)
    issue(result, "empty_table", int(df.empty))
    missing = sorted(set(contract.columns) - set(df.columns))
    result["missing_columns"] = missing
    issue(result, "missing_required_columns", len(missing))
    if missing:
        return result

    # Normalization happens only in memory, never in raw files.
    for col in df.columns:
        df[col] = df[col].str.strip().replace("", pd.NA)
    result["null_counts"] = {col: int(n) for col, n in df.isna().sum().items()}
    issue(result, "duplicate_full_rows", df.duplicated().sum(), "WARNING")

    keys = contract.primary_key
    if keys:
        missing_key = df[keys].isna().any(axis=1)
        issue(result, "null_primary_key", missing_key.sum())
        duplicate = df.loc[~missing_key, keys].duplicated(keep=False)
        issue(result, "duplicate_primary_key_rows", duplicate.sum())
        if len(keys) == 1:
            lookups[(contract.table, keys[0])] = set(df[keys[0]].dropna())

    for fk in contract.foreign_keys:
        key = (fk.parent_table, fk.parent_column)
        if key not in lookups:
            issue(result, f"parent_unavailable:{fk.parent_table}", 1, fk.severity)
            continue
        values = df[fk.column]
        invalid = values.notna() & ~values.isin(lookups[key])
        if not contract.columns[fk.column].nullable:
            invalid |= values.isna()
        issue(result, f"invalid_foreign_key:{fk.column}", invalid.sum(), fk.severity)

    parsed_dates = {}
    for col, spec in contract.columns.items():
        value = df[col]
        if spec.data_type == "string":
            if not spec.nullable and col not in keys:
                issue(result, f"required_value:{col}", value.isna().sum(), spec.severity)
        elif spec.data_type in {"integer", "decimal"}:
            number = pd.to_numeric(value, errors="coerce")
            bad = number.isna() | number.isin([float("inf"), -float("inf")])
            if spec.minimum is not None:
                bad |= number.lt(spec.minimum)
            if spec.maximum is not None:
                bad |= number.gt(spec.maximum)
            if spec.data_type == "integer":
                bad |= ~value.str.fullmatch(r"0|[1-9][0-9]*", na=False)
            if spec.nullable:
                bad &= value.notna()
            issue(result, f"invalid_number:{col}", bad.sum(), spec.severity)
        else:
            parsed = pd.to_datetime(value, format=spec.timestamp_format, errors="coerce")
            parsed_dates[col] = parsed
            bad = parsed.isna()
            if spec.nullable:
                bad &= value.notna()
            issue(result, f"invalid_date:{col}", bad.sum(), spec.severity)

    # Named quality rules are configured in YAML; no executable expressions.
    for check in contract.quality_checks:
        if check.kind == "repeated_values":
            bad = df[check.column].dropna().duplicated(keep=False)
        elif check.kind == "date_before":
            bad = parsed_dates[check.column] < parsed_dates[check.other_column]
        else:
            values = parsed_dates.get(check.column, df[check.column])
            bad = (df[check.other_column].eq(check.when_value) & values.isna())
        issue(result, check.name, bad.sum(), check.severity)

    return result


def run_validation(entries, raw_dir, report_path):
    lookups, results = {}, []
    for entry in entries:
        result = validate_file(entry, raw_dir, lookups)
        results.append(result)
        print(f"{result['table']}: {result['rows']} rows")
        for item in result["issues"]:
            print(f"  {item['severity']} {item['rule']}: {item['count']}")

    issues = [item for result in results for item in result["issues"]]
    errors = sum(item["severity"] == "ERROR" for item in issues)
    warnings = sum(item["severity"] == "WARNING" for item in issues)
    status = "BLOCKED" if errors else "PASS_WITH_WARNINGS" if warnings else "PASS"
    report = {
        "dataset_id": DATASET_ID,
        "validated_at_utc": datetime.now(timezone.utc).isoformat(),
        "status": status, "error_rules": errors, "warning_rules": warnings,
        "files": results,
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Validation status: {status}")
    print(f"Report: {report_path}")
    return report


def main():
    try:
        entries = load_contracts()
    except (ValueError, OSError, yaml.YAMLError) as error:
        print(f"Contract validation failed; no dataset validation: {error}")
        return 1
    report = run_validation(entries, RAW, REPORT)
    return 1 if report["status"] == "BLOCKED" else 0


if __name__ == "__main__":
    raise SystemExit(main())
