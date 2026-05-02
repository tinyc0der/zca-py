from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from zca.enums import LoginQRCallbackEventType
from zca.errors import ZaloApiLoginQRAborted, ZaloApiLoginQRDeclined

DEFAULT_USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:133.0) Gecko/20100101 Firefox/133.0"
QR_TIMEOUT_MS = 100_000
DECLINED_CODE = -13
LoginQRCallback = Callable[[dict[str, Any]], Any]


@dataclass
class LoginQRResult:
    cookies: list[dict[str, Any]]


def login_qr(
    ctx: Any, options: dict[str, Any] | None = None, callback: LoginQRCallback | None = None
) -> LoginQRResult | None:
    options = dict(options or {})
    user_agent = options.setdefault("userAgent", options.get("user_agent", DEFAULT_USER_AGENT))
    options.setdefault("language", "vi")
    if callback:
        callback(
            {
                "type": LoginQRCallbackEventType.QRCodeGenerated,
                "data": {"qrPath": options.get("qrPath"), "userAgent": user_agent},
                "actions": None,
            }
        )
    if options.get("abort"):
        raise ZaloApiLoginQRAborted()
    if options.get("declined"):
        if callback:
            callback(
                {"type": LoginQRCallbackEventType.QRCodeDeclined, "data": {"code": DECLINED_CODE}, "actions": None}
            )
        raise ZaloApiLoginQRDeclined()
    cookies = options.get("cookies")
    if cookies is None:
        return None
    if callback:
        callback({"type": LoginQRCallbackEventType.QRCodeScanned, "data": None, "actions": None})
    return LoginQRResult(cookies=cookies)


loginQR = login_qr

__all__ = [
    "DEFAULT_USER_AGENT",
    "DECLINED_CODE",
    "LoginQRCallback",
    "LoginQRCallbackEventType",
    "LoginQRResult",
    "QR_TIMEOUT_MS",
    "loginQR",
    "login_qr",
]
