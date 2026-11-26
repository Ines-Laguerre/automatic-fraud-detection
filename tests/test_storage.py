from datetime import UTC, datetime

from automatic_fraud_detection.contract import validate_record
from automatic_fraud_detection.storage import (
    minimize,
    to_quarantine_entry,
    to_stored_row,
)

PERSONAL_FIELDS = ("cc_num", "first", "last", "street", "city", "zip", "dob", "job")


def test_minimize_drops_personal_fields(valid_record: dict) -> None:
    """A minimized transaction keeps business fields and the label only."""
    row = minimize(validate_record(valid_record))

    assert not set(PERSONAL_FIELDS) & set(row)
    assert row["amt"] == 12.5
    assert row["category"] == "grocery_pos"


def test_stored_row_has_no_personal_field(valid_record: dict) -> None:
    """A stored row keeps business fields only."""
    row = to_stored_row(minimize(validate_record(valid_record)), 0.42, False, "v1")

    assert not set(PERSONAL_FIELDS) & set(row)
    assert row["trans_num"] == "0123456789abcdef0123456789abcdef"
    assert row["model_version"] == "v1"


def test_stored_row_converts_time_to_utc(valid_record: dict) -> None:
    """The API time in milliseconds becomes a UTC datetime."""
    row = to_stored_row(minimize(validate_record(valid_record)), 0.42, False, "v1")

    assert row["event_time"] == datetime.fromtimestamp(1_764_000_000, tz=UTC)
    assert row["is_fraud"] is False


def test_quarantine_entry_drops_personal_values(valid_record: dict) -> None:
    """A rejected record keeps no personal value."""
    entry = to_quarantine_entry(valid_record | {"amt": -1.0}, "amt: too small")

    assert not set(PERSONAL_FIELDS) & set(entry["payload"])
    assert entry["payload"]["amt"] == -1.0
    assert entry["reason"] == "amt: too small"


def test_quarantine_entry_lists_received_columns() -> None:
    """The received columns are kept to diagnose a schema change."""
    entry = to_quarantine_entry({"api_index": 3, "unexpected": 1}, "missing fields")

    assert entry["received_columns"] == ["api_index", "unexpected"]
    assert entry["api_index"] == 3
