from __future__ import annotations

import json

import pytest
import requests

from brion_quantum.local_qvm import LocalQVM, LocalQVMError


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code
        self.text = json.dumps(payload)

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.calls = []

    def get(self, url, params=None, timeout=None):
        self.calls.append({"url": url, "params": params})
        if self.error:
            raise self.error
        return self.response


def test_health():
    session = FakeSession(FakeResponse({"status": "active", "qvm_version": "3.2.0"}))
    qvm = LocalQVM(session=session)
    assert qvm.health()["status"] == "active"
    assert session.calls[0]["url"].endswith("/health")


def test_unreachable():
    session = FakeSession(error=requests.ConnectionError("down"))
    qvm = LocalQVM(session=session)
    with pytest.raises(LocalQVMError, match="unreachable"):
        qvm.status()
