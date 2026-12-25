# Refreshing Tokens

`fetch_current_token()` turns your `passportLogin` cookie — together with the paired
`he_passport_device_id` (`device_id=`) — into an active game session token. Most of the
time you don't have to call it yourself — `redeem_code()` and `get_gift_history()`
fetch a token automatically when they need one. Call it directly when you want to
refresh the token or look at your session details.

## The basics

```python
from silverpalace import SilverClient

client = SilverClient(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)

token = client.fetch_current_token()
print(token.channel_name)   # usually "official"
print(token.server_id)
print(token.expire_time)
```

`print(token)` shows the full object:

**Example output**

```text
TokenInfo(channel_token='...', hei_token='...', passport_id='123456789', server_id='1000000001', unionid='you@example.com', channel_uid='1000000002', channel_name='official', login_status='...', expire_time=1799999999)
```

The result is a [`TokenInfo`](../models-and-errors.md#tokeninfo) and is also kept on
`client.token`. Calling the method again replaces the cached token with a fresh one.
`TokenInfo` is a Pydantic model, so `token.model_dump()` returns a dict and
`token.model_dump_json()` returns JSON text (both without `raw`).

## Choosing a device ID for one call

Pass `udid=` to use a different device ID just for this call:

```python
token = client.fetch_current_token(udid="ANOTHER_DEVICE_ID")
```

!!! warning "`device_id` is required"
    The device ID must be the browser's `he_passport_device_id` from the same session
    as `passportLogin`. If you don't pass `device_id=` (or a `he_passport_device_id`
    cookie), the client falls back through `client.udid` and the cookie to a random
    UUID for that call — and the service rejects it with
    `AuthError(1028, "PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)")`. Passing a different
    UUID with `udid=` or `device_id=` gives the same error.

When you don't pass `udid=`, the client uses `client.udid` (set with `device_id=` or a
`he_passport_device_id` cookie), then the cookie itself, and finally a random UUID for
that single call.

There are two more optional keyword arguments: `channel_token=` and `hei_token=`.
They are sent only when you provide them.

## Keeping cookies fresh between runs

The server refreshes your cookies on request. With a cookie file, those updated
cookies are saved after every call, so the next run starts from the latest values:

```python
from silverpalace import SilverClient

with SilverClient(cookie_file="cookies.json") as client:
    token = client.fetch_current_token()
    print(token.expire_time)

# cookies.json now holds the refreshed cookies for the next run

with SilverClient(cookie_file="cookies.json") as client:
    token = client.fetch_current_token()   # asks again with the newest cookies
```

## Using the async client

```python
import asyncio

from silverpalace import SilverAsyncClient


async def main() -> None:
    async with SilverAsyncClient.from_cookie_file("cookies.json") as client:
        token = await client.fetch_current_token()
        print(token.channel_name, token.server_id, token.expire_time)


asyncio.run(main())
```

## Catching errors

If the cookies are missing or expired, the request fails with
[`AuthError`](../models-and-errors.md#autherror). The service reports an untrusted or
missing device ID as `code: 1028`
(`PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)`), which becomes
`AuthError(1028, "PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)")` — check `exc.code`.

```python
from silverpalace import AuthError, SilverClient, SilverPalaceError

client = SilverClient(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)

try:
    token = client.fetch_current_token()
except AuthError as exc:
    print("Token request failed:", exc.code, exc.message)   # e.g. 1028 PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)
except SilverPalaceError as exc:
    print("Unexpected error:", exc)
```

A non-2xx HTTP response raises `requests.HTTPError` (or `httpx.HTTPStatusError` with
the async client) instead. See [Models & Errors](../models-and-errors.md#exceptions)
for the full list.

## Next steps

- [Listing Characters](get-roles.md) — see which roles the account has.
- [Redeeming a Gift Code](redeem-code.md) — use the token to redeem a code.
