# Checking Gift History

`get_gift_history()` shows the gift codes that have been redeemed, one page at a time.
Each entry is a [`GiftRecord`](../models-and-errors.md#giftrecord) with the code and
when it was used.

## The basics

```python
from silverpalace import SilverClient

client = SilverClient(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)

page = client.get_gift_history()
print(f"page {page.page} / total {page.total} / limit {page.limit}")
for record in page.records:
    print(record.id, record.code, record.created_at)
```

`print(page)` shows the full `GiftHistoryPage`:

**Example output**

```text
GiftHistoryPage(records=[GiftRecord(id=123, code='SAMPLECODE', role_id='1000000001', world_id='1000000001', created_at='2026-01-01 12:00:00')], total=1, page=1, limit=10)
```

The result is a [`GiftHistoryPage`](../models-and-errors.md#gifthistorypage) with
`records`, `total`, `page` and `limit`. Without any arguments it uses the first role on
the account and the first page. Both models are Pydantic models, so
`page.model_dump()` and `page.model_dump_json()` work (records included).

## Viewing another character or server

Pass `role_id` and `world_id` to look at a specific character:

```python
roles = client.get_roles()
role = roles[0]
page = client.get_gift_history(role_id=role.role_uid, world_id=role.server_id)
```

When you pass `role_id` yourself, roles are not looked up. `world_id` is sent only if
you include it.

## Fetching the next page

`page` starts at `1`. Ask for the next page by number:

```python
page = client.get_gift_history(
    role_id=role.role_uid, world_id=role.server_id, page=2,
)
print(len(page.records))
```

Or walk through every page until the total is reached:

```python
page_number = 1
while True:
    page = client.get_gift_history(
        role_id=role.role_uid, world_id=role.server_id, page=page_number,
    )
    for record in page.records:
        print(record.id, record.code, record.created_at)
    if page_number * page.limit >= page.total:
        break
    page_number += 1
```

## Changing the language

`lang=` sets the language used for the gift service. It defaults to `client.lang`
(`"ko"`):

```python
page = client.get_gift_history(lang="en")
```

## Using the async client

```python
import asyncio

from silverpalace import SilverAsyncClient


async def main() -> None:
    async with SilverAsyncClient.from_cookie_file("cookies.json") as client:
        page = await client.get_gift_history()
        for record in page.records:
            print(record.id, record.code, record.created_at)


asyncio.run(main())
```

## Catching errors

Unlike `redeem_code()`, this call always raises
[`ExchangeError`](../models-and-errors.md#exchangeerror) when the service reports a
non-zero code:

```python
from silverpalace import AuthError, ExchangeError, RoleQueryError, SilverClient

client = SilverClient(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)

try:
    page = client.get_gift_history()
except RoleQueryError as exc:
    print("No characters on this account:", exc.message)
except ExchangeError as exc:
    print("Gift history failed:", exc.code, exc.message)
except AuthError as exc:
    print("Token request failed:", exc.code, exc.message)   # 1028 = PASSPORT_DEVICE_NOT_TRUSTED_ERROR
```

When the service reports no character yet, `exc.code` is `None` and `exc.message` is
`"No roles found for this account. Launch the game and create a character first."`. An
`AuthError` with `code: 1028` (`PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)`) means the
paired browser `he_passport_device_id` was not passed as `device_id=`.

## Next steps

- [Redeeming a Gift Code](redeem-code.md) — redeem a new code.
- [Listing Characters](get-roles.md) — look up `role_uid` and `server_id` values.
