"""Milestone M6: FastShip Client with Centralized HTTP Error Mapping.

Problem:
    Duplicating ``if response.status_code == ...`` checks across every client
    method leads to inconsistent error handling and missed network exceptions.

Approach:
    1. Route every HTTP call through a single private ``_request()`` helper that
       catches ``requests.Timeout`` / ``ConnectionError`` / ``RequestException``
       and chains them into ``UpstreamTimeout`` or ``UpstreamUnavailable``.
    2. Delegate any response with ``status_code >= 400`` to ``_raise_api_error()``,
       which safely parses JSON error bodies and maps status codes (400, 401/403,
       404, 409, 422, 429, 5xx) to the exact ``CourierError`` subclass.
    3. Keep ``create_shipment()``, ``track()``, and ``list_shipments()`` concise
       by relying on ``_request()`` for transport and status validation.

Author: Ashish Srivastava
Date: 12/12/2026
"""

import os
from dataclasses import asdict
from datetime import date
from typing import Any, Self

import requests

from .errors import (
    AuthenticationError,
    BadRequest,
    CancellationNotAllowed,
    ConflictError,
    CourierError,
    RateLimited,
    ServerError,
    ShipmentNotFound,
    UpstreamTimeout,
    UpstreamUnavailable,
    ValidationFailed,
)
from .models import Shipment, ShipmentList, ShipmentRequest, Tracking


class FastShipClient:
    """Reusable authenticated HTTP client for the FastShip API."""

    DEFAULT_BASE_URL: str = "https://api.fastship.example/v1"
    DEFAULT_TIMEOUT: tuple[float, float] = (3.05, 10)
    USER_AGENT: str = "courier-client/0.1.0"

    def __init__(
        self,
        base_url: str = DEFAULT_BASE_URL,
        token: str | None = None,
        timeout: tuple[float, float] = DEFAULT_TIMEOUT,
    ) -> None:
        """Initialize client configuration and configure the shared HTTP session."""
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

        resolved_token = token or os.getenv("FASTSHIP_TOKEN")
        if not resolved_token:
            raise ValueError("FASTSHIP_TOKEN is required")
        self.__token = resolved_token

        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Bearer {self.__token}",
                "Accept": "application/json",
                "User-Agent": self.USER_AGENT,
            }
        )

    @classmethod
    def from_env(cls) -> "FastShipClient":
        """Construct a client using ``FASTSHIP_TOKEN`` from the environment."""
        return cls()

    def get_masked_token(self) -> str:
        """Return a redacted placeholder so secrets are never printed in logs."""
        return "********"

    def close(self) -> None:
        """Release pooled connections held by the underlying HTTP session."""
        self.session.close()

    def __enter__(self) -> Self:
        """Enter context manager and return the active client instance."""
        return self

    def __exit__(self, *args: object) -> None:
        """Ensure the HTTP session is closed when exiting a ``with`` block."""
        self.close()

    def _request(
        self,
        method: str,
        endpoint: str,
        *,
        expected_status: int | None = None,
        params: dict[str, str | int] | None = None,
        json: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> requests.Response:
        """Execute an HTTP request and translate transport/HTTP errors centrally.

        Args:
            method: HTTP verb (``GET``, ``POST``, etc.).
            endpoint: Relative API path starting with ``/``.
            expected_status: Optional exact success HTTP status code to enforce.
            params: Optional query string parameters.
            json: Optional JSON-serializable body.
            headers: Optional per-request HTTP headers.

        Returns:
            The successful ``requests.Response`` object.
        """
        # Step 1: Execute HTTP call and translate low-level network errors.
        try:
            response = self.session.request(
                method=method,
                url=f"{self.base_url}{endpoint}",
                params=params,
                json=json,
                headers=headers,
                timeout=self.timeout,
            )
        except requests.Timeout as exc:
            raise UpstreamTimeout("FastShip API request timed out") from exc
        except requests.ConnectionError as exc:
            raise UpstreamUnavailable("Unable to connect to FastShip API") from exc
        except requests.RequestException as exc:
            raise UpstreamUnavailable("FastShip API request failed") from exc

        # Step 2: Convert any 4xx/5xx response into a domain exception.
        if response.status_code >= 400:
            self._raise_api_error(response, endpoint)

        # Step 3: Enforce exact success code when the caller requires one (e.g. 201).
        if expected_status is not None and response.status_code != expected_status:
            raise CourierError(
                f"Expected HTTP {expected_status}, received {response.status_code}",
                response.status_code,
            )

        return response

    def _raise_api_error(self, response: requests.Response, endpoint: str) -> None:
        """Parse an error response body and raise the matching CourierError subclass."""
        # Safely parse JSON error payload; fall back cleanly on plain-text or HTML errors.
        try:
            raw_body = response.json()
        except ValueError:
            raw_body = {}

        error_block = raw_body.get("error", {}) if isinstance(raw_body, dict) else {}
        if not isinstance(error_block, dict):
            error_block = {}

        raw_msg = error_block.get("message", response.text or "FastShip API request failed")
        message = raw_msg if isinstance(raw_msg, str) else "FastShip API request failed"

        raw_code = error_block.get("code")
        code = raw_code if isinstance(raw_code, str) else None

        status = response.status_code
        error: CourierError

        # Map each HTTP status code to its corresponding domain exception.
        if status == 400:
            error = BadRequest(message, status, code)
        elif status in (401, 403):
            error = AuthenticationError(message, status, code)
        elif status == 404:
            segments = endpoint.strip("/").split("/")
            awb = segments[1] if len(segments) > 1 else endpoint
            error = ShipmentNotFound(awb, message)
        elif status == 409:
            if code == "ALREADY_PICKED_UP":
                error = CancellationNotAllowed(message, status, code)
            else:
                error = ConflictError(message, status, code)
        elif status == 422:
            raw_fields = error_block.get("fields", {})
            field_errors = (
                {str(k): str(v) for k, v in raw_fields.items()}
                if isinstance(raw_fields, dict)
                else {}
            )
            error = ValidationFailed(message, field_errors)
            error.code = code
        elif status == 429:
            retry_header = response.headers.get("Retry-After")
            try:
                retry_after = float(retry_header) if retry_header is not None else None
            except ValueError:
                retry_after = None
            error = RateLimited(message, retry_after)
            error.code = code
        elif status >= 500:
            error = ServerError(message, status, code)
        else:
            error = CourierError(message, status, code)

        raise error

    def create_shipment(
        self,
        request: ShipmentRequest,
        idempotency_key: str,
    ) -> Shipment:
        """Book a new shipment via ``POST /shipments`` expecting HTTP 201."""
        payload = asdict(request)
        payload["cod_amount"] = str(request.cod_amount)

        response = self._request(
            "POST",
            "/shipments",
            expected_status=201,
            json=payload,
            headers={"Idempotency-Key": idempotency_key},
        )
        body = response.json()
        return Shipment(
            awb=body["awb"],
            status=body["status"],
            eta=date.fromisoformat(body["eta"]),
        )

    def track(self, awb: str) -> Tracking:
        """Fetch live tracking status via ``GET /shipments/{awb}``."""
        response = self._request("GET", f"/shipments/{awb}", expected_status=200)
        body = response.json()
        latest_scan = body["events"][-1]
        summary = f"{latest_scan['note']} at {latest_scan['location']}"

        return Tracking(
            awb=body["awb"],
            status=body["status"],
            last_event=summary,
        )

    def list_shipments(
        self,
        status: str | None = None,
        page: int = 1,
        page_size: int = 10,
    ) -> ShipmentList:
        """Fetch a paginated shipment list via ``GET /shipments``."""
        query: dict[str, str | int] = {"page": page, "page_size": page_size}
        if status is not None:
            query["status"] = status

        response = self._request(
            "GET",
            "/shipments",
            expected_status=200,
            params=query,
        )
        body = response.json()
        items = [
            Shipment(
                awb=row["awb"],
                status=row["status"],
                eta=date.fromisoformat(row["eta"]),
            )
            for row in body["shipments"]
        ]

        return ShipmentList(
            shipments=items,
            page=body["page"],
            page_size=body["page_size"],
            total=body["total"],
        )
