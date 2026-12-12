"""Milestone M6: Structured Exception Hierarchy for FastShip Client.

Problem:
    Application code calling the courier client should handle clear, specific
    domain exceptions (authentication failure, validation error with field map,
    rate limit with retry delay, upstream timeout, etc.) instead of raw HTTP
    status integers.

Approach:
    Define a common ``CourierError`` base class storing ``message``, ``status_code``,
    and optional server error ``code``, then subclass it for each HTTP failure
    category.

Author: Ashish Srivastava
Date: 12/12/2026
"""


class CourierError(Exception):
    """Base exception for all FastShip client and API errors."""

    def __init__(
        self,
        message: str,
        status_code: int | None = None,
        code: str | None = None,
    ) -> None:
        """Store error message, HTTP status code, and optional API error code."""
        self.message = message
        self.status_code = status_code
        self.code = code
        super().__init__(message)


class BadRequest(CourierError):
    """Raised on HTTP 400 when the request payload or parameters are malformed."""


class AuthenticationError(CourierError):
    """Raised on HTTP 401/403 when the Bearer token is missing, invalid, or forbidden."""


class ShipmentNotFound(CourierError):
    """Raised on HTTP 404 when the requested Air Waybill does not exist."""

    def __init__(self, awb: str, message: str | None = None) -> None:
        """Store the missing AWB alongside HTTP 404 metadata."""
        self.awb = awb
        super().__init__(message or f"AWB {awb} not found", 404)


class ConflictError(CourierError):
    """Raised on HTTP 409 when an operation conflicts with current shipment state."""


class CancellationNotAllowed(ConflictError):
    """Raised on HTTP 409 (ALREADY_PICKED_UP) when cancellation is no longer allowed."""


class ValidationFailed(CourierError):
    """Raised on HTTP 422 with per-field validation errors from the server."""

    def __init__(
        self,
        message: str,
        field_errors: dict[str, str] | None = None,
    ) -> None:
        """Store the field-level validation map alongside HTTP 422 metadata."""
        self.field_errors = field_errors or {}
        super().__init__(message, 422)


class RateLimited(CourierError):
    """Raised on HTTP 429 when API rate limits are exceeded."""

    def __init__(
        self,
        message: str,
        retry_after: float | None = None,
    ) -> None:
        """Store optional Retry-After delay in seconds alongside HTTP 429 metadata."""
        self.retry_after = retry_after
        super().__init__(message, 429)


class ServerError(CourierError):
    """Raised on HTTP 5xx when FastShip encounters an internal server failure."""


class UpstreamTimeout(CourierError):
    """Raised when the HTTP request to FastShip exceeds the configured timeout."""


class UpstreamUnavailable(CourierError):
    """Raised when FastShip cannot be reached due to network/connection errors."""
