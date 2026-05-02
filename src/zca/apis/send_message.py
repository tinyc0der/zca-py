from __future__ import annotations

import json
from typing import Any

from zca.enums import TextStyle, ThreadType, Urgency
from zca.errors import ZaloApiError
from zca.media import attachment_file_type
from zca.utils import get_file_extension, remove_undefined_keys


def _handle_mentions(type: ThreadType, msg: str, mentions: list[dict[str, Any]] | None) -> list[dict[str, Any]]:
    total = 0
    if not mentions or type != ThreadType.Group:
        return []
    final: list[dict[str, Any]] = []
    for mention in mentions:
        if mention.get("pos", -1) >= 0 and mention.get("uid") and mention.get("len", 0) > 0:
            total += int(mention["len"])
            final.append(
                {
                    "pos": mention["pos"],
                    "uid": mention["uid"],
                    "len": mention["len"],
                    "type": 1 if mention["uid"] == "-1" else 0,
                }
            )
    if total > len(msg):
        raise ZaloApiError("Invalid mentions: total mention characters exceed message length")
    return final


def _handle_styles(styles: list[dict[str, Any]] | None) -> str | None:
    if not styles:
        return None
    normalized: list[dict[str, Any]] = []
    for style in styles:
        item = dict(style)
        st = item.get("st")
        if isinstance(st, TextStyle):
            st = st.value
        if st == TextStyle.Indent.value:
            st = TextStyle.Indent.value.replace("$", f"{item.pop('indentSize', 1)}0")
        else:
            item.pop("indentSize", None)
        item["st"] = st
        normalized.append(remove_undefined_keys(item))
    return json.dumps({"styles": normalized, "ver": 0}, separators=(",", ":"))


def _validate_quote(quote: dict[str, Any] | None) -> None:
    if not quote:
        return
    if not isinstance(quote.get("content"), str) and quote.get("msgType") == "webchat":
        raise ZaloApiError("This kind of `webchat` quote type is not available")
    if quote.get("msgType") == "group.poll":
        raise ZaloApiError("The `group.poll` quote type is not available")


def _message_params(ctx: Any, message: dict[str, Any], thread_id: str, type: ThreadType) -> dict[str, Any]:
    msg = message.get("msg", "")
    if not msg:
        raise ZaloApiError("Missing message content")
    is_group = type == ThreadType.Group
    quote = message.get("quote")
    _validate_quote(quote)
    mentions = _handle_mentions(type, msg, message.get("mentions"))
    params = {
        "message": msg,
        "clientId": message.get("clientId"),
        "mentionInfo": json.dumps(mentions, separators=(",", ":")) if mentions and is_group else None,
        "imei": None if is_group else ctx.imei,
        "ttl": message.get("ttl", 0),
        "visibility": 0 if is_group else None,
        "toid": None if is_group else thread_id,
        "grid": thread_id if is_group else None,
    }
    if quote:
        params.update(
            {
                "qmsgOwner": quote.get("uidFrom"),
                "qmsgId": quote.get("msgId"),
                "qmsgCliId": quote.get("cliMsgId"),
                "qmsgType": quote.get("msgType"),
                "qmsgTs": quote.get("ts"),
                "qmsg": quote.get("content") if isinstance(quote.get("content"), str) else "",
                "qmsgTTL": quote.get("ttl"),
            }
        )
    text_properties = _handle_styles(message.get("styles"))
    if text_properties:
        params["textProperties"] = text_properties
    urgency = message.get("urgency")
    urgency_value = urgency.value if isinstance(urgency, Urgency) else urgency
    if urgency_value in {Urgency.Important.value, Urgency.Urgent.value}:
        params["metaData"] = {"urgency": urgency_value}
    return remove_undefined_keys(params)


def send_message(
    api: Any, message: dict[str, Any] | str, thread_id: str, type: ThreadType = ThreadType.User
) -> dict[str, Any]:
    if not message:
        raise ZaloApiError("Missing message content")
    if not thread_id:
        raise ZaloApiError("Missing threadId")
    if isinstance(message, str):
        message = {"msg": message}
    msg = message.get("msg", "")
    attachments = message.get("attachments")
    if attachments is not None and not isinstance(attachments, list):
        attachments = [attachments]
    if not msg and not attachments:
        raise ZaloApiError("Missing message content")
    sharefile = api.ctx.settings.get("features", {}).get("sharefile", {})
    max_file = int(sharefile.get("max_file", 50))
    if attachments and len(attachments) > max_file:
        raise ZaloApiError("Exceed maximum file of " + str(max_file))

    response: dict[str, Any] = {"message": None, "attachment": []}
    if msg:
        params = _message_params(api.ctx, message, thread_id, type)
        response["message"] = {"msgId": params.get("clientId") or 0, "params": params}
    if attachments:
        first = attachments[0]
        filename = first if isinstance(first, str) else first.get("filename", "")
        can_be_desc = len(attachments) == 1 and get_file_extension(filename).lower() in {"jpg", "jpeg", "png", "webp"}
        upload_results = api.uploadAttachment(attachments, thread_id, type)
        response["attachment"] = [
            {
                "msgId": item.get("clientFileId", 0),
                "fileType": item.get("fileType", attachment_file_type(item.get("fileName", ""))),
                "data": item,
            }
            for item in upload_results
        ]
        if not can_be_desc and msg:
            response["message"] = response["message"] or {"msgId": 0}
    return response


sendMessage = send_message
