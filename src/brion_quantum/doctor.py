"""Local health probe for the package, QVM, and optional cloud API."""

from __future__ import annotations

import os
from typing import Any, Optional

from .client import BrionAPIError, BrionClient
from .local_qvm import LocalQVM, LocalQVMError

# Avoid circular import with package __init__ (which re-exports run_doctor).
try:
    from importlib.metadata import version as _pkg_version

    __version__ = _pkg_version("brion-quantum")
except Exception:  # noqa: BLE001 — editable installs / missing metadata
    __version__ = "0.1.0"


def run_doctor(
    *,
    qvm_url: Optional[str] = None,
    api_key: Optional[str] = None,
    base_url: Optional[str] = None,
    check_api: bool = True,
) -> dict[str, Any]:
    """Collect package / QVM / API probe results without printing secrets."""
    report: dict[str, Any] = {
        "ok": True,
        "package": "brion-quantum",
        "version": __version__,
        "qvm": {"ok": False},
        "api": {"ok": None, "skipped": True},
    }

    qvm = LocalQVM(base_url=qvm_url)
    try:
        health = qvm.health()
        report["qvm"] = {
            "ok": True,
            "url": qvm.base_url,
            "status": health.get("status") if isinstance(health, dict) else None,
            "qvm_version": health.get("qvm_version") if isinstance(health, dict) else None,
            "is_simulator": True,
            "backend": "qvm-service",
        }
    except LocalQVMError as exc:
        report["qvm"] = {
            "ok": False,
            "url": qvm.base_url,
            "error": str(exc),
            "is_simulator": True,
            "backend": "qvm-service",
        }
        report["ok"] = False

    key = (api_key if api_key is not None else os.environ.get("BRION_API_KEY", "")).strip()
    if check_api and key:
        client = BrionClient(api_key=key, base_url=base_url)
        try:
            status = client.status()
            report["api"] = {
                "ok": True,
                "skipped": False,
                "base_url": client.base_url,
                "authenticated": True,
                "status": status.get("status") if isinstance(status, dict) else status,
            }
        except BrionAPIError as exc:
            report["api"] = {
                "ok": False,
                "skipped": False,
                "base_url": client.base_url,
                "authenticated": True,
                "error": str(exc),
            }
            # Cloud API is optional for local tooling; warn but keep exit 0 unless QVM down.
    elif check_api:
        report["api"] = {
            "ok": None,
            "skipped": True,
            "reason": "BRION_API_KEY not set",
        }

    return report
