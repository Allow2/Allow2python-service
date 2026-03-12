"""Thrown when an Allow2 API call fails with an unexpected error."""

from __future__ import annotations

from typing import Any, Dict, Optional

from allow2_service.exceptions.base import Allow2Error


class ApiError(Allow2Error):
    """Thrown when an Allow2 API call fails with an unexpected error.

    Args:
        message: Human-readable error description.
        http_status_code: The HTTP status code from the response.
        response_body: The decoded JSON response body, if available.
    """

    def __init__(
        self,
        message: str,
        http_status_code: int,
        response_body: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(
            message,
            context={
                "http_status_code": http_status_code,
                "response_body": response_body,
            },
        )
        self.http_status_code = http_status_code
        self.response_body = response_body
