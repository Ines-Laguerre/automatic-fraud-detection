from datetime import UTC, date, datetime

from automatic_fraud_detection.report import day_bounds, precision_recall, previous_day


def test_previous_day_of_a_morning_run() -> None:
    """A run at 10:00 in Paris reports on the day before."""
    run = datetime(2026, 11, 27, 9, 0, tzinfo=UTC)

    assert previous_day(run) == date(2026, 11, 26)


def test_previous_day_uses_paris_time_not_utc() -> None:
    """23:30 UTC is already the next day in Paris."""
    run = datetime(2026, 11, 26, 23, 30, tzinfo=UTC)

    assert previous_day(run) == date(2026, 11, 26)


def test_day_bounds_follow_daylight_saving_change() -> None:
    """The day of the switch to summer time lasts 23 hours."""
    start, end = day_bounds(date(2026, 3, 29))

    # Same-zone subtraction ignores the offset change: compare in UTC.
    assert (end.astimezone(UTC) - start.astimezone(UTC)).total_seconds() == 23 * 3600


def test_precision_recall_with_frauds() -> None:
    """Precision and recall come from the confusion counts."""
    assert precision_recall(3, 1, 2) == (0.75, 0.6)


def test_precision_recall_undefined_without_frauds() -> None:
    """A day without alert nor fraud has no precision nor recall."""
    assert precision_recall(0, 0, 0) == (None, None)
