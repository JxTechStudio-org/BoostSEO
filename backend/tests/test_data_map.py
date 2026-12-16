"""The data map must describe every stored column (COMPLIANCE: DEV-02, DATA-02)."""
import sqlite3
from pathlib import Path

import pytest
import yaml

from app.services.comments_store import CommentsStore

DATA_MAP_PATH = Path(__file__).resolve().parents[2] / "docs" / "compliance" / "data-map.yaml"
CLASSIFICATIONS = {"public", "restricted", "secret", "top_secret"}


@pytest.fixture(scope="module")
def data_map() -> dict:
    return yaml.safe_load(DATA_MAP_PATH.read_text(encoding="utf-8"))


def _stored_columns(db_path: Path) -> dict[str, set[str]]:
    """Return {table: columns} for every table the application creates."""
    CommentsStore(db_path)
    conn = sqlite3.connect(db_path)
    try:
        tables = [row[0] for row in conn.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table' AND name NOT LIKE 'sqlite_%'"
        )]
        return {
            table: {row[0] for row in conn.execute(
                "SELECT name FROM pragma_table_info(?)", (table,)
            )}
            for table in tables
        }
    finally:
        conn.close()


def test_every_stored_column_is_in_the_data_map(data_map, tmp_path):
    mapped = {
        dataset["name"]: {field["name"] for field in dataset["fields"]}
        for dataset in data_map["datasets"]
    }
    for table, columns in _stored_columns(tmp_path / "test.db").items():
        assert table in mapped, f"table '{table}' is missing from data-map.yaml"
        assert columns == mapped[table], f"data-map.yaml does not match table '{table}'"


def test_every_dataset_is_fully_described(data_map):
    for dataset in data_map["datasets"]:
        assert dataset["classification"] in CLASSIFICATIONS, dataset["name"]  # DATA-03
        for key in ("storage", "retention", "deletion"):
            assert dataset.get(key), f"{dataset['name']}: {key}"
        for field in dataset["fields"]:
            for key in ("purpose", "legal_basis"):
                assert field.get(key), f"{dataset['name']}.{field['name']}: {key}"


def test_every_purpose_used_is_declared(data_map):
    declared = {purpose["id"] for purpose in data_map["purposes"]}
    used = {field["purpose"] for ds in data_map["datasets"] for field in ds["fields"]}
    assert used <= declared
