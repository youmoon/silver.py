# Listing Characters

`get_roles()` lists the game roles (characters) linked to your Elementa account. Each
one is a [`Role`](../models-and-errors.md#role) with its name, UID and server.

## The basics

```python
from silverpalace import Passport

client = Passport(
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

It authenticates with the `passportLogin` cookie (pass the paired `device_id=` on the
client too — see [Authentication](../authentication.md)), and the result isn't cached —
calling it again asks the service again. `Role` is a Pydantic model, so
`role.model_dump()` and `role.model_dump_json()` work as on the other models.

An account that has been created but has not launched the game yet has no character:
the service answers with an empty payload, and `get_roles()` returns an empty list
`[]`. In that state `redeem_code()` and `get_gift_history()` raise
`RoleQueryError(None, "No roles found for this account. Launch the game and create a character first.")`.

## Filtering the query

`role_query_scope` defaults to `"ALL"`. Any extra keyword arguments you pass are added
to the query exactly as given — silver.py doesn't validate filter names or values:

```python
roles = client.get_roles(role_query_scope="ALL")
roles = client.get_roles(role_query_scope="ALL", some_filter="value")
```

Only Python-identifier-safe keyword arguments can be passed this way.

## Passing a character straight to redeem_code

Most of the time you need a role only to hand it to another call. Pass the `Role`
object itself with `role=` — this is the recommended way, since `redeem_code()` and
`get_gift_history()` read both `role_uid` and `server_id` from it:

```python
role = client.get_roles()[0]
result = client.redeem_code("YOUR-REDEEM-CODE", role=role)
```

Passing `role_id=role.role_uid, world_id=role.server_id` directly still works too.
Without a role, both calls pick the first role from `get_roles()` on their own.

## Using the async client

```python
import asyncio

from silverpalace import AsyncPassport


async def main() -> None:
    async with AsyncPassport.from_cookie_file("cookies.json") as client:
        roles = await client.get_roles()
        for role in roles:
            print(role.role_name, role.role_uid, role.server_id)


asyncio.run(main())
```

## Catching errors

If the service answers with an error code, [`RoleQueryError`](../models-and-errors.md#rolequeryerror)
is raised:

```python
from silverpalace import RoleQueryError, Passport

client = Passport(
    passport_login="YOUR_PASSPORT_LOGIN",
    device_id="YOUR_HE_PASSPORT_DEVICE_ID",
)

try:
    roles = client.get_roles()
except RoleQueryError as exc:
    print("Role query failed:", exc.code, exc.message)   # e.g. 1028 PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)
```

An `AuthError` with `code: 1028` (`PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)`) appears
when the paired `he_passport_device_id` was not passed as `device_id=` — see
[Authentication](../authentication.md#device-id-udid).

## Next steps

- [Redeeming a Redeem Code](redeem-code.md) — use a role's `role_uid` and `server_id`.
- [Refreshing Tokens](fetch-current-token.md) — check the session the roles come from.
