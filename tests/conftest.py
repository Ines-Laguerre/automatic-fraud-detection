import pytest


@pytest.fixture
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
