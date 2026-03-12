"""Interface for per-user OAuth2 token persistence."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from allow2_service.models.oauth_tokens import OAuthTokens


class TokenStorageInterface(ABC):
    """Interface for per-user OAuth2 token persistence.

    Implementations store tokens keyed by the application's internal user ID.
    The user ID is an opaque string from the integrating application -- not
    an Allow2 user ID.
    """

    @abstractmethod
    def store(self, user_id: str, tokens: OAuthTokens) -> None:
        """Store tokens for a user.

        Args:
            user_id: The integrating application's user ID.
            tokens: The OAuth2 token set to store.
        """

    @abstractmethod
    def retrieve(self, user_id: str) -> Optional[OAuthTokens]:
        """Retrieve tokens for a user, or None if none stored.

        Args:
            user_id: The integrating application's user ID.

        Returns:
            The stored OAuthTokens, or None if not found.
        """

    @abstractmethod
    def delete(self, user_id: str) -> None:
        """Delete tokens for a user (e.g., on unpair).

        Args:
            user_id: The integrating application's user ID.
        """

    @abstractmethod
    def exists(self, user_id: str) -> bool:
        """Check whether tokens exist for a user.

        Args:
            user_id: The integrating application's user ID.

        Returns:
            True if tokens are stored for this user.
        """
