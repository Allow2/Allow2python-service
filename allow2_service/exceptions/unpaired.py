"""Thrown when the service account is no longer linked (HTTP 401/403 from API)."""

from __future__ import annotations

from allow2_service.exceptions.base import Allow2Error


class UnpairedError(Allow2Error):
    """Thrown when the service account is no longer linked (HTTP 401/403 from API).

    The integration should redirect the user through OAuth2 re-pairing.

    Args:
        user_id: The integrating application's user ID.
        message: Human-readable error description.
    """

    def __init__(
        self,
        user_id: str,
        message: str = "Service account is no longer linked. Re-pairing required.",
    ) -> None:
        super().__init__(message, context={"user_id": user_id})
        self.user_id = user_id

    def get_user_id(self) -> str:
        """Return the user ID associated with this error."""
        return self.user_id
