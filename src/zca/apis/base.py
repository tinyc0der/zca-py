from __future__ import annotations

from collections.abc import Callable
from typing import Any

from zca.crypto import encode_aes
from zca.errors import ZaloApiError
from zca.http import request, resolve_response
from zca.utils import json_dumps_compact, make_url


class FactoryUtils:
    def __init__(self, ctx: Any) -> None:
        self.ctx = ctx

    def makeURL(
        self, base_url: str, params: dict[str, str | int | float] | None = None, apiVersion: bool = True
    ) -> str:
        return make_url(self.ctx, base_url, params, apiVersion)

    make_url = makeURL

    def encodeAES(self, data: str | bytes, retry: int = 0) -> str | None:
        return encode_aes(self.ctx.secret_key, data, retry)

    encode_aes = encodeAES

    def request(self, url: str, options: dict[str, Any] | None = None, raw: bool = False) -> Any:
        return request(self.ctx, url, options, raw)

    def resolve(
        self, response: Any, cb: Callable[[dict[str, Any]], Any] | None = None, isEncrypted: bool = True
    ) -> Any:
        return resolve_response(self.ctx, response, cb, isEncrypted)


def build_encrypted_request(
    ctx: Any, url: str, params: dict[str, Any], method: str = "POST", encrypted: bool = True
) -> Any:
    payload = json_dumps_compact(params)
    encrypted_params = encode_aes(ctx.secret_key, payload) if encrypted else payload
    if not encrypted_params:
        raise ZaloApiError("Failed to encrypt params")
    if method.upper() == "GET":
        final_url = make_url(ctx, url, {"params": encrypted_params})
        return request(ctx, final_url, {"method": "GET"})
    return request(ctx, url, {"method": method.upper(), "body": f"params={encrypted_params}"})
