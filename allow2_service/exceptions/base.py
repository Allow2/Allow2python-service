"""Base exception for all Allow2 SDK errors."""

from __future__ import annotations

from typing import Any, Dict, Optional


class Allow2Error(RuntimeError):
    """Base exception for all Allow2 SDK errors.

    Args:
        message: Human-readable error description.
        context: Optional dictionary of additional context.
    """

    def __init__(
        self,
        message: str = "",
        context: Optional[Dict[str, Any]] = None,
    ) -> None:
        super().__init__(message)
        self.context: Dict[str, Any] = context or {}
