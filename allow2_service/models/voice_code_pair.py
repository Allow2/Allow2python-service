"""A challenge-response pair for offline voice code approval."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class VoiceCodePair:
    """A challenge-response pair for offline voice code approval.

    The challenge is displayed to the child, who reads it to the parent.
    The parent's Allow2 app computes the response; the child enters it.

    Attributes:
        challenge: The challenge code to display to the child.
        expected_response: The expected 6-digit response code.
    """

    challenge: str
    expected_response: str
