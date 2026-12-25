# Clients

There are two clients, and they work the same way:

| Class | Import | Built on |
| --- | --- | --- |
| `Passport` | `from silverpalace import Passport` | `requests.Session` |
| `AsyncPassport` | `from silverpalace import AsyncPassport` | `httpx.AsyncClient` |

Both expose the same methods, parameters and cookie helpers — everything on
`AsyncPassport` is simply a coroutine you call with `await`.

## Creating a client

```python
Passport(
    cookies=None,
    *,
    passport_login=None,
    device_id=None,
    silver_website_session=None,
    app_id="silver",
    lang="en",
    cookie_file=None,
    auto_save_cookies=True,
    timeout=15.0,
    session=None,
)
```

The options you'll actually reach for:

- `passport_login`, `device_id` — the required cookie pair: the browser's
  `passportLogin` and `he_passport_device_id`. `silver_website_session` and `cookies`
  supply the optional or remaining cookies. See [Authentication](authentication.md) for
  how to get them.
- `cookie_file` — a JSON file the cookies are loaded from and saved back to.
- `auto_save_cookies` — save refreshed cookies to `cookie_file` after every request
  (default `True`).
- `lang` — default language for redeem calls (default `"en"`).
- `timeout` — request timeout in seconds (default `15.0`).
- `session` — bring your own `requests.Session` / `httpx.AsyncClient`.
- `app_id` — application ID sent with login calls (default `"silver"`).

Both clients send a desktop browser `User-Agent` by default. When you pass your own
`session`, it is used as-is if it already has a `User-Agent`.

`from_cookie_file()` is a shortcut available on both clients:

```python
client = Passport.from_cookie_file("cookies.json")
client = Passport.from_cookie_file("cookies.json", auto_save_cookies=False, timeout=30.0)
```

## Using a client

The context manager is optional. You can use a client directly right after creating
it, then call `close()` when you're done:

```python
from silverpalace import Passport

client = Passport(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)
print(client.get_roles())
client.close()
```

With a context manager, `close()` runs for you on exit:

```python
from silverpalace import Passport

with Passport(cookie_file="cookies.json") as client:
    for role in client.get_roles():
        print(role.role_name, role.role_uid, role.server_id)
```

`close()` saves the cookies if `auto_save_cookies` is on and `cookie_file` is set, then
closes the session.

For the async client, use `async with` and `await`:

```python
import asyncio

from silverpalace import AsyncPassport


async def main() -> None:
    async with AsyncPassport(cookie_file="cookies.json") as client:
        roles = await client.get_roles()
        token = await client.fetch_current_token()
        print(token.channel_name, roles)


asyncio.run(main())
```

`await client.aclose()` saves cookies and closes the session.

If you keep using an `AsyncPassport` after `aclose()`, a session the client created
itself is recreated automatically on the next call. A session you passed in yourself
(`session=...`) is not recreated — using it after it is closed raises
`RuntimeError`.

## Cookie helpers

Both clients share these methods:

- `set_cookies(cookies=None, *, passport_login=None, device_id=None, silver_website_session=None)`
  — add or update cookies on the session. Setting `device_id` also sets `client.udid`.
  `passportLogin` and `he_passport_device_id` are stored on `login.elementagames.com`,
  replacing any older copy of the same cookie.
- `save_cookies(path=None) -> Path` — write the cookie jar to a JSON file. Uses `path`,
  or `cookie_file` when omitted. Raises `ValueError` if neither is set.
- `load_cookies(path=None)` — read a cookie file (or flat `{name: value}` JSON) and
  apply it.

See [Authentication](authentication.md) for the file format.

## Client attributes

- `client.token` — the last [`TokenInfo`](models-and-errors.md#tokeninfo) from
  `fetch_current_token()`, or `None`.
- `client.udid` — the device ID sent with login calls (from `device_id=` or a
  `he_passport_device_id` cookie). Pass the browser's `he_passport_device_id`; if none
  is supplied a random UUID is used and the service answers `AuthError(1028,
  "PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)")`.
- `client.passport_login` — the current `passportLogin` cookie value, kept in
  sync when cookies are set or refreshed with `update_passport()`.
- `client.lang`, `client.app_id`, `client.timeout`, `client.cookie_file`,
  `client.auto_save_cookies` — the configuration in effect.
- `client.session` — the underlying `requests.Session` / `httpx.AsyncClient`.

## API methods

| Method | Returns | Guide |
| --- | --- | --- |
| `fetch_current_token(...)` | `TokenInfo` | [Refreshing Tokens](api/fetch-current-token.md) |
| `update_passport()` | `str` or `None` | [Refreshing the Login Cookie](authentication.md#refreshing-the-login-cookie) |
| `get_roles(...)` | `list[Role]` | [Listing Characters](api/get-roles.md) |
| `redeem_code(code, ...)` | `ExchangeResult` | [Redeeming a Redeem Code](api/redeem-code.md) |
| `get_gift_history(...)` | `GiftHistoryPage` | [Checking Redeem History](api/get-gift-history.md) |
| `iter_gift_history(...)` | `Iterator[GiftRecord]` | [Checking Redeem History](api/get-gift-history.md) |

On `AsyncPassport` every one of these is a coroutine — call it with `await`.
`iter_gift_history()` is an iterator (use `async for` on `AsyncPassport`); it fetches
pages automatically and yields `GiftRecord` items, stopping after `limit` records if
given.

To target a specific character, pass the `Role` object from `get_roles()` as `role=` —
this is the recommended way, rather than passing `role_id` and `world_id` separately.

Every response model is a Pydantic v2 model: `model_dump()`, `model_dump_json()` and
`model_validate()` work as usual — see [Models & Errors](models-and-errors.md).

## Errors

HTTP failures are not wrapped: both clients call `raise_for_status()` on every
response, so a non-2xx reply raises `requests.HTTPError` (sync) or
`httpx.HTTPStatusError` (async). Errors reported by the service itself are documented
under [Models & Errors](models-and-errors.md#exceptions). A login call with a missing
or mismatched device ID raises `AuthError(1028, "PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)")`.

## A complete async example

```python
import asyncio

from silverpalace import AsyncPassport


async def main() -> None:
    async with AsyncPassport(
        passport_login="YOUR_PASSPORT_LOGIN",
        device_id="YOUR_HE_PASSPORT_DEVICE_ID",
    ) as client:
        roles = await client.get_roles()
        if not roles:
            print("No roles on this account")
            return
        role = roles[0]
        result = await client.redeem_code("YOUR_REDEEM_CODE", role=role)
        print(result.ok, result.code, result.message)
        history = await client.get_gift_history(role=role, page=1)
        print(history.total, history.page, history.limit, len(history.records))


asyncio.run(main())
```
