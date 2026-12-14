"""Milestone M9: Command-Line Interface and Logging Setup.

Problem:
    Operations engineers need a quick terminal command (``courier``) to track,
    cancel, or list FastShip shipments with clean exit codes and safe stderr
    logging.

Approach:
    1. Configure structured ``logging`` to ``sys.stderr`` so stdout stays clean
       for scriptable command output.
    2. Build an ``argparse`` CLI exposing ``track``, ``cancel``, and ``list``
       subcommands.
    3. Catch ``CourierError`` at the CLI boundary, print a concise message to
       stderr, and return exit code ``1`` (or ``0`` on success).

Author: Ashish Srivastava
Date: 13/12/2026
"""

import argparse
import logging
import sys

from .client import FastShipClient
from .errors import CourierError

logger = logging.getLogger(__name__)


def configure_logging() -> None:
    """Configure INFO-level application logging directed to stderr."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        stream=sys.stderr,
    )


def create_parser() -> argparse.ArgumentParser:
    """Build the ``courier`` CLI parser with track, cancel, and list subcommands."""
    parser = argparse.ArgumentParser(
        prog="courier",
        description="FastShip courier operations CLI",
    )

    subparsers = parser.add_subparsers(dest="command", required=True)

    # Subcommand: courier track <awb>
    track_cmd = subparsers.add_parser("track", help="Track a shipment by its AWB")
    track_cmd.add_argument("awb", help="Air Waybill number to track")

    # Subcommand: courier cancel <awb>
    cancel_cmd = subparsers.add_parser("cancel", help="Cancel a shipment by its AWB")
    cancel_cmd.add_argument("awb", help="Air Waybill number to cancel")

    # Subcommand: courier list [--status STATUS]
    list_cmd = subparsers.add_parser("list", help="List shipments")
    list_cmd.add_argument("--status", help="Optional status filter (e.g. IN_TRANSIT)")

    return parser


def main(argv: list[str] | None = None) -> int:
    """Parse CLI arguments, dispatch the requested operation, and return exit code."""
    configure_logging()
    parser = create_parser()
    args = parser.parse_args(argv)

    try:
        with FastShipClient() as client:
            if args.command == "track":
                tracking = client.track(args.awb)
                print(f"{tracking.awb} {tracking.status} {tracking.last_event}")
            elif args.command == "cancel":
                client.cancel_shipment(args.awb)
                print(f"Shipment {args.awb} cancelled successfully.")
            elif args.command == "list":
                shipment_list = client.list_shipments(status=args.status)
                for shipment in shipment_list.shipments:
                    print(f"{shipment.awb} {shipment.status} {shipment.eta.isoformat()}")
        return 0
    except CourierError as exc:
        print(f"Error: {exc.message}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
