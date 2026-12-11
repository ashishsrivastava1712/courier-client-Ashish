"""Milestone M4: Custom Exceptions for FastShip Client.

Problem:
    Callers should catch domain-meaningful exceptions like ``ShipmentNotFound``
    rather than inspecting raw HTTP 404 responses everywhere.

Approach:
    Define ``ShipmentNotFound`` carrying the missing ``awb`` attribute and a
    readable default error message.

Author: Ashish Srivastava
Date: 11/12/2026
"""


class ShipmentNotFound(Exception):
    """Raised when a requested Air Waybill (AWB) does not exist."""

    def __init__(self, awb: str) -> None:
        """Store the missing AWB and format a clear error message."""
        self.awb = awb
        super().__init__(f"AWB {awb} not found")
