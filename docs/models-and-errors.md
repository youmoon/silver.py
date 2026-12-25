# Models & Errors

Responses come back as [Pydantic v2](https://docs.pydantic.dev/) `BaseModel` objects.
Fields are written in snake_case and each one maps to the service's camelCase key
through a Pydantic alias (`channel_token` ↔ `channelToken`). Both spellings are
accepted (`populate_by_name=True`), unknown keys from the service are kept
(`extra="allow"`), and every model also stores the untouched response dict in a `raw`
field that is excluded from `repr()` and `model_dump()`.

Because they are ordinary Pydantic models, `model_dump()`, `model_dump_json()` and
`model_validate()` work as usual:

```python
role = client.get_roles()[0]
role.model_dump()["role_name"]          # 'Detective'
role.model_dump_json()                  # JSON text, without raw
Role.model_validate({"roleUid": "1000000001", "serverId": "1000000001"})
```

## Public exports

`from silverpalace import ...` exposes:

- Clients: `SilverClient`, `SilverAsyncClient`
- Models: `APIEnvelope`, `TokenInfo`, `Role`, `GiftRecord`, `GiftHistoryPage`, `ExchangeResult`
- Errors: `SilverPalaceError`, `CryptoError`, `APIError`, `AuthError`, `RoleQueryError`, `ExchangeError`

## Models

### APIEnvelope {: #apienvelope }

Plain JSON envelope that the service wraps around every encrypted login API response.

| Field | Type | Default | Notes |
| --- | --- | --- | --- |
| `code` | `int` | *(required)* | `0` on success; e.g. `1028` for an untrusted device |
| `message` | `str` | `""` | Service message, e.g. `PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)` |
| `data` | `Any` | `None` | On success, the Base64 AES-GCM ciphertext silver.py decrypts; `null` on failure |

A non-zero `code` (such as `1028`) is handed to the matching exception
(`AuthError` / `RoleQueryError`) without attempting decryption.

### TokenInfo {: #tokeninfo }

Session token information returned by [`fetch_current_token`](api/fetch-current-token.md).

| Field | Type | Default | Notes |
| --- | --- | --- | --- |
| `channel_token` | `str` | *(required)* | `channelToken` (stringified, `""` if missing) |
| `hei_token` | `str` | *(required)* | `heiToken` (stringified, `""` if missing) |
| `passport_id` | `str \| int \| None` | `None` | `passportId` |
| `server_id` | `str \| None` | `None` | `serverId`, stringified when present |
| `unionid` | `str \| None` | `None` | `unionid` |
| `channel_uid` | `str \| None` | `None` | `channelUid` |
| `channel_name` | `str` | `"official"` | `channelName`, or `"official"` when empty/missing |
| `login_status` | `str \| None` | `None` | `loginStatus` |
| `expire_time` | `int \| None` | `None` | `expireTime` |
| `raw` | `dict[str, Any]` | `{}` (`repr=False`, excluded from `model_dump()`) | Original response dict |

### Role {: #role }

Game character/role information returned by [`get_roles`](api/get-roles.md).

| Field | Type | Default | Notes |
| --- | --- | --- | --- |
| `role_uid` | `str` | *(required)* | `roleUid` (stringified, `""` if missing) |
| `server_id` | `str` | *(required)* | `serverId` (stringified, `""` if missing) |
| `role_name` | `str` | `""` | `roleName` |
| `server_name` | `str` | `""` | `serverName` |
| `app_id` | `str` | `"silver"` | `appId` (defaults to `"silver"` when missing) |
| `app_name` | `str` | `""` | `appName` |
| `channel_name` | `str` | `"official"` | `channelName`, or `"official"` when empty/missing |
| `server_type` | `str` | `""` | `serverType` |
| `binding_type` | `str` | `""` | `bindingType` |
| `role_status` | `int \| None` | `None` | `roleStatus` |
| `bind_at` | `int \| None` | `None` | `bindAt` |
| `updated_at` | `int \| None` | `None` | `updatedAt` |
| `raw` | `dict[str, Any]` | `{}` (`repr=False`, excluded from `model_dump()`) | Original role dict |

### GiftRecord {: #giftrecord }

A single redeemed gift from [`get_gift_history`](api/get-gift-history.md).

| Field | Type | Default | Notes |
| --- | --- | --- | --- |
| `id` | `int` | *(required)* | `id`, cast with `int(...)` (missing → `0`) |
| `code` | `str` | *(required)* | `code` |
| `role_id` | `str` | *(required)* | `roleId` |
| `world_id` | `str` | *(required)* | `worldId` |
| `created_at` | `str` | *(required)* | `createdAt` |
| `raw` | `dict[str, Any]` | `{}` (`repr=False`, excluded from `model_dump()`) | Original record dict |

### GiftHistoryPage {: #gifthistorypage }

Paginated result returned by [`get_gift_history`](api/get-gift-history.md).

| Field | Type | Default | Notes |
| --- | --- | --- | --- |
| `records` | `list[GiftRecord]` | *(required)* | One `GiftRecord` per entry in the list |
| `total` | `int` | *(required)* | Total number of gifts; falls back to `len(records)` |
| `page` | `int` | *(required)* | Current page; falls back to the `page` you asked for |
| `limit` | `int` | `10` | Items per page; falls back to `10` |

### ExchangeResult {: #exchangeresult }

Result returned by [`redeem_code`](api/redeem-code.md).

| Field | Type | Default | Notes |
| --- | --- | --- | --- |
| `ok` | `bool` | *(required)* | `True` when the response `code == 0` |
| `code` | `int` | *(required)* | Response code as `int` (missing → `-1`) |
| `message` | `str` | *(required)* | Response `desc` text |
| `raw` | `dict[str, Any]` | `{}` (`repr=False`, excluded from `model_dump()`) | Full decoded response |

`redeem_code` returns this even on failure unless `raise_for_code=True`.

## Exceptions {: #exceptions }

```
SilverPalaceError (Exception)
├── CryptoError
└── APIError
    ├── AuthError
    ├── RoleQueryError
    └── ExchangeError
```

### SilverPalaceError {: #silverpalaceerror }

Base class for every wrapper error. Catching it handles both decoding and API
failures. Available from `silverpalace.errors` and the package root.

### CryptoError {: #cryptoerror }

Raised when a response from the service cannot be decoded. You normally don't need to
handle it specially — catching `SilverPalaceError` covers it.

### APIError {: #apierror }

```python
class APIError(SilverPalaceError):
    def __init__(self, code: int | str | None, message: str = "", raw: Any = None) -> None
```

| Attribute | Type | Description |
| --- | --- | --- |
| `code` | `int \| str \| None` | API error code (`None` when there is no code, e.g. no roles found) |
| `message` | `str` | Human-readable message from the service (or a default) |
| `raw` | `Any` | Raw response dict, when available |

The string form is `f"[{code}] {message}"` when `code` is not `None`, otherwise just
`message`; if both are empty it becomes `"Unknown API error"`.

### AuthError {: #autherror }

`APIError` subclass raised by `fetch_current_token()` when the service rejects the
request. Default message: `"fetchCurrentToken failed"`.

The service answers an untrusted device with `code: 1028` and
`PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)`. silver.py returns that envelope untouched
(no decryption attempt) and raises
`AuthError(1028, "PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)")`. This happens when
`device_id` is missing or is a different UUID than the browser's
`he_passport_device_id` that owns `passportLogin` — pass the paired device ID.

### RoleQueryError {: #rolequeryerror }

`APIError` subclass raised by `get_roles()` when the service answers with an error
(default message `"Failed to query roles"`). An account that was created without
launching the game answers with an empty payload; `get_roles()` returns `[]` for
that. `redeem_code()` and `get_gift_history()` need a role for automatic selection,
so they raise
`RoleQueryError(None, "No roles found for this account. Launch the game and create a character first.")`
in that case.

### ExchangeError {: #exchangeerror }

`APIError` subclass raised when a gift call reports a non-zero code:

- `get_gift_history()` raises it on any non-zero code;
- `redeem_code()` raises it only when `raise_for_code=True`.

`code` and `message` come from the service response.

### Where each error comes from {: #error-sources }

| Exception | Raised by |
| --- | --- |
| `CryptoError` | Any call that receives a response it cannot decode |
| `AuthError` | `fetch_current_token` (request rejected, e.g. `1028` `PASSPORT_DEVICE_NOT_TRUSTED_ERROR`) |
| `RoleQueryError` | `get_roles` (request rejected); `redeem_code` / `get_gift_history` (no roles) |
| `ExchangeError` | `get_gift_history` (any non-zero code); `redeem_code` (non-zero code with `raise_for_code=True`) |

HTTP-level failures are **not** wrapped: both clients call `raise_for_status()`, so
`requests.HTTPError` (sync) or `httpx.HTTPStatusError` (async) propagates directly.

## Full example

```python
from silverpalace import (
    AuthError,
    CryptoError,
    ExchangeError,
    RoleQueryError,
    SilverClient,
    SilverPalaceError,
)

client = SilverClient(passport_login="YOUR_PASSPORT_LOGIN", device_id="YOUR_DEVICE_ID")

try:
    roles = client.get_roles()
    if not roles:
        raise RoleQueryError(None, "No roles found for this account")
    result = client.redeem_code(
        "YOUR-GIFT-CODE", role_id=roles[0].role_uid, world_id=roles[0].server_id,
        raise_for_code=True,
    )
    print(result.ok, result.code, result.message)
except (AuthError, RoleQueryError, ExchangeError) as exc:
    print(f"API error {exc.code}: {exc.message}", exc.raw)
except CryptoError as exc:
    print("Could not decode the response:", exc)
except SilverPalaceError as exc:
    print("Other wrapper error:", exc)
```
