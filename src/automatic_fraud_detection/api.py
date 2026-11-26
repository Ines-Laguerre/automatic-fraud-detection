"""Client of the real-time transactions API."""

import json

import requests

PAYLOAD_KEYS = ("columns", "index", "data")


def fetch_payload(api_url: str, timeout_seconds: float) -> str:
    """Call the API and return its body; raise on HTTP error or timeout."""
    response = requests.get(api_url, timeout=timeout_seconds)
    response.raise_for_status()
    return response.json()


def parse_payload(raw: str) -> list[dict]:
    """Decode the split-oriented payload into records carrying their api_index."""
    payload = json.loads(raw)
    missing = [key for key in PAYLOAD_KEYS if key not in payload]
    if missing:
        raise ValueError(f"Payload without keys: {missing}")
    return [
        {"api_index": index, **dict(zip(payload["columns"], row))}
        for index, row in zip(payload["index"], payload["data"])
    ]
