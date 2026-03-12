"""File-based permission cache.

Each cache entry is stored as a separate JSON file in the cache directory.
Suitable for single-server deployments.
"""

from __future__ import annotations

import json
import os
import re
import time
from typing import Optional

from allow2_service.cache_interface import CacheInterface


class FileCache(CacheInterface):
    """File-based permission cache.

    Each cache entry is stored as a separate JSON file in the cache
    directory. Expired entries are removed lazily on read.

    Args:
        cache_dir: Directory for cache files. Created automatically if missing.
    """

    def __init__(self, cache_dir: str) -> None:
        self._cache_dir = cache_dir
        if not os.path.isdir(self._cache_dir):
            os.makedirs(self._cache_dir, mode=0o700, exist_ok=True)

    def get(self, key: str) -> Optional[str]:
        """Retrieve a cached value by key."""
        path = self._key_to_path(key)

        if not os.path.exists(path):
            return None

        try:
            with open(path, "r", encoding="utf-8") as f:
                entry = json.load(f)
        except (json.JSONDecodeError, OSError):
            self._safe_unlink(path)
            return None

        if "expires_at" not in entry or int(time.time()) >= entry["expires_at"]:
            self._safe_unlink(path)
            return None

        return entry.get("value")

    def set(self, key: str, value: str, ttl: int = 60) -> None:
        """Store a value in cache."""
        path = self._key_to_path(key)

        entry = json.dumps({
            "value": value,
            "expires_at": int(time.time()) + ttl,
        })

        with open(path, "w", encoding="utf-8") as f:
            f.write(entry)

    def delete(self, key: str) -> None:
        """Delete a cached value."""
        path = self._key_to_path(key)
        self._safe_unlink(path)

    def _key_to_path(self, key: str) -> str:
        """Convert a cache key to a safe filesystem path."""
        safe_key = re.sub(r"[^a-zA-Z0-9_\-]", "_", key)
        return os.path.join(self._cache_dir, safe_key + ".json")

    @staticmethod
    def _safe_unlink(path: str) -> None:
        """Remove a file if it exists, suppressing errors."""
        try:
            os.unlink(path)
        except OSError:
            pass
