"""Milestone M1: Explore HTTP Basics with Requests.

Problem:
    Before building a full courier SDK, verify how HTTP status codes,
    custom request headers, and JSON POST payloads work with ``requests``.

Approach:
    1. Send a GET request to ``httpbin.org/status/404`` and inspect ``status_code`` and ``ok``.
    2. Send a GET request with a custom ``X-Client`` header and verify the echoed header.
    3. Send a JSON POST request containing an AWB payload and print the echoed JSON body.

Author: Ashish Srivastava
Date: 10/12/2026
"""

import requests


def explore_http_basics() -> None:
    """Run three small requests against httpbin to inspect HTTP behavior."""
    # Step 1: Check how requests exposes an HTTP 404 response without raising automatically.
    status_resp = requests.get("https://httpbin.org/status/404", timeout=5)
    print(status_resp.status_code, status_resp.ok)

    # Step 2: Send a custom client identifier header and verify it is echoed back.
    header_resp = requests.get(
        "https://httpbin.org/headers",
        headers={"X-Client": "courier-sdk/0.1"},
        timeout=5,
    )
    print(header_resp.json()["headers"]["X-Client"])

    # Step 3: Send a JSON body via POST and inspect the parsed response payload.
    post_resp = requests.post(
        "https://httpbin.org/post",
        json={"awb": "AWB1"},
        timeout=5,
    )
    print(post_resp.json()["json"])


if __name__ == "__main__":
    explore_http_basics()
