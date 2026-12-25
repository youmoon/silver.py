# Authentication

silver.py doesn't log in with an ID and password. Instead it uses the **cookies of a
browser session that is already signed in** to the Elementa / Silver Palace website —
the same cookies the official site relies on. Pass them to a client once and the
library keeps them up to date as the server refreshes them.

## Cookies you need

| Cookie | Required | Purpose |
| --- | --- | --- |
| `passportLogin` | Yes | Your signed-in session. All account calls use it. |
| `he_passport_device_id` | Yes | Device identifier paired with `passportLogin`. Also stored on `client.udid`. |
| `silver_website_session` | Optional | Website session cookie for the Silver Palace site. |

To get these values, sign in to the Elementa / Silver Palace website in a browser and
read the cookies set for `elementagames.com` (or export them to a cookie file). Treat
them like a password — anyone who has `passportLogin` can act on your account.

`passportLogin` and `he_passport_device_id` are a pair: both come from the same
browser session, and the device ID must be the one that session was issued for.

!!! warning "Pass the paired `he_passport_device_id`"
    `passportLogin` only works together with the browser's `he_passport_device_id`.
    If `device_id` is omitted (the client falls back to a random UUID) or is a
    different UUID, `fetch_current_token()` fails with
    `AuthError(1028, "PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)")`.

## Passing cookies to a client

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

=== "At runtime"

    ```python
    client.set_cookies(
        passport_login="YOUR_PASSPORT_LOGIN",
        device_id="YOUR_HE_PASSPORT_DEVICE_ID",
    )
    client.save_cookies("cookies.json")
    ```

A few things worth knowing:

- Empty values in the `cookies` mapping are skipped.
- `device_id=` sets `client.udid`. A `he_passport_device_id` entry in `cookies` is used
  as `client.udid` only when it isn't set yet.
- Always provide both `passport_login` and `device_id` (or `passportLogin` and
  `he_passport_device_id` in `cookies` / the cookie file). They are a required pair.
- An existing `cookie_file` is loaded first, before keyword arguments are applied, so
  values you pass explicitly win.
- `passportLogin` and `he_passport_device_id` are stored on the host-only
  `login.elementagames.com` domain, matching the server's `Set-Cookie` (Elementa does
  not set `passportLogin` on `.elementagames.com`), so the cookie is not duplicated.

## Cookie file format

`save_cookies()` writes a JSON array with one object per cookie:

```json
[
  {
    "name": "passportLogin",
    "value": "YOUR_PASSPORT_LOGIN",
    "domain": "login.elementagames.com",
    "path": "/",
    "expires": 1767225600,
    "secure": false
  },
  {
    "name": "he_passport_device_id",
    "value": "YOUR_HE_PASSPORT_DEVICE_ID",
    "domain": "login.elementagames.com",
    "path": "/",
    "expires": null,
    "secure": false
  }
]
```

`load_cookies()` also accepts a flat `{"name": "value"}` object. If an entry in the
array is missing `domain` or `path`, `login.elementagames.com` and `/` are used
instead.

`cookies.json` is listed in the repository's `.gitignore` — keep it out of version
control.

## Keeping cookies fresh

- When the server refreshes `passportLogin`, the session picks up the new value
  automatically.
- With `cookie_file` set and `auto_save_cookies=True` (the default), the updated
  cookies are written back to the file after every request and again when the client
  closes.
- To turn automatic saving off, pass `auto_save_cookies=False` or leave `cookie_file`
  unset.

```python
from silverpalace import SilverClient

with SilverClient(cookie_file="cookies.json") as client:
    roles = client.get_roles()
# cookies.json now holds the latest cookie values, including updated expiry
```

Calling `save_cookies()` without a path and without a `cookie_file` raises
`ValueError`.

## Refreshing the login cookie {: #refreshing-the-login-cookie }

`passportLogin` has a sliding expiry — every request can extend your signed-in
session. A long-running bot or script can extend it on its own with
`update_passport()`:

```python
from silverpalace import SilverClient

client = SilverClient(cookie_file="cookies.json")

new_passport = client.update_passport()
print(new_passport)   # the refreshed passportLogin value
```

`update_passport()` returns the refreshed `passportLogin` value as a `str`, or
`None` if the session has no such cookie. The call also updates `client.token`
and mirrors the new value to `client.passport_login`, and with
`auto_save_cookies=True` the new cookie is written back to `cookie_file`. With
the async client, use `new_passport = await client.update_passport()`.

## Device ID (`udid`)

`fetch_current_token()` sends a device ID, and the service checks it against the
browser session that owns `passportLogin`. Always pass the browser's
`he_passport_device_id` as `device_id=` (or through `cookies=` / the cookie file). The
client picks the value in this order:

1. the `udid=` argument of `fetch_current_token()`;
2. `client.udid` (set by `device_id=` or a `he_passport_device_id` cookie);
3. the `he_passport_device_id` cookie;
4. a fresh random UUID — used for that call only, never saved.

Only the browser's real `he_passport_device_id` is trusted. If none is available the
random fallback (4) is sent, and the service rejects it; passing any other UUID also
fails. Both cases raise
`AuthError(1028, "PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)")`.

## Which calls use which credential

| Call | Uses |
| --- | --- |
| [`fetch_current_token`](api/fetch-current-token.md) | `passportLogin` + `he_passport_device_id` |
| [`update_passport`](#refreshing-the-login-cookie) | `passportLogin` + `he_passport_device_id` |
| [`get_roles`](api/get-roles.md) | `passportLogin` cookie |
| [`redeem_code`](api/redeem-code.md) | game token from `client.token` — fetched automatically when missing |
| [`get_gift_history`](api/get-gift-history.md) | game token from `client.token` — fetched automatically when missing |

The cached token lives at `client.token` (a [`TokenInfo`](models-and-errors.md#tokeninfo)).
`redeem_code()` and `get_gift_history()` call `fetch_current_token()` on their own when
`client.token` is empty, and you can call it yourself whenever you want a fresh one.

## Next steps

- [Clients](client.md) — every constructor option and how to close a client.
- [Refreshing Tokens](api/fetch-current-token.md) — get a game session token.
