# API Features

All four public API methods exist on both [`SilverClient`](client.md#sync-silverclient)
and [`SilverAsyncClient`](client.md#async-silverasyncclient) with identical signatures.
Examples below use the synchronous client; on the async client prefix each call with
`await`.

| Method | Endpoint | Body | Returns |
| --- | --- | --- | --- |
| `fetch_current_token` | `POST https://login.elementagames.com/v3/api/v3/fetchCurrentToken` | encrypted envelope | [`TokenInfo`](models-and-errors.md#tokeninfo) |
| `get_roles` | `POST https://login.elementagames.com/v3/api/v3/passport/role/query` | encrypted envelope | [`list[Role]`](models-and-errors.md#role) |
| `redeem_code` | `POST https://silverpalace.elementagames.com/server/index.php/gift/exchange` | plain JSON | [`ExchangeResult`](models-and-errors.md#exchangeresult) |
| `get_gift_history` | `POST https://silverpalace.elementagames.com/server/index.php/gift/history` | plain JSON | [`GiftHistoryPage`](models-and-errors.md#gifthistorypage) |

The login base URL is the constant `LOGIN_BASE_URL = "https://login.elementagames.com/v3"`
and encrypted calls append their `/api/v3/...` path to it, producing the doubled `v3`
in the URL above. Gift calls use `GIFT_API_BASE_URL = "https://silverpalace.elementagames.com/server/index.php"`.

## Shared behavior

**Token caching.** `fetch_current_token()` stores its result on `client.token`.
`redeem_code()` and `get_gift_history()` start with `_require_token()`: if `client.token`
is `None`, or its `channel_token` or `hei_token` is empty, they call
`fetch_current_token()` automatically before continuing. Tokens obtained earlier are
reused until you call `fetch_current_token()` again or clear `client.token`.

**Role auto-selection.** When `role_id` (and, for `redeem_code`, `world_id`) is not
supplied, the client calls `get_roles()` and uses the first role:

- `role_id = roles[0].role_uid`
- `world_id = roles[0].server_id`

If the account has no roles, both methods raise
`RoleQueryError(None, "No roles found for this account")`.

**Errors.** API-level errors become subclasses of [`APIError`](models-and-errors.md#apierror);
HTTP failures come from `requests`/`httpx` via `raise_for_status()`. See
[Models & Errors](models-and-errors.md#exceptions).

---

## `fetch_current_token`

```python
def fetch_current_token(
    self,
    *,
    channel_token: str | None = None,
    hei_token: str | None = None,
    udid: str | None = None,
) -> TokenInfo
```

Exchange or refresh the `passportLogin` cookie for active game tokens.

### How it works

1. Builds the payload (JSON, encrypted with a fresh ephemeral key pair — see
   [Encryption](encryption.md)).
2. Sends `POST https://login.elementagames.com/v3/api/v3/fetchCurrentToken` with the
   encrypted body and the standard encrypted headers.
3. Decrypts the response body and checks its `code` field.
4. Parses the payload into a `TokenInfo`, stores it on `client.token`, and returns it.

### Request payload

| Key | Value |
| --- | --- |
| `appId` | `client.app_id` (default `"silver"`) |
| `udid` | `udid` argument → `client.udid` → `he_passport_device_id` cookie → random UUID4 |
| `channelToken` | Included only when `channel_token` is not `None` |
| `heiToken` | Included only when `hei_token` is not `None` |

### Parameters

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `channel_token` | `str \| None` | `None` | Optional `channelToken` to include in the request. |
| `hei_token` | `str \| None` | `None` | Optional `heiToken` to include in the request. |
| `udid` | `str \| None` | `None` | Overrides the device ID for this call only. |

### Returns

A [`TokenInfo`](models-and-errors.md#tokeninfo) instance. The response's `ret` object
is used as the source when it is a dict (otherwise the whole body is), and the parser
understands both flat `loginData` payloads and `{ "ret": { "loginData": ... } }`
nesting.

### Errors

| Exception | Condition |
| --- | --- |
| `AuthError` | Response `code` is present and not `0` (or `None`). Message falls back to `"fetchCurrentToken failed"`; `raw` holds the decrypted response. |
| `CryptoError` | Response could not be decrypted or the server public key is invalid. |
| `requests.HTTPError` / `httpx.HTTPStatusError` | Non-2xx HTTP status. |

### Example

```python
from silverpalace import SilverClient

client = SilverClient(passport_login="YOUR_PASSPORT_LOGIN", device_id="YOUR_DEVICE_ID")

token = client.fetch_current_token()
print(token.channel_name)   # usually "official"
print(token.server_id)
print(token.expire_time)

# Override the device ID for this call
token = client.fetch_current_token(udid="ANOTHER_DEVICE_ID")
```

---

## `get_roles`

```python
def get_roles(
    self,
    *,
    role_query_scope: str = "ALL",
    **filters: Any,
) -> list[Role]
```

Query the game characters/roles linked to the authenticated Elementa account.

### How it works

1. Builds `{"roleQueryScope": role_query_scope, **filters}`.
2. Sends `POST https://login.elementagames.com/v3/api/v3/passport/role/query` with the
   encrypted body and the standard encrypted headers plus
   `Lys-DcAppId: <client.dc_app_id>` (default `sdk_jssdken_prod`).
3. Checks `code`; reads `ret.list` and converts each dict with `Role.from_dict`.

This call does not need a cached game token — it authenticates with the
`passportLogin` cookie only — and its results are not cached on the client.

### Parameters

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `role_query_scope` | `str` | `"ALL"` | Sent as the `roleQueryScope` field. |
| `**filters` | `Any` | — | Any additional keyword arguments are merged verbatim into the JSON payload as extra keys (for example `get_roles(role_query_scope="ALL")`). |

!!! note
    `**filters` are passed through as-is — silver.py does not define or validate
    filter names. Only Python-identifier-safe keyword arguments can be passed this way.

### Returns

`list[Role]` — an empty list when the response contains no `list` entries. Each element
is a [`Role`](models-and-errors.md#role).

### Errors

| Exception | Condition |
| --- | --- |
| `RoleQueryError` | Response `code` is present and not `0` (or `None`). Message falls back to `"Failed to query roles"`. |
| `CryptoError` | Response could not be decrypted. |
| `requests.HTTPError` / `httpx.HTTPStatusError` | Non-2xx HTTP status. |

### Example

```python
from silverpalace import SilverClient

client = SilverClient(passport_login="YOUR_PASSPORT_LOGIN", device_id="YOUR_DEVICE_ID")

roles = client.get_roles()
for role in roles:
    print(role.role_name, role.role_uid, role.server_id, role.server_name)

if roles:
    first = roles[0]
    print(first.role_uid, first.server_id)
```

---

## `redeem_code`

```python
def redeem_code(
    self,
    code: str,
    *,
    role_id: str | None = None,
    world_id: str | None = None,
    lang: str | None = None,
    utm_source: str = "",
    utm_medium: str = "",
    utm_campaign: str = "",
    raise_for_code: bool = False,
) -> ExchangeResult
```

Redeem a gift code on `/server/index.php/gift/exchange`.

### How it works

1. Obtains a token: uses `client.token`, or calls `fetch_current_token()` when it is
   missing or incomplete.
2. If `role_id` or `world_id` is missing, calls `get_roles()`. With no roles it raises
   `RoleQueryError(None, "No roles found for this account")`. Otherwise missing values
   are filled from `roles[0].role_uid` and `roles[0].server_id`.
3. Sends a **plain JSON** `POST` to
   `https://silverpalace.elementagames.com/server/index.php/gift/exchange` with headers
   `Accept: application/json`, `Content-Type: application/json`,
   `Origin: https://silverpalace.elementagames.com` and
   `Referer: https://silverpalace.elementagames.com/special/gift/`.
4. Parses the response: `code` (default `-1`), `desc`. Returns
   `ExchangeResult(ok=code == 0, code=code, message=desc, raw=data)`.

### Parameters

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `code` | `str` | — | Gift code. Leading/trailing whitespace is stripped before sending. |
| `role_id` | `str \| None` | `None` | Target role UID. Auto-selected from `get_roles()[0].role_uid` when missing. |
| `world_id` | `str \| None` | `None` | Target world/server ID. Auto-selected from `get_roles()[0].server_id` when missing. |
| `lang` | `str \| None` | `None` | Language sent to the gift API; defaults to `client.lang` (`"ko"`). |
| `utm_source` | `str` | `""` | Passed through as `utm_source`. |
| `utm_medium` | `str` | `""` | Passed through as `utm_medium`. |
| `utm_campaign` | `str` | `""` | Passed through as `utm_campaign`. |
| `raise_for_code` | `bool` | `False` | When `True`, a non-zero response code raises `ExchangeError` instead of being returned in the result. |

### Request payload

| Key | Source |
| --- | --- |
| `channelToken` | `token.channel_token` |
| `channelName` | `token.channel_name` |
| `heiToken` | `token.hei_token` |
| `passportId` | `token.passport_id` |
| `roleId` | resolved `role_id` |
| `worldId` | resolved `world_id` |
| `code` | `code.strip()` |
| `lang` | `lang` argument or `client.lang` |
| `utm_source`, `utm_medium`, `utm_campaign` | arguments (default empty strings) |

### Returns

An [`ExchangeResult`](models-and-errors.md#exchangeresult):

- `ok` — `True` when the response `code` is `0`.
- `code` — integer response code (defaults to `-1` if the response has no `code`).
- `message` — the response `desc` text.
- `raw` — the full decoded response.

By default a failed redemption does **not** raise: check `result.ok` / `result.code` /
`result.message`. Pass `raise_for_code=True` to get an `ExchangeError` instead.

### Errors

| Exception | Condition |
| --- | --- |
| `RoleQueryError` | Roles were needed but the account has none. |
| `ExchangeError` | Non-zero response code **and** `raise_for_code=True`. |
| `AuthError` | Automatic `fetch_current_token()` failed. |
| `CryptoError` | Automatic token request could not be encrypted/decrypted. |
| `requests.HTTPError` / `httpx.HTTPStatusError` | Non-2xx HTTP status. |

### Example

```python
from silverpalace import SilverClient

client = SilverClient(passport_login="YOUR_PASSPORT_LOGIN", device_id="YOUR_DEVICE_ID")

# First role is picked automatically
result = client.redeem_code("  YOUR-GIFT-CODE  ")
print(result.ok, result.code, result.message)

# Explicit role and strict error handling
try:
    result = client.redeem_code(
        "YOUR-GIFT-CODE",
        role_id="ROLE_UID",
        world_id="SERVER_ID",
        raise_for_code=True,
    )
    print("Redeemed:", result.code)
except Exception as exc:  # ExchangeError, RoleQueryError, …
    print("Failed:", exc)
```

---

## `get_gift_history`

```python
def get_gift_history(
    self,
    *,
    role_id: str | None = None,
    world_id: str | None = None,
    page: int = 1,
    lang: str | None = None,
) -> GiftHistoryPage
```

Fetch redeemed gift history from `/server/index.php/gift/history`.

### How it works

1. Obtains a token (`client.token`, else `fetch_current_token()`).
2. If `role_id` is missing, calls `get_roles()`. With no roles it raises
   `RoleQueryError(None, "No roles found for this account")`; otherwise
   `role_id = roles[0].role_uid` and `world_id = world_id or roles[0].server_id`.
   When `role_id` is passed explicitly, roles are not queried.
3. Sends a plain JSON `POST` to
   `https://silverpalace.elementagames.com/server/index.php/gift/history` with the same
   gift headers as `redeem_code`.
4. Checks `code`: if it is not `0`, raises `ExchangeError`. Otherwise reads `data.list`
   and returns a `GiftHistoryPage`.

### Parameters

| Parameter | Type | Default | Description |
| --- | --- | --- | --- |
| `role_id` | `str \| None` | `None` | Role UID. Auto-selected from `get_roles()[0].role_uid` when omitted. |
| `world_id` | `str \| None` | `None` | World/server ID. Auto-selected from `get_roles()[0].server_id` only when the client queries roles for a missing `role_id`; with an explicit `role_id` it is sent only if you pass it. |
| `page` | `int` | `1` | 1-based page number. |
| `lang` | `str \| None` | `None` | Language sent to the gift API; defaults to `client.lang` (`"ko"`). |

### Request payload

| Key | Source |
| --- | --- |
| `channelToken` | `token.channel_token` |
| `channelName` | `token.channel_name` |
| `heiToken` | `token.hei_token` |
| `passportId` | `token.passport_id` |
| `roleId` | resolved `role_id` |
| `page` | `page` argument |
| `lang` | `lang` argument or `client.lang` |
| `worldId` | included only when the resolved `world_id` is truthy |

### Returns

A [`GiftHistoryPage`](models-and-errors.md#gifthistorypage) with `records`, `total`,
`page` and `limit`:

- `records` — list of [`GiftRecord`](models-and-errors.md#giftrecord) from `data.list`
  (empty when missing).
- `total` — `int(data["total"])`, falling back to `len(records)`.
- `page` — `int(data["page"])`, falling back to the `page` argument.
- `limit` — `int(data["limit"])`, falling back to `10`.

### Errors

| Exception | Condition |
| --- | --- |
| `ExchangeError` | Response `code` is not `0` (always raised, no opt-out). |
| `RoleQueryError` | `role_id` was omitted and the account has no roles. |
| `AuthError` | Automatic `fetch_current_token()` failed. |
| `CryptoError` | Automatic token request could not be encrypted/decrypted. |
| `requests.HTTPError` / `httpx.HTTPStatusError` | Non-2xx HTTP status. |

### Example

```python
from silverpalace import SilverClient

client = SilverClient(passport_login="YOUR_PASSPORT_LOGIN", device_id="YOUR_DEVICE_ID")

roles = client.get_roles()
if roles:
    role = roles[0]

    page = client.get_gift_history(role_id=role.role_uid, world_id=role.server_id)
    print(f"page {page.page} / total {page.total} / limit {page.limit}")
    for record in page.records:
        print(record.id, record.code, record.created_at)

    # Next page
    next_page = client.get_gift_history(
        role_id=role.role_uid, world_id=role.server_id, page=2,
    )
    print(len(next_page.records))
```

When you omit `role_id`, the first role is used automatically:

```python
history = client.get_gift_history()   # first role, page 1
```
