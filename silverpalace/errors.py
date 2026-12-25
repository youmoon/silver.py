"""Exceptions for the Silver Palace API wrapper."""

from __future__ import annotations

from typing import Any


class SilverPalaceError(Exception):
    """Base exception for all wrapper errors."""


class CryptoError(SilverPalaceError):
    """Raised when ECDH / AES-GCM encryption or decryption fails."""


class APIError(SilverPalaceError):
    """Raised when a remote API endpoint returns a non-zero error code."""

    def __init__(
        self,
        code: int | str | None,
        message: str = "",
        raw: Any = None,
    ) -> None:
        self.code = code
        self.message = message
        self.raw = raw
        detail = f"[{code}] {message}" if code is not None else message
        super().__init__(detail or "Unknown API error")


class AuthError(APIError):
    """Raised when authentication/token validation fails."""


class RoleQueryError(APIError):
    """Raised when querying game roles fails."""


class ExchangeError(APIError):
    """Raised when redeeming a gift code fails."""
