"""File-based JSON token storage.

Stores all tokens in a single JSON file. Suitable for development
and single-server deployments. Not recommended for high-concurrency
production use.
"""

from __future__ import annotations

import json
import os
from typing import Any, Dict, Optional

from allow2_service.models.oauth_tokens import OAuthTokens
from allow2_service.token_storage import TokenStorageInterface


class FileTokenStorage(TokenStorageInterface):
    """File-based JSON token storage.

    Stores all tokens in a single JSON file with ``chmod 0600``
    for security.

    Args:
        file_path: Path to the JSON storage file.
    """

    def __init__(self, file_path: str) -> None:
        self._file_path = file_path
        self._data: Optional[Dict[str, Any]] = None

    def store(self, user_id: str, tokens: OAuthTokens) -> None:
        """Store tokens for a user."""
        data = self._load_all()
        data[user_id] = tokens.to_dict()
        self._save_all(data)

    def retrieve(self, user_id: str) -> Optional[OAuthTokens]:
        """Retrieve tokens for a user, or None if none stored."""
        data = self._load_all()

        if user_id not in data:
            return None

        return OAuthTokens.from_dict(data[user_id])

    def delete(self, user_id: str) -> None:
        """Delete tokens for a user."""
        data = self._load_all()
        data.pop(user_id, None)
        self._save_all(data)

    def exists(self, user_id: str) -> bool:
        """Check whether tokens exist for a user."""
        data = self._load_all()
        return user_id in data

    def _load_all(self) -> Dict[str, Any]:
        """Load all tokens from disk."""
        if self._data is not None:
            return self._data

        if not os.path.exists(self._file_path):
            self._data = {}
            return self._data

        try:
            with open(self._file_path, "r", encoding="utf-8") as f:
                self._data = json.load(f)
        except (json.JSONDecodeError, OSError):
            self._data = {}

        return self._data

    def _save_all(self, data: Dict[str, Any]) -> None:
        """Persist all tokens to disk."""
        self._data = data

        dir_path = os.path.dirname(self._file_path)
        if dir_path and not os.path.isdir(dir_path):
            os.makedirs(dir_path, mode=0o700, exist_ok=True)

        with open(self._file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)

        try:
            os.chmod(self._file_path, 0o600)
        except OSError:
            pass  # chmod may not be available on all platforms
