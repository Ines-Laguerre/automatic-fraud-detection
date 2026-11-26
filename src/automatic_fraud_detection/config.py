"""Pipeline settings read from environment variables."""

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    """Connection and model settings of the pipeline."""

    api_url: str
    fraud_database_url: str
    model_dir: Path
    model_version: str


def load_settings() -> Settings:
    """Read settings from the environment; fail fast if one is missing."""
    return Settings(
        api_url=os.environ["API_URL"],
        fraud_database_url=os.environ["FRAUD_DATABASE_URL"],
        model_dir=Path(os.environ["MODEL_DIR"]),
        model_version=os.environ["MODEL_VERSION"],
    )
