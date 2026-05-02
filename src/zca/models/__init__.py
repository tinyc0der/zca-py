from __future__ import annotations

import json
from contextlib import suppress
from dataclasses import dataclass, field
from typing import Any

from zca.enums import FriendEventType, GroupEventType, ThreadType


def _get(data: dict[str, Any], *keys: str, default: Any = None) -> Any:
    for key in keys:
        if key in data:
            return data[key]
    return default


def _json_stringify(data: Any) -> str:
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


@dataclass
class AttrDict:
    raw: dict[str, Any] = field(default_factory=dict)

    def __getattr__(self, name: str) -> Any:
        if name in self.raw:
            return self.raw[name]
        raise AttributeError(name)

    def to_dict(self) -> dict[str, Any]:
        data = dict(self.raw)
        for key, value in self.__dict__.items():
            if key != "raw":
                data[key] = value
        return data


@dataclass
class UserMessage(AttrDict):
    uid_from: str = ""
    id_to: str = ""
    msg_id: str = ""
    cli_msg_id: str = ""
    msg_type: str = ""
    content: Any = None
    quote: dict[str, Any] | None = None
    ts: Any = None
    ttl: Any = None
    thread_id: str = ""
    is_self: bool = False
    type: ThreadType = ThreadType.User

    def __init__(self, own_id: str | None, data: dict[str, Any]) -> None:
        super().__init__(data)
        raw_uid_from = str(_get(data, "uidFrom", "uid_from", default=""))
        raw_id_to = str(_get(data, "idTo", "id_to", default=""))
        self.is_self = raw_uid_from == "0"
        self.uid_from = str(own_id) if raw_uid_from == "0" and own_id is not None else raw_uid_from
        self.id_to = str(own_id) if raw_id_to == "0" and own_id is not None else raw_id_to
        self.msg_id = str(_get(data, "msgId", "msg_id", default=""))
        self.cli_msg_id = str(_get(data, "cliMsgId", "cli_msg_id", default=""))
        self.msg_type = str(_get(data, "msgType", "msg_type", default=""))
        self.content = data.get("content")
        self.quote = data.get("quote") if isinstance(data.get("quote"), dict) else None
        if self.quote and "ownerId" in self.quote:
            self.quote["ownerId"] = str(self.quote["ownerId"])
        self.ts = data.get("ts")
        self.ttl = data.get("ttl")
        self.thread_id = self.id_to if raw_uid_from == "0" else raw_uid_from
        self.type = ThreadType.User

    @property
    def uidFrom(self) -> str:
        return self.uid_from

    @property
    def idTo(self) -> str:
        return self.id_to

    @property
    def msgId(self) -> str:
        return self.msg_id

    @property
    def cliMsgId(self) -> str:
        return self.cli_msg_id

    @property
    def msgType(self) -> str:
        return self.msg_type

    @property
    def threadId(self) -> str:
        return self.thread_id

    @property
    def isSelf(self) -> bool:
        return self.is_self


@dataclass
class GroupMessage(UserMessage):
    group_id: str = ""
    type: ThreadType = ThreadType.Group

    def __init__(self, own_id: str | None, data: dict[str, Any]) -> None:
        UserMessage.__init__(self, own_id, data)
        self.group_id = str(_get(data, "groupId", "group_id", "idTo", "id_to", default=self.id_to))
        self.thread_id = self.id_to
        self.type = ThreadType.Group

    @property
    def groupId(self) -> str:
        return self.group_id


Message = UserMessage
TMessage = dict[str, Any]
TGroupMessage = dict[str, Any]


@dataclass
class Reaction(AttrDict):
    uid_from: str = ""
    msg_id: str = ""
    cli_msg_id: str = ""
    id_to: str = ""
    group_id: str = ""
    content: Any = None
    thread_id: str = ""
    is_self: bool = False
    is_group: bool = False

    def __init__(self, own_id: str | None, data: dict[str, Any], is_group: bool = False) -> None:
        super().__init__(data)
        raw_uid_from = str(_get(data, "uidFrom", "uid_from", default=""))
        raw_id_to = str(_get(data, "idTo", "id_to", default=""))
        self.uid_from = str(own_id) if raw_uid_from == "0" and own_id is not None else raw_uid_from
        self.id_to = str(own_id) if raw_id_to == "0" and own_id is not None else raw_id_to
        self.msg_id = str(_get(data, "msgId", "msg_id", default=""))
        self.cli_msg_id = str(_get(data, "cliMsgId", "cli_msg_id", default=""))
        self.group_id = str(_get(data, "groupId", "group_id", "gid", default=""))
        raw_content = data.get("content")
        if isinstance(raw_content, str):
            with suppress(json.JSONDecodeError):
                raw_content = json.loads(raw_content)
        self.content = raw_content
        self.is_group = is_group
        self.is_self = raw_uid_from == "0"
        self.thread_id = self.id_to if is_group or raw_uid_from == "0" else raw_uid_from

    @property
    def uidFrom(self) -> str:
        return self.uid_from

    @property
    def msgId(self) -> str:
        return self.msg_id

    @property
    def cliMsgId(self) -> str:
        return self.cli_msg_id

    @property
    def idTo(self) -> str:
        return self.id_to

    @property
    def groupId(self) -> str:
        return self.group_id

    @property
    def threadId(self) -> str:
        return self.thread_id

    @property
    def isSelf(self) -> bool:
        return self.is_self

    @property
    def isGroup(self) -> bool:
        return self.is_group


TReaction = dict[str, Any]


@dataclass
class Undo(AttrDict):
    thread_id: str = ""
    is_self: bool = False
    is_group: bool = False

    def __init__(self, own_id: str | None, data: dict[str, Any], is_group: bool = False) -> None:
        super().__init__(data)
        raw_uid_from = str(_get(data, "uidFrom", "uid_from", default=""))
        raw_id_to = str(_get(data, "idTo", "id_to", default=""))
        id_to = str(own_id) if raw_id_to == "0" and own_id is not None else raw_id_to
        group_id = str(_get(data, "groupId", "group_id", default=id_to))
        self.is_self = raw_uid_from == "0"
        self.is_group = is_group
        self.thread_id = group_id if is_group else (id_to if self.is_self else raw_uid_from)

    @property
    def threadId(self) -> str:
        return self.thread_id

    @property
    def isSelf(self) -> bool:
        return self.is_self


@dataclass
class FriendEvent(AttrDict):
    type: FriendEventType = FriendEventType.UNKNOWN
    data: Any = None
    thread_id: str = ""
    is_self: bool = False

    def __init__(self, own_id: str | None, data: Any, event_type: FriendEventType) -> None:
        raw = data if isinstance(data, dict) else {"data": data}
        super().__init__(raw)
        self.type = event_type
        self.data = data
        self.thread_id = ""
        self.is_self = False
        uid = str(own_id) if own_id is not None else ""

        if event_type in {
            FriendEventType.ADD,
            FriendEventType.REMOVE,
            FriendEventType.BLOCK,
            FriendEventType.UNBLOCK,
            FriendEventType.BLOCK_CALL,
            FriendEventType.UNBLOCK_CALL,
        }:
            self.thread_id = str(data)
            self.is_self = event_type not in {FriendEventType.ADD, FriendEventType.REMOVE}
        elif event_type in {
            FriendEventType.REQUEST,
            FriendEventType.REJECT_REQUEST,
            FriendEventType.UNDO_REQUEST,
        } and isinstance(data, dict):
            self.thread_id = str(data.get("toUid", ""))
            self.is_self = str(data.get("fromUid", "")) == uid
        elif event_type == FriendEventType.SEEN_FRIEND_REQUEST:
            self.thread_id = uid
            self.is_self = True
        elif event_type in {FriendEventType.PIN_CREATE, FriendEventType.PIN_UNPIN} and isinstance(data, dict):
            self.thread_id = str(data.get("conversationId", ""))
            self.is_self = str(data.get("actorId", "")) == uid
        else:
            self.type = FriendEventType.UNKNOWN
            self.data = _json_stringify(data)

    @property
    def threadId(self) -> str:
        return self.thread_id

    @property
    def isSelf(self) -> bool:
        return self.is_self


TFriendEvent = dict[str, Any]


def initialize_friend_event(own_id: str | None, data: Any, event_type: FriendEventType) -> FriendEvent:
    return FriendEvent(own_id, data, event_type)


initializeFriendEvent = initialize_friend_event


@dataclass
class GroupEvent(AttrDict):
    type: GroupEventType = GroupEventType.UNKNOWN
    data: dict[str, Any] = field(default_factory=dict)
    act: str = ""
    thread_id: str = ""
    is_self: bool = False

    def __init__(self, own_id: str | None, data: dict[str, Any], event_type: GroupEventType, act: str = "") -> None:
        super().__init__(data)
        self.type = event_type
        self.data = data
        self.act = act
        self.thread_id = str(data.get("group_id", data.get("groupId", "")))
        uid = str(own_id) if own_id is not None else ""
        update_members = (
            [str(member) for member in data.get("updateMembers", [])]
            if isinstance(data.get("updateMembers"), list)
            else []
        )

        if event_type == GroupEventType.JOIN_REQUEST:
            self.is_self = False
        elif event_type in {
            GroupEventType.NEW_PIN_TOPIC,
            GroupEventType.UPDATE_PIN_TOPIC,
            GroupEventType.UNPIN_TOPIC,
            GroupEventType.REORDER_PIN_TOPIC,
        }:
            self.is_self = str(data.get("actorId", "")) == uid
        elif event_type in {GroupEventType.UPDATE_BOARD, GroupEventType.REMOVE_BOARD}:
            self.is_self = str(data.get("sourceId", "")) == uid
        elif event_type in {GroupEventType.ACCEPT_REMIND, GroupEventType.REJECT_REMIND}:
            self.is_self = uid in update_members
        elif event_type == GroupEventType.REMIND_TOPIC:
            self.is_self = str(data.get("creatorId", "")) == uid
        else:
            self.is_self = uid in update_members or str(data.get("sourceId", "")) == uid

    @property
    def threadId(self) -> str:
        return self.thread_id

    @property
    def isSelf(self) -> bool:
        return self.is_self


TGroupEvent = dict[str, Any]


def initialize_group_event(
    own_id: str | None, data: dict[str, Any], event_type: GroupEventType, act: str = ""
) -> GroupEvent:
    return GroupEvent(own_id, data, event_type, act)


initializeGroupEvent = initialize_group_event


class UserTyping(AttrDict):
    pass


class GroupTyping(AttrDict):
    pass


Typing = UserTyping | GroupTyping


class UserSeenMessage(AttrDict):
    pass


class GroupSeenMessage(AttrDict):
    def __init__(self, own_id: str | None, data: dict[str, Any]) -> None:
        super().__init__(data)
        self.is_self = str(_get(data, "uid", "uidFrom", default="")) == str(own_id)

    @property
    def isSelf(self) -> bool:
        return self.is_self


SeenMessage = UserSeenMessage | GroupSeenMessage


class UserDeliveredMessage(AttrDict):
    pass


class GroupDeliveredMessage(AttrDict):
    def __init__(self, own_id: str | None, data: dict[str, Any]) -> None:
        super().__init__(data)
        self.is_self = str(_get(data, "uid", "uidFrom", default="")) == str(own_id)

    @property
    def isSelf(self) -> bool:
        return self.is_self


DeliveredMessage = UserDeliveredMessage | GroupDeliveredMessage


AttachmentSource = str | dict[str, Any]
TAttachment = dict[str, Any]
TUser = dict[str, Any]
User = dict[str, Any]
Group = dict[str, Any]
Sticker = dict[str, Any]
Label = dict[str, Any]
Reminder = dict[str, Any]
Board = dict[str, Any]
Catalog = dict[str, Any]
QuickMessage = dict[str, Any]
AutoReply = dict[str, Any]
ProductCatalog = dict[str, Any]
ZBusiness = dict[str, Any]
