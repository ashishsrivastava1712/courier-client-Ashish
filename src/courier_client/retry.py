"""Milestone M7: HTTP Retry Helper with Exponential Backoff and Jitter.

Problem:
    Courier APIs occasionally drop connections, time out, or respond with
    transient HTTP errors (429, 502, 503, 504). Blindly retrying every call
    is dangerous for non-idempotent POST bookings, while retrying without
    backoff/jitter can overload the server.

Approach:
    1. Allow retries for idempotent HTTP methods (GET, PUT, DELETE) and only
       allow POST retries when an ``Idempotency-Key`` header is present.
    2. Attempt up to ``MAX_ATTEMPTS`` (3) times on network timeouts, connection
       errors, or transient status codes (429, 502, 503, 504).
    3. Honor the server's ``Retry-After`` header when provided; otherwise wait
       using base backoff delays (0.5s, 1.0s) multiplied by random jitter (0.8-1.2x).
    4. Accept injectable ``sleep`` and ``random_value`` callables so tests run
       instantly and deterministically without real sleeping.

Author: Ashish Srivastava
Date: 12/12/2026
"""

import random
import time
from collections.abc import Callable
from typing import Any

import requests

# Transient HTTP status codes safe to retry after waiting.
RETRYABLE_STATUS_CODES: set[int] = {429, 502, 503, 504}

# HTTP verbs that are inherently idempotent.
RETRYABLE_METHODS: set[str] = {"GET", "PUT", "DELETE"}

# Total attempts including the initial call (1 initial + 2 retries).
MAX_ATTEMPTS: int = 3

# Base backoff intervals in seconds between failed attempts.
BACKOFF_DELAYS: tuple[float, ...] = (0.5, 1.0)


def is_retryable(method: str, headers: dict[str, str] | None = None) -> bool:
    """Return True when repeating the request is safe against duplicate side effects.

    Args:
        method: HTTP verb such as ``GET`` or ``POST``.
        headers: Optional request headers dictionary.

    Returns:
        ``True`` for GET/PUT/DELETE, or for POST carrying a non-empty ``Idempotency-Key``.
    """
    verb = method.upper()
    if verb in RETRYABLE_METHODS:
        return True

    # POST is only safe to retry if the caller supplies an Idempotency-Key header.
    if verb == "POST":
        hdrs = headers or {}
        return any(
            key.lower() == "idempotency-key" and bool(val)
            for key, val in hdrs.items()
        )

    return False


def get_retry_after(response: requests.Response) -> float | None:
    """Parse the numeric ``Retry-After`` header in seconds, or return None if absent/invalid."""
    raw_value = response.headers.get("Retry-After")
    if raw_value is None:
        return None
    try:
        return max(0.0, float(raw_value))
    except ValueError:
        return None


def request_with_retry(
    request_callable: Callable[..., requests.Response],
    *,
    method: str,
    headers: dict[str, str] | None = None,
    sleep: Callable[[float], None] = time.sleep,
    random_value: Callable[[float, float], float] = random.uniform,
    **request_kwargs: Any,
) -> requests.Response:
    """Execute an HTTP request callable with bounded retries, backoff, and jitter.

    Args:
        request_callable: Function performing the actual HTTP call (e.g. ``session.request``).
        method: HTTP verb for the request.
        headers: Optional per-request headers.
        sleep: Injectable sleep function (defaults to ``time.sleep``).
        random_value: Injectable jitter generator (defaults to ``random.uniform``).
        **request_kwargs: Additional keyword arguments forwarded to ``request_callable``.

    Returns:
        The final ``requests.Response`` received from the server.
    """
    verb = method.upper()
    allow_retry = is_retryable(verb, headers)

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            response = request_callable(
                method=verb,
                headers=headers,
                **request_kwargs,
            )
        except (requests.Timeout, requests.ConnectionError):
            # Re-raise immediately if method is non-retryable or attempts are exhausted.
            if not allow_retry or attempt == MAX_ATTEMPTS:
                raise
            base_delay = BACKOFF_DELAYS[attempt - 1]
            sleep(random_value(base_delay * 0.8, base_delay * 1.2))
            continue

        # Return immediately on success, non-retryable status, or final attempt.
        if (
            response.status_code not in RETRYABLE_STATUS_CODES
            or not allow_retry
            or attempt == MAX_ATTEMPTS
        ):
            return response

        # Prefer server-provided Retry-After; otherwise compute jittered exponential backoff.
        retry_after = get_retry_after(response)
        if retry_after is not None:
            wait_seconds = retry_after
        else:
            base_delay = BACKOFF_DELAYS[attempt - 1]
            wait_seconds = random_value(base_delay * 0.8, base_delay * 1.2)

        sleep(wait_seconds)

    raise RuntimeError("Retry loop terminated without returning a response.")
