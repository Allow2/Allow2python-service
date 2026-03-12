"""Handles the OAuth2 authorization flow for Allow2 Service API integrations.

Flow:
1. Redirect user to get_authorize_url()
2. User links their Allow2 child account
3. Allow2 redirects back with an authorization code
4. Call exchange_code() to get access + refresh tokens
5. Tokens auto-refresh via refresh_tokens() when needed
"""

from __future__ import annotations

import json
from typing import Any, Dict, Optional
from urllib.parse import urlencode

from allow2_service.exceptions.api_error import ApiError
from allow2_service.exceptions.token_expired import TokenExpiredError
from allow2_service.http_response import HttpResponse
from allow2_service.models.oauth_tokens import OAuthTokens
from allow2_service.token_storage import TokenStorageInterface


class OAuth2Manager:
    """Handles the OAuth2 authorization flow for Allow2 Service API integrations."""

    REFRESH_BUFFER = 300
    """Seconds before actual expiry to trigger a refresh."""

    def __init__(
        self,
        client_id: str,
        client_secret: str,
        token_storage: TokenStorageInterface,
        http_client: Any,
        api_host: str,
    ) -> None:
        self._client_id = client_id
        self._client_secret = client_secret
        self._token_storage = token_storage
        self._http_client = http_client
        self._api_host = api_host

    def get_authorize_url(
        self,
        user_id: str,
        redirect_uri: str,
        state: Optional[str] = None,
    ) -> str:
        """Build the OAuth2 authorization URL to redirect the user to.

        Args:
            user_id: The integrating application's user ID.
            redirect_uri: Where Allow2 should redirect after authorization.
            state: Optional CSRF state parameter.

        Returns:
            The full authorization URL.
        """
        params: Dict[str, str] = {
            "response_type": "code",
            "client_id": self._client_id,
            "redirect_uri": redirect_uri,
            "user_id": user_id,
        }

        if state is not None:
            params["state"] = state

        return self._api_host + "/oauth2/authorize?" + urlencode(params)

    def exchange_code(
        self,
        user_id: str,
        code: str,
        redirect_uri: str,
    ) -> OAuthTokens:
        """Exchange an authorization code for access and refresh tokens.

        Args:
            user_id: The integrating application's user ID.
            code: The authorization code from the callback.
            redirect_uri: Must match the redirect_uri used in get_authorize_url().

        Returns:
            The token set.

        Raises:
            ApiError: If the token exchange fails.
        """
        response: HttpResponse = self._http_client.post(
            self._api_host + "/oauth2/token",
            {
                "grant_type": "authorization_code",
                "code": code,
                "redirect_uri": redirect_uri,
                "client_id": self._client_id,
                "client_secret": self._client_secret,
            },
        )

        if not response.is_success():
            body = None
            try:
                body = response.json()
            except (json.JSONDecodeError, ValueError):
                pass
            error_desc = ""
            if body and "error_description" in body:
                error_desc = body["error_description"]
            else:
                error_desc = response.body
            raise ApiError(
                message="OAuth2 token exchange failed: " + error_desc,
                http_status_code=response.status_code,
                response_body=body,
            )

        tokens = OAuthTokens.from_api_response(response.json())
        self._token_storage.store(user_id, tokens)

        return tokens

    def get_access_token(self, user_id: str) -> str:
        """Get a valid access token for the user, refreshing if necessary.

        Args:
            user_id: The integrating application's user ID.

        Returns:
            A valid access token.

        Raises:
            TokenExpiredError: If no tokens exist or refresh fails.
        """
        tokens = self._token_storage.retrieve(user_id)

        if tokens is None:
            raise TokenExpiredError(
                user_id,
                "No tokens stored for user. Authorization required.",
            )

        if not tokens.is_expired(self.REFRESH_BUFFER):
            return tokens.access_token

        return self.refresh_tokens(user_id, tokens).access_token

    def refresh_tokens(self, user_id: str, tokens: OAuthTokens) -> OAuthTokens:
        """Refresh the OAuth2 tokens using the refresh token.

        Args:
            user_id: The integrating application's user ID.
            tokens: The current (expired) token set.

        Returns:
            The refreshed token set.

        Raises:
            TokenExpiredError: If the refresh fails.
        """
        response: HttpResponse = self._http_client.post(
            self._api_host + "/oauth2/token",
            {
                "grant_type": "refresh_token",
                "refresh_token": tokens.refresh_token,
                "client_id": self._client_id,
                "client_secret": self._client_secret,
            },
        )

        if not response.is_success():
            self._token_storage.delete(user_id)
            raise TokenExpiredError(
                user_id=user_id,
                message="OAuth2 token refresh failed. Re-authorization required.",
                previous=ApiError(
                    message="Refresh token request returned HTTP %d" % response.status_code,
                    http_status_code=response.status_code,
                ),
            )

        new_tokens = OAuthTokens.from_api_response(response.json())
        self._token_storage.store(user_id, new_tokens)

        return new_tokens

    def check_pairing_status(self, user_id: str) -> bool:
        """Check whether a user's service account pairing is still valid.

        Args:
            user_id: The integrating application's user ID.

        Returns:
            True if still paired, False otherwise.
        """
        if not self._token_storage.exists(user_id):
            return False

        try:
            access_token = self.get_access_token(user_id)
        except TokenExpiredError:
            return False

        response: HttpResponse = self._http_client.post(
            self._api_host + "/oauth2/checkStatus",
            {
                "access_token": access_token,
                "client_id": self._client_id,
                "client_secret": self._client_secret,
            },
        )

        if not response.is_success():
            return False

        try:
            data = response.json()
            return bool(data.get("paired", data.get("active", False)))
        except (json.JSONDecodeError, ValueError):
            return False

    def unpair(self, user_id: str) -> None:
        """Unpair a user by deleting their stored tokens.

        Args:
            user_id: The integrating application's user ID.
        """
        self._token_storage.delete(user_id)

    def has_tokens(self, user_id: str) -> bool:
        """Check whether tokens exist for the given user.

        Args:
            user_id: The integrating application's user ID.

        Returns:
            True if tokens exist.
        """
        return self._token_storage.exists(user_id)
