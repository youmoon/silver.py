"""Shared constants, cookie persistence, payload builders and response parsers.

``Passport`` (sync, requests) and ``AsyncPassport`` (async, httpx)
inherit from :class:`_BasePassport`; subclasses only add the transport,
cookie-jar hooks and sync/async method shells.
"""

from __future__ import annotations

import json
import uuid
from http.cookiejar import Cookie, CookieJar
from pathlib import Path
from typing import Any, Mapping, TypeVar

from pydantic import ValidationError

from .crypto import DEFAULT_SERVER_PUBLIC_KEY_B64, EncryptedEnvelope, decrypt_response
from .errors import AuthError, ExchangeError, RoleQueryError
from .models import APIEnvelope, ExchangeResult, GiftHistoryPage, GiftRecord, Role, TokenInfo

LOGIN_BASE_URL = "https://login.elementagames.com/v3"
WEB_BASE_URL = "https://silverpalace.elementagames.com"
GIFT_API_BASE_URL = f"{WEB_BASE_URL}/server/index.php"

DEFAULT_APP_ID = "silver"
DEFAULT_DC_APP_ID = "sdk_jssdken_prod"
DEFAULT_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/131.0.0.0 Safari/537.36"
)

LOGIN_COOKIE_DOMAIN = "login.elementagames.com"
WEBSITE_COOKIE_DOMAIN = "silverpalace.elementagames.com"
# Elementa sets ``passportLogin`` on the login host (not ``.elementagames.com``),
# so new cookies default to the host-only login domain to avoid duplicates.
DEFAULT_COOKIE_DOMAIN = LOGIN_COOKIE_DOMAIN

_ClientT = TypeVar("_ClientT", bound="_BasePassport")


def cookie_domain(name: str) -> str:
    """Return the cookie domain Elementa uses for ``name``.

    ``silver_website_session`` lives on the website host, while the login
    cookies (``passportLogin``, ``he_passport_device_id``) are host-only cookies
    on ``login.elementagames.com``.
    """
    return WEBSITE_COOKIE_DOMAIN if name == "silver_website_session" else LOGIN_COOKIE_DOMAIN


def make_cookie(
    name: str, value: str, *, domain: str, path: str = "/",
    expires: int | float | None = None, secure: bool = False,
) -> Cookie:
    """Build an ``http.cookiejar.Cookie`` with domain/path/expiry preserved."""
    expires_at = int(expires) if expires is not None else None
    return Cookie(
        version=0, name=name, value=value, port=None, port_specified=False,
        domain=domain, domain_specified=bool(domain), domain_initial_dot=domain.startswith("."),
        path=path, path_specified=bool(path), secure=secure, expires=expires_at,
        discard=expires_at is None, comment=None, comment_url=None, rest={},
    )


class _BasePassport:
    """Transport-agnostic core shared by ``Passport`` and ``AsyncPassport``.

    Subclasses set ``self.session`` and implement :meth:`_cookie_jar` and
    :meth:`_set_cookie`; everything else (cookie persistence via
    ``http.cookiejar.CookieJar``, header/payload builders, response parsers)
    lives here.
    """

    session: Any

    def __init__(
        self,
        cookies: Mapping[str, str] | None = None,
        *,
        passport_login: str | None = None,
        device_id: str | None = None,
        silver_website_session: str | None = None,
        app_id: str = DEFAULT_APP_ID,
        dc_app_id: str = DEFAULT_DC_APP_ID,
        lang: str = "en",
        server_public_key_b64: str = DEFAULT_SERVER_PUBLIC_KEY_B64,
        cookie_file: str | Path | None = None,
        auto_save_cookies: bool = True,
        timeout: float = 15.0,
    ) -> None:
        self.app_id = app_id
        self.dc_app_id = dc_app_id
        self.lang = lang
        self.server_public_key_b64 = server_public_key_b64
        self.cookie_file = Path(cookie_file) if cookie_file is not None else None
        self.auto_save_cookies = auto_save_cookies
        self.timeout = timeout
        self.session_id = str(uuid.uuid4())
        self.udid: str | None = None
        self.passport_login: str | None = None
        self.token: TokenInfo | None = None

        if self.cookie_file is not None and self.cookie_file.exists():
            self.load_cookies(self.cookie_file)
        if cookies or passport_login or device_id or silver_website_session:
            self.set_cookies(
                cookies, passport_login=passport_login,
                device_id=device_id, silver_website_session=silver_website_session,
            )

    @classmethod
    def from_cookie_file(
        cls: type[_ClientT], path: str | Path, *, auto_save_cookies: bool = True, **kwargs: Any,
    ) -> _ClientT:
        """Create a client backed by a JSON cookie jar file."""
        return cls(cookie_file=path, auto_save_cookies=auto_save_cookies, **kwargs)

    # -- Transport hooks (implemented by the sync / async subclasses) ------

    def _cookie_jar(self) -> CookieJar:
        raise NotImplementedError

    def _set_cookie(
        self, name: str, value: str, *, domain: str, path: str = "/",
        expires: int | float | None = None, secure: bool = False,
    ) -> None:
        raise NotImplementedError

    # -- Cookie helpers ----------------------------------------------------

    @staticmethod
    def _cookie_priority(cookie: Cookie) -> tuple[int, int, float, int]:
        """Sort key putting the best candidate first for :meth:`_get_cookie`.

        Prefer the most specific domain (``login.elementagames.com`` beats
        ``.elementagames.com``; a dot-prefixed ``.login.elementagames.com`` is
        the same host), then the longer path, then the latest ``expires``. On a
        full tie a dot-domain cookie wins, because that is how cookiejar stores
        a freshly received ``Set-Cookie: ...; Domain=...`` header.
        """
        raw_domain = (cookie.domain or "").lstrip(".").lower()
        dot_domain = 0 if (cookie.domain or "").startswith(".") else 1
        expires = float(cookie.expires) if cookie.expires is not None else -1.0
        return (-len(raw_domain), -len(cookie.path or "/"), -expires, dot_domain)

    def _get_cookie(self, name: str) -> str | None:
        """Return the most relevant value for ``name`` when domains collide."""
        candidates = [cookie for cookie in self._cookie_jar() if cookie.name == name]
        if not candidates:
            return None
        candidates.sort(key=self._cookie_priority)
        return candidates[0].value

    def _remove_cookies_named(self, name: str) -> None:
        """Drop every cookie called ``name`` regardless of domain/path."""
        jar = self._cookie_jar()
        for cookie in list(jar):
            if cookie.name == name:
                try:
                    jar.clear(cookie.domain, cookie.path, cookie.name)
                except KeyError:
                    pass

    def _dedupe_cookies(self) -> None:
        """Keep only the best-ranked cookie when a name exists in several domains.

        ``Set-Cookie: ...; Domain=login.elementagames.com`` is stored by
        cookiejar as ``.login.elementagames.com`` while a manually seeded
        cookie lives on ``login.elementagames.com``; both would otherwise be
        sent and saved, so the stale duplicate is removed and the winner is
        re-stored as a host-only cookie on the login/website host.
        """
        jar = self._cookie_jar()
        by_name: dict[str, list[Cookie]] = {}
        for cookie in list(jar):
            by_name.setdefault(cookie.name, []).append(cookie)
        host_only_domains = {LOGIN_COOKIE_DOMAIN, WEBSITE_COOKIE_DOMAIN}
        for cookies in by_name.values():
            if len(cookies) < 2:
                continue
            cookies.sort(key=self._cookie_priority)
            winner, losers = cookies[0], cookies[1:]
            for stale in losers:
                try:
                    jar.clear(stale.domain, stale.path, stale.name)
                except KeyError:
                    pass
            stripped = (winner.domain or "").lstrip(".").lower()
            if (winner.domain or "").startswith(".") and stripped in host_only_domains:
                try:
                    jar.clear(winner.domain, winner.path, winner.name)
                except KeyError:
                    pass
                self._set_cookie(
                    winner.name, winner.value, domain=stripped, path=winner.path or "/",
                    expires=int(winner.expires) if winner.expires is not None else None,
                    secure=bool(winner.secure),
                )

    def _sync_cookie_state(self) -> None:
        """Mirror cookies refreshed by ``Set-Cookie`` back onto attributes."""
        self._dedupe_cookies()
        current = self._get_cookie("passportLogin")
        if current:
            self.passport_login = current
        device = self._get_cookie("he_passport_device_id")
        if device and not self.udid:
            self.udid = device

    def _get_device_id(self, udid: str | None = None) -> str:
        return (
            udid or self.udid or self._get_cookie("he_passport_device_id")
            or str(uuid.uuid4())
        )

    def set_cookies(
        self,
        cookies: Mapping[str, str] | None = None,
        *,
        passport_login: str | None = None,
        device_id: str | None = None,
        silver_website_session: str | None = None,
    ) -> None:
        """Set Elementa / Silver Palace cookies on the underlying session."""
        if cookies:
            for name, value in cookies.items():
                if not value:
                    continue
                self._remove_cookies_named(name)
                self._set_cookie(name, value, domain=cookie_domain(name))
                if name == "he_passport_device_id" and not self.udid:
                    self.udid = value
                if name == "passportLogin":
                    self.passport_login = value

        if passport_login:
            self._remove_cookies_named("passportLogin")
            self._set_cookie("passportLogin", passport_login, domain=cookie_domain("passportLogin"))
            self.passport_login = passport_login
        if device_id:
            self._remove_cookies_named("he_passport_device_id")
            self._set_cookie(
                "he_passport_device_id", device_id, domain=cookie_domain("he_passport_device_id"),
            )
            self.udid = device_id
        if silver_website_session:
            self._remove_cookies_named("silver_website_session")
            self._set_cookie(
                "silver_website_session", silver_website_session,
                domain=cookie_domain("silver_website_session"),
            )

    def _resolve_cookie_path(self, path: str | Path | None) -> Path:
        target = Path(path) if path is not None else self.cookie_file
        if target is None:
            raise ValueError("No cookie file path provided")
        return target

    def save_cookies(self, path: str | Path | None = None) -> Path:
        """Persist the cookie jar (including expiry updates) to JSON."""
        target = self._resolve_cookie_path(path)
        data = [
            {"name": c.name, "value": c.value, "domain": c.domain,
             "path": c.path, "expires": c.expires, "secure": c.secure}
            for c in self._cookie_jar()
        ]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        return target

    def load_cookies(self, path: str | Path | None = None) -> None:
        """Load cookies saved by :meth:`save_cookies` (or a flat ``{name: value}`` dict)."""
        target = self._resolve_cookie_path(path)
        raw = json.loads(target.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            self.set_cookies(raw)
            return

        for entry in raw:
            if not isinstance(entry, dict) or not entry.get("name"):
                continue
            self._set_cookie(
                entry["name"], entry.get("value", ""),
                domain=entry.get("domain") or DEFAULT_COOKIE_DOMAIN,
                path=entry.get("path") or "/",
                expires=entry.get("expires"),
                secure=bool(entry.get("secure", True)),
            )
            if entry["name"] == "he_passport_device_id" and not self.udid:
                self.udid = entry.get("value")
            if entry["name"] == "passportLogin":
                self.passport_login = entry.get("value", "")

    def _maybe_save_cookies(self) -> None:
        if self.auto_save_cookies and self.cookie_file is not None:
            self.save_cookies(self.cookie_file)

    # -- Header builders ---------------------------------------------------

    def _build_encrypted_headers(
        self, envelope: EncryptedEnvelope, *, extra_headers: Mapping[str, str] | None = None,
    ) -> dict[str, str]:
        headers = {
            "Accept": "*/*",
            "Content-Type": "application/json; charset=UTF-8",
            "Lys-Service": "web",
            "Lys-Client-Pub": envelope.client_pub_b64,
            "lys-request-base64encoded": "true",
            "Lys-SessionId": self.session_id,
            "Lys-TraceId": str(uuid.uuid4()),
            "Origin": WEB_BASE_URL,
            "Referer": f"{WEB_BASE_URL}/",
        }
        if extra_headers:
            headers.update(extra_headers)
        return headers

    @staticmethod
    def _build_gift_headers() -> dict[str, str]:
        return {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Origin": WEB_BASE_URL,
            "Referer": f"{WEB_BASE_URL}/special/gift/",
        }

    # -- Payload builders --------------------------------------------------

    def _build_token_payload(
        self, *, channel_token: str | None = None, hei_token: str | None = None,
        udid: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {"appId": self.app_id, "udid": self._get_device_id(udid)}
        if channel_token is not None:
            payload["channelToken"] = channel_token
        if hei_token is not None:
            payload["heiToken"] = hei_token
        return payload

    @staticmethod
    def _build_roles_payload(role_query_scope: str = "ALL", **filters: Any) -> dict[str, Any]:
        return {"roleQueryScope": role_query_scope, **filters}

    @staticmethod
    def _resolve_role_ids(
        role: Role | None = None,
        role_id: str | None = None,
        world_id: str | None = None,
    ) -> tuple[str | None, str | None]:
        """Fill missing role/world IDs from a ``Role`` object.

        Explicit ``role_id`` / ``world_id`` arguments always take precedence.
        """
        if role is not None:
            role_id = role_id or role.role_uid
            world_id = world_id or role.server_id
        return role_id, world_id

    def _build_exchange_payload(
        self, token: TokenInfo, code: str, *, role_id: str, world_id: str,
        lang: str | None = None, utm_source: str = "", utm_medium: str = "",
        utm_campaign: str = "",
    ) -> dict[str, Any]:
        return {
            "channelToken": token.channel_token,
            "channelName": token.channel_name,
            "heiToken": token.hei_token,
            "passportId": token.passport_id,
            "roleId": role_id,
            "worldId": world_id,
            "code": code.strip(),
            "lang": lang or self.lang,
            "utm_source": utm_source,
            "utm_medium": utm_medium,
            "utm_campaign": utm_campaign,
        }

    def _build_history_payload(
        self, token: TokenInfo, *, role_id: str, world_id: str | None = None,
        page: int = 1, lang: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "channelToken": token.channel_token,
            "channelName": token.channel_name,
            "heiToken": token.hei_token,
            "passportId": token.passport_id,
            "roleId": role_id,
            "page": page,
            "lang": lang or self.lang,
        }
        if world_id:
            payload["worldId"] = world_id
        return payload

    # -- Response parsers / error validation -------------------------------

    @staticmethod
    def _parse_encrypted_body(body_text: str, shared_key: bytes) -> dict[str, Any]:
        """Decode a login API response body.

        Real responses are a plain JSON envelope whose ``data`` holds the
        AES-GCM Base64 ciphertext::

            {"code": 0, "message": "", "data": "<ciphertext>"}
            {"code": 1028, "message": "PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)", "data": null}

        * ``code != 0`` is returned as-is without attempting decryption so the
          caller can raise a clean ``AuthError`` / ``RoleQueryError``.
        * ``code == 0`` with a non-empty string ``data`` is decrypted and
          returned as ``{"code", "message", "data", "ret"}`` to match the
          ``_parse_token_response`` / ``_parse_roles_response`` helpers.
        * Bodies that are not JSON are treated as legacy raw Base64 ciphertext
          and decrypted directly.
        """
        body_text = (body_text or "").strip()
        if not body_text:
            return {}

        plain: Any = None
        try:
            plain = json.loads(body_text)
        except json.JSONDecodeError:
            plain = None

        # A JSON string literal (e.g. "<ciphertext>") is still ciphertext.
        if isinstance(plain, str):
            body_text = plain.strip()
            plain = None
        elif isinstance(plain, dict):
            is_envelope = "code" in plain and ("message" in plain or "data" in plain)
            if not is_envelope:
                # Plaintext JSON response from the service.
                return plain
            try:
                envelope = APIEnvelope.model_validate(plain)
            except ValidationError:
                return plain
            payload = envelope.model_dump()
            if envelope.code != 0:
                return payload
            data = envelope.data
            if isinstance(data, str) and data.strip():
                decrypted = decrypt_response(data.strip(), shared_key)
            elif isinstance(data, (dict, list)):
                decrypted = data
            else:
                return payload
            return {
                "code": envelope.code,
                "message": envelope.message,
                "data": decrypted,
                "ret": decrypted,
            }
        elif plain is not None:
            return {"raw": plain}

        # Legacy/raw transport: the whole body is a Base64 AES-GCM string.
        if not body_text:
            return {}
        decoded = decrypt_response(body_text, shared_key)
        return decoded if isinstance(decoded, dict) else {"raw": decoded}

    @staticmethod
    def _parse_token_response(data: dict[str, Any]) -> TokenInfo:
        code = data.get("code")
        if code not in (None, 0):
            message = data.get("message") or "fetchCurrentToken failed"
            raise AuthError(code, str(message), raw=data)
        ret = data.get("ret") if isinstance(data.get("ret"), dict) else data
        return TokenInfo.from_dict(ret)

    @staticmethod
    def _parse_roles_response(data: dict[str, Any]) -> list[Role]:
        """Return roles, or ``[]`` when the account has no character yet.

        An account that was created without launching the game answers with no
        usable ``ret``/``list`` (``None``, ``""``, ``{}``, ``{"list": null}``
        or ``{"list": []}``); all of those map to an empty list instead of
        raising ``AttributeError`` / ``TypeError``.
        """
        if not isinstance(data, dict):
            return []
        code = data.get("code")
        if code not in (None, 0):
            message = data.get("message") or "Failed to query roles"
            raise RoleQueryError(code, str(message), raw=data)
        ret = data.get("ret")
        if not isinstance(ret, dict):
            ret = data.get("data")
        if not isinstance(ret, dict):
            return []
        items = ret.get("list")
        if not isinstance(items, list):
            return []
        return [Role.from_dict(item) for item in items if isinstance(item, dict)]

    @staticmethod
    def _parse_exchange_response(
        data: dict[str, Any], *, raise_for_code: bool = False,
    ) -> ExchangeResult:
        resp_code = int(data.get("code", -1))
        desc = str(data.get("desc", ""))
        result = ExchangeResult(ok=resp_code == 0, code=resp_code, message=desc, raw=data)
        if raise_for_code and not result.ok:
            raise ExchangeError(resp_code, desc, raw=data)
        return result

    @staticmethod
    def _parse_history_response(data: dict[str, Any], *, page: int = 1) -> GiftHistoryPage:
        if int(data.get("code", -1)) != 0:
            raise ExchangeError(data.get("code"), str(data.get("desc", "")), raw=data)
        inner = data.get("data") if isinstance(data.get("data"), dict) else {}
        raw_list = inner.get("list") if isinstance(inner.get("list"), list) else []
        records = [GiftRecord.from_dict(item) for item in raw_list if isinstance(item, dict)]
        return GiftHistoryPage(
            records=records,
            total=int(inner.get("total", len(records))),
            page=int(inner.get("page", page)),
            limit=int(inner.get("limit", 10)),
        )
