"""Data models for Silver Palace API responses."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class TokenInfo:
    """Session token information returned by ``fetchCurrentToken``."""

    channel_token: str
    hei_token: str
    passport_id: str | int | None = None
    server_id: str | None = None
    unionid: str | None = None
    channel_uid: str | None = None
    channel_name: str = "official"
    login_status: str | None = None
    expire_time: int | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TokenInfo:
        # Handle both flat loginData and nested ret/loginData payloads.
        source = data
        if isinstance(data.get("loginData"), dict):
            source = data["loginData"]
        elif isinstance(data.get("data"), dict):
            source = data["data"]

        return cls(
            channel_token=str(source.get("channelToken", "")),
            hei_token=str(source.get("heiToken", "")),
            passport_id=source.get("passportId"),
            server_id=str(source["serverId"]) if source.get("serverId") is not None else None,
            unionid=source.get("unionid"),
            channel_uid=source.get("channelUid"),
            channel_name=str(source.get("channelName") or "official"),
            login_status=source.get("loginStatus"),
            expire_time=source.get("expireTime"),
            raw=data,
        )


@dataclass(slots=True)
class Role:
    """Game character/role information returned by ``passport/role/query``."""

    role_uid: str
    server_id: str
    role_name: str = ""
    server_name: str = ""
    app_id: str = "silver"
    app_name: str = ""
    channel_name: str = "official"
    server_type: str = ""
    binding_type: str = ""
    role_status: int | None = None
    bind_at: int | None = None
    updated_at: int | None = None
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Role:
        return cls(
            role_uid=str(data.get("roleUid", "")),
            server_id=str(data.get("serverId", "")),
            role_name=str(data.get("roleName", "")),
            server_name=str(data.get("serverName", "")),
            app_id=str(data.get("appId", "silver")),
            app_name=str(data.get("appName", "")),
            channel_name=str(data.get("channelName") or "official"),
            server_type=str(data.get("serverType", "")),
            binding_type=str(data.get("bindingType", "")),
            role_status=data.get("roleStatus"),
            bind_at=data.get("bindAt"),
            updated_at=data.get("updatedAt"),
            raw=data,
        )


@dataclass(slots=True)
class GiftRecord:
    """Single redeemed gift record from ``/gift/history``."""

    id: int
    code: str
    role_id: str
    world_id: str
    created_at: str
    raw: dict[str, Any] = field(default_factory=dict, repr=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GiftRecord:
        return cls(
            id=int(data.get("id", 0)),
            code=str(data.get("code", "")),
            role_id=str(data.get("roleId", "")),
            world_id=str(data.get("worldId", "")),
            created_at=str(data.get("createdAt", "")),
            raw=data,
        )


@dataclass(slots=True)
class GiftHistoryPage:
    """Paginated result returned by ``/gift/history``."""

    records: list[GiftRecord]
    total: int
    page: int
    limit: int = 10


@dataclass(slots=True)
class ExchangeResult:
    """Result returned by ``/gift/exchange``."""

    ok: bool
    code: int
    message: str
    raw: dict[str, Any] = field(default_factory=dict, repr=False)
