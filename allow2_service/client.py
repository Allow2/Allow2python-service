"""Main entry point for the Allow2 Python SDK (Service API).

This is the facade that integrating applications interact with.
It wraps OAuth2 authorization, permission checking, request creation,
feedback, and offline voice code features into a single coherent API.

Each linked service account maps to exactly one Allow2 child -- there is
no child selector in Service API integrations.

Example usage::

    from allow2_service import Allow2Client
    from allow2_service.storage import FileTokenStorage
    from allow2_service.cache import MemoryCache

    client = Allow2Client(
        client_id="your-service-token",
        client_secret="your-service-secret",
        token_storage=FileTokenStorage("/var/lib/allow2/tokens.json"),
        cache=MemoryCache(),
    )

    # Start OAuth flow
    url = client.get_authorize_url(user_id, "https://example.com/callback")

    # After callback
    client.exchange_code(user_id, code, "https://example.com/callback")

    # Check permissions
    result = client.check(user_id, [1, 3])
    if result.allowed:
        # Allow access
        pass

See https://developer.allow2.com for the Allow2 Developer Portal.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from allow2_service.cache_interface import CacheInterface
from allow2_service.checker import PermissionChecker
from allow2_service.exceptions.unpaired import UnpairedError
from allow2_service.feedback import FeedbackManager
from allow2_service.http_client import HttpClient
from allow2_service.models.check_result import CheckResult
from allow2_service.models.feedback_category import FeedbackCategory
from allow2_service.models.oauth_tokens import OAuthTokens
from allow2_service.models.request_result import RequestResult
from allow2_service.models.request_type import RequestType
from allow2_service.models.voice_code_pair import VoiceCodePair
from allow2_service.oauth2 import OAuth2Manager
from allow2_service.requests_ import RequestManager
from allow2_service.token_storage import TokenStorageInterface
from allow2_service.voice_code import VoiceCode


class Allow2Client:
    """Main entry point for the Allow2 Python SDK (Service API).

    Args:
        client_id: Service token from developer.allow2.com.
        client_secret: Service secret from developer.allow2.com.
        token_storage: Per-user token persistence.
        cache: Permission check result cache.
        http_client: Custom HTTP client (default: requests-based).
        api_host: Allow2 API base URL.
        service_host: Allow2 Service base URL.
        cache_ttl: Permission check cache TTL in seconds (default 60).
    """

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        token_storage: TokenStorageInterface,
        cache: CacheInterface,
        http_client: Optional[Any] = None,
        api_host: str = "https://api.allow2.com",
        service_host: str = "https://service.allow2.com",
        cache_ttl: int = 60,
    ) -> None:
        self._client_id = client_id
        self._client_secret = client_secret
        self._token_storage = token_storage
        self._cache = cache
        self._api_host = api_host
        self._service_host = service_host
        self._cache_ttl = cache_ttl

        self._http = http_client if http_client is not None else HttpClient()

        self._oauth = OAuth2Manager(
            client_id=self._client_id,
            client_secret=self._client_secret,
            token_storage=self._token_storage,
            http_client=self._http,
            api_host=self._api_host,
        )

        self._checker = PermissionChecker(
            http_client=self._http,
            cache=self._cache,
            service_host=self._service_host,
            cache_ttl=self._cache_ttl,
        )

        self._requests = RequestManager(
            http_client=self._http,
            api_host=self._api_host,
        )

        self._feedback = FeedbackManager(
            http_client=self._http,
            api_host=self._api_host,
        )

    # ------------------------------------------------------------------
    # OAuth2
    # ------------------------------------------------------------------

    def get_authorize_url(
        self,
        user_id: str,
        redirect_uri: str,
        state: Optional[str] = None,
    ) -> str:
        """Build the OAuth2 authorization URL to redirect the user to.

        The user will be asked to link their Allow2 child account to your service.

        Args:
            user_id: Your application's user ID.
            redirect_uri: Where Allow2 should redirect after authorization.
            state: Optional CSRF state parameter (recommended).

        Returns:
            The full authorization URL.
        """
        return self._oauth.get_authorize_url(user_id, redirect_uri, state)

    def exchange_code(
        self,
        user_id: str,
        code: str,
        redirect_uri: str,
    ) -> OAuthTokens:
        """Exchange an authorization code for OAuth2 tokens.

        Call this in your redirect_uri callback handler.

        Args:
            user_id: Your application's user ID.
            code: The authorization code from the callback query string.
            redirect_uri: Must match the redirect_uri used in get_authorize_url().

        Returns:
            The token set (also stored automatically).

        Raises:
            ApiError: If the token exchange fails.
        """
        return self._oauth.exchange_code(user_id, code, redirect_uri)

    def check_pairing_status(self, user_id: str) -> bool:
        """Check whether a user's Allow2 account pairing is still valid.

        Args:
            user_id: Your application's user ID.

        Returns:
            True if the account is still linked.
        """
        return self._oauth.check_pairing_status(user_id)

    def unpair(self, user_id: str) -> None:
        """Unpair a user by removing their stored OAuth2 tokens.

        Args:
            user_id: Your application's user ID.
        """
        self._oauth.unpair(user_id)

    def is_paired(self, user_id: str) -> bool:
        """Check whether the user has stored OAuth2 tokens (i.e., has been paired).

        Args:
            user_id: Your application's user ID.

        Returns:
            True if tokens exist.
        """
        return self._oauth.has_tokens(user_id)

    # ------------------------------------------------------------------
    # Permission Checking
    # ------------------------------------------------------------------

    def check(
        self,
        user_id: str,
        activities: List[Any],
        timezone: Optional[str] = None,
    ) -> CheckResult:
        """Check permissions for a user's linked Allow2 child account.

        Activities can be specified in several formats:

        1. List of dicts (Allow2 API / WP plugin format)::

            [{"id": 1, "log": True}, {"id": 3, "log": True}]

        2. Simple list of activity IDs (auto-expanded with log=True)::

            [1, 3, 8]

        3. Legacy dict format::

            {1: 1, 3: 1, 8: 1}

        Common activity IDs: 1 (Internet), 3 (Gaming), 6 (Social), 8 (Screen Time).

        Args:
            user_id: Your application's user ID.
            activities: Activities to check (see format options above).
            timezone: IANA timezone (e.g., "Australia/Brisbane").

        Returns:
            Detailed permission check result.

        Raises:
            UnpairedError: If the account is no longer linked.
            TokenExpiredError: If token refresh fails.
            ApiError: On API errors.
        """
        access_token = self._get_access_token(user_id)

        try:
            return self._checker.check(access_token, user_id, activities, timezone)
        except UnpairedError:
            self._handle_unpaired(user_id)
            raise  # unreachable -- _handle_unpaired always raises

    def is_allowed(self, user_id: str, activity_ids: List[int]) -> bool:
        """Convenience: check if all specified activities are currently allowed.

        Args:
            user_id: Your application's user ID.
            activity_ids: Activity IDs to check.

        Returns:
            True if all activities are allowed.

        Raises:
            UnpairedError: If the account is no longer linked.
            TokenExpiredError: If token refresh fails.
            ApiError: On API errors.
        """
        access_token = self._get_access_token(user_id)

        try:
            return self._checker.is_allowed(access_token, user_id, activity_ids)
        except UnpairedError:
            self._handle_unpaired(user_id)
            raise  # unreachable -- _handle_unpaired always raises

    # ------------------------------------------------------------------
    # Requests (More Time, Day Type Change, Ban Lift)
    # ------------------------------------------------------------------

    def request_more_time(
        self,
        user_id: str,
        activity_id: int,
        minutes: int,
        message: str = "",
    ) -> RequestResult:
        """Request more time for an activity.

        Args:
            user_id: Your application's user ID.
            activity_id: The activity to request more time for.
            minutes: Number of additional minutes.
            message: Optional message to the parent.

        Returns:
            Request ID and status secret for polling.

        Raises:
            UnpairedError: If the account is no longer linked.
            TokenExpiredError: If token refresh fails.
            ApiError: On API errors.
        """
        access_token = self._get_access_token(user_id)

        try:
            return self._requests.request_more_time(
                access_token, user_id, activity_id, minutes, message
            )
        except UnpairedError:
            self._handle_unpaired(user_id)
            raise  # unreachable

    def request_day_type_change(
        self,
        user_id: str,
        day_type_id: int,
        message: str = "",
    ) -> RequestResult:
        """Request a day type change (e.g., treat today as a weekend).

        Args:
            user_id: Your application's user ID.
            day_type_id: The desired day type ID.
            message: Optional message to the parent.

        Returns:
            Request ID and status secret for polling.

        Raises:
            UnpairedError: If the account is no longer linked.
            TokenExpiredError: If token refresh fails.
            ApiError: On API errors.
        """
        access_token = self._get_access_token(user_id)

        try:
            return self._requests.request_day_type_change(
                access_token, user_id, day_type_id, message
            )
        except UnpairedError:
            self._handle_unpaired(user_id)
            raise  # unreachable

    def request_ban_lift(
        self,
        user_id: str,
        activity_id: int,
        message: str = "",
    ) -> RequestResult:
        """Request lifting a ban on an activity.

        Args:
            user_id: Your application's user ID.
            activity_id: The banned activity.
            message: Optional message to the parent.

        Returns:
            Request ID and status secret for polling.

        Raises:
            UnpairedError: If the account is no longer linked.
            TokenExpiredError: If token refresh fails.
            ApiError: On API errors.
        """
        access_token = self._get_access_token(user_id)

        try:
            return self._requests.request_ban_lift(
                access_token, user_id, activity_id, message
            )
        except UnpairedError:
            self._handle_unpaired(user_id)
            raise  # unreachable

    def get_request_status(self, request_id: str, status_secret: str) -> str:
        """Poll the status of a pending request.

        Args:
            request_id: The request ID from a create method.
            status_secret: The status secret from a create method.

        Returns:
            Current status: "pending", "approved", or "denied".

        Raises:
            ApiError: On API errors.
        """
        return self._requests.get_request_status(request_id, status_secret)

    def get_request_token(
        self,
        user_id: str,
        nonce: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Obtain a temporary request token from the Allow2 API.

        Used by integrations that manage the request creation flow themselves
        and need a temp token independently.

        Args:
            user_id: Your application's user ID.
            nonce: Optional nonce for idempotency.

        Returns:
            Raw response dict with 'tempToken' and 'secretToken' keys.

        Raises:
            TokenExpiredError: If no tokens exist or refresh fails.
            ApiError: On API errors.
        """
        access_token = self._get_access_token(user_id)
        return self._requests.get_temp_token(access_token, nonce)

    # ------------------------------------------------------------------
    # Voice Codes (Offline Approval)
    # ------------------------------------------------------------------

    def generate_voice_challenge(
        self,
        secret: str,
        type_: RequestType,
        activity_id: int,
        minutes: int = 0,
        user_id: Optional[str] = None,
        date: Optional[str] = None,
    ) -> VoiceCodePair:
        """Generate an offline voice code challenge-response pair.

        The challenge is displayed to the child, who reads it to the parent.
        The parent's Allow2 app computes the response; the child enters it.

        Args:
            secret: The child's pairing secret. Must be provided by the integration.
            type_: The type of request.
            activity_id: The activity ID.
            minutes: Minutes requested (for MoreTime type, ignored otherwise).
            user_id: Your application's user ID (reserved for future use).
            date: Override date for testing (Y-m-d format).

        Returns:
            Challenge to display and expected response.

        Raises:
            ValueError: If secret is empty.
        """
        if not secret:
            raise ValueError(
                "A pairing secret is required for voice code generation. "
                "This should be stored during the OAuth2 pairing process."
            )

        return VoiceCode.generate(secret, type_, activity_id, minutes, date)

    def verify_voice_response(
        self,
        secret: str,
        challenge: str,
        response: str,
        user_id: Optional[str] = None,
        date: Optional[str] = None,
    ) -> bool:
        """Verify a voice code response entered by the child.

        Args:
            secret: The child's pairing secret.
            challenge: The challenge code that was displayed.
            response: The response code entered by the child.
            user_id: Your application's user ID (reserved for future use).
            date: Override date for testing (Y-m-d format).

        Returns:
            True if the response is valid.

        Raises:
            ValueError: If secret is empty.
        """
        if not secret:
            raise ValueError(
                "A pairing secret is required for voice code verification."
            )

        return VoiceCode.verify(secret, challenge, response, date)

    # ------------------------------------------------------------------
    # Feedback
    # ------------------------------------------------------------------

    def submit_feedback(
        self,
        user_id: str,
        category: FeedbackCategory,
        message: str,
    ) -> str:
        """Submit feedback from the user.

        Args:
            user_id: Your application's user ID.
            category: Feedback category.
            message: The feedback message.

        Returns:
            The discussion ID for the created thread.

        Raises:
            UnpairedError: If the account is no longer linked.
            TokenExpiredError: If token refresh fails.
            ApiError: On API errors.
        """
        access_token = self._get_access_token(user_id)

        try:
            return self._feedback.submit(access_token, user_id, category, message)
        except UnpairedError:
            self._handle_unpaired(user_id)
            raise  # unreachable

    def load_feedback(self, user_id: str) -> List[Dict[str, Any]]:
        """Load all feedback discussion threads for the user.

        Args:
            user_id: Your application's user ID.

        Returns:
            List of discussion threads.

        Raises:
            UnpairedError: If the account is no longer linked.
            TokenExpiredError: If token refresh fails.
            ApiError: On API errors.
        """
        access_token = self._get_access_token(user_id)

        try:
            return self._feedback.load(access_token, user_id)
        except UnpairedError:
            self._handle_unpaired(user_id)
            raise  # unreachable

    def reply_to_feedback(
        self,
        user_id: str,
        discussion_id: str,
        message: str,
    ) -> None:
        """Reply to an existing feedback discussion thread.

        Args:
            user_id: Your application's user ID.
            discussion_id: The discussion thread ID.
            message: The reply message.

        Raises:
            UnpairedError: If the account is no longer linked.
            TokenExpiredError: If token refresh fails.
            ApiError: On API errors.
        """
        access_token = self._get_access_token(user_id)

        try:
            self._feedback.reply(access_token, user_id, discussion_id, message)
        except UnpairedError:
            self._handle_unpaired(user_id)
            raise  # unreachable

    # ------------------------------------------------------------------
    # Internal
    # ------------------------------------------------------------------

    def _get_access_token(self, user_id: str) -> str:
        """Get a valid access token for the user, auto-refreshing if needed.

        Args:
            user_id: Your application's user ID.

        Returns:
            A valid access token.

        Raises:
            TokenExpiredError: If no tokens exist or refresh fails.
        """
        return self._oauth.get_access_token(user_id)

    def _handle_unpaired(self, user_id: str) -> None:
        """Handle an unpaired response: clear tokens and raise.

        Args:
            user_id: Your application's user ID.

        Raises:
            UnpairedError: Always raised.
        """
        self._token_storage.delete(user_id)
        raise UnpairedError(user_id)
