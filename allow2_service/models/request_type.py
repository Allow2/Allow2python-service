"""Types of requests a child can make."""

from __future__ import annotations

from enum import Enum


class RequestType(Enum):
    """Types of requests a child can make.

    Each value corresponds to the API string used in request payloads.
    """

    MORE_TIME = "extension"
    DAY_TYPE_CHANGE = "daytype"
    BAN_LIFT = "banlift"

    def voice_code(self) -> int:
        """Numeric code used in voice challenge generation.

        T field in the T A MM NN format.

        Returns:
            0 for MORE_TIME, 1 for DAY_TYPE_CHANGE, 2 for BAN_LIFT.
        """
        mapping = {
            RequestType.MORE_TIME: 0,
            RequestType.DAY_TYPE_CHANGE: 1,
            RequestType.BAN_LIFT: 2,
        }
        return mapping[self]
