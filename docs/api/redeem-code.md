# Redeeming a Redeem Code

`redeem_code()` enters a redeem code for one of your game roles. If you don't name a
role, the first one on the account is used.

## The basics

```python
from silverpalace import Passport

client = Passport(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)

result = client.redeem_code("YOUR-REDEEM-CODE")
print(result.ok, result.code, result.message)
```

`print(result)` shows the full `ExchangeResult`. On success:

**Example output (success)**

```text
ExchangeResult(ok=True, code=0, message='Success')
```

On failure:

**Example output (failure)**

```text
ExchangeResult(ok=False, code=1001, message='Invalid redeem code')
```

Leading and trailing spaces in the code are stripped for you. A token is fetched
automatically if you haven't called `fetch_current_token()` yet.

## Checking success and failure

You get back an [`ExchangeResult`](../models-and-errors.md#exchangeresult) with `ok`,
`code`, `message` and the untouched response in `raw`. By default a failed redemption
does **not** raise — check `result.ok`. `ExchangeResult` is a Pydantic model, so
`result.model_dump()` and `result.model_dump_json()` are available as well.

```python
result = client.redeem_code("  YOUR-REDEEM-CODE  ")
if result.ok:
    print("Redeemed:", result.message)
else:
    print(f"Failed ({result.code}): {result.message}")
```

## Raising an exception on failure

Pass `raise_for_code=True` if you'd rather catch a failed redemption:

```python
from silverpalace import ExchangeError, Passport

client = Passport(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)

try:
    result = client.redeem_code("YOUR-REDEEM-CODE", raise_for_code=True)
    print("Redeemed:", result.code)
except ExchangeError as exc:
    print("Failed:", exc.code, exc.message, exc.raw)
```

## Redeeming for a specific character

Pass the [`Role`](../models-and-errors.md#role) object to `role=` when you already have
one — this is the recommended way, since it carries both `role_uid` and `server_id`:

```python
roles = client.get_roles()
result = client.redeem_code("YOUR-REDEEM-CODE", role=roles[0])
```

If you prefer, you can pass `role_id` and `world_id` directly instead:

```python
roles = client.get_roles()
role = roles[0]
result = client.redeem_code(
    "YOUR-REDEEM-CODE", role_id=role.role_uid, world_id=role.server_id,
)
```

You can also write the IDs directly: `client.redeem_code("YOUR-REDEEM-CODE", role_id="ROLE_UID", world_id="SERVER_ID")`.

An explicit `role_id` or `world_id` takes precedence over the matching value from
`role=`. If a value is missing from all of these, the first role from `get_roles()` is
used — passing `role=` skips that extra lookup. When the account has no roles at all,
[`RoleQueryError`](../models-and-errors.md#rolequeryerror) is raised.

## Redeeming several codes

Call it once per code — for example when you have a list from an event:

```python
codes = ["CODE-ONE", "CODE-TWO", "CODE-THREE"]

for code in codes:
    result = client.redeem_code(code)
    print(code, result.ok, result.message)
```

`result.raw` holds the full response if you need more detail than `message`.

## Changing the language

`lang=` picks the language used for the redeem service; it defaults to `client.lang`
(`"en"`). Tracking parameters `utm_source`, `utm_medium` and `utm_campaign` are also
accepted and default to empty strings. For example, `lang="ko"` requests Korean:

```python
result = client.redeem_code("YOUR-REDEEM-CODE", lang="ko")
```

## Using the async client

```python
import asyncio

from silverpalace import AsyncPassport


async def main() -> None:
    async with AsyncPassport.from_cookie_file("cookies.json") as client:
        result = await client.redeem_code("YOUR-REDEEM-CODE")
        print(result.ok, result.code, result.message)


asyncio.run(main())
```

## Catching errors

```python
from silverpalace import AuthError, ExchangeError, RoleQueryError, Passport

client = Passport(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)

try:
    result = client.redeem_code("YOUR-REDEEM-CODE", raise_for_code=True)
except RoleQueryError as exc:
    print("No characters on this account:", exc.message)
except ExchangeError as exc:
    print("Code rejected:", exc.code, exc.message)
except AuthError as exc:
    print("Cookies are not valid:", exc.code, exc.message)   # 1028 = PASSPORT_DEVICE_NOT_TRUSTED_ERROR
```

An `AuthError` with `code: 1028` (`PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)`) means the
token request was sent without the paired browser `he_passport_device_id` (or with a
different UUID) — pass it as `device_id=`. A `RoleQueryError` with `exc.code is None`
means the account has no character yet: launch the game first.

A non-2xx HTTP response raises `requests.HTTPError` (or `httpx.HTTPStatusError` with
the async client). See [Models & Errors](../models-and-errors.md#exceptions) for the
full list.

## Next steps

- [Checking Redeem History](get-gift-history.md) — see what has been redeemed.
- [Listing Characters](get-roles.md) — look up `role_uid` and `server_id` values.
