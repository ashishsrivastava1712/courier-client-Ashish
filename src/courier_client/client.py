"""Milestone M3: FastShip Client with Shipment Booking.

Problem:
    Book a shipment via ``POST /shipments`` with JSON serialization for ``Decimal``
    COD amounts and an ``Idempotency-Key`` header so retries never create duplicate
    bookings.

Approach:
    1. Convert ``ShipmentRequest`` to a dict via ``asdict()`` and stringify ``cod_amount``.
    2. Send ``POST /shipments`` with ``Idempotency-Key`` header and configured timeout.
    3. Verify HTTP success via ``raise_for_status()`` and parse the JSON response into
       a typed ``Shipment`` object.

Author: Ashish Srivastava
Date: 11/12/2026
"""

import os
from dataclasses import asdict
from datetime import date
from typing import Self

import requests

from .models import Shipment, ShipmentRequest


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
        """Book a new shipment with FastShip using an idempotency key.

        Args:
            request: Booking payload containing order, consignee, and weight info.
            idempotency_key: Unique client key preventing duplicate bookings.

        Returns:
            A ``Shipment`` instance containing the generated AWB, status, and ETA.
        """
        # Convert dataclass to dict and turn Decimal into string for valid JSON.
        payload = asdict(request)
        payload["cod_amount"] = str(request.cod_amount)

        # Dispatch POST request with per-call Idempotency-Key header.
        response = self.session.post(
            f"{self.base_url}/shipments",
            json=payload,
            headers={"Idempotency-Key": idempotency_key},
            timeout=self.timeout,
        )
        response.raise_for_status()

        # Parse JSON body into the typed Shipment dataclass.
        body = response.json()
        return Shipment(
            awb=body["awb"],
            status=body["status"],
            eta=date.fromisoformat(body["eta"]),
        )
