"""Async high-level client for Silver Palace web endpoints, backed by httpx."""

from __future__ import annotations

import json
import uuid
from http.cookiejar import Cookie
from pathlib import Path
from typing import Any, Mapping

import httpx

from .client import (
    DEFAULT_APP_ID,
    DEFAULT_DC_APP_ID,
    DEFAULT_USER_AGENT,
    GIFT_API_BASE_URL,
    LOGIN_BASE_URL,
    WEB_BASE_URL,
)
from .crypto import (
    DEFAULT_SERVER_PUBLIC_KEY_B64,
    decrypt_response,
    encrypt_payload,
)
from .errors import (
    AuthError,
    ExchangeError,
    RoleQueryError,
)
from .models import (
    ExchangeResult,
    GiftHistoryPage,
    GiftRecord,
    Role,
    TokenInfo,
)


def _make_cookie(
    name: str,
    value: str,
    *,
    domain: str,
    path: str = "/",
    expires: int | float | None = None,
    secure: bool = False,
) -> Cookie:
    """Build an ``http.cookiejar.Cookie`` with domain/path/expiry preserved."""
    expires_at = int(expires) if expires is not None else None
    return Cookie(
        version=0,
        name=name,
        value=value,
        port=None,
        port_specified=False,
        domain=domain,
        domain_specified=bool(domain),
        domain_initial_dot=domain.startswith("."),
        path=path,
        path_specified=bool(path),
        secure=secure,
        expires=expires_at,
        discard=expires_at is None,
        comment=None,
        comment_url=None,
        rest={},
    )


class AsyncClient:
    """Asynchronous Silver Palace API client with automatic cookie persistence.

    Uses ``httpx.AsyncClient`` so sliding ``Set-Cookie`` updates (especially
    ``passportLogin`` on ``login.elementagames.com``) are applied automatically
    and saved back to disk via :meth:`save_cookies`, after each request when
    ``cookie_file`` is set, or on context-manager exit. The context manager is
    optional: cookies can be passed directly to ``__init__`` and methods can be
    awaited immediately, with :meth:`aclose` as an optional cleanup.
    """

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
        session: httpx.AsyncClient | None = None,
    ) -> None:
        self.app_id = app_id
        self.dc_app_id = dc_app_id
        self.lang = lang
        self.server_public_key_b64 = server_public_key_b64
        self.cookie_file = Path(cookie_file) if cookie_file is not None else None
        self.auto_save_cookies = auto_save_cookies
        self.timeout = timeout

        self._owns_session = session is None
        if session is not None:
            self.session = session
            self.session.headers.setdefault("User-Agent", DEFAULT_USER_AGENT)
        else:
            self.session = httpx.AsyncClient(
                headers={"User-Agent": DEFAULT_USER_AGENT},
                timeout=timeout,
            )
        self.session_id = str(uuid.uuid4())
        self.udid: str | None = None
        self.token: TokenInfo | None = None

        if self.cookie_file is not None and self.cookie_file.exists():
            self.load_cookies(self.cookie_file)
        if cookies or passport_login or device_id or silver_website_session:
            self.set_cookies(
                cookies,
                passport_login=passport_login,
                device_id=device_id,
                silver_website_session=silver_website_session,
            )

    @classmethod
    def from_cookie_file(
        cls,
        path: str | Path,
        *,
        auto_save_cookies: bool = True,
        **kwargs: Any,
    ) -> AsyncClient:
        """Create an async client backed by a JSON cookie jar file."""
        return cls(cookie_file=path, auto_save_cookies=auto_save_cookies, **kwargs)

    async def __aenter__(self) -> AsyncClient:
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        """Optional cleanup: save cookies if configured and close the transport."""
        if self.auto_save_cookies and self.cookie_file is not None:
            self.save_cookies(self.cookie_file)
        await self.session.aclose()

    def _ensure_session(self) -> httpx.AsyncClient:
        """Return an open ``httpx.AsyncClient`` for the next request.

        An internally created session that was closed by :meth:`aclose` is
        transparently recreated with its cookies preserved. A caller-supplied
        session that is closed must be replaced by the caller.
        """
        if not self.session.is_closed:
            return self.session
        if not self._owns_session:
            raise RuntimeError(
                "The provided httpx.AsyncClient session is closed; "
                "pass an open session or create a new client"
            )
        cookies = list(self.session.cookies.jar)
        self.session = httpx.AsyncClient(
            headers={"User-Agent": DEFAULT_USER_AGENT},
            timeout=self.timeout,
        )
        for cookie in cookies:
            self.session.cookies.jar.set_cookie(cookie)
        return self.session

    # ------------------------------------------------------------------
    # Cookie helpers
    # ------------------------------------------------------------------

    def _set_cookie(
        self,
        name: str,
        value: str,
        *,
        domain: str,
        path: str = "/",
        expires: int | float | None = None,
        secure: bool = False,
    ) -> None:
        self.session.cookies.jar.set_cookie(
            _make_cookie(
                name,
                value,
                domain=domain,
                path=path,
                expires=expires,
                secure=secure,
            )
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
                domain = (
                    "silverpalace.elementagames.com"
                    if name == "silver_website_session"
                    else ".elementagames.com"
                )
                self._set_cookie(name, value, domain=domain)
                if name == "he_passport_device_id" and not self.udid:
                    self.udid = value

        if passport_login:
            self._set_cookie("passportLogin", passport_login, domain=".elementagames.com")
        if device_id:
            self._set_cookie(
                "he_passport_device_id", device_id, domain=".elementagames.com"
            )
            self.udid = device_id
        if silver_website_session:
            self._set_cookie(
                "silver_website_session",
                silver_website_session,
                domain="silverpalace.elementagames.com",
            )

    def save_cookies(self, path: str | Path | None = None) -> Path:
        """Persist ``session.cookies`` (including expiry updates) to JSON."""
        target = Path(path) if path is not None else self.cookie_file
        if target is None:
            raise ValueError("No cookie file path provided")

        data = [
            {
                "name": c.name,
                "value": c.value,
                "domain": c.domain,
                "path": c.path,
                "expires": c.expires,
                "secure": c.secure,
            }
            for c in self.session.cookies.jar
        ]
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        return target

    def load_cookies(self, path: str | Path | None = None) -> None:
        """Load cookies saved by :meth:`save_cookies` (or a flat ``{name: value}`` dict)."""
        target = Path(path) if path is not None else self.cookie_file
        if target is None:
            raise ValueError("No cookie file path provided")

        raw = json.loads(target.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            self.set_cookies(raw)
            return

        for entry in raw:
            if not isinstance(entry, dict) or not entry.get("name"):
                continue
            self._set_cookie(
                entry["name"],
                entry.get("value", ""),
                domain=entry.get("domain") or ".elementagames.com",
                path=entry.get("path") or "/",
                expires=entry.get("expires"),
                secure=bool(entry.get("secure", True)),
            )
            if entry["name"] == "he_passport_device_id" and not self.udid:
                self.udid = entry.get("value")

    def _maybe_save_cookies(self) -> None:
        if self.auto_save_cookies and self.cookie_file is not None:
            self.save_cookies(self.cookie_file)

    # ------------------------------------------------------------------
    # Low-level transports
    # ------------------------------------------------------------------

    async def _encrypted_post(
        self,
        path: str,
        payload: dict[str, Any],
        *,
        extra_headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        envelope = encrypt_payload(
            payload,
            server_public_key_b64=self.server_public_key_b64,
        )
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

        url = f"{LOGIN_BASE_URL}{path}"
        resp = await self._ensure_session().post(
            url,
            content=envelope.body_b64,
            headers=headers,
            timeout=self.timeout,
        )
        resp.raise_for_status()
        self._maybe_save_cookies()

        body_text = resp.text.strip()
        if not body_text:
            return {}

        # SDK responses are Base64 AES-GCM strings; fall back to JSON if plain.
        decoded = decrypt_response(body_text, envelope.shared_key)
        if isinstance(decoded, dict):
            return decoded
        return {"raw": decoded}

    async def _gift_post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        url = f"{GIFT_API_BASE_URL}{path}"
        headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Origin": WEB_BASE_URL,
            "Referer": f"{WEB_BASE_URL}/special/gift/",
        }
        resp = await self._ensure_session().post(
            url,
            json=payload,
            headers=headers,
            timeout=self.timeout,
        )
        resp.raise_for_status()
        self._maybe_save_cookies()
        return resp.json()

    async def _require_token(self) -> TokenInfo:
        if self.token is None or not self.token.channel_token or not self.token.hei_token:
            return await self.fetch_current_token()
        return self.token

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    async def fetch_current_token(
        self,
        *,
        channel_token: str | None = None,
        hei_token: str | None = None,
        udid: str | None = None,
    ) -> TokenInfo:
        """Exchange/refresh ``passportLogin`` cookie for active game tokens."""
        device_id = (
            udid
            or self.udid
            or self.session.cookies.get("he_passport_device_id")
            or str(uuid.uuid4())
        )
        payload: dict[str, Any] = {
            "appId": self.app_id,
            "udid": device_id,
        }
        if channel_token is not None:
            payload["channelToken"] = channel_token
        if hei_token is not None:
            payload["heiToken"] = hei_token

        data = await self._encrypted_post("/api/v3/fetchCurrentToken", payload)
        code = data.get("code")
        if code not in (None, 0):
            raise AuthError(code, str(data.get("message", "fetchCurrentToken failed")), raw=data)

        ret = data.get("ret") if isinstance(data.get("ret"), dict) else data
        token = TokenInfo.from_dict(ret)
        self.token = token
        return token

    async def get_roles(
        self,
        *,
        role_query_scope: str = "ALL",
        **filters: Any,
    ) -> list[Role]:
        """Query characters linked to the authenticated Elementa account."""
        payload: dict[str, Any] = {"roleQueryScope": role_query_scope, **filters}
        data = await self._encrypted_post(
            "/api/v3/passport/role/query",
            payload,
            extra_headers={"Lys-DcAppId": self.dc_app_id},
        )
        code = data.get("code")
        if code not in (None, 0):
            raise RoleQueryError(code, str(data.get("message", "Failed to query roles")), raw=data)

        ret = data.get("ret") if isinstance(data.get("ret"), dict) else {}
        items = ret.get("list") if isinstance(ret.get("list"), list) else []
        return [Role.from_dict(item) for item in items if isinstance(item, dict)]

    async def redeem_code(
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
    ) -> ExchangeResult:
        """Redeem a gift code on ``/server/index.php/gift/exchange``."""
        token = await self._require_token()
        if not role_id or not world_id:
            roles = await self.get_roles()
            if not roles:
                raise RoleQueryError(None, "No roles found for this account")
            role_id = role_id or roles[0].role_uid
            world_id = world_id or roles[0].server_id

        payload = {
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
        data = await self._gift_post("/gift/exchange", payload)
        resp_code = int(data.get("code", -1))
        desc = str(data.get("desc", ""))
        result = ExchangeResult(ok=resp_code == 0, code=resp_code, message=desc, raw=data)

        if raise_for_code and not result.ok:
            raise ExchangeError(resp_code, desc, raw=data)
        return result

    async def get_gift_history(
        self,
        *,
        role_id: str | None = None,
        world_id: str | None = None,
        page: int = 1,
        lang: str | None = None,
    ) -> GiftHistoryPage:
        """Fetch redeemed gift history from ``/server/index.php/gift/history``."""
        token = await self._require_token()
        if not role_id:
            roles = await self.get_roles()
            if not roles:
                raise RoleQueryError(None, "No roles found for this account")
            role_id = roles[0].role_uid
            world_id = world_id or roles[0].server_id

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

        data = await self._gift_post("/gift/history", payload)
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
