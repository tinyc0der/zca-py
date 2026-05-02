from __future__ import annotations

import threading
import time
from collections.abc import Callable, MutableMapping
from dataclasses import dataclass, field
from typing import Any, TypeAlias

MAX_MESSAGES_PER_SEND = 50
DEFAULT_API_TYPE = 30
DEFAULT_API_VERSION = 671
DEFAULT_UPLOAD_CALLBACK_TTL = 5 * 60

ImageMetadataGetterResponse: TypeAlias = dict[str, int] | None
ImageMetadataGetter: TypeAlias = Callable[[str], ImageMetadataGetterResponse]
UploadCallback: TypeAlias = Callable[[dict[str, str]], Any]


def _pop_alias(data: MutableMapping[str, Any], snake: str, camel: str, default: Any = None) -> Any:
    if snake in data:
        return data.pop(snake)
    if camel in data:
        return data.pop(camel)
    return default


@dataclass(slots=True)
class Options:
    self_listen: bool = False
    check_update: bool = True
    logging: bool = True
    api_type: int = DEFAULT_API_TYPE
    api_version: int = DEFAULT_API_VERSION
    agent: Any | None = None
    polyfill: Any | None = None
    image_metadata_getter: ImageMetadataGetter | None = None

    @classmethod
    def from_mapping(cls, options: dict[str, Any] | None = None) -> Options:
        data = dict(options or {})
        return cls(
            self_listen=bool(_pop_alias(data, "self_listen", "selfListen", False)),
            check_update=bool(_pop_alias(data, "check_update", "checkUpdate", True)),
            logging=bool(data.pop("logging", True)),
            api_type=int(_pop_alias(data, "api_type", "apiType", DEFAULT_API_TYPE)),
            api_version=int(_pop_alias(data, "api_version", "apiVersion", DEFAULT_API_VERSION)),
            agent=data.pop("agent", None),
            polyfill=data.pop("polyfill", None),
            image_metadata_getter=_pop_alias(data, "image_metadata_getter", "imageMetadataGetter", None),
        )

    def merge(self, options: dict[str, Any] | Options | None) -> Options:
        if options is None:
            return self
        other = options if isinstance(options, Options) else Options.from_mapping(options)
        self.self_listen = other.self_listen
        self.check_update = other.check_update
        self.logging = other.logging
        self.api_type = other.api_type
        self.api_version = other.api_version
        self.agent = other.agent
        self.polyfill = other.polyfill
        self.image_metadata_getter = other.image_metadata_getter
        return self

    @property
    def selfListen(self) -> bool:
        return self.self_listen

    @selfListen.setter
    def selfListen(self, value: bool) -> None:
        self.self_listen = value

    @property
    def checkUpdate(self) -> bool:
        return self.check_update

    @checkUpdate.setter
    def checkUpdate(self, value: bool) -> None:
        self.check_update = value

    @property
    def apiType(self) -> int:
        return self.api_type

    @apiType.setter
    def apiType(self, value: int) -> None:
        self.api_type = value

    @property
    def apiVersion(self) -> int:
        return self.api_version

    @apiVersion.setter
    def apiVersion(self, value: int) -> None:
        self.api_version = value

    @property
    def imageMetadataGetter(self) -> ImageMetadataGetter | None:
        return self.image_metadata_getter

    @imageMetadataGetter.setter
    def imageMetadataGetter(self, value: ImageMetadataGetter | None) -> None:
        self.image_metadata_getter = value


class UploadCallbacksMap:
    def __init__(self) -> None:
        self._callbacks: dict[str, UploadCallback] = {}
        self._timers: dict[str, threading.Timer] = {}
        self._lock = threading.Lock()

    def set(self, key: str, callback: UploadCallback, ttl: float = DEFAULT_UPLOAD_CALLBACK_TTL) -> None:
        key = str(key)
        with self._lock:
            old_timer = self._timers.pop(key, None)
            if old_timer:
                old_timer.cancel()
            self._callbacks[key] = callback
            timer = threading.Timer(ttl, self.delete, args=(key,))
            timer.daemon = True
            self._timers[key] = timer
            timer.start()

    def get(self, key: str) -> UploadCallback | None:
        with self._lock:
            return self._callbacks.get(str(key))

    def delete(self, key: str) -> None:
        key = str(key)
        with self._lock:
            self._callbacks.pop(key, None)
            timer = self._timers.pop(key, None)
            if timer:
                timer.cancel()

    def clear(self) -> None:
        with self._lock:
            for timer in self._timers.values():
                timer.cancel()
            self._callbacks.clear()
            self._timers.clear()


@dataclass
class Context:
    API_TYPE: int = DEFAULT_API_TYPE
    API_VERSION: int = DEFAULT_API_VERSION
    upload_callbacks: UploadCallbacksMap = field(default_factory=UploadCallbacksMap)
    options: Options = field(default_factory=Options)
    secret_key: str | None = None
    uid: str | None = None
    imei: str | None = None
    cookie: Any | None = None
    user_agent: str | None = None
    language: str = "vi"
    zpw_service_map: dict[str, Any] = field(default_factory=dict)
    settings: dict[str, Any] = field(default_factory=dict)
    login_info: dict[str, Any] = field(default_factory=dict)
    extra_ver: Any | None = None
    ws_urls: list[str] = field(default_factory=list)
    created_at: float = field(default_factory=time.time)

    @property
    def uploadCallbacks(self) -> UploadCallbacksMap:
        return self.upload_callbacks

    @property
    def secretKey(self) -> str | None:
        return self.secret_key

    @secretKey.setter
    def secretKey(self, value: str | None) -> None:
        self.secret_key = value

    @property
    def userAgent(self) -> str | None:
        return self.user_agent

    @userAgent.setter
    def userAgent(self, value: str | None) -> None:
        self.user_agent = value

    @property
    def zpwServiceMap(self) -> dict[str, Any]:
        return self.zpw_service_map

    @zpwServiceMap.setter
    def zpwServiceMap(self, value: dict[str, Any]) -> None:
        self.zpw_service_map = value

    @property
    def loginInfo(self) -> dict[str, Any]:
        return self.login_info

    @loginInfo.setter
    def loginInfo(self, value: dict[str, Any]) -> None:
        self.login_info = value

    @property
    def extraVer(self) -> Any | None:
        return self.extra_ver

    @extraVer.setter
    def extraVer(self, value: Any | None) -> None:
        self.extra_ver = value


def create_context(api_type: int = DEFAULT_API_TYPE, api_version: int = DEFAULT_API_VERSION) -> Context:
    return Context(
        API_TYPE=api_type, API_VERSION=api_version, options=Options(api_type=api_type, api_version=api_version)
    )


def createContext(apiType: int = DEFAULT_API_TYPE, apiVersion: int = DEFAULT_API_VERSION) -> Context:
    return create_context(apiType, apiVersion)


def is_context_session(ctx: Context) -> bool:
    return bool(ctx.secret_key)


def isContextSession(ctx: Context) -> bool:
    return is_context_session(ctx)


ContextBase = Context
ContextSession = Context
ZPWServiceMap = dict[str, Any]
