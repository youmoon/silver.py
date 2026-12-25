# Sync & Async Clients

Two public clients cover the API:

| Class | Module | Transport | Lifecycle methods |
| --- | --- | --- | --- |
| `SilverClient` | `silverpalace.client` | `requests.Session` | context manager, `close()` |
| `SilverAsyncClient` | `silverpalace.async_client` | `httpx.AsyncClient` | async context manager, `await aclose()` |

Both inherit from the transport-agnostic `_BaseSilverClient` in
`silverpalace._base`, so cookies, headers, payloads, response parsing and method
signatures are identical; only the transport and `async`/`await` differ.

## Constructor

```python
SilverClient(
    cookies=None,
    *,
    passport_login=None,
    device_id=None,
    silver_website_session=None,
    app_id="silver",
    dc_app_id="sdk_jssdken_prod",
    lang="ko",
    server_public_key_b64=DEFAULT_SERVER_PUBLIC_KEY_B64,
    cookie_file=None,
    auto_save_cookies=True,
    timeout=15.0,
    session=None,          # requests.Session (silver) / httpx.AsyncClient (async)
)
```

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `cookies` | `Mapping[str, str] \| None` | `None` | Cookie name → value pairs set on the session. Empty values are skipped. |
| `passport_login` | `str \| None` | `None` | Sets the `passportLogin` cookie. |
| `device_id` | `str \| None` | `None` | Sets the `he_passport_device_id` cookie and `self.udid`. |
| `silver_website_session` | `str \| None` | `None` | Sets the `silver_website_session` cookie. |
| `app_id` | `str` | `"silver"` | `appId` field sent in the `fetchCurrentToken` payload. |
| `dc_app_id` | `str` | `"sdk_jssdken_prod"` | `Lys-DcAppId` header sent on `passport/role/query`. |
| `lang` | `str` | `"ko"` | Default language for the gift exchange/history payloads. |
| `server_public_key_b64` | `str` | `DEFAULT_SERVER_PUBLIC_KEY_B64` | Elementa server P-256 public key used for the ECDH handshake. |
| `cookie_file` | `str \| Path \| None` | `None` | JSON cookie jar. Loaded at construction if it exists and saved after each request. |
| `auto_save_cookies` | `bool` | `True` | Whether to persist the jar to `cookie_file` automatically. |
| `timeout` | `float` | `15.0` | Request timeout in seconds. |
| `session` | transport session `\| None` | `None` | Bring your own `requests.Session` / `httpx.AsyncClient`. |

`SilverClient` sets a desktop Chrome `User-Agent` on the session with
`headers.setdefault("User-Agent", DEFAULT_USER_AGENT)` if none is set.
`SilverAsyncClient` creates an `httpx.AsyncClient(headers={"User-Agent": DEFAULT_USER_AGENT}, timeout=timeout)`
when no session is supplied; if you pass your own session it applies that default user
agent via `setdefault`. Either way, every request passes `client.timeout` explicitly.

`cookie_file` is stored as a `pathlib.Path` (or `None`). `from_cookie_file()` is a
classmethod available on both clients:

```python
client = SilverClient.from_cookie_file("cookies.json")
client = SilverClient.from_cookie_file("cookies.json", auto_save_cookies=False, timeout=30.0)
```

It is equivalent to `cls(cookie_file=path, auto_save_cookies=auto_save_cookies, **kwargs)`.

## Instance attributes

| Attribute | Type | Notes |
| --- | --- | --- |
| `session` | `requests.Session` / `httpx.AsyncClient` | Underlying transport. |
| `session_id` | `str` | UUID generated per client, sent as `Lys-SessionId`. |
| `udid` | `str \| None` | Device ID, set by `device_id=` or a `he_passport_device_id` cookie. |
| `token` | `TokenInfo \| None` | Cached result of `fetch_current_token()`. |
| `app_id`, `dc_app_id`, `lang`, `server_public_key_b64` | `str` | Effective configuration values. |
| `cookie_file` | `Path \| None` | Cookie jar path, if configured. |
| `auto_save_cookies` | `bool` | Auto-persistence flag. |
| `timeout` | `float` | Timeout in seconds. |

## Lifecycle

### Sync (`SilverClient`)

The context manager is optional: pass cookies to `__init__` and call methods right
away, then call `close()` when you are done.

```python
from silverpalace import SilverClient

client = SilverClient(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)
print(client.get_roles())
client.close()
```

Or with a context manager, which calls `close()` on exit:

```python
from silverpalace import SilverClient

with SilverClient(cookie_file="cookies.json") as client:
    for role in client.get_roles():
        print(role.role_name, role.role_uid, role.server_id)
```

`close()` saves cookies if `auto_save_cookies` is on and `cookie_file` is set, then
closes the `requests.Session`.

### Async (`SilverAsyncClient`)

```python
import asyncio

from silverpalace import SilverAsyncClient


async def main() -> None:
    async with SilverAsyncClient(cookie_file="cookies.json") as client:
        roles = await client.get_roles()
        token = await client.fetch_current_token()
        print(token.channel_name, roles)


asyncio.run(main())
```

`await aclose()` saves cookies if configured and closes the transport.

**Closed-session behavior.** `SilverAsyncClient` remembers whether it created the
`httpx.AsyncClient` itself:

- A session it created that was closed by `aclose()` is recreated transparently on the
  next request, with its cookies copied over.
- A caller-supplied session (`session=...`) that is closed raises
  `RuntimeError("The provided httpx.AsyncClient session is closed; pass an open session or create a new client")`.

`SilverClient` and `SilverAsyncClient` are both usable directly after construction
without a `with` block.

## Cookie helpers (shared)

Both clients expose the same cookie methods from `_BaseSilverClient`:

| Method | Description |
| --- | --- |
| `set_cookies(cookies=None, *, passport_login=None, device_id=None, silver_website_session=None)` | Adds or updates cookies on the session. Domains follow `cookie_domain(name)`. Setting `device_id` also sets `self.udid`. |
| `save_cookies(path=None) -> Path` | Writes the jar as a JSON array of `{name, value, domain, path, expires, secure}`. Uses `path`, or `cookie_file` when omitted; creates parent directories. Raises `ValueError` if neither is available. |
| `load_cookies(path=None)` | Reads a file written by `save_cookies()` or a flat `{name: value}` JSON object and applies it. |

See [Authentication & Cookies](authentication.md) for the file format and persistence
details.

## API methods (shared signatures)

| Method | Returns | Summary |
| --- | --- | --- |
| `fetch_current_token(*, channel_token=None, hei_token=None, udid=None)` | `TokenInfo` | Exchange/refresh `passportLogin` for active game tokens. |
| `get_roles(*, role_query_scope="ALL", **filters)` | `list[Role]` | Query characters linked to the Elementa account. |
| `redeem_code(code, *, role_id=None, world_id=None, lang=None, utm_source="", utm_medium="", utm_campaign="", raise_for_code=False)` | `ExchangeResult` | Redeem a gift code. |
| `get_gift_history(*, role_id=None, world_id=None, page=1, lang=None)` | `GiftHistoryPage` | Fetch redeemed gift history. |

On `SilverAsyncClient` every one of these is a coroutine: call it with `await`.
Full parameter tables, payloads, return values and errors are on the
[API Features](features.md) page.

## Transport-level errors

Both clients call `raise_for_status()` on every HTTP response, so transport failures
surface as `requests.HTTPError` (sync) or `httpx.HTTPStatusError` (async); they are not
wrapped in `SilverPalaceError`. Library-specific failures are documented under
[Models & Errors](models-and-errors.md#exceptions).

## Async parity example

```python
import asyncio

from silverpalace import SilverAsyncClient


async def main() -> None:
    async with SilverAsyncClient(
        passport_login="YOUR_PASSPORT_LOGIN",
        device_id="YOUR_HE_PASSPORT_DEVICE_ID",
    ) as client:
        roles = await client.get_roles()
        if not roles:
            print("No roles on this account")
            return
        role = roles[0]
        result = await client.redeem_code(
            "YOUR_GIFT_CODE", role_id=role.role_uid, world_id=role.server_id,
        )
        print(result.ok, result.code, result.message)
        history = await client.get_gift_history(
            role_id=role.role_uid, world_id=role.server_id, page=1,
        )
        print(history.total, history.page, history.limit, len(history.records))


asyncio.run(main())
```
