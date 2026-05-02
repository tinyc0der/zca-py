from __future__ import annotations

from typing import Any, TypedDict

from typing_extensions import NotRequired


class Credentials(TypedDict):
    imei: str
    cookie: Any
    userAgent: NotRequired[str]
    user_agent: NotRequired[str]
    language: NotRequired[str]


class AttachmentMetadata(TypedDict, total=False):
    totalSize: int
    total_size: int
    width: int
    height: int


class AttachmentSourceObject(TypedDict):
    data: bytes
    filename: str
    metadata: AttachmentMetadata


AttachmentSource = str | AttachmentSourceObject
