"""Allow2 Parental Freedom Service SDK for Python.

Server-side integration for websites and web applications with user accounts.
Handles OAuth2 pairing, permission checking, all 3 request types,
voice codes (offline approval), and feedback via the Allow2 Service API.

See https://developer.allow2.com for documentation.
"""

from allow2_service.cache_interface import CacheInterface
from allow2_service.client import Allow2Client
from allow2_service.http_client import HttpClient
from allow2_service.http_response import HttpResponse
from allow2_service.token_storage import TokenStorageInterface

from allow2_service.exceptions import (
    Allow2Error,
    ApiError,
    TokenExpiredError,
    UnpairedError,
)

from allow2_service.models import (
    Activity,
    CheckResult,
    DayType,
    FeedbackCategory,
    OAuthTokens,
    RequestResult,
    RequestType,
    VoiceCodePair,
)

from allow2_service.voice_code import VoiceCode

__version__ = "2.0.0a1"

__all__ = [
    # Client
    "Allow2Client",
    # Interfaces
    "CacheInterface",
    "TokenStorageInterface",
    # HTTP
    "HttpClient",
    "HttpResponse",
    # Exceptions
    "Allow2Error",
    "ApiError",
    "TokenExpiredError",
    "UnpairedError",
    # Models
    "Activity",
    "CheckResult",
    "DayType",
    "FeedbackCategory",
    "OAuthTokens",
    "RequestResult",
    "RequestType",
    "VoiceCodePair",
    # Voice Code
    "VoiceCode",
]
