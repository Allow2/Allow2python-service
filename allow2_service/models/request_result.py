"""Result of creating a request (more time, day type change, or ban lift)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict


@dataclass(frozen=True)
class RequestResult:
    """Result of creating a request (more time, day type change, or ban lift).

    Attributes:
        request_id: The unique request identifier.
        status_secret: Secret for polling the request status.
        status: Current status string ("pending", "approved", or "denied").
    """

    request_id: str
    status_secret: str
    status: str

    @staticmethod
    def from_api_response(response: Dict[str, Any]) -> RequestResult:
        """Create from API response.

        Args:
            response: Dictionary with ``requestId``, ``statusSecret``,
                and optionally ``status`` keys.

        Returns:
            A RequestResult instance.
        """
        return RequestResult(
            request_id=str(response["requestId"]),
            status_secret=str(response["statusSecret"]),
            status=str(response.get("status", "pending")),
        )

    def is_pending(self) -> bool:
        """Whether the request is still pending."""
        return self.status == "pending"

    def is_approved(self) -> bool:
        """Whether the request was approved."""
        return self.status == "approved"

    def is_denied(self) -> bool:
        """Whether the request was denied."""
        return self.status == "denied"
