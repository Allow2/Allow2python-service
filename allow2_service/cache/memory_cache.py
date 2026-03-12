"""In-memory cache that lives for the duration of the process.

No persistence between restarts. Useful for testing or when you
only need to deduplicate checks within a single request lifecycle.
"""

from __future__ import annotations

import time
from typing import Dict, Optional

from allow2_service.cache_interface import CacheInterface


class MemoryCache(CacheInterface):
    """In-memory dict-based cache with TTL support.

    Each entry stores a value and an ``expires_at`` timestamp.
    Expired entries are removed lazily on read.
    """

    def __init__(self) -> None:
        self._store: Dict[str, Dict[str, object]] = {}

    def get(self, key: str) -> Optional[str]:
        """Retrieve a cached value by key."""
        if key not in self._store:
            return None

        entry = self._store[key]
        if int(time.time()) >= int(entry["expires_at"]):  # type: ignore[arg-type]
            del self._store[key]
            return None

        return str(entry["value"])

    def set(self, key: str, value: str, ttl: int = 60) -> None:
        """Store a value in cache."""
        self._store[key] = {
            "value": value,
            "expires_at": int(time.time()) + ttl,
        }

    def delete(self, key: str) -> None:
        """Delete a cached value."""
        self._store.pop(key, None)
