"""ECDH (P-256) + SHA-256 + AES-GCM wire codec matching ``dist-WqIB8L4E.js``.

Wire format verified from Elementa's web SDK bundle:
1. Generate an ephemeral P-256 key pair per request (``Mo.genKeyPair()``).
2. Encode the client public key as Base64 SPKI DER (91 bytes -> 124 chars)
   and send it in the ``Lys-Client-Pub`` header.
3. Derive the 32-byte raw ECDH x-coordinate against the embedded server
   public key (``Xo``) and hash it with SHA-256 to obtain ``sharedKey``.
4. Encrypt/decrypt JSON payloads using AES-256-GCM with a 12-byte random IV
   prepended to the ciphertext (+ 16-byte authentication tag), Base64 encoded.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
from dataclasses import dataclass
from typing import Any

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from .errors import CryptoError

# Embedded server P-256 SPKI public key (constant `Xo` in dist-WqIB8L4E.js).
DEFAULT_SERVER_PUBLIC_KEY_B64 = (
    "MFkwEwYHKoZIzj0CAQYIKoZIzj0DAQcDQgAE"
    "XuQV2Y7pkxj3n/YklieUeUcXjDXMYTyRinUnn30TkS5n9Y3k6KYhBMlUSEeJCIPqgl4VHYLYjy+FTCA+xtThJw=="
)


@dataclass(slots=True)
class EncryptedEnvelope:
    """Prepared request payload and per-request decryption key."""

    client_pub_b64: str
    body_b64: str
    shared_key: bytes


def _load_server_public_key(server_public_key_b64: str) -> ec.EllipticCurvePublicKey:
    try:
        der = base64.b64decode(server_public_key_b64)
        if len(der) == 65 and der[0] == 0x04:
            return ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), der)
        key = serialization.load_der_public_key(der)
    except Exception as exc:
        raise CryptoError(f"Invalid server public key: {exc}") from exc

    if not isinstance(key, ec.EllipticCurvePublicKey):
        raise CryptoError("Server public key is not an EC key")
    return key


def derive_shared_key(
    private_key: ec.EllipticCurvePrivateKey,
    server_public_key_b64: str = DEFAULT_SERVER_PUBLIC_KEY_B64,
) -> bytes:
    """Compute ``SHA-256(ECDH_x_coordinate)`` matching ``Wo()`` in the SDK."""
    peer_pub = _load_server_public_key(server_public_key_b64)
    raw_secret = private_key.exchange(ec.ECDH(), peer_pub)
    # raw_secret is the big-endian 32-byte x-coordinate (matches toArray('be', 32)).
    return hashlib.sha256(raw_secret).digest()


def encrypt_payload(
    payload: dict[str, Any],
    *,
    server_public_key_b64: str = DEFAULT_SERVER_PUBLIC_KEY_B64,
) -> EncryptedEnvelope:
    """Encrypt a JSON payload with a fresh ephemeral P-256 key pair (``$o()``)."""
    private_key = ec.generate_private_key(ec.SECP256R1())
    pub_der = private_key.public_key().public_bytes(
        encoding=serialization.Encoding.DER,
        format=serialization.PublicFormat.SubjectPublicKeyInfo,
    )
    client_pub_b64 = base64.b64encode(pub_der).decode("ascii")
    shared_key = derive_shared_key(private_key, server_public_key_b64)

    iv = os.urandom(12)
    plaintext = json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    ciphertext = AESGCM(shared_key).encrypt(iv, plaintext, None)
    body_b64 = base64.b64encode(iv + ciphertext).decode("ascii")

    return EncryptedEnvelope(
        client_pub_b64=client_pub_b64,
        body_b64=body_b64,
        shared_key=shared_key,
    )


def decrypt_response(data_b64: str, shared_key: bytes) -> Any:
    """Decrypt a Base64-encoded ``iv(12) || ciphertext+tag`` response (``fh()``)."""
    if not isinstance(data_b64, str) or not data_b64:
        return data_b64

    try:
        raw = base64.b64decode(data_b64)
        if len(raw) < 12 + 16:
            raise CryptoError("Encrypted payload too short")
        iv, ciphertext = raw[:12], raw[12:]
        plaintext_bytes = AESGCM(shared_key).decrypt(iv, ciphertext, None)
        text = plaintext_bytes.decode("utf-8")
    except CryptoError:
        raise
    except Exception as exc:
        raise CryptoError(f"Failed to decrypt response: {exc}") from exc

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return text
