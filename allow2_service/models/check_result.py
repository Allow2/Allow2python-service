"""Result of a permission check from the Allow2 service API."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from allow2_service.models.activity import Activity
from allow2_service.models.day_type import DayType


@dataclass(frozen=True)
class CheckResult:
    """Result of a permission check from the Allow2 service API.

    Contains the overall allowed status, per-activity breakdown,
    and current/upcoming day type information.

    Attributes:
        allowed: Whether the child is globally allowed right now.
        activities: Per-activity permission breakdown.
        today_day_type: The current day type.
        tomorrow_day_type: The upcoming day type (if provided).
        raw: The raw API response for advanced use.
    """

    allowed: bool
    activities: List[Activity]
    today_day_type: Optional[DayType]
    tomorrow_day_type: Optional[DayType]
    raw: Dict[str, Any] = field(default_factory=dict)

    def get_activity(self, activity_id: int) -> Optional[Activity]:
        """Get a specific activity by ID, or None if not present.

        Args:
            activity_id: The activity ID to look up.

        Returns:
            The matching Activity, or None.
        """
        for activity in self.activities:
            if activity.id == activity_id:
                return activity
        return None

    def is_activity_allowed(self, activity_id: int) -> bool:
        """Check whether a specific activity is allowed.

        Args:
            activity_id: The activity ID to check.

        Returns:
            True if the activity is present and allowed.
        """
        activity = self.get_activity(activity_id)
        return activity is not None and activity.allowed

    def get_remaining_seconds(self, activity_id: int) -> int:
        """Get remaining seconds for a specific activity.

        Args:
            activity_id: The activity ID to check.

        Returns:
            Remaining seconds, or 0 if activity not found.
        """
        activity = self.get_activity(activity_id)
        return activity.remaining if activity is not None else 0

    @staticmethod
    def from_api_response(response: Dict[str, Any]) -> CheckResult:
        """Build from the raw API response.

        Args:
            response: The decoded JSON response from /serviceapi/check.

        Returns:
            A CheckResult instance.
        """
        activities: List[Activity] = []
        raw_activities = response.get("activities", [])

        for act_data in raw_activities:
            activities.append(Activity.from_array(act_data))

        today_day_type: Optional[DayType] = None
        if "dayType" in response:
            today_day_type = DayType.from_array(response["dayType"])
        elif "today" in response:
            today_day_type = DayType.from_array(response["today"])

        tomorrow_day_type: Optional[DayType] = None
        if "tomorrowDayType" in response:
            tomorrow_day_type = DayType.from_array(response["tomorrowDayType"])
        elif "tomorrow" in response:
            tomorrow_day_type = DayType.from_array(response["tomorrow"])

        # Global "allowed" is true only if ALL activities are allowed
        allowed = True
        for act in activities:
            if not act.allowed:
                allowed = False
                break

        # Override with explicit server value if present
        if "allowed" in response:
            allowed = bool(response["allowed"])

        return CheckResult(
            allowed=allowed,
            activities=activities,
            today_day_type=today_day_type,
            tomorrow_day_type=tomorrow_day_type,
            raw=response,
        )
