"""Scoring of validated transactions with the fraud model."""

import pandas as pd

from automatic_fraud_detection.contract import Transaction
from automatic_fraud_detection.model import FraudModel
from automatic_fraud_detection.storage import to_stored_row


def score_transactions(
    model: FraudModel, transactions: list[Transaction]
) -> list[dict]:
    """Score validated transactions and return the rows to store."""
    if not transactions:
        return []
    features = pd.DataFrame([transaction.model_dump() for transaction in transactions])
    scores = model.pipeline.predict_proba(features)[:, 1]
    return [
        to_stored_row(
            transaction, float(score), bool(score >= model.threshold), model.version
        )
        for transaction, score in zip(transactions, scores)
    ]
