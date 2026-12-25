"""Silver Palace (Elementa Games) unofficial Python API wrapper."""

from .async_client import SilverAsyncClient
from .client import SilverClient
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
    APIEnvelope,
    ExchangeResult,
    GiftHistoryPage,
    GiftRecord,
    Role,
    TokenInfo,
)

__all__ = [
    "SilverClient",
    "SilverAsyncClient",
    "EncryptedEnvelope",
    "DEFAULT_SERVER_PUBLIC_KEY_B64",
    "encrypt_payload",
    "decrypt_response",
    "APIEnvelope",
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
