from __future__ import annotations

import json

from brion_quantum.cli import main
from brion_quantum.doctor import run_doctor
from brion_quantum.local_qvm import LocalQVM, LocalQVMError


class FakeResponse:
    def __init__(self, payload, status_code=200):
        self._payload = payload
        self.status_code = status_code
        self.text = json.dumps(payload)

    def json(self):
        return self._payload


class FakeSession:
    def __init__(self, mapping=None, error=None):
        self.mapping = mapping or {}
        self.error = error

    def get(self, url, params=None, timeout=None):
        if self.error:
            raise self.error
        for suffix, payload in self.mapping.items():
            if url.endswith(suffix):
                return FakeResponse(payload)
        raise AssertionError(f"unexpected url {url}")

    def request(self, method, url, headers=None, json=None, params=None, timeout=None):
        for suffix, payload in self.mapping.items():
            if url.endswith(suffix):
                return FakeResponse(payload)
        raise AssertionError(f"unexpected url {url}")


def test_run_doctor_qvm_ok(monkeypatch):
    session = FakeSession({"/health": {"status": "active", "qvm_version": "3.2.0"}})

    def fake_qvm(**kwargs):
        kwargs["session"] = session
        return LocalQVM(**kwargs)

    monkeypatch.setattr("brion_quantum.doctor.LocalQVM", fake_qvm)
    report = run_doctor(check_api=False)
    assert report["ok"] is True
    assert report["version"]
    assert report["qvm"]["ok"] is True
    assert report["qvm"]["is_simulator"] is True


def test_run_doctor_qvm_down(monkeypatch):
    class RaisingQVM(LocalQVM):
        def health(self):
            raise LocalQVMError("unreachable")

    monkeypatch.setattr("brion_quantum.doctor.LocalQVM", RaisingQVM)
    report = run_doctor(check_api=False)
    assert report["ok"] is False
    assert report["qvm"]["ok"] is False


def test_doctor_cli(monkeypatch, capsys):
    import brion_quantum.cli as cli

    monkeypatch.setattr(
        cli,
        "run_doctor",
        lambda **kwargs: {
            "ok": True,
            "package": "brion-quantum",
            "version": "0.1.0",
            "qvm": {"ok": True, "is_simulator": True, "backend": "qvm-service"},
            "api": {"skipped": True},
        },
    )
    assert main(["doctor", "--skip-api"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["ok"] is True


def test_help_lists_primary_groups(capsys):
    assert main([]) == 2
    help_text = capsys.readouterr().out
    for name in ("quantum", "brian", "api", "doctor"):
        assert name in help_text


def test_quantum_run_alias(monkeypatch, capsys):
    import brion_quantum.cli as cli
    from brion_quantum.local_qvm import LocalQVM

    session = FakeSession(
        {
            "/run": {
                "counts": {"00": 512, "11": 512},
                "backend": "aer",
            }
        }
    )

    def fake_qvm(**kwargs):
        kwargs["session"] = session
        return LocalQVM(**kwargs)

    monkeypatch.setattr(cli, "LocalQVM", fake_qvm)
    assert main(["quantum", "run", "ghz", "-n", "2", "--shots", "128"]) == 0
    captured = capsys.readouterr()
    payload = json.loads(captured.out)
    assert payload["is_simulator"] is True
    assert payload["backend"] == "aer"
    assert "classical simulation" in captured.err
