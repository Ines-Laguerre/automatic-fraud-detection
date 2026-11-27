"""Daily report: at 10:00 (Paris), the payments and frauds of the day before."""

from datetime import timedelta

import pendulum
from airflow.sdk import Param, dag, get_current_context, task

from automatic_fraud_detection import database, report
from automatic_fraud_detection.config import load_settings


@dag(
    schedule="0 10 * * *",
    start_date=pendulum.datetime(2026, 1, 1, tz="Europe/Paris"),
    catchup=False,
    is_paused_upon_creation=True,
    max_active_runs=1,
    default_args={"retries": 2, "retry_delay": timedelta(minutes=1)},
    params={
        "report_date": Param(
            None,
            type=["null", "string"],
            format="date",
            description="Day to report (YYYY-MM-DD); empty = the day before the run",
        )
    },
    tags=["report"],
)
def daily_report():
    """Compute and store the report of the day before, in Paris time."""

    @task
    def create_tables() -> None:
        """Create the pipeline tables if needed."""
        database.create_tables(load_settings().fraud_database_url)

    @task
    def build_report() -> dict:
        """Build and store the daily report."""
        context = get_current_context()
        dag_run = context["dag_run"]
        run_date = dag_run.logical_date or dag_run.run_after
        return report.run_daily_report(
            load_settings(), run_date, context["params"]["report_date"]
        )

    create_tables() >> build_report()


daily_report()
