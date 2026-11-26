"""Manual check that Airflow reaches the fraud database and loads the model."""

from datetime import datetime

from airflow.sdk import dag, task

from automatic_fraud_detection.config import load_settings
from automatic_fraud_detection.database import check_connection
from automatic_fraud_detection.model import load_model


@dag(schedule=None, start_date=datetime(2026, 1, 1), catchup=False, tags=["infra"])
def smoke_test():
    """Check the infrastructure: database connection and model loading."""

    @task
    def check_database() -> str:
        """Connect to the fraud database and return its name."""
        return check_connection(load_settings().fraud_database_url)

    @task
    def check_model() -> dict:
        """Load the configured model version and return its version and threshold."""
        settings = load_settings()
        model = load_model(settings.model_dir, settings.model_version)
        return {"version": model.version, "threshold": model.threshold}

    check_database()
    check_model()


smoke_test()
