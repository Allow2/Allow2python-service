"""In-memory token storage.

Suitable for testing or single-process development. Tokens are lost
when the process exits.
"""

from __future__ import annotations

from typing import Dict, Optional

from allow2_service.models.oauth_tokens import OAuthTokens
from allow2_service.token_storage import TokenStorageInterface


class MemoryTokenStorage(TokenStorageInterface):
    """In-memory dict-based token storage.

    No persistence between process restarts. Useful for testing or
    simple single-process applications.
    """

    def __init__(self) -> None:
        self._store: Dict[str, Dict[str, object]] = {}

    def store(self, user_id: str, tokens: OAuthTokens) -> None:
        """Store tokens for a user."""
        self._store[user_id] = tokens.to_dict()

    def retrieve(self, user_id: str) -> Optional[OAuthTokens]:
        """Retrieve tokens for a user, or None if none stored."""
        if user_id not in self._store:
            return None

        return OAuthTokens.from_dict(self._store[user_id])  # type: ignore[arg-type]

    def delete(self, user_id: str) -> None:
        """Delete tokens for a user."""
        self._store.pop(user_id, None)

    def exists(self, user_id: str) -> bool:
        """Check whether tokens exist for a user."""
        return user_id in self._store
