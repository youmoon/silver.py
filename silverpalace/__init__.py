"""Silver Palace (Elementa Games) unofficial Python API wrapper."""

from .async_client import AsyncClient
from .client import Client
from .crypto import (
    DEFAULT_SERVER_PUBLIC_KEY_B64,
    EncryptedEnvelope,
    decrypt_response,
    encrypt_payload,
)
from .errors import (
    APIError,
    AuthError,
    CryptoError,
    ExchangeError,
    RoleQueryError,
    SilverPalaceError,
)
from .models import (
    ExchangeResult,
    GiftHistoryPage,
    GiftRecord,
    Role,
    TokenInfo,
)

__all__ = [
    "Client",
    "AsyncClient",
    "EncryptedEnvelope",
    "DEFAULT_SERVER_PUBLIC_KEY_B64",
    "encrypt_payload",
    "decrypt_response",
    "TokenInfo",
    "Role",
    "GiftRecord",
    "GiftHistoryPage",
    "ExchangeResult",
    "SilverPalaceError",
    "CryptoError",
    "APIError",
    "AuthError",
    "RoleQueryError",
    "ExchangeError",
]
