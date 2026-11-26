from automatic_fraud_detection.contract import Transaction
from automatic_fraud_detection.pipeline import partition_records


def test_partition_separates_valid_and_rejected(valid_record: dict) -> None:
    """A valid record is kept, an invalid one goes to quarantine."""
    invalid = valid_record | {"api_index": 43, "amt": -1.0}

    valid, rejected = partition_records([valid_record, invalid])

    assert [type(transaction) for transaction in valid] == [Transaction]
    assert [entry["api_index"] for entry in rejected] == [43]
    assert "amt" in rejected[0]["reason"]


def test_partition_quarantine_has_no_personal_value(valid_record: dict) -> None:
    """A quarantined record carries no personal value."""
    _, rejected = partition_records([valid_record | {"category": "crypto"}])

    assert "first" not in rejected[0]["payload"]
    assert "cc_num" not in rejected[0]["payload"]
