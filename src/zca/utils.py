from __future__ import annotations

import hashlib
import json
import mimetypes
import os
import time
import uuid
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from .crypto import ParamsEncryptor, decodeAES, decodeEventData, decryptResp, encodeAES
from .enums import FriendEventType, GroupEventType
from .errors import ZaloApiError, ZaloApiMissingImageMetadataGetter


def has_own(obj: dict[str, Any], key: str) -> bool:
    return key in obj


hasOwn = has_own


def _stringify_for_sign(value: Any) -> str:
    if value is True:
        return "true"
    if value is False:
        return "false"
    if value is None:
        return "null"
    return str(value)


def get_sign_key(type: str, params: dict[str, Any]) -> str:
    seed = "zsecure" + type + "".join(_stringify_for_sign(params[key]) for key in sorted(params))
    return hashlib.md5(seed.encode()).hexdigest()


getSignKey = get_sign_key


def make_url(
    ctx: Any, base_url: str, params: dict[str, str | int | float] | None = None, api_version: bool = True
) -> str:
    parsed = urlparse(base_url)
    query = parse_qsl(parsed.query, keep_blank_values=True)
    query.extend((key, str(value)) for key, value in (params or {}).items())
    keys = {key for key, _ in query}
    if api_version:
        if "zpw_ver" not in keys:
            query.append(("zpw_ver", str(ctx.API_VERSION)))
        if "zpw_type" not in keys:
            query.append(("zpw_type", str(ctx.API_TYPE)))
    return urlunparse(parsed._replace(query=urlencode(query)))


makeURL = make_url


class Logger:
    def __init__(self, ctx: Any) -> None:
        self.ctx = ctx

    def _enabled(self) -> bool:
        return bool(getattr(getattr(self.ctx, "options", None), "logging", True))

    def verbose(self, *args: Any) -> None:
        if self._enabled():
            print("VERBOSE", *args)

    def info(self, *args: Any) -> None:
        if self._enabled():
            print("INFO", *args)

    def warn(self, *args: Any) -> None:
        if self._enabled():
            print("WARN", *args)

    def error(self, *args: Any) -> None:
        if self._enabled():
            print("ERROR", *args)

    def success(self, *args: Any) -> None:
        if self._enabled():
            print("SUCCESS", *args)

    def timestamp(self, *args: Any) -> None:
        if self._enabled():
            print(f"[{time.strftime('%Y-%m-%dT%H:%M:%S')}Z]", *args)


def logger(ctx: Any) -> Logger:
    return Logger(ctx)


def generate_zalo_uuid(user_agent: str) -> str:
    return f"{uuid.uuid4()}-{hashlib.md5(user_agent.encode()).hexdigest()}"


generateZaloUUID = generate_zalo_uuid


def get_client_message_type(msg_type: str) -> int:
    return {
        "webchat": 1,
        "chat.voice": 31,
        "chat.photo": 32,
        "chat.sticker": 36,
        "chat.doodle": 37,
        "chat.recommended": 38,
        "chat.link": 38,
        "chat.video.msg": 44,
        "share.file": 46,
        "chat.gif": 49,
        "chat.location.new": 43,
    }.get(msg_type, 1)


getClientMessageType = get_client_message_type


def str_pad_left(value: int | str, pad: str, length: int) -> str:
    text = str(value)
    if len(text) == length:
        return text
    if len(text) > length:
        return text[-length:]
    return pad * (length - len(text)) + text


strPadLeft = str_pad_left


def format_time(format: str, timestamp: int | None = None) -> str:
    local = time.localtime((timestamp if timestamp is not None else int(time.time() * 1000)) / 1000)
    return (
        format.replace("%H", f"{local.tm_hour:02d}")
        .replace("%M", f"{local.tm_min:02d}")
        .replace("%S", f"{local.tm_sec:02d}")
        .replace("%d", f"{local.tm_mday:02d}")
        .replace("%m", f"{local.tm_mon:02d}")
        .replace("%Y", str(local.tm_year))
    )


formatTime = format_time


def get_full_time_from_millisecond(value: int) -> str:
    local = time.localtime(value / 1000)
    return f"{local.tm_hour:02d}:{local.tm_min:02d} {local.tm_mday:02d}/{local.tm_mon:02d}/{local.tm_year}"


getFullTimeFromMillisecond = get_full_time_from_millisecond


def get_file_extension(path: str) -> str:
    return Path(path).suffix[1:]


getFileExtension = get_file_extension


def get_file_name(path: str) -> str:
    return Path(path).name


getFileName = get_file_name


def get_file_size(file_path: str) -> int:
    return os.path.getsize(file_path)


getFileSize = get_file_size


def remove_undefined_keys(data: dict[str, Any]) -> dict[str, Any]:
    for key in list(data):
        if data[key] is None:
            del data[key]
    return data


removeUndefinedKeys = remove_undefined_keys


def get_group_event_type(act: str) -> GroupEventType:
    return {
        "join_request": GroupEventType.JOIN_REQUEST,
        "join": GroupEventType.JOIN,
        "leave": GroupEventType.LEAVE,
        "remove_member": GroupEventType.REMOVE_MEMBER,
        "block_member": GroupEventType.BLOCK_MEMBER,
        "update_setting": GroupEventType.UPDATE_SETTING,
        "update_avatar": GroupEventType.UPDATE_AVATAR,
        "update": GroupEventType.UPDATE,
        "new_link": GroupEventType.NEW_LINK,
        "add_admin": GroupEventType.ADD_ADMIN,
        "remove_admin": GroupEventType.REMOVE_ADMIN,
        "new_pin_topic": GroupEventType.NEW_PIN_TOPIC,
        "update_pin_topic": GroupEventType.UPDATE_PIN_TOPIC,
        "update_topic": GroupEventType.UPDATE_TOPIC,
        "update_board": GroupEventType.UPDATE_BOARD,
        "remove_board": GroupEventType.REMOVE_BOARD,
        "reorder_pin_topic": GroupEventType.REORDER_PIN_TOPIC,
        "unpin_topic": GroupEventType.UNPIN_TOPIC,
        "remove_topic": GroupEventType.REMOVE_TOPIC,
        "accept_remind": GroupEventType.ACCEPT_REMIND,
        "reject_remind": GroupEventType.REJECT_REMIND,
        "remind_topic": GroupEventType.REMIND_TOPIC,
    }.get(act, GroupEventType.UNKNOWN)


getGroupEventType = get_group_event_type


def get_friend_event_type(act: str) -> FriendEventType:
    return {
        "add": FriendEventType.ADD,
        "remove": FriendEventType.REMOVE,
        "block": FriendEventType.BLOCK,
        "unblock": FriendEventType.UNBLOCK,
        "block_call": FriendEventType.BLOCK_CALL,
        "unblock_call": FriendEventType.UNBLOCK_CALL,
        "req_v2": FriendEventType.REQUEST,
        "reject": FriendEventType.REJECT_REQUEST,
        "undo_req": FriendEventType.UNDO_REQUEST,
        "seen_fr_req": FriendEventType.SEEN_FRIEND_REQUEST,
        "pin_unpin": FriendEventType.PIN_UNPIN,
        "pin_create": FriendEventType.PIN_CREATE,
    }.get(act, FriendEventType.UNKNOWN)


getFriendEventType = get_friend_event_type


def get_md5_large_file_object(source: Any, file_size: int | None = None) -> dict[str, Any]:
    if isinstance(source, str):
        data = Path(source).read_bytes()
    else:
        data = source["data"] if isinstance(source, dict) else source.data
    size = file_size if file_size is not None else len(data)
    chunk_size = 2_097_152
    chunks = max(1, (size + chunk_size - 1) // chunk_size)
    md5 = hashlib.md5()
    for index in range(chunks):
        start = index * chunk_size
        md5.update(data[start : min(start + chunk_size, size)])
    return {"currentChunk": chunks, "data": md5.hexdigest()}


getMd5LargeFileObject = get_md5_large_file_object


def encrypt_pin(pin: str) -> str:
    return hashlib.md5(pin.encode()).hexdigest()


encryptPin = encrypt_pin


def validate_pin(encrypted_pin: str, pin: str) -> bool:
    return hashlib.md5(pin.encode()).hexdigest() == encrypted_pin


validatePin = validate_pin


def hex_to_negative_color(hex_value: str) -> int:
    if not hex_value.startswith("#"):
        hex_value = "#" + hex_value
    value = hex_value[1:]
    if len(value) == 6:
        value = "FF" + value
    decimal = int(value, 16)
    return decimal - 4_294_967_296 if decimal > 0x7FFFFFFF else decimal


hexToNegativeColor = hex_to_negative_color


def negative_color_to_hex(negative_color: int) -> str:
    positive = negative_color + 4_294_967_296
    return "#" + f"{positive:x}"[-6:].zfill(6)


negativeColorToHex = negative_color_to_hex


def get_image_metadata(ctx: Any, file_path: str) -> dict[str, Any]:
    getter = getattr(ctx.options, "image_metadata_getter", None)
    if getter is None:
        raise ZaloApiMissingImageMetadataGetter()
    image_data = getter(file_path)
    if not image_data:
        raise ZaloApiError("Failed to get image metadata")
    return {
        "fileName": get_file_name(file_path),
        "totalSize": image_data.get("size", image_data.get("totalSize", image_data.get("total_size"))),
        "width": image_data.get("width"),
        "height": image_data.get("height"),
    }


getImageMetaData = get_image_metadata


def get_gif_metadata(ctx: Any, file_path: str) -> dict[str, Any]:
    return get_image_metadata(ctx, file_path)


getGifMetaData = get_gif_metadata


def guess_content_type(path: str) -> str:
    return mimetypes.guess_type(path)[0] or "application/octet-stream"


def now_ms() -> int:
    return int(time.time() * 1000)


def json_dumps_compact(value: Any) -> str:
    return json.dumps(value, separators=(",", ":"), ensure_ascii=False)


__all__ = [
    "ParamsEncryptor",
    "decodeAES",
    "decodeEventData",
    "decryptResp",
    "encodeAES",
    "getSignKey",
    "get_sign_key",
    "makeURL",
    "make_url",
]
