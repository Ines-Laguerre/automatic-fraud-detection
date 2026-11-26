from pathlib import Path

import pytest

from automatic_fraud_detection.config import load_settings


def test_load_settings_reads_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    """Settings are read from the environment variables."""
    monkeypatch.setenv("API_URL", "https://api.example/transactions")
    monkeypatch.setenv("FRAUD_DATABASE_URL", "postgresql://user:pass@host/fraud")
    monkeypatch.setenv("MODEL_DIR", "/models")
    monkeypatch.setenv("MODEL_VERSION", "v2")

    settings = load_settings()

    assert settings.api_url == "https://api.example/transactions"
    assert settings.fraud_database_url == "postgresql://user:pass@host/fraud"
    assert settings.model_dir == Path("/models")
    assert settings.model_version == "v2"


def test_load_settings_fails_when_variable_is_missing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A missing variable raises an error naming it."""
    monkeypatch.setenv("API_URL", "https://api.example/transactions")
    monkeypatch.setenv("FRAUD_DATABASE_URL", "postgresql://user:pass@host/fraud")
    monkeypatch.setenv("MODEL_DIR", "/models")
    monkeypatch.delenv("MODEL_VERSION", raising=False)

    with pytest.raises(KeyError, match="MODEL_VERSION"):
        load_settings()
