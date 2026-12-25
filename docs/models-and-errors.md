# Models & Errors

Response data is returned as lightweight `@dataclass(slots=True)` objects. All of them
carry the untouched API dict in a `raw` field (`repr=False`) so you can inspect fields
the wrapper does not expose.

## Public exports

`from silverpalace import ...` exposes:

- Clients: `SilverClient`, `SilverAsyncClient`
- Crypto: `DEFAULT_SERVER_PUBLIC_KEY_B64`, `EncryptedEnvelope`, `encrypt_payload`, `decrypt_response`
- Models: `TokenInfo`, `Role`, `GiftRecord`, `GiftHistoryPage`, `ExchangeResult`
- Errors: `SilverPalaceError`, `CryptoError`, `APIError`, `AuthError`, `RoleQueryError`, `ExchangeError`

## Models

### TokenInfo

Session token information returned by [`fetch_current_token`](features.md#fetch_current_token).

| Field | Type | Default | Source key / notes |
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
| `raw` | `dict[str, Any]` | `{}` (`repr=False`) | Original dict passed to `from_dict()` |

`TokenInfo.from_dict(data)` handles both flat and nested payloads:

- if `data["loginData"]` is a dict, its keys are used as the source;
- else if `data["data"]` is a dict, its keys are used;
- otherwise `data` itself is the source.

`raw` always stores the original `data` argument, whichever branch was taken.

### Role

Game character/role information returned by [`get_roles`](features.md#get_roles).

| Field | Type | Default | Source key / notes |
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

`Role.from_dict(data)` maps the camelCase API keys shown above to the snake_case
attributes.

### GiftRecord

A single redeemed gift from [`get_gift_history`](features.md#get_gift_history)
(`/gift/history` → `data.list[]`).

| Field | Type | Default | Source key / notes |
| --- | --- | --- | --- |
| `id` | `int` | *(required)* | `id`, cast with `int(...)` (missing → `0`) |
| `code` | `str` | *(required)* | `code` |
| `role_id` | `str` | *(required)* | `roleId` |
| `world_id` | `str` | *(required)* | `worldId` |
| `created_at` | `str` | *(required)* | `createdAt` |
| `raw` | `dict[str, Any]` | `{}` (`repr=False`) | Original record dict |

`GiftRecord.from_dict(data)` builds an instance; the history parser skips non-dict
entries in `data.list`.

### GiftHistoryPage

Paginated result returned by [`get_gift_history`](features.md#get_gift_history).

| Field | Type | Default | Source / notes |
| --- | --- | --- | --- |
| `records` | `list[GiftRecord]` | *(required)* | `data.list` mapped through `GiftRecord.from_dict` |
| `total` | `int` | *(required)* | `int(data["total"])`, fallback `len(records)` |
| `page` | `int` | *(required)* | `int(data["page"])`, fallback to the requested `page` |
| `limit` | `int` | `10` | `int(data["limit"])`, fallback `10` |

### ExchangeResult

Result returned by [`redeem_code`](features.md#redeem_code)
(`/gift/exchange`).

| Field | Type | Default | Source / notes |
| --- | --- | --- | --- |
| `ok` | `bool` | *(required)* | `True` when the response `code == 0` |
| `code` | `int` | *(required)* | Response `code` as `int` (missing → `-1`) |
| `message` | `str` | *(required)* | Response `desc` |
| `raw` | `dict[str, Any]` | `{}` (`repr=False`) | Full decoded response |

`redeem_code` returns this even on failure unless `raise_for_code=True`.

## Exceptions

```
SilverPalaceError (Exception)
├── CryptoError
└── APIError
    ├── AuthError
    ├── RoleQueryError
    └── ExchangeError
```

### SilverPalaceError

Base class for every wrapper error. Catching it handles both crypto and API failures.
Available from `silverpalace.errors` and the package root.

### CryptoError

Raised when loading the server key, deriving the shared key, or AES-GCM
encryption/decryption fails. See [Encryption](encryption.md#decrypt_response) for the
exact messages.

### APIError

```python
class APIError(SilverPalaceError):
    def __init__(self, code: int | str | None, message: str = "", raw: Any = None) -> None
```

| Attribute | Type | Description |
| --- | --- | --- |
| `code` | `int \| str \| None` | API error code (`None` when there is no code, e.g. no roles found) |
| `message` | `str` | Human-readable message from the API (or wrapper fallback) |
| `raw` | `Any` | Raw response dict, when available |

The string form is `f"[{code}] {message}"` when `code` is not `None`, otherwise just
`message`; if both are empty it becomes `"Unknown API error"`.

### AuthError

`APIError` subclass raised by `fetch_current_token()` when the decrypted response has a
`code` that is present and not `0`. Default message: `"fetchCurrentToken failed"`.

### RoleQueryError

`APIError` subclass raised by `get_roles()` when the response `code` is present and not
`0` (default message `"Failed to query roles"`). Also raised by `redeem_code()` and
`get_gift_history()` when role auto-selection finds no roles:
`RoleQueryError(None, "No roles found for this account")`.

### ExchangeError

`APIError` subclass raised when a gift endpoint reports a non-zero code:

- `get_gift_history()` raises it on any non-zero `code`;
- `redeem_code()` raises it only when `raise_for_code=True`.

`code` and `message` come from the response `code` and `desc` fields.

### Where each error comes from

| Exception | Raised by |
| --- | --- |
| `CryptoError` | `encrypt_payload`, `decrypt_response`, `derive_shared_key` (invalid key / decrypt failure) |
| `AuthError` | `fetch_current_token` (non-zero response `code`) |
| `RoleQueryError` | `get_roles` (non-zero response `code`); `redeem_code` / `get_gift_history` (no roles) |
| `ExchangeError` | `get_gift_history` (any non-zero `code`); `redeem_code` (non-zero `code` with `raise_for_code=True`) |

HTTP-level failures are **not** wrapped: both clients call `raise_for_status()`, so
`requests.HTTPError` (sync) or `httpx.HTTPStatusError` (async) propagates directly.

## Full exception example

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
    print("Crypto error:", exc)
except SilverPalaceError as exc:
    print("Other wrapper error:", exc)
```
