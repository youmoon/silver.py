# silver.py

Unofficial Python API wrapper for **Silver Palace** (Elementa Games) web endpoints.

!!! warning "Unofficial project"
    silver.py is a community-made library and is not affiliated with, endorsed by, or
    supported by Elementa Games. Use it at your own risk and in line with the game's
    terms of service.

## Features

- **Sync and async clients** — `Passport` (built on `requests`) and
  `AsyncPassport` (built on `httpx`) expose the same methods.
- **Cookie-based sign-in** — reuse the cookies of an already signed-in Elementa web
  session. Cookies the server refreshes stay up to date in the session and, when a
  `cookie_file` is configured, are written back to disk automatically.
- **Game roles and redeem codes** — list the roles linked to your account, enter a
  redeem code and page through redeem history.
- **Pydantic models and a small exception hierarchy** — every response is a Pydantic v2
  `BaseModel` (`model_dump()`, `model_dump_json()`), and all errors sit under
  `SilverPalaceError`.

## Requirements

- Python 3.10 or newer (`requires-python = ">=3.10"`). The repository pins 3.12 in
  `.python-version`.
- Runtime dependencies: `requests>=2.31.0`, `httpx>=0.27.0`, `cryptography>=42.0.0`,
  `pydantic>=2.7.0`.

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
from silverpalace import Passport

client = Passport(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)

print(client.get_roles())
print(client.redeem_code("YOUR_REDEEM_CODE"))
```

Both cookies are required and must come from the same browser session: the
`passportLogin` cookie and its paired `he_passport_device_id` (`device_id=`). Without
the paired device ID the token request fails with
`AuthError(1028, "PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)")`.

With a cookie file, so refreshed cookies are persisted between runs:

```python
from silverpalace import Passport

with Passport.from_cookie_file("cookies.json") as client:
    for role in client.get_roles():
        print(role.role_name, role.role_uid, role.server_id)
```

Async is the same, with `await`:

```python
import asyncio

from silverpalace import AsyncPassport


async def main() -> None:
    async with AsyncPassport.from_cookie_file("cookies.json") as client:
        roles = await client.get_roles()
        print(roles)


asyncio.run(main())
```

## What you can import

| Import | Contents |
| --- | --- |
| `from silverpalace import Passport, AsyncPassport` | Synchronous and asynchronous clients |
| `from silverpalace import APIEnvelope, TokenInfo, Role, GiftRecord, GiftHistoryPage, ExchangeResult` | Response models (Pydantic v2) |
| `from silverpalace import SilverPalaceError, APIError, AuthError, RoleQueryError, ExchangeError, CryptoError` | Exceptions |

The package is `silverpalace` while the project is named `silver.py`:

```python
from silverpalace import Passport  # package import name
```

## Documentation

- [Authentication](authentication.md) — which cookies are needed and how to pass them
  to a client.
- [Clients](client.md) — constructor parameters, lifecycle and cookie helpers for both
  clients.
- Guides:
    - [Refreshing Tokens](api/fetch-current-token.md) — turn your cookies into a game
      session token.
    - [Listing Characters](api/get-roles.md) — see the game roles linked to your
      account.
    - [Redeeming a Redeem Code](api/redeem-code.md) — enter a redeem code.
    - [Checking Redeem History](api/get-gift-history.md) — page through redeem history.
- [Models & Errors](models-and-errors.md) — every model field and the exception
  hierarchy.
