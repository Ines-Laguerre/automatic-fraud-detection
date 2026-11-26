"""Real-time fraud pipeline: every minute, one API transaction to the database."""

from datetime import datetime, timedelta

from airflow.sdk import dag, get_current_context, task

from automatic_fraud_detection import database, pipeline
from automatic_fraud_detection.config import load_settings


@dag(
    schedule="* * * * *",
    start_date=datetime(2026, 1, 1),
    catchup=False,
    is_paused_upon_creation=True,
    max_active_runs=1,
    default_args={"retries": 3, "retry_delay": timedelta(seconds=15)},
    tags=["pipeline"],
)
def realtime_fraud():
    """Ingest, score and store one API transaction every minute."""

    @task
    def create_tables() -> None:
        """Create the pipeline tables if needed."""
        database.create_tables(load_settings().fraud_database_url)

    @task
    def ingest() -> dict:
        """Fetch and validate transactions; only non-personal fields go out."""
        return pipeline.ingest(load_settings(), get_current_context()["run_id"])

    @task
    def predict(ingestion: dict) -> list[dict]:
        """Score the valid transactions."""
        return pipeline.predict(load_settings(), ingestion["valid"])

    @task
    def load(ingestion: dict, rows: list[dict]) -> dict:
        """Store transactions and run metrics."""
        dag_run = get_current_context()["dag_run"]
        run_date = dag_run.logical_date or dag_run.run_after
        return pipeline.load(
            load_settings(),
            dag_run.run_id,
            run_date,
            dag_run.start_date,
            ingestion,
            rows,
        )

    ingestion = ingest()
    create_tables() >> ingestion
    load(ingestion, predict(ingestion))


realtime_fraud()
