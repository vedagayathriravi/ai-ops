"""Resilient HTTP client for the dashboard's FastAPI dependency."""

from typing import Any

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry


class APIError(RuntimeError):
    """Raised when FastAPI cannot provide a valid response."""


class AnalyticsAPIClient:
    """Typed boundary around analytics API HTTP calls."""

    def __init__(self, base_url: str, timeout: float = 10) -> None:
        self._base_url = base_url.rstrip("/")
        self._timeout = timeout
        self._session = requests.Session()
        retries = Retry(
            total=2,
            backoff_factor=0.25,
            status_forcelist=(502, 503, 504),
            allowed_methods=frozenset({"GET"}),
        )
        self._session.mount("http://", HTTPAdapter(max_retries=retries))
        self._session.mount("https://", HTTPAdapter(max_retries=retries))

    def _get(
        self, path: str, params: dict[str, int | str] | None = None
    ) -> dict[str, Any]:
        try:
            response = self._session.get(
                f"{self._base_url}{path}", params=params, timeout=self._timeout
            )
            response.raise_for_status()
            payload = response.json()
        except (requests.RequestException, ValueError) as exc:
            raise APIError(f"FastAPI request failed for {path}: {exc}") from exc
        if not isinstance(payload, dict):
            raise APIError(f"FastAPI returned an invalid response for {path}")
        return payload

    def _post(self, path: str, payload: dict[str, str]) -> dict[str, Any]:
        try:
            response = self._session.post(
                f"{self._base_url}{path}", json=payload, timeout=max(self._timeout, 45)
            )
            response.raise_for_status()
            data = response.json()
        except (requests.RequestException, ValueError) as exc:
            raise APIError(f"FastAPI request failed for {path}: {exc}") from exc
        if not isinstance(data, dict):
            raise APIError(f"FastAPI returned an invalid response for {path}")
        return data

    def dashboard(self) -> dict[str, Any]:
        return self._get("/dashboard")

    def kpis(self) -> dict[str, Any]:
        return self._get("/kpis")

    def page(self, resource: str, limit: int = 500, offset: int = 0) -> dict[str, Any]:
        if resource not in {"orders", "reviews", "products", "sellers"}:
            raise ValueError(f"Unsupported analytics resource: {resource}")
        return self._get(f"/{resource}", {"limit": limit, "offset": offset})

    def ask(self, question: str) -> dict[str, Any]:
        """Submit one natural-language question without automatic POST retries."""
        return self._post("/assistant", {"question": question})

    def upload_sops(self, files: list[tuple[str, bytes]]) -> dict[str, Any]:
        """Upload PDF bytes to the SOP ingestion endpoint."""
        multipart = [("files", (name, content, "application/pdf")) for name, content in files]
        try:
            response = self._session.post(
                f"{self._base_url}/rag/documents",
                files=multipart,
                timeout=max(self._timeout, 120),
            )
            response.raise_for_status()
            data = response.json()
        except (requests.RequestException, ValueError) as exc:
            raise APIError(f"SOP upload failed: {exc}") from exc
        if not isinstance(data, dict):
            raise APIError("FastAPI returned an invalid SOP ingestion response")
        return data

    def ask_sop(self, question: str) -> dict[str, Any]:
        """Ask a question grounded in indexed SOP documents."""
        return self._post("/rag/ask", {"question": question})

    def anomalies(self, category: str | None = None) -> dict[str, Any]:
        """Retrieve Isolation Forest results for all or one anomaly category."""
        params = {"category": category} if category else None
        return self._get("/anomalies", params)

    def executive_report(self, report_type: str) -> dict[str, Any]:
        """Generate one standard executive intelligence report."""
        paths = {
            "weekly": "/executive/reports/weekly",
            "monthly": "/executive/reports/monthly",
            "recommendations": "/executive/recommendations",
            "risks": "/executive/risks",
        }
        if report_type not in paths:
            raise ValueError(f"Unsupported executive report: {report_type}")
        return self._get(paths[report_type])

    def root_cause(self, question: str) -> dict[str, Any]:
        """Generate focused root-cause intelligence."""
        return self._post("/executive/root-cause", {"question": question})
