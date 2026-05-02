from __future__ import annotations

import base64
import json
import zlib

import pytest
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from zca import API, API_METHODS, ThreadType, Zalo, ZaloApiError, __version__, create_context
from zca.api import camel_to_snake
from zca.crypto import ParamsEncryptor, decode_aes, decode_event_data, encode_aes
from zca.enums import (
    CloseReason,
    FriendEventType,
    GroupEventType,
    LoginQRCallbackEventType,
    Reactions,
    TextStyle,
    Urgency,
)
from zca.errors import ZaloApiMissingImageMetadataGetter
from zca.http import CookieStore, get_default_headers
from zca.models import GroupMessage, Reaction, UserMessage, initialize_friend_event, initialize_group_event
from zca.utils import (
    encrypt_pin,
    generate_zalo_uuid,
    get_friend_event_type,
    get_group_event_type,
    get_sign_key,
    hex_to_negative_color,
    make_url,
    negative_color_to_hex,
    validate_pin,
)


def session_context():
    ctx = create_context()
    ctx.secret_key = base64.b64encode(b"0123456789abcdef").decode()
    ctx.uid = "me"
    ctx.imei = "imei"
    ctx.user_agent = "ua"
    ctx.cookie = CookieStore()
    ctx.cookie.set_cookie_from_dict({"name": "zpw_sek", "value": "sek", "domain": "chat.zalo.me", "path": "/"})
    ctx.settings = {
        "features": {
            "sharefile": {
                "max_file": 3,
                "max_size_share_file_v3": 1,
                "chunk_size_file": 4,
                "restricted_ext_file": ["exe"],
            },
            "socket": {"retries": {}, "ping_interval": 1000},
        }
    }
    ctx.login_info = {"uid": "me"}
    ctx.extra_ver = {"phonebook": 1}
    return ctx


def test_root_imports_and_version():
    assert __version__ == "2.1.2"
    assert Zalo is not None
    assert API is not None


def test_options_aliases_and_context_defaults():
    ctx = create_context(31, 700)
    assert ctx.API_TYPE == 31
    assert ctx.API_VERSION == 700
    assert ctx.options.selfListen is False
    ctx.options.merge({"selfListen": True, "apiVersion": 701, "imageMetadataGetter": lambda _: None})
    assert ctx.options.self_listen is True
    assert ctx.options.api_version == 701
    assert ctx.options.imageMetadataGetter is not None


def test_cookie_parsing_and_headers():
    zalo = Zalo({"logging": False})
    jar = zalo.parseCookies([{"name": "a", "value": "b", "domain": ".chat.zalo.me", "path": "/"}])
    ctx = create_context()
    ctx.cookie = jar
    ctx.user_agent = "ua"
    assert "a=b" in jar.get_cookie_string("https://chat.zalo.me")
    headers = get_default_headers(ctx, "https://chat.zalo.me")
    assert headers["User-Agent"] == "ua"
    assert "a=b" in headers["Cookie"]


def test_errors_preserve_js_name_and_code():
    err = ZaloApiError("bad", 123)
    assert err.name == "ZcaApiError"
    assert err.code == 123
    assert str(err) == "bad"


def test_enums_values():
    assert ThreadType.User == 0
    assert CloseReason.DuplicateConnection == 3000
    assert LoginQRCallbackEventType.GotLoginInfo == 4
    assert TextStyle.Indent.value == "ind_$"
    assert Urgency.Urgent == 2
    assert Reactions.SUN.value == "/-li"
    assert Reactions.BEER.value == "/-beer"
    assert Reactions.NONE.value == ""


def test_sign_url_aes_and_pin_helpers():
    ctx = create_context()
    assert get_sign_key("abc", {"b": 2, "a": 1}) == "504571f63bcaec7d50098ce5a0b21f4d"
    assert (
        make_url(ctx, "https://example.test/path?x=1", {"a": 2})
        == "https://example.test/path?x=1&a=2&zpw_ver=671&zpw_type=30"
    )
    key = base64.b64encode(b"0123456789abcdef").decode()
    encrypted = encode_aes(key, '{"ok":true}')
    assert encrypted
    assert decode_aes(key, encrypted) == '{"ok":true}'
    pin = encrypt_pin("1234")
    assert validate_pin(pin, "1234") is True
    assert hex_to_negative_color("#00FF00") == -16711936
    assert negative_color_to_hex(-16711936) == "#00ff00"


def test_params_encryptor_shape():
    encryptor = ParamsEncryptor(type=30, imei="imei", firstLaunchTime=1)
    params = encryptor.getParams()
    assert params and params["enc_ver"] == "v2"
    assert len(encryptor.getEncryptKey()) == 32


def test_decode_event_data_encrypt_zero_and_gcm():
    assert decode_event_data({"data": '{"data":{"x":1}}', "encrypt": 0}) == {"data": {"x": 1}}
    key = AESGCM.generate_key(bit_length=128)
    iv = bytes(range(16))
    aad = bytes(range(16, 32))
    plaintext = json.dumps({"data": {"y": 2}}).encode()
    compressed = zlib.compress(plaintext)
    ciphertext = AESGCM(key).encrypt(iv, compressed, aad)
    payload = base64.b64encode(iv + aad + ciphertext).decode()
    assert decode_event_data({"data": payload, "encrypt": 2}, base64.b64encode(key).decode()) == {"data": {"y": 2}}


def test_model_normalization():
    user_msg = UserMessage(
        "me",
        {
            "uidFrom": "0",
            "idTo": "you",
            "msgId": "m",
            "cliMsgId": "c",
            "msgType": "webchat",
            "content": "hi",
            "quote": {"ownerId": 123},
        },
    )
    assert user_msg.uidFrom == "me"
    assert user_msg.threadId == "you"
    assert user_msg.isSelf is True
    assert user_msg.quote == {"ownerId": "123"}
    group_msg = GroupMessage("me", {"uidFrom": "0", "idTo": "g", "content": "hi"})
    assert group_msg.uidFrom == "me"
    assert group_msg.threadId == "g"
    assert group_msg.type == ThreadType.Group
    reaction = Reaction("me", {"uidFrom": "0", "idTo": "you", "content": '{"r":1}'}, False)
    assert reaction.uidFrom == "me"
    assert reaction.threadId == "you"
    assert reaction.isSelf is True
    assert reaction.content == {"r": 1}
    group_reaction = Reaction("me", {"uidFrom": "other", "idTo": "g"}, True)
    assert group_reaction.threadId == "g"


def test_event_initializer_normalization():
    add_event = initialize_friend_event("me", "friend", FriendEventType.ADD)
    assert add_event.threadId == "friend"
    assert add_event.isSelf is False
    block_event = initialize_friend_event("me", "friend", FriendEventType.BLOCK)
    assert block_event.isSelf is True
    request_event = initialize_friend_event("me", {"fromUid": "me", "toUid": "friend"}, FriendEventType.REQUEST)
    assert request_event.threadId == "friend"
    assert request_event.isSelf is True
    unknown_event = initialize_friend_event("me", {"x": 1}, FriendEventType.UNKNOWN)
    assert unknown_event.type == FriendEventType.UNKNOWN
    assert unknown_event.data == '{"x":1}'

    group_event = initialize_group_event(
        "me", {"group_id": "g", "sourceId": "me"}, GroupEventType.UPDATE_BOARD, "update_board"
    )
    assert group_event.threadId == "g"
    assert group_event.isSelf is True
    join_request = initialize_group_event("me", {"groupId": "g", "sourceId": "me"}, GroupEventType.JOIN_REQUEST)
    assert join_request.threadId == "g"
    assert join_request.isSelf is False

    api = API(session_context(), {"chat": ["https://chat"], "group": ["https://group"], "file": ["https://file"]}, [])
    for name in API_METHODS:
        assert hasattr(api, name), name
        assert hasattr(api, camel_to_snake(name)), name
    assert api.getOwnId() == "me"
    assert api.getContext().uid == "me"


def test_send_message_validation_and_response():
    api = API(session_context(), {}, [])
    with pytest.raises(ZaloApiError, match="Missing threadId"):
        api.sendMessage("hi", "")
    with pytest.raises(ZaloApiError, match="total mention"):
        api.sendMessage({"msg": "hi", "mentions": [{"pos": 0, "uid": "u", "len": 3}]}, "g", ThreadType.Group)
    response = api.sendMessage(
        {"msg": "hello", "styles": [{"start": 0, "len": 5, "st": TextStyle.Bold}], "urgency": Urgency.Important}, "u"
    )
    assert response["message"]["params"]["message"] == "hello"
    assert response["message"]["params"]["metaData"] == {"urgency": 1}


def test_upload_attachment_validation_and_metadata():
    api = API(session_context(), {}, [])
    source = {"data": b"abc", "filename": "a.png", "metadata": {"width": 1, "height": 2, "totalSize": 3}}
    result = api.uploadAttachment(source, "u")
    assert result[0]["fileType"] == "image"
    assert result[0]["width"] == 1
    with pytest.raises(ZaloApiError, match='extension "exe"'):
        api.uploadAttachment({"data": b"abc", "filename": "a.exe", "metadata": {"totalSize": 3}}, "u")


def test_missing_image_metadata_getter_for_path(tmp_path):
    api = API(session_context(), {}, [])
    path = tmp_path / "a.png"
    path.write_bytes(b"abc")
    with pytest.raises(ZaloApiMissingImageMetadataGetter):
        api.uploadAttachment(str(path), "u")


def test_zalo_uuid_and_event_type_mapping():
    generated = generate_zalo_uuid("ua")
    assert generated.endswith("-" + b"ua".hex()) is False
    assert get_group_event_type("join").value == "join"
    assert get_friend_event_type("req_v2").name == "REQUEST"
