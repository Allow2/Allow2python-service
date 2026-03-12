"""Simple value object representing an HTTP response."""

from __future__ import annotations

import json
from typing import Any, Dict, Optional


class HttpResponse:
    """Simple value object representing an HTTP response."""

    def __init__(self, status_code: int, body: str) -> None:
        self.status_code = status_code
        self.body = body
        self._decoded: Optional[Dict[str, Any]] = None

    def json(self) -> Dict[str, Any]:
        """Decode the response body as JSON.

        Returns:
            The decoded JSON dictionary.

        Raises:
            json.JSONDecodeError: If the body is not valid JSON.
        """
        if self._decoded is None:
            self._decoded = json.loads(self.body)
        return self._decoded  # type: ignore[return-value]

    def is_success(self) -> bool:
        """Whether the HTTP status code indicates success (2xx)."""
        return 200 <= self.status_code < 300

    def is_unauthorized(self) -> bool:
        """Whether the HTTP status code indicates an authentication/authorization error."""
        return self.status_code in (401, 403)
