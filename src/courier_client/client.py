"""Milestone M5: FastShip Client with Paginated Shipment Listing.

Problem:
    Allow callers to list shipments filtered by optional ``status`` and paginated
    with ``page`` and ``page_size`` query parameters.

Approach:
    1. Build a query-parameter dict containing ``page`` and ``page_size`` (plus
       ``status`` only when supplied).
    2. Send ``GET /shipments`` and convert each JSON item into a ``Shipment``.
    3. Return a ``ShipmentList`` containing the parsed page and total count.

Author: Ashish Srivastava
Date: 12/12/2026
"""

import os
from dataclasses import asdict
from datetime import date
from typing import Self

import requests

from .errors import ShipmentNotFound
from .models import Shipment, ShipmentList, ShipmentRequest, Tracking


class FastShipClient:
    """Reusable authenticated HTTP session client for the FastShip API."""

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

    def create_shipment(
        self,
        request: ShipmentRequest,
        idempotency_key: str,
    ) -> Shipment:
        """Book a new shipment with FastShip and enforce HTTP 201 Created."""
        payload = asdict(request)
        payload["cod_amount"] = str(request.cod_amount)

        response = self.session.post(
            f"{self.base_url}/shipments",
            json=payload,
            headers={"Idempotency-Key": idempotency_key},
            timeout=self.timeout,
        )
        response.raise_for_status()
        if response.status_code != 201:
            raise requests.HTTPError(
                f"Expected HTTP 201, received {response.status_code}",
                response=response,
            )

        body = response.json()
        return Shipment(
            awb=body["awb"],
            status=body["status"],
            eta=date.fromisoformat(body["eta"]),
        )

    def track(self, awb: str) -> Tracking:
        """Retrieve tracking status and latest checkpoint for a shipment."""
        response = self.session.get(
            f"{self.base_url}/shipments/{awb}",
            timeout=self.timeout,
        )
        if response.status_code == 404:
            raise ShipmentNotFound(awb)

        response.raise_for_status()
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
        """Fetch a single page of shipments with optional status filtering.

        Args:
            status: Optional status filter such as ``IN_TRANSIT`` or ``DELIVERED``.
            page: 1-based page index to fetch.
            page_size: Maximum number of records returned per page.

        Returns:
            A ``ShipmentList`` containing the parsed shipments and pagination counts.
        """
        # Assemble query parameters; omit status when no filter is requested.
        query: dict[str, str | int] = {"page": page, "page_size": page_size}
        if status is not None:
            query["status"] = status

        response = self.session.get(
            f"{self.base_url}/shipments",
            params=query,
            timeout=self.timeout,
        )
        response.raise_for_status()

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
