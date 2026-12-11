"""Milestone M4: FastShip Client with Shipment Tracking.

Problem:
    Fetch live tracking updates for an AWB via ``GET /shipments/{awb}`` and
    translate HTTP 404 responses into a clean ``ShipmentNotFound`` exception.

Approach:
    1. Request ``GET /shipments/{awb}`` using the shared session.
    2. Convert HTTP 404 directly to ``ShipmentNotFound(awb)``.
    3. Read the most recent checkpoint from ``events[-1]`` and build ``Tracking``.

Author: Ashish Srivastava
Date: 11/12/2026
"""

import os
from dataclasses import asdict
from datetime import date
from typing import Self

import requests

from .errors import ShipmentNotFound
from .models import Shipment, ShipmentRequest, Tracking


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
        """Retrieve tracking status and latest checkpoint for a shipment.

        Args:
            awb: Air Waybill identifier of the shipment.

        Returns:
            A ``Tracking`` object with status and formatted latest event text.

        Raises:
            ShipmentNotFound: If the API responds with HTTP 404.
        """
        response = self.session.get(
            f"{self.base_url}/shipments/{awb}",
            timeout=self.timeout,
        )

        # Translate HTTP 404 into a domain-specific exception.
        if response.status_code == 404:
            raise ShipmentNotFound(awb)

        response.raise_for_status()
        body = response.json()

        # Extract the latest scan event and build a readable summary.
        latest_scan = body["events"][-1]
        summary = f"{latest_scan['note']} at {latest_scan['location']}"

        return Tracking(
            awb=body["awb"],
            status=body["status"],
            last_event=summary,
        )
