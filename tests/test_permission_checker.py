"""Tests for PermissionChecker, focusing on activity normalization."""

from __future__ import annotations

from allow2_service.checker import PermissionChecker


def test_normalize_activities_list_of_dicts() -> None:
    """Format 1: list of dicts [{"id": 1, "log": True}, ...] -- pass through."""
    activities = [{"id": 1, "log": True}, {"id": 3, "log": False}]
    result = PermissionChecker._normalize_activities(activities)
    assert result == [{"id": 1, "log": True}, {"id": 3, "log": False}]


def test_normalize_activities_simple_list() -> None:
    """Format 2: simple list of IDs [1, 3, 8] -- expand with log=True."""
    activities = [1, 3, 8]
    result = PermissionChecker._normalize_activities(activities)
    assert result == [
        {"id": 1, "log": True},
        {"id": 3, "log": True},
        {"id": 8, "log": True},
    ]


def test_normalize_activities_legacy_dict() -> None:
    """Format 3: legacy dict {1: 1, 3: 1} -- convert."""
    activities = {1: 1, 3: 1, 8: 0}
    result = PermissionChecker._normalize_activities(activities)
    assert len(result) == 3

    # Check all are converted properly
    ids = {a["id"] for a in result}
    assert ids == {1, 3, 8}

    # Check log values
    for a in result:
        if a["id"] == 8:
            assert a["log"] is False
        else:
            assert a["log"] is True


def test_normalize_activities_empty_list() -> None:
    result = PermissionChecker._normalize_activities([])
    assert result == []


def test_normalize_activities_empty_dict() -> None:
    result = PermissionChecker._normalize_activities({})
    assert result == []


def test_build_cache_key_deterministic() -> None:
    """Cache key should be the same regardless of activity order."""
    activities1 = [{"id": 3, "log": True}, {"id": 1, "log": True}]
    activities2 = [{"id": 1, "log": True}, {"id": 3, "log": True}]

    key1 = PermissionChecker._build_cache_key("user-1", activities1)
    key2 = PermissionChecker._build_cache_key("user-1", activities2)

    assert key1 == key2
    assert "allow2_check_user-1_1_3" == key1


def test_build_cache_key_different_users() -> None:
    activities = [{"id": 1, "log": True}]

    key1 = PermissionChecker._build_cache_key("user-1", activities)
    key2 = PermissionChecker._build_cache_key("user-2", activities)

    assert key1 != key2
