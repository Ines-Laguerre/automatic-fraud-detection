from automatic_fraud_detection.contract import Transaction, validate_record


def test_valid_record_is_accepted(valid_record: dict) -> None:
    """A record respecting every rule becomes a Transaction."""
    result = validate_record(valid_record)

    assert isinstance(result, Transaction)
    assert result.trans_num == "0123456789abcdef0123456789abcdef"


def test_extra_column_is_ignored(valid_record: dict) -> None:
    """An unexpected column does not reject the record and is not kept."""
    result = validate_record(valid_record | {"new_column": "x"})

    assert isinstance(result, Transaction)
    assert not hasattr(result, "new_column")


def test_missing_field_is_rejected(valid_record: dict) -> None:
    """A missing field is rejected and named in the reason."""
    del valid_record["amt"]

    assert "amt" in validate_record(valid_record)


def test_wrong_type_is_rejected_without_conversion(valid_record: dict) -> None:
    """Strict mode refuses an amount sent as text."""
    assert "amt" in validate_record(valid_record | {"amt": "12.5"})


def test_unknown_category_is_rejected(valid_record: dict) -> None:
    """A category outside the known list is rejected."""
    assert "category" in validate_record(valid_record | {"category": "crypto"})


def test_non_positive_amount_is_rejected(valid_record: dict) -> None:
    """A negative amount is rejected."""
    assert "amt" in validate_record(valid_record | {"amt": -5.0})


def test_reason_never_contains_received_value(valid_record: dict) -> None:
    """The rejection reason names the field but never copies the value."""
    reason = validate_record(valid_record | {"first": 987654321})

    assert "first" in reason
    assert "987654321" not in reason
