"""Loading of a versioned fraud detection model."""

import json
from dataclasses import dataclass
from pathlib import Path

import joblib
import sklearn
from sklearn.pipeline import Pipeline


@dataclass(frozen=True)
class FraudModel:
    """A loaded model: pipeline, version and decision threshold."""

    pipeline: Pipeline
    version: str
    threshold: float


def load_model(model_dir: Path, version: str) -> FraudModel:
    """Load a model version after checking it was trained with this scikit-learn."""
    metadata = json.loads((model_dir / f"fraud_model_{version}.json").read_text())
    if metadata["sklearn_version"] != sklearn.__version__:
        raise RuntimeError(
            f"Model {version} needs scikit-learn {metadata['sklearn_version']}, "
            f"found {sklearn.__version__}"
        )
    pipeline = joblib.load(model_dir / f"fraud_model_{version}.joblib")
    return FraudModel(
        pipeline=pipeline, version=version, threshold=metadata["threshold"]
    )


def load_test_index(model_dir: Path, version: str) -> list[int]:
    """Return the API indexes kept out of training for a model version."""
    path = model_dir / f"fraud_model_{version}_test_index.json"
    return json.loads(path.read_text())
