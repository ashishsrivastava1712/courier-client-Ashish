"""Milestone M3: FastShip Client with Strict HTTP 201 Booking Check.

Problem:
    Ensure ``create_shipment`` verifies not only 2xx success, but specifically
    HTTP ``201 Created`` as required by the FastShip booking contract.

Approach:
    1. Serialize ``ShipmentRequest`` and send ``POST /shipments`` with ``Idempotency-Key``.
    2. Call ``response.raise_for_status()`` and explicitly check ``status_code == 201``.
    3. Return the parsed ``Shipment`` object.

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
        """Book a new shipment with FastShip and enforce HTTP 201 Created.

        Args:
            request: Booking payload containing order, consignee, and weight info.
            idempotency_key: Unique client key preventing duplicate bookings.

        Returns:
            A ``Shipment`` instance containing the generated AWB, status, and ETA.

        Raises:
            requests.HTTPError: If the API fails or returns a status other than 201.
        """
        payload = asdict(request)
        payload["cod_amount"] = str(request.cod_amount)

        response = self.session.post(
            f"{self.base_url}/shipments",
            json=payload,
            headers={"Idempotency-Key": idempotency_key},
            timeout=self.timeout,
        )

        # Reject 4xx/5xx responses and also guard against unexpected 2xx codes.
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
