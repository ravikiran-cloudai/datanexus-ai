"""Load and validate project-specific YAML data contracts (ODCS-inspired)."""
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

ROOT = Path(__file__).resolve().parents[1]
CONTRACT_DIR = ROOT / "contracts" / "olist"
DATASET_ID = "olist_ecommerce"
EXPECTED_TABLES = {
    "customers", "sellers", "products", "orders", "order_items", "order_payments", "order_reviews", "geolocation", "category_translation",
}
Severity = Literal["ERROR", "WARNING"]


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class ColumnSpec(StrictModel):
    data_type: Literal["string", "integer", "decimal", "timestamp"]
    nullable: bool
    minimum: float | None = None
    maximum: float | None = None
    severity: Severity = "ERROR"
    timestamp_format: str = "%Y-%m-%d %H:%M:%S"

    @model_validator(mode="after")
    def check_range(self):
        if self.minimum is not None or self.maximum is not None:
            if self.data_type not in {"integer", "decimal"}:
                raise ValueError("Numeric limits require a numeric type")
        if (self.minimum is not None and self.maximum is not None
                and self.minimum > self.maximum):
            raise ValueError("minimum must not exceed maximum")
        return self


class ForeignKey(StrictModel):
    column: str
    parent_table: str
    parent_column: str
    severity: Severity = "ERROR"


class QualityCheck(StrictModel):
    name: str
    kind: Literal["repeated_values", "date_before", "required_when"]
    column: str
    other_column: str | None = None
    when_value: str | None = None
    severity: Severity = "WARNING"


class Contract(StrictModel):
    dataset_id: str
    table: str
    version: str = Field(pattern=r"^[0-9]+\.[0-9]+\.[0-9]+$")
    owner: str = Field(min_length=1)
    status: Literal["draft", "active", "deprecated"]
    description: str
    source_file: str
    columns: dict[str, ColumnSpec] = Field(min_length=1)
    primary_key: list[str] = Field(default_factory=list)
    foreign_keys: list[ForeignKey] = Field(default_factory=list)
    quality_checks: list[QualityCheck] = Field(default_factory=list)

    @model_validator(mode="after")
    def check_local_references(self):
        if len(self.primary_key) != len(set(self.primary_key)):
            raise ValueError("Repeated primary-key column")
        for key in self.primary_key:
            if key not in self.columns or self.columns[key].nullable:
                raise ValueError(f"Primary key {key} must exist and be non-nullable")
            if self.columns[key].severity != "ERROR":
                raise ValueError(f"Primary key {key} must be blocking")
        for fk in self.foreign_keys:
            if fk.column not in self.columns:
                raise ValueError(f"Unknown foreign-key column {fk.column}")
        names = [check.name for check in self.quality_checks]
        if len(names) != len(set(names)):
            raise ValueError("Quality check names must be unique")
        for check in self.quality_checks:
            if check.column not in self.columns:
                raise ValueError(f"Unknown quality-check column {check.column}")
            if check.kind in {"date_before", "required_when"}:
                if check.other_column not in self.columns:
                    raise ValueError("Quality check needs a valid other_column")
            if check.kind == "date_before":
                if any(self.columns[col].data_type != "timestamp"
                       for col in (check.column, check.other_column)):
                    raise ValueError("date_before requires timestamp columns")
            if check.kind == "required_when" and check.when_value is None:
                raise ValueError("required_when needs when_value")
        return self


class UniqueKeyLoader(yaml.SafeLoader):
    """Reject repeated YAML mapping keys rather than silently replacing them."""


def unique_mapping(loader, node, deep=False):
    loader.flatten_mapping(node)
    result = {}
    for key, value in node.value:
        name = loader.construct_object(key, deep=deep)
        if not isinstance(name, str):
            raise ValueError("Contract mapping keys must be strings")
        if name in result:
            raise ValueError(f"Duplicate YAML key: {name}")
        result[name] = loader.construct_object(value, deep=deep)
    return result


UniqueKeyLoader.add_constructor(
    yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, unique_mapping
)


@dataclass(frozen=True)
class LoadedContract:
    contract: Contract
    fingerprint: str


def load_contracts(directory=CONTRACT_DIR):
    """Return validated contracts in parent-before-child dependency order."""
    loaded = {}
    for path in sorted(directory.glob("*.yaml")):
        raw = path.read_bytes()
        model = Contract.model_validate(
            yaml.load(raw.decode("utf-8-sig"), Loader=UniqueKeyLoader)
        )
        if model.dataset_id != DATASET_ID or model.table != path.stem:
            raise ValueError(f"Contract identity mismatch: {path.name}")
        expected = ("product_category_name_translation.csv"
                    if model.table == "category_translation"
                    else f"olist_{model.table}_dataset.csv")
        if model.source_file != expected:
            raise ValueError(f"Unexpected source file: {path.name}")
        loaded[model.table] = LoadedContract(model, sha256(raw).hexdigest())

    if set(loaded) != EXPECTED_TABLES:
        raise ValueError(
            f"Contract inventory mismatch: missing {sorted(EXPECTED_TABLES - set(loaded))}, "
            f"unexpected {sorted(set(loaded) - EXPECTED_TABLES)}"
        )

    # Validate references between contracts. Parent keys are single-column
    # keys for this Olist learning pipeline.
    for entry in loaded.values():
        for fk in entry.contract.foreign_keys:
            if fk.parent_table not in loaded:
                raise ValueError(f"Unknown parent table: {fk.parent_table}")
            parent = loaded[fk.parent_table].contract
            if parent.primary_key != [fk.parent_column]:
                raise ValueError(f"Reference is not a parent primary key: {fk.parent_table}")
            child_type = entry.contract.columns[fk.column].data_type
            if child_type != parent.columns[fk.parent_column].data_type:
                raise ValueError("Foreign-key type mismatch")

    ordered, visiting, done = [], set(), set()

    def visit(table):
        if table in visiting:
            raise ValueError("Circular contract dependency")
        if table in done:
            return
        visiting.add(table)
        for fk in loaded[table].contract.foreign_keys:
            visit(fk.parent_table)
        visiting.remove(table)
        done.add(table)
        ordered.append(loaded[table])

    for table in loaded:
        visit(table)
    return ordered


def main():
    try:
        entries = load_contracts()
    except (ValueError, OSError, yaml.YAMLError) as error:
        print(f"Contract validation failed: {error}")
        return 1
    for entry in entries:
        c = entry.contract
        print(f"{c.table}: valid contract version {c.version} ({c.status})")
    print(f"Contract validation passed: {len(entries)} contracts")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
