from __future__ import annotations

import json
from collections.abc import Callable
from http.cookiejar import Cookie, CookieJar
from typing import Any, cast
from urllib.parse import urlparse

import httpx

from .crypto import decode_aes
from .errors import ZaloApiError
from .utils import logger


class CookieStore(CookieJar):
    def get_cookie_string(self, url: str) -> str:
        request = _CookieRequest(url)
        self.add_cookie_header(cast(Any, request))
        return request.headers.get("Cookie", "")

    def getCookieString(self, url: str) -> str:
        return self.get_cookie_string(url)

    def getCookieStringSync(self, url: str) -> str:
        return self.get_cookie_string(url)

    def set_cookie_from_dict(self, data: dict[str, Any], default_domain: str = "chat.zalo.me") -> None:
        name = data.get("name") or data.get("key")
        value = data.get("value", "")
        if not name:
            return
        domain = str(data.get("domain") or default_domain).lstrip(".")
        path = str(data.get("path") or "/")
        expires = data.get("expirationDate") or data.get("expires")
        try:
            expires_int = int(expires) if expires is not None else None
        except (TypeError, ValueError):
            expires_int = None
        cookie = Cookie(
            version=0,
            name=str(name),
            value=str(value),
            port=None,
            port_specified=False,
            domain=domain,
            domain_specified=True,
            domain_initial_dot=False,
            path=path,
            path_specified=True,
            secure=bool(data.get("secure", False)),
            expires=expires_int,
            discard=expires_int is None,
            comment=None,
            comment_url=None,
            rest={"HttpOnly": data.get("httpOnly", False)},
            rfc2109=False,
        )
        self.set_cookie(cookie)


class _CookieRequest:
    unverifiable = False

    def __init__(self, url: str) -> None:
        self._url = url
        self.headers: dict[str, str] = {}
        self.type = urlparse(url).scheme
        self.host = urlparse(url).netloc
        self.origin_req_host = self.host

    def get_full_url(self) -> str:
        return self._url

    def has_header(self, name: str) -> bool:
        return name in self.headers

    def get_header(self, name: str, default: str | None = None) -> str | None:
        return self.headers.get(name, default)

    def add_unredirected_header(self, name: str, value: str) -> None:
        self.headers[name] = value

    def is_unverifiable(self) -> bool:
        return False


def get_default_headers(ctx: Any, origin: str = "https://chat.zalo.me") -> dict[str, str]:
    if not ctx.cookie:
        raise ZaloApiError("Cookie is not available")
    if not ctx.user_agent:
        raise ZaloApiError("User agent is not available")
    cookie_string = ctx.cookie.get_cookie_string(origin) if hasattr(ctx.cookie, "get_cookie_string") else ""
    return {
        "Accept": "application/json, text/plain, */*",
        "Accept-Encoding": "gzip, deflate, br, zstd",
        "Accept-Language": "en-US,en;q=0.9",
        "content-type": "application/x-www-form-urlencoded",
        "Cookie": cookie_string,
        "Origin": "https://chat.zalo.me",
        "Referer": "https://chat.zalo.me/",
        "User-Agent": ctx.user_agent,
    }


getDefaultHeaders = get_default_headers


def _client_for_ctx(ctx: Any) -> httpx.Client:
    client = getattr(ctx.options, "polyfill", None)
    if isinstance(client, httpx.Client):
        return client
    return httpx.Client(follow_redirects=False)


def _store_response_cookies(ctx: Any, response: httpx.Response, origin: str) -> None:
    if not ctx.cookie:
        ctx.cookie = CookieStore()
    for cookie in response.cookies.jar:
        ctx.cookie.set_cookie(cookie)


def request(ctx: Any, url: str, options: dict[str, Any] | None = None, raw: bool = False) -> httpx.Response:
    if not ctx.cookie:
        ctx.cookie = CookieStore()
    options = dict(options or {})
    origin = f"{urlparse(url).scheme}://{urlparse(url).netloc}"
    headers = dict(options.pop("headers", {}) or {})
    if not raw:
        default_headers = get_default_headers(ctx, origin)
        default_headers.update(headers)
        headers = default_headers
    method = options.pop("method", "GET")
    body = options.pop("body", None)
    client = _client_for_ctx(ctx)
    close_client = not isinstance(getattr(ctx.options, "polyfill", None), httpx.Client)
    try:
        response = client.request(method, url, headers=headers, content=body, **options)
        if not raw:
            _store_response_cookies(ctx, response, origin)
        if response.headers.get("location"):
            redirect_options = dict(options)
            redirect_headers = dict(headers)
            if not raw:
                redirect_headers["Referer"] = "https://id.zalo.me/"
            redirect_options.update({"method": "GET", "headers": redirect_headers})
            return request(ctx, response.headers["location"], redirect_options, raw)
        return response
    finally:
        if close_client:
            client.close()


def handle_zalo_response(ctx: Any, response: httpx.Response, is_encrypted: bool = True) -> dict[str, Any]:
    result: dict[str, Any] = {"data": None, "error": None}
    if response.status_code < 200 or response.status_code >= 300:
        result["error"] = {"message": f"Request failed with status code {response.status_code}"}
        return result
    try:
        json_data = response.json()
        if json_data.get("error_code") != 0:
            result["error"] = {"message": json_data.get("error_message", ""), "code": json_data.get("error_code")}
            return result
        decoded_data = (
            json.loads(decode_aes(ctx.secret_key, json_data["data"]) or "null") if is_encrypted else json_data
        )
        if decoded_data.get("error_code") != 0:
            result["error"] = {"message": decoded_data.get("error_message", ""), "code": decoded_data.get("error_code")}
            return result
        result["data"] = decoded_data.get("data")
    except Exception as exc:
        logger(ctx).error("Failed to parse response data:", exc)
        result["error"] = {"message": "Failed to parse response data"}
    return result


handleZaloResponse = handle_zalo_response


def resolve_response(
    ctx: Any,
    response: httpx.Response,
    cb: Callable[[dict[str, Any]], Any] | None = None,
    is_encrypted: bool = True,
) -> Any:
    result = handle_zalo_response(ctx, response, is_encrypted)
    if result["error"]:
        raise ZaloApiError(result["error"].get("message", ""), result["error"].get("code"))
    if cb:
        return cb(result)
    return result["data"]


resolveResponse = resolve_response
