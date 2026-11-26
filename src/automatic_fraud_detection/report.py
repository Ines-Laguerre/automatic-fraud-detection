"""Daily report of payments and frauds, shared by the DAG and the dashboard."""

from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import text

from automatic_fraud_detection.config import Settings
from automatic_fraud_detection.database import connect
from automatic_fraud_detection.model import load_test_index

REPORT_TIMEZONE = ZoneInfo("Europe/Paris")

DAY_AGGREGATES = text(
    """
    SELECT
        count(*) AS payments,
        coalesce(sum(amt), 0) AS total_amount,
        count(*) FILTER (WHERE predicted_fraud) AS predicted_frauds,
        count(*) FILTER (WHERE is_fraud) AS actual_frauds,
        count(*) FILTER (WHERE evaluated) AS evaluated,
        count(*) FILTER (WHERE evaluated AND predicted_fraud AND is_fraud)
            AS true_positives,
        count(*) FILTER (WHERE evaluated AND predicted_fraud AND NOT is_fraud)
            AS false_positives,
        count(*) FILTER (WHERE evaluated AND NOT predicted_fraud AND is_fraud)
            AS false_negatives,
        (SELECT count(*) FROM quarantine
            WHERE received_at >= :start AND received_at < :end) AS rejected,
        (SELECT count(*) FROM run_metrics
            WHERE recorded_at >= :start AND recorded_at < :end) AS runs
    FROM (
        SELECT *, api_index = ANY(:test_index) AS evaluated
        FROM transactions
        WHERE event_time >= :start AND event_time < :end
    ) AS day_transactions
    """
)
UPSERT_REPORT = text(
    """
    INSERT INTO daily_report (
        report_date, payments, total_amount, predicted_frauds, actual_frauds,
        rejected, runs, evaluated, true_positives, false_positives,
        false_negatives, precision, recall
    ) VALUES (
        :report_date, :payments, :total_amount, :predicted_frauds, :actual_frauds,
        :rejected, :runs, :evaluated, :true_positives, :false_positives,
        :false_negatives, :precision, :recall
    )
    ON CONFLICT (report_date) DO UPDATE SET
        payments = EXCLUDED.payments,
        total_amount = EXCLUDED.total_amount,
        predicted_frauds = EXCLUDED.predicted_frauds,
        actual_frauds = EXCLUDED.actual_frauds,
        rejected = EXCLUDED.rejected,
        runs = EXCLUDED.runs,
        evaluated = EXCLUDED.evaluated,
        true_positives = EXCLUDED.true_positives,
        false_positives = EXCLUDED.false_positives,
        false_negatives = EXCLUDED.false_negatives,
        precision = EXCLUDED.precision,
        recall = EXCLUDED.recall,
        computed_at = now()
    """
)
RECENT_FRAUDS = text(
    """
    SELECT event_time, trans_num, amt, category, merchant, state, fraud_score
    FROM transactions
    WHERE predicted_fraud AND event_time >= :since
    ORDER BY event_time DESC
    """
)
DAY_PAYMENTS = text(
    """
    SELECT event_time, trans_num, amt, category, merchant, state,
        fraud_score, predicted_fraud, is_fraud
    FROM transactions
    WHERE event_time >= :start AND event_time < :end
    ORDER BY event_time
    """
)
LATEST_REPORTS = text(
    "SELECT * FROM daily_report ORDER BY report_date DESC LIMIT :limit"
)


def previous_day(run_date: datetime) -> date:
    """Return the calendar day before the run, in Paris time."""
    return run_date.astimezone(REPORT_TIMEZONE).date() - timedelta(days=1)


def day_bounds(day: date) -> tuple[datetime, datetime]:
    """Return the start and end of a Paris calendar day, as aware datetimes."""
    start = datetime.combine(day, time.min, tzinfo=REPORT_TIMEZONE)
    end = datetime.combine(day + timedelta(days=1), time.min, tzinfo=REPORT_TIMEZONE)
    return start, end


def precision_recall(
    true_positives: int, false_positives: int, false_negatives: int
) -> tuple[float | None, float | None]:
    """Return precision and recall, or None when undefined (no denominator)."""
    flagged = true_positives + false_positives
    frauds = true_positives + false_negatives
    return (
        true_positives / flagged if flagged else None,
        true_positives / frauds if frauds else None,
    )


def build_daily_report(database_url: str, day: date, test_index: list[int]) -> dict:
    """Compute the report of a day, store it (replacing any previous one), return it."""
    start, end = day_bounds(day)
    with connect(database_url) as connection:
        aggregates = (
            connection.execute(
                DAY_AGGREGATES, {"start": start, "end": end, "test_index": test_index}
            )
            .mappings()
            .one()
        )
        precision, recall = precision_recall(
            aggregates["true_positives"],
            aggregates["false_positives"],
            aggregates["false_negatives"],
        )
        report = {
            **aggregates,
            "report_date": day,
            "precision": precision,
            "recall": recall,
        }
        connection.execute(UPSERT_REPORT, report)
    return report


def run_daily_report(
    settings: Settings, run_date: datetime, forced_day: str | None
) -> dict:
    """Build the report of the forced day, or of the day before the run."""
    day = date.fromisoformat(forced_day) if forced_day else previous_day(run_date)
    test_index = load_test_index(settings.model_dir, settings.model_version)
    report = build_daily_report(settings.fraud_database_url, day, test_index)
    return {
        "report_date": day.isoformat(),
        "payments": report["payments"],
        "predicted_frauds": report["predicted_frauds"],
        "actual_frauds": report["actual_frauds"],
        "evaluated": report["evaluated"],
    }


def recent_frauds(database_url: str, since: datetime) -> list[dict]:
    """Return the transactions predicted as fraud since a given time."""
    with connect(database_url) as connection:
        return [
            dict(row)
            for row in connection.execute(RECENT_FRAUDS, {"since": since}).mappings()
        ]


def payments_of_day(database_url: str, day: date) -> list[dict]:
    """Return the payments of a Paris calendar day, without personal data."""
    start, end = day_bounds(day)
    with connect(database_url) as connection:
        rows = connection.execute(DAY_PAYMENTS, {"start": start, "end": end})
        return [dict(row) for row in rows.mappings()]


def latest_reports(database_url: str, limit: int = 7) -> list[dict]:
    """Return the most recent daily reports, newest first."""
    with connect(database_url) as connection:
        rows = connection.execute(LATEST_REPORTS, {"limit": limit})
        return [dict(row) for row in rows.mappings()]
