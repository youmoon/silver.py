# Authentication & Cookies

silver.py does not implement a username/password login flow. Instead it authenticates
with the **cookies of an already signed-in Elementa web session**, the same way the
official Silver Palace website does. Cookies are attached to the underlying
`requests.Session` / `httpx.AsyncClient`, and the client keeps them up to date as the
server sends sliding `Set-Cookie` updates.

## Cookies used

| Cookie | Domain the client sets | Required | Purpose |
| --- | --- | --- | --- |
| `passportLogin` | `.elementagames.com` | Yes, for the encrypted login/passport calls | Session credential for `login.elementagames.com`. `fetch_current_token` exchanges it for active game tokens. |
| `he_passport_device_id` | `.elementagames.com` | Recommended | Device identifier. Used as `udid` in `fetchCurrentToken` and stored on `client.udid`. |
| `silver_website_session` | `silverpalace.elementagames.com` | Optional | Website session cookie scoped to the Silver Palace site. |

The cookie domain is decided by name in `silverpalace._base.cookie_domain()`:
`silver_website_session` is scoped to `silverpalace.elementagames.com` and every other
cookie to `.elementagames.com`.

You obtain these values by signing in to the Elementa / Silver Palace website in a
browser and reading the cookies for `elementagames.com` (or by exporting them to a
cookie file). Treat them like passwords: anyone holding `passportLogin` can act on the
account.

## Ways to give cookies to a client

=== "Keyword arguments"

    ```python
    from silverpalace import SilverClient

    client = SilverClient(
        passport_login="YOUR_PASSPORT_LOGIN",
        device_id="YOUR_HE_PASSPORT_DEVICE_ID",
        silver_website_session="OPTIONAL_WEBSITE_SESSION",
    )
    ```

=== "Cookies mapping"

    ```python
    from silverpalace import SilverClient

    client = SilverClient(
        cookies={
            "passportLogin": "YOUR_PASSPORT_LOGIN",
            "he_passport_device_id": "YOUR_DEVICE_ID",
            "silver_website_session": "OPTIONAL_WEBSITE_SESSION",
        }
    )
    ```

=== "Cookie file"

    ```python
    from silverpalace import SilverClient

    # Loads the file if it exists, and saves cookie updates back to it.
    client = SilverClient(cookie_file="cookies.json")

    # Equivalent convenience constructor:
    client = SilverClient.from_cookie_file("cookies.json")
    ```

=== "Runtime helper"

    ```python
    client.set_cookies(
        passport_login="YOUR_PASSPORT_LOGIN",
        device_id="YOUR_HE_PASSPORT_DEVICE_ID",
    )
    client.save_cookies("cookies.json")
    ```

Rules that apply to all of them:

- Empty values in the `cookies` mapping are skipped.
- Setting `device_id=` sets `client.udid` (overwriting any previous value). A
  `he_passport_device_id` entry in `cookies` fills `client.udid` only when it is not
  already set.
- A `cookie_file` that already exists is loaded during construction, before any
  keyword arguments are applied, so explicitly passed values win.
- Cookie values are set with `secure=False` and no expiry by default; entries loaded
  from a cookie file keep their saved `domain`, `path`, `expires` and `secure`.

## Cookie file format

`save_cookies()` writes a JSON array, one object per cookie in the jar:

```json
[
  {
    "name": "passportLogin",
    "value": "YOUR_PASSPORT_LOGIN",
    "domain": ".elementagames.com",
    "path": "/",
    "expires": 1767225600,
    "secure": false
  },
  {
    "name": "he_passport_device_id",
    "value": "YOUR_HE_PASSPORT_DEVICE_ID",
    "domain": ".elementagames.com",
    "path": "/",
    "expires": null,
    "secure": false
  }
]
```

`load_cookies()` also accepts a flat `{"name": "value"}` object, which is passed
straight to `set_cookies()`. When an array entry lacks a domain or path, the loader
falls back to `.elementagames.com` and `/`, and treats `secure` as `true` unless it is
explicitly `false`.

`cookies.json` is listed in the repository's `.gitignore` — keep it out of version
control.

## Sliding cookie persistence

The docstrings of both clients describe the behavior:

- `requests.Session` / `httpx.AsyncClient` apply `Set-Cookie` responses automatically,
  including sliding updates to `passportLogin` from `login.elementagames.com`.
- When `cookie_file` is set and `auto_save_cookies=True` (the default), the jar is
  saved back to that file after **every** HTTP request (`_maybe_save_cookies`), and
  again on `close()` / `aclose()` (context-manager exit).
- To disable writing, pass `auto_save_cookies=False` or omit `cookie_file`.

```python
from silverpalace import SilverClient

with SilverClient(cookie_file="cookies.json") as client:
    roles = client.get_roles()
# cookies.json now contains the latest cookie values, including updated expiry
```

Calling `save_cookies()` without a path and without a `cookie_file` raises
`ValueError("No cookie file path provided")`.

## Device ID (`udid`) resolution

`fetchCurrentToken` sends a `udid`. The client resolves it in this order:

1. the `udid=` argument of `fetch_current_token()`;
2. `client.udid` (set by `device_id=` or a `he_passport_device_id` cookie);
3. the `he_passport_device_id` cookie in the jar;
4. a fresh random `uuid.uuid4()` (used for the payload only; not persisted).

## Session identity

Each client instance generates `client.session_id = str(uuid.uuid4())` once. It is sent
on every encrypted request as the `Lys-SessionId` header, while `Lys-TraceId` is a new
UUID per request. See [Encryption](encryption.md) for the full header list.

## Which calls use which credential

| Call | Endpoint | Credential |
| --- | --- | --- |
| `fetch_current_token` | `login.elementagames.com` (encrypted) | `passportLogin` cookie |
| `get_roles` | `login.elementagames.com` (encrypted) | `passportLogin` cookie |
| `redeem_code` | `silverpalace.elementagames.com/server/index.php/gift/exchange` (plain JSON) | game tokens from `client.token`, obtained automatically via `fetch_current_token` when missing |
| `get_gift_history` | `silverpalace.elementagames.com/server/index.php/gift/history` (plain JSON) | game tokens from `client.token`, obtained automatically via `fetch_current_token` when missing |

A cached token lives at `client.token` (a [`TokenInfo`](models-and-errors.md#tokeninfo)).
`redeem_code` and `get_gift_history` call `fetch_current_token()` on their own when
`client.token` is `None` or lacks `channel_token` / `hei_token`; call
`fetch_current_token()` yourself to refresh it explicitly.
