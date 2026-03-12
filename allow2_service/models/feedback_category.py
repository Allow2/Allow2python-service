"""Categories for feedback submissions."""

from __future__ import annotations

from enum import Enum


class FeedbackCategory(Enum):
    """Categories for feedback submissions."""

    BUG = "bug"
    FEATURE_REQUEST = "feature_request"
    NOT_WORKING = "not_working"
    OTHER = "other"
