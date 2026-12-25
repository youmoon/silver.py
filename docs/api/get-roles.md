# Listing Characters

`get_roles()` lists the game roles (characters) linked to your Elementa account. Each
one is a [`Role`](../models-and-errors.md#role) with its name, UID and server.

## The basics

```python
from silverpalace import SilverClient

client = SilverClient(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)

roles = client.get_roles()
for role in roles:
    print(role.role_name, role.role_uid, role.server_id, role.server_name)
```

`print(roles)` shows the full list of `Role` objects:

**Example output**

```text
[Role(role_uid='1000000001', server_id='1000000001', role_name='Detective', server_name='Example Server', app_id='silver', app_name='Silver Palace', channel_name='official', server_type='normal', binding_type='passport', role_status=1, bind_at=1700000000000, updated_at=1700000000000)]
```

It only needs the `passportLogin` cookie, and the result isn't cached — calling it
again asks the service again. An account with no roles returns an empty list.

## Filtering the query

`role_query_scope` defaults to `"ALL"`. Any extra keyword arguments you pass are added
to the query exactly as given — silver.py doesn't validate filter names or values:

```python
roles = client.get_roles(role_query_scope="ALL")
roles = client.get_roles(role_query_scope="ALL", some_filter="value")
```

Only Python-identifier-safe keyword arguments can be passed this way.

## Passing a character straight to redeem_code

Most of the time you need a role only to give its UID and server ID to another call.
`redeem_code()` and `get_gift_history()` pick the first role on their own, but you can
be explicit:

```python
role = client.get_roles()[0]
result = client.redeem_code(
    "YOUR-GIFT-CODE", role_id=role.role_uid, world_id=role.server_id,
)
```

## Using the async client

```python
import asyncio

from silverpalace import SilverAsyncClient


async def main() -> None:
    async with SilverAsyncClient.from_cookie_file("cookies.json") as client:
        roles = await client.get_roles()
        for role in roles:
            print(role.role_name, role.role_uid, role.server_id)


asyncio.run(main())
```

## Catching errors

If the service answers with an error code, [`RoleQueryError`](../models-and-errors.md#rolequeryerror)
is raised:

```python
from silverpalace import RoleQueryError, SilverClient

client = SilverClient(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)

try:
    roles = client.get_roles()
except RoleQueryError as exc:
    print("Role query failed:", exc.code, exc.message)
```

## Next steps

- [Redeeming a Gift Code](redeem-code.md) — use a role's `role_uid` and `server_id`.
- [Refreshing Tokens](fetch-current-token.md) — check the session the roles come from.
