from __future__ import annotations

import asyncio
import json
import threading
from collections.abc import Callable
from typing import Any

import websockets

from zca.crypto import decode_event_data
from zca.enums import CloseReason, ThreadType
from zca.errors import ZaloApiError
from zca.events import EventEmitter
from zca.models import (
    GroupMessage,
    GroupTyping,
    Reaction,
    Undo,
    UserMessage,
    UserTyping,
    initialize_friend_event,
    initialize_group_event,
)
from zca.utils import get_friend_event_type, get_group_event_type, make_url, now_ms


def get_header(buffer: bytes) -> tuple[int, int, int]:
    if len(buffer) < 4:
        raise ZaloApiError("Invalid header")
    return buffer[0], int.from_bytes(buffer[1:3], "little"), buffer[3]


getHeader = get_header


class Listener(EventEmitter):
    def __init__(self, ctx: Any, urls: list[str]) -> None:
        super().__init__()
        if not ctx.cookie:
            raise ZaloApiError("Cookie is not available")
        if not ctx.user_agent:
            raise ZaloApiError("User agent is not available")
        self.ctx = ctx
        self.urls = urls or []
        self.ws_url = make_url(ctx, self.urls[0], {"t": now_ms()}) if self.urls else ""
        self.ws: Any | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._id = 0
        self.cipher_key: str | None = None
        self.self_listen = bool(ctx.options.self_listen)
        self.on_connected_callback: Callable[[], Any] = lambda: None
        self.on_closed_callback: Callable[[CloseReason, str], Any] = lambda code, reason: None
        self.on_error_callback: Callable[[Any], Any] = lambda error: None
        self.on_message_callback: Callable[[Any], Any] = lambda message: None

    def onConnected(self, callback: Any) -> None:
        self.on_connected_callback = callback

    def onClosed(self, callback: Any) -> None:
        self.on_closed_callback = callback

    def onError(self, callback: Any) -> None:
        self.on_error_callback = callback

    def onMessage(self, callback: Any) -> None:
        self.on_message_callback = callback

    def start(
        self,
        options: dict[str, Any] | None = None,
        *,
        retryOnClose: bool | None = None,
        retry_on_close: bool | None = None,
    ) -> None:
        if self.ws is not None or (self._thread and self._thread.is_alive()):
            raise ZaloApiError("Already started")
        retry = bool((options or {}).get("retryOnClose", False) if retryOnClose is None else retryOnClose)
        if retry_on_close is not None:
            retry = retry_on_close
        self._stop.clear()
        self._thread = threading.Thread(target=self._run_loop, args=(retry,), daemon=True)
        self._thread.start()

    def _run_loop(self, retry_on_close: bool) -> None:
        self._loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self._loop)
        self._loop.run_until_complete(self._connect_once(retry_on_close))

    async def _connect_once(self, retry_on_close: bool) -> None:
        headers = {
            "accept-encoding": "gzip, deflate, br, zstd",
            "accept-language": "en-US,en;q=0.9",
            "cache-control": "no-cache",
            "origin": "https://chat.zalo.me",
            "user-agent": self.ctx.user_agent,
            "cookie": self.ctx.cookie.get_cookie_string("https://chat.zalo.me")
            if hasattr(self.ctx.cookie, "get_cookie_string")
            else "",
        }
        try:
            async with websockets.connect(self.ws_url, additional_headers=headers) as ws:
                self.ws = ws
                self.on_connected_callback()
                self.emit("connected")
                async for data in ws:
                    if self._stop.is_set():
                        break
                    if isinstance(data, str):
                        continue
                    await self._handle_frame(bytes(data))
        except Exception as exc:
            self.on_error_callback(exc)
            self.emit("error", exc)
        finally:
            self.reset()
            if not retry_on_close:
                self.on_closed_callback(CloseReason.ManualClosure, "")
                self.emit("closed", CloseReason.ManualClosure, "")

    async def _handle_frame(self, data: bytes) -> None:
        version, cmd, sub_cmd = get_header(data[:4])
        text = data[4:].decode("utf-8")
        if not text:
            return
        parsed = json.loads(text)
        if version == 1 and cmd == 1 and sub_cmd == 1 and "key" in parsed:
            self.cipher_key = parsed["key"]
            self.emit("cipher_key", parsed["key"])
            return
        decoded = None
        try:
            decoded_root = decode_event_data(parsed, self.cipher_key)
            decoded = decoded_root.get("data", decoded_root) if isinstance(decoded_root, dict) else decoded_root
        except Exception as exc:
            self.on_error_callback(exc)
            self.emit("error", exc)
            return
        self.route_decoded_event(version, cmd, sub_cmd, decoded)

    def route_decoded_event(self, version: int, cmd: int, sub_cmd: int, decoded: dict[str, Any]) -> None:
        if version == 1 and cmd == 501 and sub_cmd == 0:
            for msg in decoded.get("msgs", []):
                obj = (
                    Undo(self.ctx.uid, msg, False)
                    if isinstance(msg.get("content"), dict) and "deleteMsg" in msg["content"]
                    else UserMessage(self.ctx.uid, msg)
                )
                if getattr(obj, "isSelf", False) and not self.self_listen:
                    continue
                self.emit("undo" if isinstance(obj, Undo) else "message", obj)
                if isinstance(obj, UserMessage):
                    self.on_message_callback(obj)
        elif version == 1 and cmd == 521 and sub_cmd == 0:
            for msg in decoded.get("groupMsgs", []):
                obj = (
                    Undo(self.ctx.uid, msg, True)
                    if isinstance(msg.get("content"), dict) and "deleteMsg" in msg["content"]
                    else GroupMessage(self.ctx.uid, msg)
                )
                if getattr(obj, "isSelf", False) and not self.self_listen:
                    continue
                self.emit("undo" if isinstance(obj, Undo) else "message", obj)
                if isinstance(obj, GroupMessage):
                    self.on_message_callback(obj)
        elif version == 1 and cmd == 601 and sub_cmd == 0:
            for control in decoded.get("controls", []):
                content = control.get("content", {})
                act_type = content.get("act_type")
                if act_type == "file_done":
                    data = {"fileUrl": content.get("data", {}).get("url"), "fileId": content.get("fileId")}
                    callback = self.ctx.upload_callbacks.get(str(content.get("fileId")))
                    if callback:
                        callback(data)
                    self.ctx.upload_callbacks.delete(str(content.get("fileId")))
                    self.emit("upload_attachment", data)
                elif act_type == "group" and content.get("act") != "join_reject":
                    raw = content.get("data")
                    data = json.loads(raw) if isinstance(raw, str) else raw
                    group_event = initialize_group_event(
                        self.ctx.uid, data or {}, get_group_event_type(content.get("act", "")), content.get("act", "")
                    )
                    if not (group_event.isSelf and not self.self_listen):
                        self.emit("group_event", group_event)
                elif act_type == "fr" and content.get("act") != "req":
                    raw = content.get("data")
                    data = json.loads(raw) if isinstance(raw, str) and raw.startswith("{") else raw
                    friend_event = initialize_friend_event(
                        self.ctx.uid, data, get_friend_event_type(content.get("act", ""))
                    )
                    if not (friend_event.isSelf and not self.self_listen):
                        self.emit("friend_event", friend_event)
        elif cmd == 612:
            for react in decoded.get("reacts", []):
                reaction = Reaction(self.ctx.uid, react, False)
                if not (reaction.isSelf and not self.self_listen):
                    self.emit("reaction", reaction)
            for react in decoded.get("reactGroups", []):
                reaction = Reaction(self.ctx.uid, react, True)
                if not (reaction.isSelf and not self.self_listen):
                    self.emit("reaction", reaction)
        elif cmd in {610, 611}:
            is_group = cmd == 611
            reacts = decoded.get("reactGroups" if is_group else "reacts", [])
            self.emit("old_reactions", [Reaction(self.ctx.uid, react, is_group) for react in reacts], is_group)
        elif cmd == 510 and sub_cmd == 1:
            self.emit(
                "old_messages", [UserMessage(self.ctx.uid, msg) for msg in decoded.get("msgs", [])], ThreadType.User
            )
        elif cmd == 511 and sub_cmd == 1:
            self.emit(
                "old_messages",
                [GroupMessage(self.ctx.uid, msg) for msg in decoded.get("groupMsgs", [])],
                ThreadType.Group,
            )
        elif cmd == 602 and sub_cmd == 0:
            for action in decoded.get("actions", []):
                if action.get("act_type") == "typing":
                    text = action.get("data", "")
                    data = json.loads("{" + text + "}") if isinstance(text, str) else text
                    self.emit("typing", UserTyping(data) if action.get("act") == "typing" else GroupTyping(data))

    def stop(self) -> None:
        self._stop.set()
        if self._loop and self.ws:
            asyncio.run_coroutine_threadsafe(self.ws.close(code=int(CloseReason.ManualClosure)), self._loop)
        self.reset()

    def send_ws(self, payload: dict[str, Any], require_id: bool = True) -> bytes | None:
        if require_id:
            payload.setdefault("data", {})["req_id"] = f"req_{self._id}"
            self._id += 1
        data = json.dumps(payload.get("data", {}), separators=(",", ":")).encode()
        frame = (
            bytes([payload["version"]]) + int(payload["cmd"]).to_bytes(2, "little") + bytes([payload["subCmd"]]) + data
        )
        if self._loop and self.ws:
            asyncio.run_coroutine_threadsafe(self.ws.send(frame), self._loop)
        return frame

    sendWs = send_ws

    def request_old_messages(self, thread_type: ThreadType, last_msg_id: str | None = None) -> bytes | None:
        return self.send_ws(
            {
                "version": 1,
                "cmd": 510 if thread_type == ThreadType.User else 511,
                "subCmd": 1,
                "data": {"first": True, "lastId": last_msg_id, "preIds": []},
            }
        )

    requestOldMessages = request_old_messages

    def request_old_reactions(self, thread_type: ThreadType, last_msg_id: str | None = None) -> bytes | None:
        return self.send_ws(
            {
                "version": 1,
                "cmd": 610 if thread_type == ThreadType.User else 611,
                "subCmd": 1,
                "data": {"first": True, "lastId": last_msg_id, "preIds": []},
            }
        )

    requestOldReactions = request_old_reactions

    def reset(self) -> None:
        self.ws = None
        self.cipher_key = None
