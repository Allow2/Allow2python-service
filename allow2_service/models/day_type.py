"""Represents a day type in the Allow2 system (e.g., School Day, Weekend, Holiday)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict


@dataclass(frozen=True)
class DayType:
    """Represents a day type in the Allow2 system.

    Attributes:
        id: The day type ID.
        name: Human-readable name (e.g., "School Day", "Weekend").
    """

    id: int
    name: str

    @staticmethod
    def from_array(data: Dict[str, Any]) -> DayType:
        """Create from API response data.

        Args:
            data: Day type dictionary from the API response.

        Returns:
            A DayType instance.
        """
        return DayType(
            id=int(data["id"]),
            name=str(data["name"]),
        )
