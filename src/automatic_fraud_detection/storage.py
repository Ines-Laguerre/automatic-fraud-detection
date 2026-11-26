"""Conversion of transactions into the rows stored in the database."""

from datetime import UTC, datetime

from automatic_fraud_detection.contract import Transaction

STORED_FIELDS = ("trans_num", "api_index", "amt", "category", "merchant", "state")
NON_PERSONAL_FIELDS = (*STORED_FIELDS, "current_time", "is_fraud")


def minimize(transaction: Transaction) -> dict:
    """Keep only the non-personal fields needed after validation."""
    return {field: getattr(transaction, field) for field in NON_PERSONAL_FIELDS}


def to_stored_row(
    row: dict,
    fraud_score: float,
    predicted_fraud: bool,
    model_version: str,
) -> dict:
    """Build the database row of a minimized, scored transaction."""
    return {
        **{field: row[field] for field in STORED_FIELDS},
        "event_time": datetime.fromtimestamp(row["current_time"] / 1000, tz=UTC),
        "is_fraud": bool(row["is_fraud"]),
        "fraud_score": fraud_score,
        "predicted_fraud": predicted_fraud,
        "model_version": model_version,
    }


def to_quarantine_entry(record: dict, reason: str) -> dict:
    """Describe a rejected record without any personal value."""
    return {
        "api_index": record.get("api_index", -1),
        "reason": reason,
        "received_columns": sorted(record),
        "payload": {
            field: record[field] for field in NON_PERSONAL_FIELDS if field in record
        },
    }
