"""Mock HTTP client for testing."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional, Tuple

from allow2_service.http_response import HttpResponse


class MockHttpClient:
    """Mock HTTP client that returns pre-configured responses.

    Records all requests for later assertions and returns queued responses.
    """

    def __init__(self) -> None:
        self.requests: List[Dict[str, Any]] = []
        self._responses: List[HttpResponse] = []

    def queue_response(
        self,
        status_code: int = 200,
        body: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Queue a response to be returned by the next request.

        Args:
            status_code: HTTP status code.
            body: Response body dictionary (JSON-encoded).
        """
        self._responses.append(HttpResponse(
            status_code=status_code,
            body=json.dumps(body) if body is not None else "{}",
        ))

    def post(
        self,
        url: str,
        data: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> HttpResponse:
        """Send a mock POST request."""
        self.requests.append({
            "method": "POST",
            "url": url,
            "data": data or {},
            "headers": headers or {},
        })
        return self._next_response()

    def get(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
    ) -> HttpResponse:
        """Send a mock GET request."""
        self.requests.append({
            "method": "GET",
            "url": url,
            "data": {},
            "headers": headers or {},
        })
        return self._next_response()

    def _next_response(self) -> HttpResponse:
        """Return the next queued response, or a default 200 OK."""
        if self._responses:
            return self._responses.pop(0)
        return HttpResponse(status_code=200, body="{}")

    @property
    def last_request(self) -> Optional[Dict[str, Any]]:
        """Return the most recent request, if any."""
        if self.requests:
            return self.requests[-1]
        return None
