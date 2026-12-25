# Encryption

The login/passport endpoints (`fetchCurrentToken` and `passport/role/query`) speak an
encrypted JSON envelope that mirrors Elementa's web SDK bundle (`dist-WqIB8L4E.js`).
`silverpalace.crypto` implements the wire codec:

**ECDH (P-256) → SHA-256 → AES-256-GCM**

Gift endpoints (`/gift/exchange`, `/gift/history`) are *not* encrypted; they use plain
JSON with game tokens, as described in [API Features](features.md).

## Protocol

1. **Ephemeral key pair.** For every request, generate a fresh P-256
   (`SECP256R1`) key pair (`ec.generate_private_key(ec.SECP256R1())`).
2. **Client public key.** Encode the ephemeral public key as Base64 of its DER SPKI
   form (91 bytes → 124 Base64 characters) and send it in the `Lys-Client-Pub` header.
3. **Shared key.** Perform ECDH against the embedded server public key and take the
   raw 32-byte x-coordinate; hash it with SHA-256 to obtain the 32-byte `shared_key`
   (the SDK's `Wo()`):
   `shared_key = SHA-256(ECDH_x_coordinate)`.
4. **Encrypt the request.** Serialize the payload as compact JSON
   (`separators=(",", ":")`, `ensure_ascii=False`, UTF-8). Encrypt with AES-256-GCM
   under `shared_key` using a random 12-byte IV and no associated data (AAD = `None`).
   Prepend the IV to the ciphertext + 16-byte authentication tag, then Base64-encode
   the concatenation. That Base64 string is the request body.

```
Base64( iv[12] || AES-256-GCM ciphertext || GCM tag[16] )
```

5. **Decrypt the response.** The server answers in the same format. Split the first
   12 bytes as the IV, decrypt the remainder with the same `shared_key`, then parse
   UTF-8 text as JSON.

The server's public key is embedded as a constant:

```python
from silverpalace import DEFAULT_SERVER_PUBLIC_KEY_B64
# "MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAE...xtThJw=="  (base64 DER SPKI, 91 bytes)
```

It is the constant `Xo` in Elementa's SDK bundle. You can override it per client with
`SilverClient(server_public_key_b64=...)` or per call with
`encrypt_payload(payload, server_public_key_b64=...)`.

### Accepted server key encodings

`_load_server_public_key()` accepts either:

- Base64 of a **raw 65-byte uncompressed P-256 point** (starts with `0x04`), decoded via
  `EllipticCurvePublicKey.from_encoded_point`; or
- Base64 of a **DER SubjectPublicKeyInfo** key, loaded via
  `serialization.load_der_public_key`.

Anything else — bad Base64, bad DER, or a non-EC key — raises `CryptoError`.

## Encrypted request headers

`_BaseSilverClient._build_encrypted_headers()` produces these headers for every
encrypted call:

| Header | Value |
| --- | --- |
| `Accept` | `*/*` |
| `Content-Type` | `application/json; charset=UTF-8` |
| `Lys-Service` | `web` |
| `Lys-Client-Pub` | `envelope.client_pub_b64` — Base64 SPKI of the ephemeral public key |
| `lys-request-base64encoded` | `true` |
| `Lys-SessionId` | `client.session_id` — one UUID4 per client instance |
| `Lys-TraceId` | a new UUID4 per request |
| `Origin` | `https://silverpalace.elementagames.com` |
| `Referer` | `https://silverpalace.elementagames.com/` |
| `Lys-DcAppId` | Added on `passport/role/query` only; value is `client.dc_app_id` (`sdk_jssdken_prod` by default) |

The gift API uses a separate small header set
(`Accept`/`Content-Type: application/json`, `Origin`, `Referer: .../special/gift/`).

## API reference (`silverpalace.crypto`)

### `DEFAULT_SERVER_PUBLIC_KEY_B64`

`str` — default Elementa server P-256 public key (Base64 SPKI DER). Re-exported from
the package root.

### `EncryptedEnvelope`

```python
@dataclass(slots=True)
class EncryptedEnvelope:
    client_pub_b64: str   # Base64 SPKI DER public key for Lys-Client-Pub
    body_b64: str         # Base64(iv || ciphertext || tag) request body
    shared_key: bytes     # 32-byte SHA-256(ECDH x) key used to decrypt the response
```

Prepared request payload plus the per-request key needed to decrypt the matching
response. Re-exported from the package root.

### `encrypt_payload`

```python
def encrypt_payload(
    payload: dict[str, Any],
    *,
    server_public_key_b64: str = DEFAULT_SERVER_PUBLIC_KEY_B64,
) -> EncryptedEnvelope
```

Encrypts `payload` with a fresh ephemeral P-256 key pair (the SDK's `$o()`):

- generates the key pair and Base64 DER SPKI public key (`client_pub_b64`);
- derives `shared_key` via `derive_shared_key()`;
- generates a random 12-byte IV (`os.urandom(12)`);
- serializes `payload` as compact UTF-8 JSON, encrypts with AES-256-GCM and returns
  `Base64(iv + ciphertext + tag)` in `body_b64`.

Raises `CryptoError` if the server public key cannot be loaded. Re-exported from the
package root.

### `decrypt_response`

```python
def decrypt_response(data_b64: str, shared_key: bytes) -> Any
```

Decrypts a Base64 `iv(12) || ciphertext+tag` response (the SDK's `fh()`):

| Input / situation | Result |
| --- | --- |
| Non-`str` or empty string | Returned unchanged (pass-through) |
| Decoded bytes shorter than 28 bytes (12 IV + 16 tag) | `CryptoError("Encrypted payload too short")` |
| Base64 or AES-GCM decryption/authentication failure | `CryptoError("Failed to decrypt response: ...")` |
| Plaintext is valid JSON | The parsed Python object (usually `dict`) |
| Plaintext is valid UTF-8 but not JSON | The plaintext `str` |
| Plaintext is not valid UTF-8 | `CryptoError` (wrapped) |

Re-exported from the package root.

`_BaseSilverClient._parse_encrypted_body()` calls this helper: empty bodies become `{}`,
and a decrypted non-dict value is wrapped as `{"raw": decoded}`.

### `derive_shared_key`

```python
def derive_shared_key(
    private_key: ec.EllipticCurvePrivateKey,
    server_public_key_b64: str = DEFAULT_SERVER_PUBLIC_KEY_B64,
) -> bytes
```

Computes `SHA-256(ECDH(private_key, server_pub) x-coordinate)` — the 32-byte session
key matching `Wo()` in the SDK. `private_key.exchange(ec.ECDH(), peer_pub)` yields the
big-endian 32-byte x-coordinate, which is passed through SHA-256.

Available from `silverpalace.crypto`; it is **not** re-exported from the package root
because `encrypt_payload()` already generates the ephemeral private key internally and
returns the derived `shared_key` in the `EncryptedEnvelope`.

### Internal helper

`_load_server_public_key(server_public_key_b64)` — private function used by
`derive_shared_key()`. Raises `CryptoError` for an invalid key or a non-EC key.

## Offline example

```python
from silverpalace import decrypt_response, encrypt_payload

payload = {"appId": "silver", "udid": "YOUR_DEVICE_ID"}
envelope = encrypt_payload(payload)

print(envelope.client_pub_b64)   # -> Lys-Client-Pub header
print(envelope.body_b64)         # -> request body (Base64 string)

# The server's reply is Base64 text in the same iv || ciphertext || tag layout.
# data = decrypt_response(reply_text, envelope.shared_key)
```

With a custom server key:

```python
from silverpalace import SilverClient
from silverpalace.crypto import decrypt_response, encrypt_payload

envelope = encrypt_payload({"appId": "silver"}, server_public_key_b64="YOUR_KEY_B64")

client = SilverClient(passport_login="...", server_public_key_b64="YOUR_KEY_B64")
```

Each call creates its own ephemeral key pair, so `shared_key` is valid only for that
request/response pair; `decrypt_response` needs the `shared_key` from the matching
`EncryptedEnvelope`.
