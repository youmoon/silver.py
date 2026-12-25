# Checking Redeem History

`get_gift_history()` shows the redeem codes that have been used, one page at a time.
Each entry is a [`GiftRecord`](../models-and-errors.md#giftrecord) with the code and
when it was used.

## The basics

```python
from silverpalace import Passport

client = Passport(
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

Pass the [`Role`](../models-and-errors.md#role) object to `role=` when you already have
one — this is the recommended way:

```python
roles = client.get_roles()
role = roles[0]
page = client.get_gift_history(role=role)
```

If you prefer, you can pass `role_id` and `world_id` directly instead:

```python
page = client.get_gift_history(
    role_id=role.role_uid, world_id=role.server_id,
)
```

An explicit `role_id` or `world_id` takes precedence over the matching value from
`role=`. When you pass `role_id` (or `role=`) yourself, roles are not looked up —
`role=` also saves you the `get_roles()` call. `world_id` is sent only if you include
it (or `role=` supplies it).

## Iterating over the history

`iter_gift_history()` fetches the pages for you and yields one
[`GiftRecord`](../models-and-errors.md#giftrecord) at a time, starting from page 1.
It stops after `limit` records or when the service has no more records:

```python
roles = client.get_roles()
role = roles[0]

for record in client.iter_gift_history(role=role, limit=25):
    print(record.id, record.code, record.created_at)
```

Want a plain list instead of a loop? `list(client.iter_gift_history(role=role, limit=25))`
collects the same records. A `limit` of 0 sends no request. With the async client, use
`async for`:

```python
async for record in client.iter_gift_history(role=role, limit=25):
    print(record.id, record.code, record.created_at)

recent = [r async for r in client.iter_gift_history(role=role, limit=25)]
```

Leave `limit` out to fetch the whole history. The manual `page=` loop below still
works when you want to control each page yourself.

## Fetching the next page

`page` starts at `1`. Ask for the next page by number:

```python
page = client.get_gift_history(role=role, page=2)
print(len(page.records))
```

Or walk through every page until the total is reached:

```python
page_number = 1
while True:
    page = client.get_gift_history(role=role, page=page_number)
    for record in page.records:
        print(record.id, record.code, record.created_at)
    if page_number * page.limit >= page.total:
        break
    page_number += 1
```

## Changing the language

`lang=` sets the language used for the redeem service. It defaults to `client.lang`
(`"en"`). For example, `lang="ko"` requests Korean:

```python
page = client.get_gift_history(lang="ko")
```

## Using the async client

```python
import asyncio

from silverpalace import AsyncPassport


async def main() -> None:
    async with AsyncPassport.from_cookie_file("cookies.json") as client:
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
from silverpalace import AuthError, ExchangeError, RoleQueryError, Passport

client = Passport(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)

try:
    page = client.get_gift_history()
except RoleQueryError as exc:
    print("No characters on this account:", exc.message)
except ExchangeError as exc:
    print("Redeem history failed:", exc.code, exc.message)
except AuthError as exc:
    print("Token request failed:", exc.code, exc.message)   # 1028 = PASSPORT_DEVICE_NOT_TRUSTED_ERROR
```

When the service reports no character yet, `exc.code` is `None` and `exc.message` is
`"No roles found for this account. Launch the game and create a character first."`. An
`AuthError` with `code: 1028` (`PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)`) means the
paired browser `he_passport_device_id` was not passed as `device_id=`.

## Next steps

- [Redeeming a Redeem Code](redeem-code.md) — enter a new redeem code.
- [Listing Characters](get-roles.md) — look up `role_uid` and `server_id` values.
