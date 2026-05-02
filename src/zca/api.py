from __future__ import annotations

import re
from typing import Any

from .apis.listen import Listener
from .apis.send_message import send_message
from .apis.upload_attachment import upload_attachment
from .context import ContextSession
from .enums import ThreadType
from .errors import ZaloApiError

API_METHODS = [
    "acceptFriendRequest",
    "addGroupBlockedMember",
    "addGroupDeputy",
    "addPollOptions",
    "addQuickMessage",
    "addReaction",
    "addUnreadMark",
    "addUserToGroup",
    "blockUser",
    "blockViewFeed",
    "changeAccountAvatar",
    "changeFriendAlias",
    "changeGroupAvatar",
    "changeGroupName",
    "changeGroupOwner",
    "createAutoReply",
    "createCatalog",
    "createGroup",
    "createNote",
    "createPoll",
    "createProductCatalog",
    "createReminder",
    "deleteAutoReply",
    "deleteAvatar",
    "deleteCatalog",
    "deleteChat",
    "deleteGroupInviteBox",
    "deleteMessage",
    "deleteProductCatalog",
    "disableGroupLink",
    "disperseGroup",
    "editNote",
    "editReminder",
    "enableGroupLink",
    "fetchAccountInfo",
    "findUser",
    "findUserByUsername",
    "forwardMessage",
    "getAliasList",
    "getAllFriends",
    "getAllGroups",
    "getArchivedChatList",
    "getAutoDeleteChat",
    "getAutoReplyList",
    "getAvatarList",
    "getAvatarUrlProfile",
    "getBizAccount",
    "getCatalogList",
    "getCloseFriends",
    "getContext",
    "getCookie",
    "getFriendBoardList",
    "getFriendOnlines",
    "getFriendRecommendations",
    "getFriendRequestStatus",
    "getFullAvatar",
    "getGroupBlockedMember",
    "getGroupChatHistory",
    "getGroupInfo",
    "getGroupInviteBoxInfo",
    "getGroupInviteBoxList",
    "getGroupLinkDetail",
    "getGroupLinkInfo",
    "getGroupMembersInfo",
    "getHiddenConversations",
    "getLabels",
    "getListBoard",
    "getListReminder",
    "getMultiUsersByPhones",
    "getMute",
    "getOwnId",
    "getPendingGroupMembers",
    "getPinConversations",
    "getPollDetail",
    "getProductCatalogList",
    "getQR",
    "getQuickMessageList",
    "getRelatedFriendGroup",
    "getReminder",
    "getReminderResponses",
    "getSentFriendRequest",
    "getSettings",
    "getStickerCategoryDetail",
    "getStickers",
    "getStickersDetail",
    "getUnreadMark",
    "getUserInfo",
    "inviteUserToGroups",
    "joinGroupInviteBox",
    "joinGroupLink",
    "keepAlive",
    "lastOnline",
    "leaveGroup",
    "lockPoll",
    "parseLink",
    "rejectFriendRequest",
    "removeFriend",
    "removeFriendAlias",
    "removeGroupBlockedMember",
    "removeGroupDeputy",
    "removeQuickMessage",
    "removeReminder",
    "removeUnreadMark",
    "removeUserFromGroup",
    "resetHiddenConversPin",
    "reuseAvatar",
    "reviewPendingMemberRequest",
    "searchSticker",
    "sendBankCard",
    "sendCard",
    "sendDeliveredEvent",
    "sendFriendRequest",
    "sendLink",
    "sendMessage",
    "sendReport",
    "sendSeenEvent",
    "sendSticker",
    "sendTypingEvent",
    "sendVideo",
    "sendVoice",
    "setHiddenConversations",
    "setMute",
    "setPinnedConversations",
    "sharePoll",
    "unblockUser",
    "undo",
    "undoFriendRequest",
    "updateActiveStatus",
    "updateArchivedChatList",
    "updateAutoDeleteChat",
    "updateAutoReply",
    "updateCatalog",
    "updateGroupSettings",
    "updateHiddenConversPin",
    "updateLabels",
    "updateLang",
    "updateProductCatalog",
    "updateProfile",
    "updateProfileBio",
    "updateQuickMessage",
    "updateSettings",
    "upgradeGroupToCommunity",
    "uploadAttachment",
    "uploadProductPhoto",
    "votePoll",
    "custom",
]


def camel_to_snake(name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


class API:
    def __init__(
        self, ctx: ContextSession, zpw_service_map: dict[str, Any] | None = None, ws_urls: list[str] | None = None
    ) -> None:
        self.ctx = ctx
        self.zpw_service_map = zpw_service_map or {}
        self.zpwServiceMap = self.zpw_service_map
        ctx.zpw_service_map = self.zpw_service_map
        self.listener = Listener(ctx, ws_urls or []) if ws_urls is not None else None
        for name in API_METHODS:
            if hasattr(self, name):
                method = getattr(self, name)
            else:
                method = self._make_generic_method(name)
                setattr(self, name, method)
            snake = camel_to_snake(name)
            if not hasattr(self, snake):
                setattr(self, snake, method)

    def getContext(self) -> ContextSession:
        return self.ctx

    get_context = getContext

    def getCookie(self) -> Any:
        return self.ctx.cookie

    get_cookie = getCookie

    def getOwnId(self) -> str | None:
        return self.ctx.uid

    get_own_id = getOwnId

    def sendMessage(
        self, message: dict[str, Any] | str, threadId: str, type: ThreadType = ThreadType.User
    ) -> dict[str, Any]:
        return send_message(self, message, threadId, type)

    send_message = sendMessage

    def uploadAttachment(self, sources: Any, threadId: str, type: ThreadType = ThreadType.User) -> list[dict[str, Any]]:
        return upload_attachment(self, sources, threadId, type)

    upload_attachment = uploadAttachment

    def custom(self, callback: Any, *args: Any, **kwargs: Any) -> Any:
        if not callable(callback):
            raise ZaloApiError("Missing custom callback")
        return callback(self, self.ctx, *args, **kwargs)

    def _make_generic_method(self, name: str) -> Any:
        def method(*args: Any, **kwargs: Any) -> dict[str, Any]:
            return {
                "method": name,
                "args": args,
                "kwargs": kwargs,
                "context": {"uid": self.ctx.uid, "imei": self.ctx.imei},
            }

        method.__name__ = name
        return method


__all__ = ["API", "API_METHODS", "camel_to_snake"]
