import json

import pytest
import requests

from automatic_fraud_detection import api


class FakeResponse:
    """Minimal stand-in for requests.Response."""

    def __init__(self, status_code: int, body: str) -> None:
        """Store the status code and the decoded JSON body."""
        self.status_code = status_code
        self.body = body

    def raise_for_status(self) -> None:
        """Raise like requests does for an error status."""
        if self.status_code >= 400:
            raise requests.HTTPError(f"{self.status_code} error")

    def json(self) -> str:
        """Return the body as requests would after one JSON decoding."""
        return self.body


def test_parse_payload_builds_records_with_api_index() -> None:
    """A split payload becomes one record per row, with its index."""
    raw = json.dumps(
        {"columns": ["amt", "category"], "index": [7], "data": [[9.5, "home"]]}
    )

    assert api.parse_payload(raw) == [{"api_index": 7, "amt": 9.5, "category": "home"}]


def test_parse_payload_rejects_missing_key() -> None:
    """A payload without one of the split keys is a format change."""
    raw = json.dumps({"columns": ["amt"], "index": [7]})

    with pytest.raises(ValueError, match="data"):
        api.parse_payload(raw)


def test_fetch_payload_returns_body(monkeypatch: pytest.MonkeyPatch) -> None:
    """A successful call returns the body for parsing."""
    monkeypatch.setattr(
        api.requests, "get", lambda url, timeout: FakeResponse(200, "{}")
    )

    assert api.fetch_payload("https://api.example", 30) == "{}"


def test_fetch_payload_raises_on_quota_error(monkeypatch: pytest.MonkeyPatch) -> None:
    """A 429 response raises so that Airflow retries the task."""
    monkeypatch.setattr(api.requests, "get", lambda url, timeout: FakeResponse(429, ""))

    with pytest.raises(requests.HTTPError):
        api.fetch_payload("https://api.example", 30)
