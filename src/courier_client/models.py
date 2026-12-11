"""Milestone M3: Shipment Request and Response Data Models.

Problem:
    Raw dictionaries make API payloads error-prone and difficult to type-check.
    Typed dataclasses keep shipment booking requests and responses explicit.

Approach:
    Define simple dataclasses for ``ShipmentRequest`` (booking input) and
    ``Shipment`` (booked AWB, status, and parsed ETA date).

Author: Ashish Srivastava
Date: 11/12/2026
"""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass
class ShipmentRequest:
    """Data required to book a new courier shipment."""

    order_id: str
    consignee: str
    phone: str
    pincode: str
    weight_g: int
    cod_amount: Decimal


@dataclass
class Shipment:
    """Summary of a booked shipment returned by FastShip."""

    awb: str
    status: str
    eta: date
