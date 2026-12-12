from __future__ import annotations

import json
from typing import Any

import pytest

from brion_quantum.client import BrionAPIError, BrionClient


class FakeResponse:
    def __init__(self, payload: Any, status_code: int = 200, text: str = ""):
        self._payload = payload
        self.status_code = status_code
        self.text = text or json.dumps(payload)

    def json(self):
        if isinstance(self._payload, Exception):
            raise self._payload
        return self._payload


class FakeSession:
    def __init__(self, response: FakeResponse):
        self.response = response
        self.calls: list[dict[str, Any]] = []

    def request(self, method, url, headers=None, json=None, params=None, timeout=None):
        self.calls.append(
            {
                "method": method,
                "url": url,
                "headers": headers,
                "json": json,
                "params": params,
                "timeout": timeout,
            }
        )
        return self.response


def test_engine_unwraps_data_envelope():
    session = FakeSession(
        FakeResponse({"success": True, "data": {"online": True, "model": "gpt-oss-120b"}})
    )
    client = BrionClient(api_key="", session=session)
    data = client.engine()
    assert data["online"] is True
    assert session.calls[0]["url"].endswith("/brian/engine")
    assert "X-API-Key" not in session.calls[0]["headers"]


def test_ask_requires_api_key():
    client = BrionClient(api_key="", session=FakeSession(FakeResponse({})))
    with pytest.raises(BrionAPIError, match="BRION_API_KEY"):
        client.ask("hello")


def test_run_circuit_sends_pattern_body():
    session = FakeSession(
        FakeResponse(
            {
                "success": True,
                "data": {"counts": {"00": 60, "11": 68}, "backend": "brion-sim", "is_simulator": True},
            }
        )
    )
    client = BrionClient(api_key="test-key", session=session)
    data = client.run_circuit(pattern="ghz", qubits=2, shots=128)
    assert data["is_simulator"] is True
    call = session.calls[0]
    assert call["method"] == "POST"
    assert call["headers"]["X-API-Key"] == "test-key"
    assert call["json"]["pattern"] == "ghz"
    assert call["json"]["qubits"] == 2


def test_http_error_raises_api_error():
    session = FakeSession(
        FakeResponse(
            {"success": False, "error": {"code": "UNAUTHORIZED", "message": "bad key"}},
            status_code=401,
        )
    )
    client = BrionClient(api_key="bad", session=session)
    with pytest.raises(BrionAPIError, match="bad key") as exc:
        client.status()
    assert exc.value.status == 401
