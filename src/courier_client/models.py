"""Milestone M5: Shipment, Tracking, and Paginated List Models.

Problem:
    Support paginated shipment queries by wrapping the list of ``Shipment``
    records together with page metadata (``page``, ``page_size``, ``total``).

Approach:
    Add ``ShipmentList`` alongside ``ShipmentRequest``, ``Shipment``, and ``Tracking``.

Author: Ashish Srivastava
Date: 12/12/2026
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


@dataclass
class ShipmentList:
    """Paginated collection of shipments returned by ``GET /shipments``."""

    shipments: list[Shipment]
    page: int
    page_size: int
    total: int
