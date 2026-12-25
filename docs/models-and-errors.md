# Models & Errors

Responses come back as lightweight dataclass objects. Every model also keeps the
untouched response dict in a `raw` field (`repr=False`), so you can inspect anything
the wrapper doesn't expose.

## Public exports

`from silverpalace import ...` exposes:

- Clients: `SilverClient`, `SilverAsyncClient`
- Models: `TokenInfo`, `Role`, `GiftRecord`, `GiftHistoryPage`, `ExchangeResult`
- Errors: `SilverPalaceError`, `CryptoError`, `APIError`, `AuthError`, `RoleQueryError`, `ExchangeError`

## Models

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
| `raw` | `dict[str, Any]` | `{}` (`repr=False`) | Original response dict |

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
| `raw` | `dict[str, Any]` | `{}` (`repr=False`) | Original role dict |

### GiftRecord {: #giftrecord }

A single redeemed gift from [`get_gift_history`](api/get-gift-history.md).

| Field | Type | Default | Notes |
| --- | --- | --- | --- |
| `id` | `int` | *(required)* | `id`, cast with `int(...)` (missing → `0`) |
| `code` | `str` | *(required)* | `code` |
| `role_id` | `str` | *(required)* | `roleId` |
| `world_id` | `str` | *(required)* | `worldId` |
| `created_at` | `str` | *(required)* | `createdAt` |
| `raw` | `dict[str, Any]` | `{}` (`repr=False`) | Original record dict |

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
| `raw` | `dict[str, Any]` | `{}` (`repr=False`) | Full decoded response |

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

### RoleQueryError {: #rolequeryerror }

`APIError` subclass raised by `get_roles()` when the service answers with an error
(default message `"Failed to query roles"`). Also raised by `redeem_code()` and
`get_gift_history()` when role auto-selection finds no roles:
`RoleQueryError(None, "No roles found for this account")`.

### ExchangeError {: #exchangeerror }

`APIError` subclass raised when a gift call reports a non-zero code:

- `get_gift_history()` raises it on any non-zero code;
- `redeem_code()` raises it only when `raise_for_code=True`.

`code` and `message` come from the service response.

### Where each error comes from {: #error-sources }

| Exception | Raised by |
| --- | --- |
| `CryptoError` | Any call that receives a response it cannot decode |
| `AuthError` | `fetch_current_token` (request rejected) |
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
