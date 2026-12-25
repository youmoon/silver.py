"""Pydantic v2 models for Silver Palace API responses.

Every model accepts the wire (camelCase) aliases as well as the Python
snake_case field names (``populate_by_name=True``), tolerates unknown fields
from the service (``extra="allow"``), and keeps the untouched response dict in
a ``raw`` field that is excluded from ``repr()`` and ``model_dump()``.

Models are normal Pydantic ``BaseModel`` subclasses, so ``model_dump()``,
``model_dump_json()`` and ``model_validate()`` all work as usual. Each model
also keeps a ``from_dict()`` convenience constructor for the nested payloads
the service returns.
"""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field


def _as_str(value: Any) -> str:
    return "" if value is None else str(value)


def _as_str_or_none(value: Any) -> str | None:
    return None if value is None else str(value)


def _as_int_or_none(value: Any) -> int | None:
    if value is None or value == "":
        return None
    if isinstance(value, bool):
        return int(value)
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


class _APIModel(BaseModel):
    """Shared Pydantic configuration for response models."""

    model_config = ConfigDict(populate_by_name=True, extra="allow")


class APIEnvelope(_APIModel):
    """Plain JSON envelope that wraps every encrypted SDK response.

    Success looks like ``{"code": 0, "message": "", "data": "<ciphertext>"}``
    and failures like
    ``{"code": 1028, "message": "PASSPORT_DEVICE_NOT_TRUSTED_ERROR(1028)", "data": null}``.
    """

    code: int
    message: str = ""
    data: Any = None


class TokenInfo(_APIModel):
    """Session token information returned by ``fetchCurrentToken``."""

    channel_token: str = Field(alias="channelToken")
    hei_token: str = Field(alias="heiToken")
    passport_id: str | int | None = Field(default=None, alias="passportId")
    server_id: str | None = Field(default=None, alias="serverId")
    unionid: str | None = None
    channel_uid: str | None = Field(default=None, alias="channelUid")
    channel_name: str = Field(default="official", alias="channelName")
    login_status: str | None = Field(default=None, alias="loginStatus")
    expire_time: int | None = Field(default=None, alias="expireTime")
    raw: dict[str, Any] = Field(default_factory=dict, exclude=True, repr=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TokenInfo:
        # Handle both flat loginData and nested ret/loginData payloads.
        source: dict[str, Any] = data
        if isinstance(data.get("loginData"), dict):
            source = data["loginData"]
        elif isinstance(data.get("data"), dict):
            source = data["data"]

        server_id = source.get("serverId")
        return cls(
            channel_token=_as_str(source.get("channelToken")),
            hei_token=_as_str(source.get("heiToken")),
            passport_id=source.get("passportId"),
            server_id=None if server_id is None else str(server_id),
            unionid=_as_str_or_none(source.get("unionid")),
            channel_uid=_as_str_or_none(source.get("channelUid")),
            channel_name=_as_str(source.get("channelName")) or "official",
            login_status=_as_str_or_none(source.get("loginStatus")),
            expire_time=_as_int_or_none(source.get("expireTime")),
            raw=data,
        )


class Role(_APIModel):
    """Game character/role information returned by ``passport/role/query``."""

    role_uid: str = Field(alias="roleUid")
    server_id: str = Field(alias="serverId")
    role_name: str = Field(default="", alias="roleName")
    server_name: str = Field(default="", alias="serverName")
    app_id: str = Field(default="silver", alias="appId")
    app_name: str = Field(default="", alias="appName")
    channel_name: str = Field(default="official", alias="channelName")
    server_type: str = Field(default="", alias="serverType")
    binding_type: str = Field(default="", alias="bindingType")
    role_status: int | None = Field(default=None, alias="roleStatus")
    bind_at: int | None = Field(default=None, alias="bindAt")
    updated_at: int | None = Field(default=None, alias="updatedAt")
    raw: dict[str, Any] = Field(default_factory=dict, exclude=True, repr=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Role:
        return cls(
            role_uid=_as_str(data.get("roleUid")),
            server_id=_as_str(data.get("serverId")),
            role_name=_as_str(data.get("roleName")),
            server_name=_as_str(data.get("serverName")),
            app_id=_as_str(data.get("appId")) or "silver",
            app_name=_as_str(data.get("appName")),
            channel_name=_as_str(data.get("channelName")) or "official",
            server_type=_as_str(data.get("serverType")),
            binding_type=_as_str(data.get("bindingType")),
            role_status=_as_int_or_none(data.get("roleStatus")),
            bind_at=_as_int_or_none(data.get("bindAt")),
            updated_at=_as_int_or_none(data.get("updatedAt")),
            raw=data,
        )


class GiftRecord(_APIModel):
    """Single redeemed gift record from ``/gift/history``."""

    id: int
    code: str
    role_id: str = Field(alias="roleId")
    world_id: str = Field(alias="worldId")
    created_at: str = Field(alias="createdAt")
    raw: dict[str, Any] = Field(default_factory=dict, exclude=True, repr=False)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> GiftRecord:
        return cls(
            id=_as_int_or_none(data.get("id")) or 0,
            code=_as_str(data.get("code")),
            role_id=_as_str(data.get("roleId")),
            world_id=_as_str(data.get("worldId")),
            created_at=_as_str(data.get("createdAt")),
            raw=data,
        )


class GiftHistoryPage(_APIModel):
    """Paginated result returned by ``/gift/history``."""

    records: list[GiftRecord]
    total: int
    page: int
    limit: int = 10


class ExchangeResult(_APIModel):
    """Result returned by ``/gift/exchange``."""

    ok: bool
    code: int
    message: str = ""
    raw: dict[str, Any] = Field(default_factory=dict, exclude=True, repr=False)
