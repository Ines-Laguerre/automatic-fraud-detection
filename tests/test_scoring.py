import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.pipeline import Pipeline

from automatic_fraud_detection.contract import validate_record
from automatic_fraud_detection.model import FraudModel
from automatic_fraud_detection.scoring import score_transactions
from automatic_fraud_detection.storage import minimize


def tiny_model(threshold: float) -> FraudModel:
    """Build a model that always scores 0.25, with the given threshold."""
    features = pd.DataFrame({"amt": [10.0, 20.0, 30.0, 40.0]})
    pipeline = Pipeline([("classifier", DummyClassifier(strategy="prior"))])
    pipeline.fit(features, [0, 0, 0, 1])
    return FraudModel(pipeline=pipeline, version="v1", threshold=threshold)


def test_score_above_threshold_is_predicted_fraud(valid_record: dict) -> None:
    """A score above the threshold is flagged as fraud."""
    rows = score_transactions(
        tiny_model(0.2), [minimize(validate_record(valid_record))]
    )

    assert rows[0]["predicted_fraud"] is True
    assert rows[0]["fraud_score"] == 0.25


def test_score_below_threshold_is_predicted_legitimate(valid_record: dict) -> None:
    """A score below the threshold is not flagged and the row is minimised."""
    rows = score_transactions(
        tiny_model(0.3), [minimize(validate_record(valid_record))]
    )

    assert rows[0]["predicted_fraud"] is False
    assert rows[0]["model_version"] == "v1"
    assert "cc_num" not in rows[0]


def test_no_transaction_gives_no_row() -> None:
    """An empty batch (everything quarantined) is scored without error."""
    assert score_transactions(tiny_model(0.5), []) == []
