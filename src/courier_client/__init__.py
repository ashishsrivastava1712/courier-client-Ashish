"""Courier Client public package exports (M3).

Author: Ashish Srivastava
Date: 11/12/2026
"""

from .client import FastShipClient
from .models import Shipment, ShipmentRequest

__all__ = ["FastShipClient", "Shipment", "ShipmentRequest"]
