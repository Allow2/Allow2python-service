"""Represents the permission state of a single activity from a check result."""

from __future__ import annotations

import dataclasses
from dataclasses import dataclass, field
from typing import Any, ClassVar, Dict


@dataclass(frozen=True)
class Activity:
    """Represents the permission state of a single activity from a check result.

    Attributes:
        id: The activity ID.
        name: Human-readable activity name.
        allowed: Whether this activity is currently allowed.
        remaining: Remaining seconds for this activity.
        banned: Whether this activity is banned indefinitely.
        time_block_allowed: Whether the current time block permits this activity.
    """

    # Well-known activity IDs (class variables, not dataclass fields)
    SCREEN_TIME: ClassVar[int] = 8
    GAMING: ClassVar[int] = 3
    INTERNET: ClassVar[int] = 1
    SOCIAL: ClassVar[int] = 6

    id: int
    name: str
    allowed: bool
    remaining: int
    banned: bool
    time_block_allowed: bool

    @staticmethod
    def from_array(data: Dict[str, Any]) -> Activity:
        """Create from a single activity entry in the API check response.

        Args:
            data: Activity dictionary from the API response.

        Returns:
            An Activity instance.
        """
        return Activity(
            id=int(data.get("id", 0)),
            name=str(data.get("activity", data.get("name", ""))),
            allowed=bool(data.get("allowed", False)),
            remaining=int(data.get("remaining", 0)),
            banned=bool(data.get("banned", False)),
            time_block_allowed=bool(
                data.get("timeblock", data.get("timeBlockAllowed", True))
            ),
        )
