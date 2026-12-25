"""Shared constants, cookie persistence, payload builders and response parsers.

``SilverClient`` (sync, requests) and ``SilverAsyncClient`` (async, httpx)
inherit from :class:`_BaseSilverClient`; subclasses only add the transport,
cookie-jar hooks and sync/async method shells.
"""

from __future__ import annotations

import json
import uuid
from http.cookiejar import Cookie, CookieJar
from pathlib import Path
from typing import Any, Mapping, TypeVar

from .crypto import DEFAULT_SERVER_PUBLIC_KEY_B64, EncryptedEnvelope, decrypt_response
from .errors import AuthError, ExchangeError, RoleQueryError
from .models import ExchangeResult, GiftHistoryPage, GiftRecord, Role, TokenInfo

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

DEFAULT_COOKIE_DOMAIN = ".elementagames.com"
WEBSITE_COOKIE_DOMAIN = "silverpalace.elementagames.com"

_ClientT = TypeVar("_ClientT", bound="_BaseSilverClient")


def cookie_domain(name: str) -> str:
    """Return the cookie domain Elementa uses for ``name``."""
    return WEBSITE_COOKIE_DOMAIN if name == "silver_website_session" else DEFAULT_COOKIE_DOMAIN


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


class _BaseSilverClient:
    """Transport-agnostic core shared by ``SilverClient`` and ``SilverAsyncClient``.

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
        lang: str = "ko",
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

    def _get_cookie(self, name: str) -> str | None:
        for cookie in self._cookie_jar():
            if cookie.name == name:
                return cookie.value
        return None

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
                self._set_cookie(name, value, domain=cookie_domain(name))
                if name == "he_passport_device_id" and not self.udid:
                    self.udid = value
                if name == "passportLogin":
                    self.passport_login = value

        if passport_login:
            self._set_cookie("passportLogin", passport_login, domain=cookie_domain("passportLogin"))
            self.passport_login = passport_login
        if device_id:
            self._set_cookie(
                "he_passport_device_id", device_id, domain=cookie_domain("he_passport_device_id"),
            )
            self.udid = device_id
        if silver_website_session:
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
        body_text = body_text.strip()
        if not body_text:
            return {}
        # SDK responses are Base64 AES-GCM strings; fall back to JSON if plain.
        decoded = decrypt_response(body_text, shared_key)
        return decoded if isinstance(decoded, dict) else {"raw": decoded}

    @staticmethod
    def _parse_token_response(data: dict[str, Any]) -> TokenInfo:
        code = data.get("code")
        if code not in (None, 0):
            raise AuthError(code, str(data.get("message", "fetchCurrentToken failed")), raw=data)
        ret = data.get("ret") if isinstance(data.get("ret"), dict) else data
        return TokenInfo.from_dict(ret)

    @staticmethod
    def _parse_roles_response(data: dict[str, Any]) -> list[Role]:
        code = data.get("code")
        if code not in (None, 0):
            raise RoleQueryError(code, str(data.get("message", "Failed to query roles")), raw=data)
        ret = data.get("ret") if isinstance(data.get("ret"), dict) else {}
        items = ret.get("list") if isinstance(ret.get("list"), list) else []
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
