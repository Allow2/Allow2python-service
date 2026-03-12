"""Tests for CheckResult model."""

from __future__ import annotations

from allow2_service.models import CheckResult


def test_from_api_response_basic() -> None:
    response = {
        "allowed": True,
        "activities": [
            {"id": 1, "activity": "Internet", "allowed": True, "remaining": 3600, "banned": False},
            {"id": 3, "activity": "Gaming", "allowed": False, "remaining": 0, "banned": True},
        ],
        "dayType": {"id": 1, "name": "School Day"},
    }

    result = CheckResult.from_api_response(response)

    # Server says allowed=True, so it should be True
    assert result.allowed is True
    assert len(result.activities) == 2


def test_from_api_response_all_activities_blocked() -> None:
    response = {
        "activities": [
            {"id": 1, "activity": "Internet", "allowed": False, "remaining": 0},
            {"id": 3, "activity": "Gaming", "allowed": False, "remaining": 0},
        ],
    }

    result = CheckResult.from_api_response(response)

    # No explicit "allowed" key; should be derived from activities
    assert result.allowed is False


def test_from_api_response_all_activities_allowed() -> None:
    response = {
        "activities": [
            {"id": 1, "activity": "Internet", "allowed": True, "remaining": 3600},
            {"id": 3, "activity": "Gaming", "allowed": True, "remaining": 1800},
        ],
    }

    result = CheckResult.from_api_response(response)

    assert result.allowed is True


def test_from_api_response_explicit_allowed_overrides() -> None:
    response = {
        "allowed": False,
        "activities": [
            {"id": 1, "activity": "Internet", "allowed": True, "remaining": 3600},
        ],
    }

    result = CheckResult.from_api_response(response)

    # Server says allowed=False even though activity is allowed
    assert result.allowed is False


def test_get_activity_returns_matching() -> None:
    response = {
        "activities": [
            {"id": 1, "activity": "Internet", "allowed": True, "remaining": 3600},
            {"id": 3, "activity": "Gaming", "allowed": False, "remaining": 0},
        ],
    }

    result = CheckResult.from_api_response(response)

    activity = result.get_activity(3)
    assert activity is not None
    assert activity.id == 3
    assert activity.name == "Gaming"
    assert activity.allowed is False


def test_get_activity_returns_none_for_missing() -> None:
    response = {
        "activities": [
            {"id": 1, "activity": "Internet", "allowed": True, "remaining": 3600},
        ],
    }

    result = CheckResult.from_api_response(response)

    assert result.get_activity(99) is None


def test_is_activity_allowed() -> None:
    response = {
        "activities": [
            {"id": 1, "activity": "Internet", "allowed": True, "remaining": 3600},
            {"id": 3, "activity": "Gaming", "allowed": False, "remaining": 0},
        ],
    }

    result = CheckResult.from_api_response(response)

    assert result.is_activity_allowed(1) is True
    assert result.is_activity_allowed(3) is False
    assert result.is_activity_allowed(99) is False


def test_get_remaining_seconds() -> None:
    response = {
        "activities": [
            {"id": 1, "activity": "Internet", "allowed": True, "remaining": 3600},
        ],
    }

    result = CheckResult.from_api_response(response)

    assert result.get_remaining_seconds(1) == 3600
    assert result.get_remaining_seconds(99) == 0


def test_from_api_response_day_types() -> None:
    response = {
        "activities": [],
        "dayType": {"id": 1, "name": "School Day"},
        "tomorrowDayType": {"id": 2, "name": "Weekend"},
    }

    result = CheckResult.from_api_response(response)

    assert result.today_day_type is not None
    assert result.today_day_type.id == 1
    assert result.today_day_type.name == "School Day"
    assert result.tomorrow_day_type is not None
    assert result.tomorrow_day_type.id == 2
    assert result.tomorrow_day_type.name == "Weekend"


def test_from_api_response_alternate_day_type_keys() -> None:
    response = {
        "activities": [],
        "today": {"id": 3, "name": "Holiday"},
        "tomorrow": {"id": 1, "name": "School Day"},
    }

    result = CheckResult.from_api_response(response)

    assert result.today_day_type is not None
    assert result.today_day_type.id == 3
    assert result.tomorrow_day_type is not None
    assert result.tomorrow_day_type.id == 1


def test_from_api_response_raw_preserved() -> None:
    response = {
        "allowed": True,
        "activities": [],
        "custom_field": "custom_value",
    }

    result = CheckResult.from_api_response(response)

    assert result.raw == response
    assert result.raw["custom_field"] == "custom_value"
