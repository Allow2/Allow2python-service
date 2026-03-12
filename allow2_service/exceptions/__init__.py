"""Allow2 SDK exceptions."""

from allow2_service.exceptions.base import Allow2Error
from allow2_service.exceptions.api_error import ApiError
from allow2_service.exceptions.token_expired import TokenExpiredError
from allow2_service.exceptions.unpaired import UnpairedError

__all__ = [
    "Allow2Error",
    "ApiError",
    "TokenExpiredError",
    "UnpairedError",
]
