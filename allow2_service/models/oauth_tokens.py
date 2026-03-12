"""Value object representing an OAuth2 token set."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Any, Dict


@dataclass(frozen=True)
class OAuthTokens:
    """Value object representing an OAuth2 token set.

    Attributes:
        access_token: The OAuth2 access token.
        refresh_token: The OAuth2 refresh token.
        expires_at: Unix timestamp when the access token expires.
    """

    access_token: str
    refresh_token: str
    expires_at: int

    def is_expired(self, buffer_seconds: int = 300) -> bool:
        """Check whether the access token has expired or is about to expire.

        Args:
            buffer_seconds: Seconds before actual expiry to consider "expired"
                (default 300 = 5 min).

        Returns:
            True if the token should be refreshed.
        """
        return int(time.time()) >= (self.expires_at - buffer_seconds)

    @staticmethod
    def from_api_response(response: Dict[str, Any]) -> OAuthTokens:
        """Create from an API token response.

        Args:
            response: Dictionary with ``access_token``, ``refresh_token``,
                and ``expires_in`` keys.

        Returns:
            An OAuthTokens instance.
        """
        return OAuthTokens(
            access_token=response["access_token"],
            refresh_token=response["refresh_token"],
            expires_at=int(time.time()) + int(response["expires_in"]),
        )

    def to_dict(self) -> Dict[str, Any]:
        """Serialize to dictionary for storage.

        Returns:
            Dictionary with ``access_token``, ``refresh_token``,
            and ``expires_at`` keys.
        """
        return {
            "access_token": self.access_token,
            "refresh_token": self.refresh_token,
            "expires_at": self.expires_at,
        }

    @staticmethod
    def from_dict(data: Dict[str, Any]) -> OAuthTokens:
        """Reconstitute from stored dictionary.

        Args:
            data: Dictionary with ``access_token``, ``refresh_token``,
                and ``expires_at`` keys.

        Returns:
            An OAuthTokens instance.
        """
        return OAuthTokens(
            access_token=data["access_token"],
            refresh_token=data["refresh_token"],
            expires_at=int(data["expires_at"]),
        )
