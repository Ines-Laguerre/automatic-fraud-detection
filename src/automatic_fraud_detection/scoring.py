"""Scoring of minimized transactions with the fraud model."""

import pandas as pd

from automatic_fraud_detection.model import FraudModel
from automatic_fraud_detection.storage import to_stored_row


def score_transactions(model: FraudModel, rows: list[dict]) -> list[dict]:
    """Score minimized transactions and return the rows to store."""
    if not rows:
        return []
    scores = model.pipeline.predict_proba(pd.DataFrame(rows))[:, 1]
    return [
        to_stored_row(row, float(score), bool(score >= model.threshold), model.version)
        for row, score in zip(rows, scores)
    ]
