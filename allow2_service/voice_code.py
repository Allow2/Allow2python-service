"""HMAC-SHA256 challenge-response system for offline voice code approval.

When a child is offline, they can read a challenge code to the parent
(over phone/voice). The parent's Allow2 app computes the matching
response code. The child enters it to get temporary approval.

Challenge format: T A MM NN
  T  = Request type (0 = more time, 1 = day type change, 2 = ban lift)
  A  = Activity ID (0-99)
  MM = Minutes in 5-minute increments (0-99, so 0-495 minutes)
  NN = Random nonce (0-99)

Response: First 6 digits of HMAC-SHA256(secret, challenge + date)
Date-bound: expires at midnight in the child's timezone.
"""

from __future__ import annotations

import hashlib
import hmac
import random
from datetime import date
from typing import Any, Dict, Optional

from allow2_service.models.request_type import RequestType
from allow2_service.models.voice_code_pair import VoiceCodePair


class VoiceCode:
    """HMAC-SHA256 challenge-response system for offline voice code approval."""

    @staticmethod
    def generate(
        secret: str,
        type_: RequestType,
        activity_id: int,
        minutes: int = 0,
        date_str: Optional[str] = None,
    ) -> VoiceCodePair:
        """Generate a challenge-response pair for offline approval.

        Args:
            secret: The child's pairing secret (shared between parent and child device).
            type_: The type of request.
            activity_id: The activity ID (0-99).
            minutes: Minutes requested (rounded to nearest 5-min increment, max 495).
            date_str: Date string in Y-m-d format (default: today). Used for date-binding.

        Returns:
            The challenge to display and the expected response.
        """
        if date_str is None:
            date_str = date.today().strftime("%Y-%m-%d")

        # T: request type code (0-2)
        t = type_.voice_code()

        # A: activity ID clamped to 0-99
        a = max(0, min(99, activity_id))

        # MM: minutes in 5-minute increments, clamped to 0-99
        mm = max(0, min(99, round(minutes / 5)))

        # NN: random nonce 0-99
        nn = random.randint(0, 99)

        challenge = "%d %02d %02d %02d" % (t, a, mm, nn)
        expected_response = VoiceCode._compute_response(secret, challenge, date_str)

        return VoiceCodePair(
            challenge=challenge,
            expected_response=expected_response,
        )

    @staticmethod
    def verify(
        secret: str,
        challenge: str,
        response: str,
        date_str: Optional[str] = None,
    ) -> bool:
        """Verify a voice code response against a challenge.

        Args:
            secret: The child's pairing secret.
            challenge: The challenge code that was displayed.
            response: The response code entered by the child.
            date_str: Date string (default: today). Must match when the challenge
                was generated.

        Returns:
            True if the response is valid.
        """
        if date_str is None:
            date_str = date.today().strftime("%Y-%m-%d")

        expected = VoiceCode._compute_response(secret, challenge, date_str)

        return hmac.compare_digest(expected, response)

    @staticmethod
    def decode_challenge(challenge: str) -> Optional[Dict[str, Any]]:
        """Decode a challenge string into its component parts.

        Args:
            challenge: The challenge in "T A MM NN" or "T AA MM NN" format.

        Returns:
            Dictionary with type, activityId, minutes, nonce keys, or None
            if the format is invalid.
        """
        parts = challenge.strip().split()

        if len(parts) != 4:
            return None

        try:
            return {
                "type": int(parts[0]),
                "activityId": int(parts[1]),
                "minutes": int(parts[2]) * 5,
                "nonce": int(parts[3]),
            }
        except ValueError:
            return None

    @staticmethod
    def _compute_response(secret: str, challenge: str, date_str: str) -> str:
        """Compute the 6-digit response for a challenge + date.

        Args:
            secret: Shared secret.
            challenge: Challenge string.
            date_str: Date in Y-m-d format.

        Returns:
            6-digit numeric response string.
        """
        message = challenge + date_str
        digest = hmac.new(
            secret.encode("utf-8"),
            message.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

        # Take first 8 hex chars (32 bits), convert to integer, modulo 1,000,000 for 6 digits
        truncated = int(digest[:8], 16)
        code = truncated % 1_000_000

        return str(code).zfill(6)
