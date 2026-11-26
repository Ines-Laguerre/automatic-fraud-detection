"""Access to the fraud database."""

import json
from collections.abc import Iterator
from contextlib import contextmanager
from importlib.resources import files

from sqlalchemy import Connection, create_engine, text

INSERT_TRANSACTION = text(
    """
    INSERT INTO transactions (
        trans_num, api_index, event_time, amt, category, merchant, state,
        is_fraud, fraud_score, predicted_fraud, model_version
    ) VALUES (
        :trans_num, :api_index, :event_time, :amt, :category, :merchant, :state,
        :is_fraud, :fraud_score, :predicted_fraud, :model_version
    )
    ON CONFLICT (trans_num) DO NOTHING
    """
)
INSERT_QUARANTINE = text(
    """
    INSERT INTO quarantine (run_id, api_index, reason, received_columns, payload)
    VALUES (:run_id, :api_index, :reason, :received_columns, CAST(:payload AS JSONB))
    ON CONFLICT (run_id, api_index) DO NOTHING
    """
)
UPSERT_RUN_METRICS = text(
    """
    INSERT INTO run_metrics (
        run_id, logical_date, received, rejected, inserted,
        predicted_frauds, duration_seconds
    ) VALUES (
        :run_id, :logical_date, :received, :rejected, :inserted,
        :predicted_frauds, :duration_seconds
    )
    ON CONFLICT (run_id) DO UPDATE SET
        logical_date = EXCLUDED.logical_date,
        received = EXCLUDED.received,
        rejected = EXCLUDED.rejected,
        inserted = EXCLUDED.inserted,
        predicted_frauds = EXCLUDED.predicted_frauds,
        duration_seconds = EXCLUDED.duration_seconds,
        recorded_at = now()
    """
)


@contextmanager
def connect(database_url: str) -> Iterator[Connection]:
    """Open a connection in a transaction committed on success, then release it."""
    engine = create_engine(database_url)
    try:
        with engine.begin() as connection:
            yield connection
    finally:
        engine.dispose()


def check_connection(database_url: str) -> str:
    """Return the name of the database reached with this URL."""
    with connect(database_url) as connection:
        return connection.execute(text("SELECT current_database()")).scalar_one()


def create_tables(database_url: str) -> None:
    """Create the pipeline tables if they do not exist yet."""
    schema = files("automatic_fraud_detection").joinpath("schema.sql").read_text()
    with connect(database_url) as connection:
        connection.exec_driver_sql(schema)


def insert_transactions(database_url: str, rows: list[dict]) -> int:
    """Insert scored transactions, ignore those already stored; return the count."""
    with connect(database_url) as connection:
        return sum(connection.execute(INSERT_TRANSACTION, row).rowcount for row in rows)


def insert_quarantine(database_url: str, run_id: str, entries: list[dict]) -> None:
    """Store rejected records of a run, once per record."""
    with connect(database_url) as connection:
        for entry in entries:
            connection.execute(
                INSERT_QUARANTINE,
                {**entry, "run_id": run_id, "payload": json.dumps(entry["payload"])},
            )


def record_run_metrics(database_url: str, metrics: dict) -> None:
    """Store the metrics of a run, replacing them if the run is replayed."""
    with connect(database_url) as connection:
        connection.execute(UPSERT_RUN_METRICS, metrics)
