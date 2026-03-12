"""Interface for caching permission check results."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional


class CacheInterface(ABC):
    """Interface for caching permission check results.

    Simple key-value cache with TTL support. Values are serialized strings.
    """

    @abstractmethod
    def get(self, key: str) -> Optional[str]:
        """Retrieve a cached value by key.

        Args:
            key: Cache key.

        Returns:
            The cached value, or None if not found or expired.
        """

    @abstractmethod
    def set(self, key: str, value: str, ttl: int = 60) -> None:
        """Store a value in cache.

        Args:
            key: Cache key.
            value: Value to cache.
            ttl: Time-to-live in seconds (default 60).
        """

    @abstractmethod
    def delete(self, key: str) -> None:
        """Delete a cached value.

        Args:
            key: Cache key.
        """
