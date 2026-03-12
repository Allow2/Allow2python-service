"""Thrown when the OAuth2 token refresh fails and no valid token is available."""

from __future__ import annotations

from typing import Optional

from allow2_service.exceptions.base import Allow2Error


class TokenExpiredError(Allow2Error):
    """Thrown when the OAuth2 token refresh fails and no valid token is available.

    The integration should redirect the user through OAuth2 re-pairing.

    Args:
        user_id: The integrating application's user ID.
        message: Human-readable error description.
    """

    def __init__(
        self,
        user_id: str,
        message: str = "OAuth2 token refresh failed. Re-authorization required.",
        previous: Optional[BaseException] = None,
    ) -> None:
        super().__init__(message, context={"user_id": user_id})
        self.user_id = user_id
        if previous is not None:
            self.__cause__ = previous

    def get_user_id(self) -> str:
        """Return the user ID associated with this error."""
        return self.user_id
