from automatic_fraud_detection.contract import Transaction, validate_record


def valid_record() -> dict:
    """Return an invented transaction that respects the contract."""
    return {
        "api_index": 42,
        "trans_num": "0123456789abcdef0123456789abcdef",
        "current_time": 1_764_000_000_000,
        "amt": 12.5,
        "category": "grocery_pos",
        "merchant": "fraud_Example Shop",
        "state": "CA",
        "is_fraud": 0,
        "cc_num": 1234567890123456,
        "first": "Jane",
        "last": "Doe",
        "gender": "F",
        "street": "1 Example Street",
        "city": "Sampletown",
        "zip": 90001,
        "lat": 34.0,
        "long": -118.2,
        "city_pop": 1000,
        "job": "Engineer",
        "dob": "1980-01-31",
        "merch_lat": 34.1,
        "merch_long": -118.3,
    }


def test_valid_record_is_accepted() -> None:
    """A record respecting every rule becomes a Transaction."""
    result = validate_record(valid_record())

    assert isinstance(result, Transaction)
    assert result.trans_num == "0123456789abcdef0123456789abcdef"


def test_extra_column_is_ignored() -> None:
    """An unexpected column does not reject the record and is not kept."""
    result = validate_record(valid_record() | {"new_column": "x"})

    assert isinstance(result, Transaction)
    assert not hasattr(result, "new_column")


def test_missing_field_is_rejected() -> None:
    """A missing field is rejected and named in the reason."""
    record = valid_record()
    del record["amt"]

    assert "amt" in validate_record(record)


def test_wrong_type_is_rejected_without_conversion() -> None:
    """Strict mode refuses an amount sent as text."""
    assert "amt" in validate_record(valid_record() | {"amt": "12.5"})


def test_unknown_category_is_rejected() -> None:
    """A category outside the known list is rejected."""
    assert "category" in validate_record(valid_record() | {"category": "crypto"})


def test_non_positive_amount_is_rejected() -> None:
    """A negative amount is rejected."""
    assert "amt" in validate_record(valid_record() | {"amt": -5.0})


def test_reason_never_contains_received_value() -> None:
    """The rejection reason names the field but never copies the value."""
    reason = validate_record(valid_record() | {"first": 987654321})

    assert "first" in reason
    assert "987654321" not in reason
