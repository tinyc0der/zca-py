from __future__ import annotations

from typing import Any

from .api import API
from .apis.login import get_server_info
from .apis.login import login as login_cookie_request
from .apis.login_qr import DEFAULT_USER_AGENT, LoginQRCallback, LoginQRCallbackEventType, login_qr
from .context import Context, Options, create_context, is_context_session
from .errors import ZaloApiError
from .http import CookieStore
from .update import check_update
from .utils import generate_zalo_uuid, logger


class Zalo:
    def __init__(self, options: dict[str, Any] | Options | None = None) -> None:
        self.options = options if isinstance(options, Options) else Options.from_mapping(options)
        self.enable_encrypt_param = True

    def parse_cookies(self, cookie: Any) -> CookieStore:
        cookie_arr = (
            cookie if isinstance(cookie, list) else cookie.get("cookies", []) if isinstance(cookie, dict) else []
        )
        jar = CookieStore()
        default_domain = "chat.zalo.me"
        for item in cookie_arr:
            if not isinstance(item, dict):
                continue
            normalized = dict(item)
            if isinstance(normalized.get("domain"), str):
                normalized["domain"] = normalized["domain"].lstrip(".")
            try:
                jar.set_cookie_from_dict(normalized, default_domain)
            except Exception as exc:
                logger(type("Ctx", (), {"options": self.options})()).error("Failed to set cookie:", exc)
        return jar

    parseCookies = parse_cookies

    def validate_params(self, credentials: dict[str, Any]) -> None:
        user_agent = credentials.get("userAgent") or credentials.get("user_agent")
        if not credentials.get("imei") or not credentials.get("cookie") or not user_agent:
            raise ZaloApiError("Missing required params")

    validateParams = validate_params

    def login(self, credentials: dict[str, Any]) -> API:
        ctx = create_context(self.options.api_type, self.options.api_version)
        ctx.options.merge(self.options)
        return self.login_cookie(ctx, credentials)

    def login_cookie(self, ctx: Context, credentials: dict[str, Any]) -> API:
        if ctx.options.check_update:
            check_update(ctx)
        self.validate_params(credentials)
        ctx.imei = credentials["imei"]
        ctx.cookie = self.parse_cookies(credentials["cookie"])
        ctx.user_agent = credentials.get("userAgent") or credentials.get("user_agent")
        ctx.language = credentials.get("language", "vi")
        login_data = login_cookie_request(ctx, self.enable_encrypt_param)
        server_info = get_server_info(ctx, self.enable_encrypt_param)
        login_info = login_data.get("data") if isinstance(login_data, dict) else None
        if not login_data or not login_info or not server_info:
            raise ZaloApiError("Đăng nhập thất bại")
        ctx.secret_key = login_info.get("zpw_enk")
        ctx.uid = login_info.get("uid")
        ctx.settings = server_info.get("setttings") or server_info.get("settings") or {}
        ctx.extra_ver = server_info.get("extra_ver")
        ctx.login_info = login_info
        service_map = login_info.get("zpw_service_map_v3", {})
        ws_urls = login_info.get("zpw_ws", [])
        if not is_context_session(ctx):
            raise ZaloApiError("Khởi tạo ngữ cảnh thất bại.")
        logger(ctx).info("Logged in as", login_info.get("uid"))
        return API(ctx, service_map, ws_urls)

    loginCookie = login_cookie

    def login_qr(self, options: dict[str, Any] | None = None, callback: LoginQRCallback | None = None) -> API:
        options = dict(options or {})
        options.setdefault("userAgent", options.get("user_agent", DEFAULT_USER_AGENT))
        options.setdefault("language", "vi")
        ctx = create_context(self.options.api_type, self.options.api_version)
        ctx.options.merge(self.options)
        result = login_qr(ctx, options, callback)
        if not result:
            raise ZaloApiError("Unable to login with QRCode")
        imei = generate_zalo_uuid(options["userAgent"])
        if callback:
            callback(
                {
                    "type": LoginQRCallbackEventType.GotLoginInfo,
                    "data": {"cookie": result.cookies, "imei": imei, "userAgent": options["userAgent"]},
                    "actions": None,
                }
            )
        return self.login_cookie(
            ctx,
            {
                "cookie": result.cookies,
                "imei": imei,
                "userAgent": options["userAgent"],
                "language": options["language"],
            },
        )

    loginQR = login_qr


__all__ = ["API", "Zalo"]
