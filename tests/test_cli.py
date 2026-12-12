from __future__ import annotations

import json

from brion_quantum.cli import main


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code
        self.text = json.dumps(payload)

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, mapping):
        self.mapping = mapping

    def request(self, method, url, headers=None, json=None, params=None, timeout=None):
        for suffix, payload in self.mapping.items():
            if url.endswith(suffix):
                return FakeResponse(payload)
        raise AssertionError(f"unexpected url {url}")

    def get(self, url, params=None, timeout=None):
        for suffix, payload in self.mapping.items():
            if url.endswith(suffix):
                return FakeResponse(payload)
        raise AssertionError(f"unexpected url {url}")


def test_version(capsys):
    assert main(["version"]) == 0
    assert "brion-quantum" in capsys.readouterr().out


def test_engine_command(monkeypatch, capsys):
    import brion_quantum.cli as cli
    from brion_quantum.client import BrionClient

    session = FakeSession(
        {"/brian/engine": {"success": True, "data": {"online": True, "model": "x"}}}
    )

    def fake_client(**kwargs):
        kwargs["session"] = session
        return BrionClient(**kwargs)

    monkeypatch.setattr(cli, "BrionClient", fake_client)
    assert main(["engine"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["online"] is True


def test_local_health(monkeypatch, capsys):
    import brion_quantum.cli as cli
    from brion_quantum.local_qvm import LocalQVM

    session = FakeSession({"/health": {"status": "active", "qvm_version": "3.2.0"}})

    def fake_qvm(**kwargs):
        kwargs["session"] = session
        return LocalQVM(**kwargs)

    monkeypatch.setattr(cli, "LocalQVM", fake_qvm)
    assert main(["local", "health"]) == 0
    captured = capsys.readouterr()
    assert json.loads(captured.out)["qvm_version"] == "3.2.0"
    assert "classical simulation" in captured.err
