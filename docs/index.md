# silver.py

Unofficial Python API wrapper for **Silver Palace** (Elementa Games) web endpoints.

!!! warning "Unofficial project"
    silver.py is a community-made library and is not affiliated with, endorsed by, or
    supported by Elementa Games. Use it at your own risk and in line with the game's
    terms of service.

## Features

- **Sync and async clients** — `SilverClient` (built on `requests`) and
  `SilverAsyncClient` (built on `httpx`) expose the same methods and share one core
  implementation in `silverpalace._base`.
- **Automatic cookie handling** — sliding `Set-Cookie` updates (especially
  `passportLogin` on `login.elementagames.com`) stay in the session and, when a
  `cookie_file` is configured, are written back to disk after every request.
- **Encrypted transport** — login/passport calls use the same ECDH (P-256) + SHA-256 +
  AES-256-GCM envelope as Elementa's web SDK.
- **Gift codes** — redeem a code and page through gift history for a game role.
- **Typed models and a small exception hierarchy** rooted at `SilverPalaceError`.

## Requirements

- Python 3.10 or newer (`requires-python = ">=3.10"`). The repository pins 3.12 in
  `.python-version`.
- Runtime dependencies: `requests>=2.31.0`, `httpx>=0.27.0`, `cryptography>=42.0.0`.

## Installation

The project is managed with [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/youmoon/silver.py.git
cd silver.py
uv sync
```

The documentation toolchain (MkDocs Material) lives in the optional `docs` dependency
group:

```bash
uv sync --group docs
```

## Quick start

```python
from silverpalace import SilverClient

client = SilverClient(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)

print(client.get_roles())
print(client.redeem_code("YOUR_GIFT_CODE"))
```

With a cookie file, so refreshed cookies are persisted between runs:

```python
from silverpalace import SilverClient

with SilverClient.from_cookie_file("cookies.json") as client:
    for role in client.get_roles():
        print(role.role_name, role.role_uid, role.server_id)
```

Async is the same, with `await`:

```python
import asyncio

from silverpalace import SilverAsyncClient


async def main() -> None:
    async with SilverAsyncClient.from_cookie_file("cookies.json") as client:
        roles = await client.get_roles()
        print(roles)


asyncio.run(main())
```

## What's in the package

| Module | Contents |
| --- | --- |
| `silverpalace.client` | `SilverClient` — synchronous client backed by `requests` |
| `silverpalace.async_client` | `SilverAsyncClient` — asynchronous client backed by `httpx` |
| `silverpalace._base` | Shared core: constants, cookie helpers, payload builders, response parsers |
| `silverpalace.crypto` | ECDH P-256 + SHA-256 + AES-256-GCM wire codec |
| `silverpalace.models` | `TokenInfo`, `Role`, `GiftRecord`, `GiftHistoryPage`, `ExchangeResult` |
| `silverpalace.errors` | `SilverPalaceError`, `CryptoError`, `APIError`, `AuthError`, `RoleQueryError`, `ExchangeError` |

The package is `silverpalace` while the project is named `silver.py`:

```python
from silverpalace import SilverClient  # package import name
```

## Documentation

- [Authentication & Cookies](authentication.md) — which cookies are needed and how they
  are stored and refreshed.
- [Sync & Async Clients](client.md) — constructor parameters, lifecycle and cookie
  helpers for both clients.
- [API Features](features.md) — `fetch_current_token`, `get_roles`, `redeem_code` and
  `get_gift_history` in detail.
- [Encryption](encryption.md) — the ECDH + AES-GCM protocol and the functions that
  implement it.
- [Models & Errors](models-and-errors.md) — every dataclass field and the exception
  hierarchy.
