"""Manual inspection script for M2 - Authenticated Session Client.

Author: Ashish Srivastava
Date: 10/12/2026
"""

from courier_client import FastShipClient


def main() -> None:
    """Print configured client settings safely without making network calls."""
    with FastShipClient.from_env() as client:
        print("Base URL     :", client.base_url)
        print("User-Agent   :", client.session.headers["User-Agent"])
        print("Accept       :", client.session.headers["Accept"])
        print("Authorization:", f"Bearer {client.get_masked_token()}")
        print("Timeout      :", client.timeout)


if __name__ == "__main__":
    main()
