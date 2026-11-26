import json
from pathlib import Path

import joblib
import pandas as pd
import pytest
import sklearn
from sklearn.dummy import DummyClassifier
from sklearn.pipeline import Pipeline

from automatic_fraud_detection.model import load_model, load_test_index


def save_tiny_model(model_dir: Path, sklearn_version: str) -> None:
    """Save a minimal v1 model and its metadata, without any real data."""
    features = pd.DataFrame({"amt": [10.0, 20.0, 500.0, 900.0]})
    pipeline = Pipeline([("classifier", DummyClassifier())]).fit(features, [0, 0, 1, 1])
    joblib.dump(pipeline, model_dir / "fraud_model_v1.joblib")
    metadata = {"sklearn_version": sklearn_version, "threshold": 0.9}
    (model_dir / "fraud_model_v1.json").write_text(json.dumps(metadata))


def test_load_model_returns_pipeline_and_threshold(tmp_path: Path) -> None:
    """A model saved with the current scikit-learn loads with its threshold."""
    save_tiny_model(tmp_path, sklearn.__version__)

    model = load_model(tmp_path, "v1")

    assert isinstance(model.pipeline, Pipeline)
    assert model.version == "v1"
    assert model.threshold == 0.9


def test_load_model_rejects_other_sklearn_version(tmp_path: Path) -> None:
    """A model saved with another scikit-learn version is refused."""
    save_tiny_model(tmp_path, "0.0.0")

    with pytest.raises(RuntimeError, match="scikit-learn 0.0.0"):
        load_model(tmp_path, "v1")


def test_load_test_index_reads_saved_indexes(tmp_path: Path) -> None:
    """The test indexes saved next to a model version are returned as integers."""
    (tmp_path / "fraud_model_v1_test_index.json").write_text(json.dumps([3, 7, 42]))

    assert load_test_index(tmp_path, "v1") == [3, 7, 42]
