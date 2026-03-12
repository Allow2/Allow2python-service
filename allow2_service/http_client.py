"""Default HTTP client implementation using the requests library."""

from __future__ import annotations

from typing import Any, Dict, Optional

import requests as _requests

from allow2_service.exceptions import ApiError
from allow2_service.http_response import HttpResponse


class HttpClient:
    """Default HTTP client using the ``requests`` library.

    Provides POST and GET methods that JSON-encode request bodies
    and return :class:`HttpResponse` objects.
    """

    DEFAULT_TIMEOUT = 15
    DEFAULT_CONNECT_TIMEOUT = 5

    def __init__(
        self,
        timeout: int = DEFAULT_TIMEOUT,
        connect_timeout: int = DEFAULT_CONNECT_TIMEOUT,
        user_agent: Optional[str] = None,
    ) -> None:
        self._timeout = (connect_timeout, timeout)
        self._user_agent = user_agent or "Allow2-Python-SDK/2.0"

    def post(
        self,
        url: str,
        data: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> HttpResponse:
        """Send a POST request with a JSON body.

        Args:
            url: Full URL to send to.
            data: Body data (will be JSON-encoded).
            headers: Additional headers.

        Returns:
            An HttpResponse wrapping status code and body text.
        """
        return self._request("POST", url, data=data, headers=headers)

    def get(
        self,
        url: str,
        headers: Optional[Dict[str, str]] = None,
    ) -> HttpResponse:
        """Send a GET request.

        Args:
            url: Full URL to send to.
            headers: Additional headers.

        Returns:
            An HttpResponse wrapping status code and body text.
        """
        return self._request("GET", url, headers=headers)

    def _request(
        self,
        method: str,
        url: str,
        data: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
    ) -> HttpResponse:
        req_headers: Dict[str, str] = {
            "Content-Type": "application/json",
            "Accept": "application/json",
            "User-Agent": self._user_agent,
        }
        if headers:
            req_headers.update(headers)

        try:
            if method == "POST":
                resp = _requests.post(
                    url,
                    json=data or {},
                    headers=req_headers,
                    timeout=self._timeout,
                    allow_redirects=True,
                )
            else:
                resp = _requests.get(
                    url,
                    headers=req_headers,
                    timeout=self._timeout,
                    allow_redirects=True,
                )
        except _requests.RequestException as exc:
            raise ApiError(
                message="HTTP request failed: %s" % exc,
                http_status_code=0,
                response_body=None,
            ) from exc

        return HttpResponse(
            status_code=resp.status_code,
            body=resp.text,
        )
