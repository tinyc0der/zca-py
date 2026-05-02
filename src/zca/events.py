from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable
from typing import Any


class EventEmitter:
    def __init__(self) -> None:
        self._events: dict[str, list[Callable[..., Any]]] = defaultdict(list)

    def on(self, event: str, callback: Callable[..., Any]) -> EventEmitter:
        self._events[event].append(callback)
        return self

    def once(self, event: str, callback: Callable[..., Any]) -> EventEmitter:
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            self.off(event, wrapper)
            return callback(*args, **kwargs)

        self.on(event, wrapper)
        return self

    def off(self, event: str, callback: Callable[..., Any] | None = None) -> EventEmitter:
        if callback is None:
            self._events.pop(event, None)
        else:
            self._events[event] = [candidate for candidate in self._events[event] if candidate is not callback]
        return self

    def emit(self, event: str, *args: Any) -> bool:
        callbacks = list(self._events.get(event, []))
        for callback in callbacks:
            callback(*args)
        return bool(callbacks)
