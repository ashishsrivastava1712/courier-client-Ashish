"""Automated unit tests for M2 - Authenticated FastShip Session Client.

Author: Ashish Srivastava
Date: 10/12/2026
"""

import pytest

from courier_client import FastShipClient


def test_client_initializes_with_explicit_token() -> None:
    """Client sets default base URL and Bearer header from explicit token."""
    with FastShipClient(token="sample_token") as client:
        assert client.base_url == "https://api.fastship.example/v1"
        assert client.session.headers["Authorization"] == "Bearer sample_token"


def test_client_reads_token_from_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """from_env() reads FASTSHIP_TOKEN from environment variables."""
    monkeypatch.setenv("FASTSHIP_TOKEN", "env_secret_token")
    with FastShipClient.from_env() as client:
        assert client.session.headers["Authorization"] == "Bearer env_secret_token"


def test_client_fails_when_token_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    """Missing token raises ValueError immediately during initialization."""
    monkeypatch.delenv("FASTSHIP_TOKEN", raising=False)
    with pytest.raises(ValueError, match="FASTSHIP_TOKEN is required"):
        FastShipClient()


def test_client_sets_default_headers() -> None:
    """Session includes JSON Accept header and courier-client User-Agent."""
    with FastShipClient(token="sample_token") as client:
        assert client.session.headers["Accept"] == "application/json"
        assert client.session.headers["User-Agent"] == "courier-client/0.1.0"


def test_client_uses_default_timeout() -> None:
    """Client applies the standard (3.05, 10) connect/read timeout tuple."""
    with FastShipClient(token="sample_token") as client:
        assert client.timeout == (3.05, 10)
