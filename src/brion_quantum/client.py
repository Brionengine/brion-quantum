"""HTTP client for the Brion Quantum public API."""

from __future__ import annotations

import os
from typing import Any, Mapping, MutableMapping, Optional

import requests

DEFAULT_BASE = "https://brionquantum.com/api/v1"


class BrionAPIError(RuntimeError):
    """Raised when the API returns a non-success envelope or HTTP error."""

    def __init__(self, message: str, *, status: Optional[int] = None, payload: Any = None):
        super().__init__(message)
        self.status = status
        self.payload = payload


class BrionClient:
    """Thin client for Brian and Brion Quantum HTTP endpoints."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        session: Optional[requests.Session] = None,
        timeout: float = 60.0,
    ) -> None:
        self.api_key = (api_key if api_key is not None else os.environ.get("BRION_API_KEY", "")).strip()
        self.base_url = (base_url or os.environ.get("BRION_API_BASE") or DEFAULT_BASE).rstrip("/")
        self.session = session or requests.Session()
        self.timeout = timeout

    def _headers(self, authenticated: bool) -> dict[str, str]:
        headers = {"Accept": "application/json", "Content-Type": "application/json"}
        if authenticated:
            if not self.api_key:
                raise BrionAPIError(
                    "BRION_API_KEY is not set. Create a key at brionquantum.com and export it."
                )
            headers["X-API-Key"] = self.api_key
        return headers

    def _unwrap(self, response: requests.Response) -> Any:
        try:
            payload = response.json()
        except ValueError as exc:
            raise BrionAPIError(
                f"Non-JSON response ({response.status_code})",
                status=response.status_code,
                payload=response.text[:500],
            ) from exc

        if response.status_code >= 400:
            err = payload.get("error") if isinstance(payload, dict) else None
            if isinstance(err, dict):
                message = err.get("message") or err.get("code") or str(err)
            else:
                message = str(payload)
            raise BrionAPIError(message, status=response.status_code, payload=payload)

        if isinstance(payload, dict) and payload.get("success") is False:
            err = payload.get("error") or {}
            message = err.get("message") if isinstance(err, dict) else str(err)
            raise BrionAPIError(message or "API reported success=false", payload=payload)

        if isinstance(payload, dict) and "data" in payload:
            return payload["data"]
        return payload

    def request(
        self,
        method: str,
        path: str,
        *,
        authenticated: bool = False,
        json: Any = None,
        params: Optional[Mapping[str, Any]] = None,
    ) -> Any:
        url = path if path.startswith("http") else f"{self.base_url}/{path.lstrip('/')}"
        response = self.session.request(
            method,
            url,
            headers=self._headers(authenticated),
            json=json,
            params=params,
            timeout=self.timeout,
        )
        return self._unwrap(response)

    def root(self) -> Any:
        return self.request("GET", "/")

    def status(self) -> Any:
        return self.request("GET", "/status", authenticated=True)

    def engine(self) -> Any:
        return self.request("GET", "/brian/engine")

    def resources(self) -> Any:
        return self.request("GET", "/brian/resources")

    def ask(
        self,
        prompt: str,
        *,
        history: Optional[list[MutableMapping[str, Any]]] = None,
    ) -> Any:
        body: dict[str, Any] = {"prompt": prompt}
        if history is not None:
            body["history"] = history
        return self.request("POST", "/brian/agent", authenticated=True, json=body)

    def run_circuit(
        self,
        *,
        circuit: Optional[list[Mapping[str, Any]]] = None,
        pattern: Optional[str] = None,
        qubits: Optional[int] = None,
        backend: str = "brion-sim",
        shots: int = 1024,
        extra: Optional[Mapping[str, Any]] = None,
    ) -> Any:
        body: dict[str, Any] = {"backend": backend, "shots": shots}
        if pattern is not None:
            body["pattern"] = pattern
            if qubits is not None:
                body["qubits"] = qubits
        elif circuit is not None:
            body["circuit"] = list(circuit)
        else:
            raise ValueError("Provide either pattern= or circuit=")
        if extra:
            body.update(dict(extra))
        return self.request(
            "POST",
            "/brian/tools/run_quantum_circuit",
            authenticated=True,
            json=body,
        )

    def agents(self) -> Any:
        return self.request("GET", "/agents", authenticated=True)

    def processors(self) -> Any:
        return self.request("GET", "/quantum/processors", authenticated=True)
