"""Milestone M2: Authenticated FastShip Session Client.

Problem:
    Every call to the FastShip API needs a Bearer token, standard JSON headers,
    a connect/read timeout, and TCP connection reuse instead of opening a brand
    new socket per request.

Approach:
    1. Read the token from an explicit argument or the ``FASTSHIP_TOKEN`` env var.
    2. Reject missing tokens early with ``ValueError`` (fail-fast).
    3. Create one ``requests.Session`` pre-loaded with ``Authorization``, ``Accept``,
       and ``User-Agent`` headers.
    4. Support context-manager usage (``with FastShipClient(...) as client:``) so
       the session always closes cleanly.

Author: Ashish Srivastava
Date: 10/12/2026
"""

import os
from typing import Self

import requests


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
        """Initialize client configuration and configure the shared HTTP session.

        Args:
            base_url: Root URL of the FastShip REST API.
            token: Optional Bearer token (falls back to ``FASTSHIP_TOKEN`` env var).
            timeout: ``(connect_timeout, read_timeout)`` tuple in seconds.

        Raises:
            ValueError: If no authentication token is provided or found in environment.
        """
        # Normalize base_url by trimming any trailing slash so endpoint joins stay clean.
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

        # Keep the raw secret token private and fail immediately if missing.
        resolved_token = token or os.getenv("FASTSHIP_TOKEN")
        if not resolved_token:
            raise ValueError("FASTSHIP_TOKEN is required")
        self.__token = resolved_token

        # Create a single persistent Session for connection pooling and default headers.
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
