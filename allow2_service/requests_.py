"""Manages child requests (more time, day type change, ban lift) via the Allow2 Service API.

Flow:
1. Obtain a temporary request token via /request/tempToken
2. Create the request via /request/createRequest
3. Poll status via /request/{id}/status using the statusSecret

Note: This module is named ``requests_`` (with trailing underscore) to avoid
collision with the ``requests`` standard library.
"""

from __future__ import annotations

import json
from typing import Any, Dict, Optional
from urllib.parse import quote

from allow2_service.exceptions.api_error import ApiError
from allow2_service.exceptions.unpaired import UnpairedError
from allow2_service.http_response import HttpResponse
from allow2_service.models.request_result import RequestResult
from allow2_service.models.request_type import RequestType


class RequestManager:
    """Manages child requests via the Allow2 Service API."""

    def __init__(
        self,
        http_client: Any,
        api_host: str,
    ) -> None:
        self._http_client = http_client
        self._api_host = api_host

    def request_more_time(
        self,
        access_token: str,
        user_id: str,
        activity_id: int,
        minutes: int,
        message: str = "",
    ) -> RequestResult:
        """Request more time for an activity.

        Args:
            access_token: Valid OAuth2 access token.
            user_id: The integrating application's user ID.
            activity_id: The activity to request more time for.
            minutes: Number of additional minutes requested.
            message: Optional message to the parent.

        Returns:
            The created request with ID and status secret.

        Raises:
            UnpairedError: If the API returns 401/403.
            ApiError: On other API failures.
        """
        return self._create_request(access_token, user_id, {
            "type": RequestType.MORE_TIME.value,
            "activityId": activity_id,
            "minutes": minutes,
            "message": message,
        })

    def request_day_type_change(
        self,
        access_token: str,
        user_id: str,
        day_type_id: int,
        message: str = "",
    ) -> RequestResult:
        """Request a day type change.

        Args:
            access_token: Valid OAuth2 access token.
            user_id: The integrating application's user ID.
            day_type_id: The desired day type ID.
            message: Optional message to the parent.

        Returns:
            The created request.

        Raises:
            UnpairedError: If the API returns 401/403.
            ApiError: On other API failures.
        """
        return self._create_request(access_token, user_id, {
            "type": RequestType.DAY_TYPE_CHANGE.value,
            "dayTypeId": day_type_id,
            "message": message,
        })

    def request_ban_lift(
        self,
        access_token: str,
        user_id: str,
        activity_id: int,
        message: str = "",
    ) -> RequestResult:
        """Request lifting a ban on an activity.

        Args:
            access_token: Valid OAuth2 access token.
            user_id: The integrating application's user ID.
            activity_id: The banned activity to request lifting.
            message: Optional message to the parent.

        Returns:
            The created request.

        Raises:
            UnpairedError: If the API returns 401/403.
            ApiError: On other API failures.
        """
        return self._create_request(access_token, user_id, {
            "type": RequestType.BAN_LIFT.value,
            "activityId": activity_id,
            "message": message,
        })

    def get_request_status(self, request_id: str, status_secret: str) -> str:
        """Poll the status of an existing request.

        Args:
            request_id: The request ID from create_request.
            status_secret: The status secret from create_request.

        Returns:
            The current status: "pending", "approved", or "denied".

        Raises:
            ApiError: On API failures.
        """
        response: HttpResponse = self._http_client.get(
            self._api_host + "/request/" + quote(request_id, safe="") + "/status",
            headers={"X-Status-Secret": status_secret},
        )

        if not response.is_success():
            body = None
            try:
                body = response.json()
            except (json.JSONDecodeError, ValueError):
                pass
            raise ApiError(
                message="Failed to get request status: HTTP %d" % response.status_code,
                http_status_code=response.status_code,
                response_body=body,
            )

        data = response.json()
        return str(data.get("status", "pending"))

    def get_temp_token(
        self,
        access_token: str,
        nonce: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Obtain a temporary request token from /request/tempToken.

        Returns the raw API response dictionary containing token data.

        Args:
            access_token: Valid OAuth2 access token.
            nonce: Optional nonce for idempotency.

        Returns:
            The raw response dict with token data.

        Raises:
            UnpairedError: If the API returns 401/403.
            ApiError: On other API failures.
        """
        payload: Dict[str, Any] = {"access_token": access_token}

        if nonce is not None:
            payload["nonce"] = nonce

        response: HttpResponse = self._http_client.post(
            self._api_host + "/request/tempToken",
            payload,
        )

        if response.is_unauthorized():
            raise UnpairedError("")

        if not response.is_success():
            body = None
            try:
                body = response.json()
            except (json.JSONDecodeError, ValueError):
                pass
            raise ApiError(
                message="Failed to obtain request token: HTTP %d" % response.status_code,
                http_status_code=response.status_code,
                response_body=body,
            )

        return response.json()

    def _create_request(
        self,
        access_token: str,
        user_id: str,
        payload: Dict[str, Any],
    ) -> RequestResult:
        """Obtain a temporary token then create the request.

        Args:
            access_token: Valid OAuth2 access token.
            user_id: The integrating application's user ID.
            payload: The request-specific payload.

        Returns:
            A RequestResult.

        Raises:
            UnpairedError: If the API returns 401/403.
            ApiError: On other API failures.
        """
        # Step 1: Get a temporary request token
        temp_data = self.get_temp_token(access_token)
        temp_token = (
            temp_data.get("token")
            or temp_data.get("requestToken")
            or temp_data.get("tempToken")
        )

        if temp_token is None:
            raise ApiError(
                message="Temporary request token not found in API response",
                http_status_code=200,
                response_body=temp_data,
            )

        # Step 2: Create the request
        payload["requestToken"] = temp_token
        payload["access_token"] = access_token

        response: HttpResponse = self._http_client.post(
            self._api_host + "/request/createRequest",
            payload,
        )

        if response.is_unauthorized():
            raise UnpairedError(user_id)

        if not response.is_success():
            body = None
            try:
                body = response.json()
            except (json.JSONDecodeError, ValueError):
                pass
            raise ApiError(
                message="Failed to create request: HTTP %d" % response.status_code,
                http_status_code=response.status_code,
                response_body=body,
            )

        return RequestResult.from_api_response(response.json())
