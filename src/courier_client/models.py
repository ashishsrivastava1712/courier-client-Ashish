"""Milestone M4: Shipment and Tracking Data Models.

Problem:
    Represent shipment booking payloads, booked shipment summaries, and live
    tracking snapshots as clean typed dataclasses.

Approach:
    Add the ``Tracking`` dataclass alongside ``ShipmentRequest`` and ``Shipment``.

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


@dataclass
class Tracking:
    """Current tracking status and latest checkpoint of a shipment."""

    awb: str
    status: str
    last_event: str
