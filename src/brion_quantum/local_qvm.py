"""Local Quantum VM (qvm.py serve) probe client."""

from __future__ import annotations

import os
from typing import Any, Optional

import requests

DEFAULT_QVM_URL = "http://127.0.0.1:8787"


class LocalQVMError(RuntimeError):
    """Raised when the local Quantum VM is unreachable or returns an error."""

    def __init__(self, message: str, *, status: Optional[int] = None, payload: Any = None):
        super().__init__(message)
        self.status = status
        self.payload = payload


class LocalQVM:
    """Talk to the always-on local QVM HTTP service."""

    def __init__(
        self,
        base_url: Optional[str] = None,
        session: Optional[requests.Session] = None,
        timeout: float = 30.0,
    ) -> None:
        self.base_url = (base_url or os.environ.get("BRION_QVM_URL") or DEFAULT_QVM_URL).rstrip("/")
        self.session = session or requests.Session()
        self.timeout = timeout

    def _get(self, path: str, params: Optional[dict[str, Any]] = None) -> Any:
        url = f"{self.base_url}/{path.lstrip('/')}"
        try:
            response = self.session.get(url, params=params, timeout=self.timeout)
        except requests.RequestException as exc:
            raise LocalQVMError(
                f"Local QVM unreachable at {self.base_url}: {exc}. "
                "Start it with `qvm.py serve` or the Brion Quantum startup service."
            ) from exc

        try:
            payload = response.json()
        except ValueError as exc:
            raise LocalQVMError(
                f"Non-JSON response from local QVM ({response.status_code})",
                status=response.status_code,
                payload=response.text[:500],
            ) from exc

        if response.status_code >= 400:
            message = payload.get("error") if isinstance(payload, dict) else str(payload)
            raise LocalQVMError(str(message), status=response.status_code, payload=payload)
        return payload

    def health(self) -> Any:
        return self._get("/health")

    def status(self) -> Any:
        return self._get("/status")

    def run(self, circuit: str = "bell", **params: Any) -> Any:
        query = {"circuit": circuit, **params}
        return self._get("/run", params=query)
