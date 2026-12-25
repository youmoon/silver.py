"""Asynchronous client for Silver Palace web endpoints, backed by ``httpx``."""

from __future__ import annotations

from http.cookiejar import CookieJar
from pathlib import Path
from typing import Any, AsyncIterator, Mapping

import httpx

from ._base import (
    DEFAULT_APP_ID,
    DEFAULT_DC_APP_ID,
    DEFAULT_USER_AGENT,
    GIFT_API_BASE_URL,
    LOGIN_BASE_URL,
    WEB_BASE_URL,
    _BasePassport,
    make_cookie,
)
from .crypto import DEFAULT_SERVER_PUBLIC_KEY_B64, encrypt_payload
from .errors import RoleQueryError
from .models import ExchangeResult, GiftHistoryPage, GiftRecord, Role, TokenInfo


class AsyncPassport(_BasePassport):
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
        lang: str = "en",
        server_public_key_b64: str = DEFAULT_SERVER_PUBLIC_KEY_B64,
        cookie_file: str | Path | None = None,
        auto_save_cookies: bool = True,
        timeout: float = 15.0,
        session: httpx.AsyncClient | None = None,
    ) -> None:
        self._owns_session = session is None
        if session is not None:
            self.session = session
            self.session.headers.setdefault("User-Agent", DEFAULT_USER_AGENT)
        else:
            self.session = httpx.AsyncClient(
                headers={"User-Agent": DEFAULT_USER_AGENT}, timeout=timeout,
            )
        super().__init__(
            cookies, passport_login=passport_login, device_id=device_id,
            silver_website_session=silver_website_session, app_id=app_id,
            dc_app_id=dc_app_id, lang=lang, server_public_key_b64=server_public_key_b64,
            cookie_file=cookie_file, auto_save_cookies=auto_save_cookies, timeout=timeout,
        )

    async def __aenter__(self) -> AsyncPassport:
        return self

    async def __aexit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        """Optional cleanup: save cookies if configured and close the transport."""
        self._maybe_save_cookies()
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
            headers={"User-Agent": DEFAULT_USER_AGENT}, timeout=self.timeout,
        )
        for cookie in cookies:
            self.session.cookies.jar.set_cookie(cookie)
        return self.session

    # -- Transport hooks ---------------------------------------------------

    def _cookie_jar(self) -> CookieJar:
        return self.session.cookies.jar

    def _set_cookie(
        self, name: str, value: str, *, domain: str, path: str = "/",
        expires: int | float | None = None, secure: bool = False,
    ) -> None:
        cookie = make_cookie(
            name, value, domain=domain, path=path, expires=expires, secure=secure,
        )
        self.session.cookies.jar.set_cookie(cookie)

    # -- Low-level transports ----------------------------------------------

    async def _encrypted_post(
        self, path: str, payload: dict[str, Any],
        *, extra_headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        envelope = encrypt_payload(payload, server_public_key_b64=self.server_public_key_b64)
        headers = self._build_encrypted_headers(envelope, extra_headers=extra_headers)
        resp = await self._ensure_session().post(
            f"{LOGIN_BASE_URL}{path}", content=envelope.body_b64,
            headers=headers, timeout=self.timeout,
        )
        resp.raise_for_status()
        self._sync_cookie_state()
        self._maybe_save_cookies()
        return self._parse_encrypted_body(resp.text, envelope.shared_key)

    async def _gift_post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        resp = await self._ensure_session().post(
            f"{GIFT_API_BASE_URL}{path}", json=payload,
            headers=self._build_gift_headers(), timeout=self.timeout,
        )
        resp.raise_for_status()
        self._sync_cookie_state()
        self._maybe_save_cookies()
        return resp.json()

    async def _require_token(self) -> TokenInfo:
        if self.token is None or not self.token.channel_token or not self.token.hei_token:
            return await self.fetch_current_token()
        return self.token

    # -- Public API methods ------------------------------------------------

    async def fetch_current_token(
        self, *, channel_token: str | None = None, hei_token: str | None = None,
        udid: str | None = None,
    ) -> TokenInfo:
        """Exchange/refresh ``passportLogin`` cookie for active game tokens."""
        payload = self._build_token_payload(
            channel_token=channel_token, hei_token=hei_token, udid=udid,
        )
        data = await self._encrypted_post("/api/v3/fetchCurrentToken", payload)
        self.token = self._parse_token_response(data)
        return self.token

    async def update_passport(self) -> str | None:
        """Refresh the ``passportLogin`` cookie and return its new value.

        Calls :meth:`fetch_current_token` so the server's sliding ``Set-Cookie``
        renewal is applied and ``self.token`` is refreshed, then mirrors the
        updated cookie to ``self.passport_login`` and saves the cookie file
        when automatic saving is enabled. Returns the refreshed
        ``passportLogin`` value, or ``None`` if the jar has none.
        """
        await self.fetch_current_token()
        self._sync_cookie_state()
        self._maybe_save_cookies()
        return self.passport_login

    async def get_roles(self, *, role_query_scope: str = "ALL", **filters: Any) -> list[Role]:
        """Query characters linked to the authenticated Elementa account."""
        data = await self._encrypted_post(
            "/api/v3/passport/role/query",
            self._build_roles_payload(role_query_scope, **filters),
            extra_headers={"Lys-DcAppId": self.dc_app_id},
        )
        return self._parse_roles_response(data)

    async def redeem_code(
        self, code: str, *, role: Role | None = None,
        role_id: str | None = None, world_id: str | None = None,
        lang: str | None = None, utm_source: str = "", utm_medium: str = "",
        utm_campaign: str = "", raise_for_code: bool = False,
    ) -> ExchangeResult:
        """Redeem a gift code on ``/server/index.php/gift/exchange``."""
        token = await self._require_token()
        role_id, world_id = self._resolve_role_ids(role, role_id, world_id)
        if not role_id or not world_id:
            roles = await self.get_roles()
            if not roles:
                raise RoleQueryError(
                    None,
                    "No roles found for this account. Launch the game and create a character first.",
                )
            role_id = role_id or roles[0].role_uid
            world_id = world_id or roles[0].server_id

        payload = self._build_exchange_payload(
            token, code, role_id=role_id, world_id=world_id, lang=lang,
            utm_source=utm_source, utm_medium=utm_medium, utm_campaign=utm_campaign,
        )
        data = await self._gift_post("/gift/exchange", payload)
        return self._parse_exchange_response(data, raise_for_code=raise_for_code)

    async def get_gift_history(
        self, *, role: Role | None = None,
        role_id: str | None = None, world_id: str | None = None,
        page: int = 1, lang: str | None = None,
    ) -> GiftHistoryPage:
        """Fetch redeemed gift history from ``/server/index.php/gift/history``."""
        token = await self._require_token()
        role_id, world_id = self._resolve_role_ids(role, role_id, world_id)
        if not role_id:
            roles = await self.get_roles()
            if not roles:
                raise RoleQueryError(
                    None,
                    "No roles found for this account. Launch the game and create a character first.",
                )
            role_id = roles[0].role_uid
            world_id = world_id or roles[0].server_id

        payload = self._build_history_payload(
            token, role_id=role_id, world_id=world_id, page=page, lang=lang,
        )
        data = await self._gift_post("/gift/history", payload)
        return self._parse_history_response(data, page=page)

    async def iter_gift_history(
        self, *, role: Role | None = None,
        role_id: str | None = None, world_id: str | None = None,
        limit: int | None = None, lang: str | None = None,
    ) -> AsyncIterator[GiftRecord]:
        """Yield gift history records, fetching pages automatically.

        The role is resolved once for the whole run. Iteration stops after
        ``limit`` records, or when the service reports no more records. A
        ``limit`` of 0 (or less) sends no request and yields nothing.
        """
        if limit is not None and limit <= 0:
            return

        role_id, world_id = self._resolve_role_ids(role, role_id, world_id)
        if not role_id:
            roles = await self.get_roles()
            if not roles:
                raise RoleQueryError(
                    None,
                    "No roles found for this account. Launch the game and create a character first.",
                )
            role_id = roles[0].role_uid
            world_id = world_id or roles[0].server_id

        yielded = 0
        page = 1
        while True:
            page_data = await self.get_gift_history(
                role_id=role_id, world_id=world_id, page=page, lang=lang,
            )
            records = page_data.records
            for record in records:
                yield record
                yielded += 1
                if limit is not None and yielded >= limit:
                    return
            if not records or yielded >= page_data.total:
                return
            if len(records) < page_data.limit:
                return
            page += 1
