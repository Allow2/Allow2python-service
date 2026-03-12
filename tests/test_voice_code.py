"""Tests for voice code challenge-response (offline approval) functionality.

Format: T A MM NN where:
- T = request type (0=MoreTime, 1=DayTypeChange, 2=BanLift)
- A = activity ID
- MM = minutes (in 5-min increments)
- NN = nonce
"""

from __future__ import annotations

import pytest

from allow2_service import Allow2Client, VoiceCode
from allow2_service.cache import MemoryCache
from allow2_service.models import OAuthTokens, RequestType, VoiceCodePair
from allow2_service.storage import MemoryTokenStorage

from tests.mock_http_client import MockHttpClient

CLIENT_ID = "voice-test-client"
CLIENT_SECRET = "voice-test-secret"
TEST_SECRET = "test-pairing-secret"
API_HOST = "https://api.allow2.com"
SERVICE_HOST = "https://service.allow2.com"


def make_client() -> tuple:
    """Create a test client with mock dependencies."""
    http = MockHttpClient()
    storage = MemoryTokenStorage()
    cache = MemoryCache()

    client = Allow2Client(
        client_id=CLIENT_ID,
        client_secret=CLIENT_SECRET,
        token_storage=storage,
        cache=cache,
        http_client=http,
        api_host=API_HOST,
        service_host=SERVICE_HOST,
    )

    return client, storage, http


def store_valid_tokens(storage: MemoryTokenStorage, user_id: str = "user-1") -> None:
    """Store valid (non-expired) tokens for a test user."""
    import time
    storage.store(user_id, OAuthTokens(
        access_token="valid_at",
        refresh_token="valid_rt",
        expires_at=int(time.time()) + 7200,
    ))


# --- RequestType voice codes ---

def test_request_type_more_time_voice_code_is_zero() -> None:
    assert RequestType.MORE_TIME.voice_code() == 0


def test_request_type_day_type_change_voice_code_is_one() -> None:
    assert RequestType.DAY_TYPE_CHANGE.voice_code() == 1


def test_request_type_ban_lift_voice_code_is_two() -> None:
    assert RequestType.BAN_LIFT.voice_code() == 2


# --- VoiceCodePair model ---

def test_voice_code_pair_constructor_sets_properties() -> None:
    pair = VoiceCodePair(
        challenge="0 3 06 42",
        expected_response="1234",
    )

    assert pair.challenge == "0 3 06 42"
    assert pair.expected_response == "1234"


# --- generate_voice_challenge ---

def test_generate_voice_challenge_returns_voice_code_pair() -> None:
    client, storage, _ = make_client()
    store_valid_tokens(storage)

    result = client.generate_voice_challenge(
        secret=TEST_SECRET,
        type_=RequestType.MORE_TIME,
        activity_id=3,
        minutes=30,
    )

    assert isinstance(result, VoiceCodePair)
    assert result.challenge
    assert result.expected_response


def test_generate_voice_challenge_throws_without_secret() -> None:
    client, storage, _ = make_client()
    store_valid_tokens(storage)

    with pytest.raises(ValueError):
        client.generate_voice_challenge(
            secret="",
            type_=RequestType.MORE_TIME,
            activity_id=3,
            minutes=30,
        )


def test_same_challenge_same_secret_produces_same_response() -> None:
    """Verify that the same challenge + secret always produces the same HMAC response."""
    date = "2026-03-11"

    # Generate a pair and verify it round-trips
    pair = VoiceCode.generate(TEST_SECRET, RequestType.MORE_TIME, 3, 30, date)
    verified = VoiceCode.verify(TEST_SECRET, pair.challenge, pair.expected_response, date)
    assert verified is True


def test_generate_voice_challenge_encodes_request_type_in_challenge() -> None:
    client, storage, _ = make_client()
    store_valid_tokens(storage)
    date = "2026-03-11"

    more_time = client.generate_voice_challenge(
        secret=TEST_SECRET,
        type_=RequestType.MORE_TIME,
        activity_id=3,
        minutes=30,
        date=date,
    )
    ban_lift = client.generate_voice_challenge(
        secret=TEST_SECRET,
        type_=RequestType.BAN_LIFT,
        activity_id=3,
        minutes=30,
        date=date,
    )

    # Different request types should produce different challenges
    # (the T field differs: 0 vs 2)
    assert more_time.challenge != ban_lift.challenge


def test_generate_voice_challenge_produces_different_response_for_different_secret() -> None:
    date = "2026-03-11"

    pair1 = VoiceCode.generate("secret-AAA", RequestType.MORE_TIME, 3, 30, date)
    pair2 = VoiceCode.generate("secret-BBB", RequestType.MORE_TIME, 3, 30, date)

    # Different secrets should not cross-verify
    cross_verified = VoiceCode.verify("secret-BBB", pair1.challenge, pair1.expected_response, date)
    assert cross_verified is False


# --- verify_voice_response ---

def test_verify_voice_response_returns_true_for_correct_response() -> None:
    client, storage, _ = make_client()
    store_valid_tokens(storage)
    date = "2026-03-11"

    pair = client.generate_voice_challenge(
        secret=TEST_SECRET,
        type_=RequestType.MORE_TIME,
        activity_id=3,
        minutes=30,
        date=date,
    )

    verified = client.verify_voice_response(
        secret=TEST_SECRET,
        challenge=pair.challenge,
        response=pair.expected_response,
        date=date,
    )

    assert verified is True


def test_verify_voice_response_returns_false_for_wrong_response() -> None:
    client, storage, _ = make_client()
    store_valid_tokens(storage)
    date = "2026-03-11"

    pair = client.generate_voice_challenge(
        secret=TEST_SECRET,
        type_=RequestType.MORE_TIME,
        activity_id=3,
        minutes=30,
        date=date,
    )

    verified = client.verify_voice_response(
        secret=TEST_SECRET,
        challenge=pair.challenge,
        response="000000",
        date=date,
    )

    assert verified is False


def test_verify_voice_response_returns_false_for_empty_response() -> None:
    client, storage, _ = make_client()
    store_valid_tokens(storage)
    date = "2026-03-11"

    pair = client.generate_voice_challenge(
        secret=TEST_SECRET,
        type_=RequestType.MORE_TIME,
        activity_id=3,
        minutes=30,
        date=date,
    )

    verified = client.verify_voice_response(
        secret=TEST_SECRET,
        challenge=pair.challenge,
        response="",
        date=date,
    )

    assert verified is False


# --- decode_challenge ---

def test_decode_challenge_returns_components() -> None:
    result = VoiceCode.decode_challenge("0 03 06 42")
    assert result is not None
    assert result["type"] == 0
    assert result["activityId"] == 3
    assert result["minutes"] == 30
    assert result["nonce"] == 42


def test_decode_challenge_returns_none_for_invalid_format() -> None:
    assert VoiceCode.decode_challenge("invalid") is None
    assert VoiceCode.decode_challenge("0 1 2") is None
    assert VoiceCode.decode_challenge("") is None
