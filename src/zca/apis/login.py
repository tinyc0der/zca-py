from __future__ import annotations

import json
from typing import Any

from zca.context import Context
from zca.crypto import ParamsEncryptor, decrypt_resp
from zca.errors import ZaloApiError
from zca.http import request
from zca.utils import get_sign_key, make_url, now_ms


def _encrypt_param(ctx: Context, data: dict[str, Any], encrypt_params: bool) -> dict[str, Any] | None:
    if not encrypt_params:
        return None
    encryptor = ParamsEncryptor(type=ctx.API_TYPE, imei=str(data["imei"]), firstLaunchTime=now_ms())
    encrypted_key = encryptor.get_encrypt_key()
    encoded = ParamsEncryptor.encode_aes(encrypted_key, json.dumps(data, separators=(",", ":")), "base64", False)
    params = encryptor.get_params()
    if not params or not encoded:
        return None
    return {"encrypted_data": encoded, "encrypted_params": params, "enk": encrypted_key}


def get_encrypt_param(ctx: Context, encrypt_params: bool, type: str) -> dict[str, Any]:
    params: dict[str, Any] = {}
    data = {"computer_name": "Web", "imei": ctx.imei, "language": ctx.language, "ts": now_ms()}
    encrypted = _encrypt_param(ctx, data, encrypt_params)
    if encrypted is None:
        params.update(data)
        enk = None
    else:
        params.update(encrypted["encrypted_params"])
        params["params"] = encrypted["encrypted_data"]
        enk = encrypted["enk"]
    params["type"] = ctx.API_TYPE
    params["client_version"] = ctx.API_VERSION
    if type == "getserverinfo":
        sign_params = {
            "imei": ctx.imei,
            "type": ctx.API_TYPE,
            "client_version": ctx.API_VERSION,
            "computer_name": "Web",
        }
    else:
        sign_params = params
    params["signkey"] = get_sign_key(type, sign_params)
    return {"params": params, "enk": enk}


getEncryptParam = get_encrypt_param


def login(ctx: Context, encrypt_params: bool = True) -> dict[str, Any] | None:
    encrypted = get_encrypt_param(ctx, encrypt_params, "getlogininfo")
    response = request(
        ctx, make_url(ctx, "https://wpa.chat.zalo.me/api/login/getLoginInfo", {**encrypted["params"], "nretry": 0})
    )
    if response.status_code < 200 or response.status_code >= 300:
        raise ZaloApiError("Failed to fetch login info: " + response.reason_phrase)
    data = response.json()
    if encrypted["enk"]:
        decrypted = decrypt_resp(encrypted["enk"], data.get("data", ""))
        return decrypted if isinstance(decrypted, dict) else None
    return None


def get_server_info(ctx: Context, encrypt_params: bool = True) -> dict[str, Any]:
    encrypted = get_encrypt_param(ctx, encrypt_params, "getserverinfo")
    signkey = encrypted["params"].get("signkey")
    if not signkey:
        raise ZaloApiError("Missing signkey")
    response = request(
        ctx,
        make_url(
            ctx,
            "https://wpa.chat.zalo.me/api/login/getServerInfo",
            {
                "imei": str(ctx.imei),
                "type": ctx.API_TYPE,
                "client_version": ctx.API_VERSION,
                "computer_name": "Web",
                "signkey": str(signkey),
            },
            False,
        ),
    )
    if response.status_code < 200 or response.status_code >= 300:
        raise ZaloApiError("Failed to fetch server info: " + response.reason_phrase)
    data = response.json()
    if data.get("data") is None:
        raise ZaloApiError("Failed to fetch server info: " + str(data.get("error_message", "")))
    result = data["data"]
    return result if isinstance(result, dict) else {"data": result}


getServerInfo = get_server_info
