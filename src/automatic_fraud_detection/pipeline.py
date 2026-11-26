"""Steps of the real-time pipeline, called by the Airflow tasks."""

from datetime import UTC, datetime

from automatic_fraud_detection import database
from automatic_fraud_detection.api import fetch_payload, parse_payload
from automatic_fraud_detection.config import Settings
from automatic_fraud_detection.contract import Transaction, validate_record
from automatic_fraud_detection.model import load_model
from automatic_fraud_detection.scoring import score_transactions
from automatic_fraud_detection.storage import minimize, to_quarantine_entry

API_TIMEOUT_SECONDS = 30


def partition_records(records: list[dict]) -> tuple[list[Transaction], list[dict]]:
    """Split records into valid transactions and quarantine entries."""
    valid, rejected = [], []
    for record in records:
        result = validate_record(record)
        if isinstance(result, Transaction):
            valid.append(result)
        else:
            rejected.append(to_quarantine_entry(record, result))
    return valid, rejected


def ingest(settings: Settings, run_id: str) -> dict:
    """Fetch, validate and quarantine; return counts and minimized valid rows."""
    # Raw records hold personal data: they never leave this function (XCom).
    records = parse_payload(fetch_payload(settings.api_url, API_TIMEOUT_SECONDS))
    valid, rejected = partition_records(records)
    database.insert_quarantine(settings.fraud_database_url, run_id, rejected)
    return {
        "received": len(records),
        "rejected": len(rejected),
        "valid": [minimize(transaction) for transaction in valid],
    }


def predict(settings: Settings, valid: list[dict]) -> list[dict]:
    """Score the valid transactions with the configured model version."""
    model = load_model(settings.model_dir, settings.model_version)
    return score_transactions(model, valid)


def load(
    settings: Settings,
    run_id: str,
    run_date: datetime,
    started_at: datetime,
    ingestion: dict,
    rows: list[dict],
) -> dict:
    """Store the scored transactions and the metrics of the run."""
    inserted = database.insert_transactions(settings.fraud_database_url, rows)
    metrics = {
        "run_id": run_id,
        "logical_date": run_date,
        "received": ingestion["received"],
        "rejected": ingestion["rejected"],
        "inserted": inserted,
        "predicted_frauds": sum(row["predicted_fraud"] for row in rows),
        "duration_seconds": (datetime.now(UTC) - started_at).total_seconds(),
    }
    database.record_run_metrics(settings.fraud_database_url, metrics)
    return metrics
