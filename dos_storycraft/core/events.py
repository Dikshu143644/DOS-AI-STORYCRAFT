"""Lightweight event bus for live studio telemetry and dashboard updates."""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Any, Callable, Deque, Dict, List

from dos_storycraft.core.models import utc_now_iso


@dataclass
class StudioEvent:
    event_type: str
    source: str
    message: str
    payload: Dict[str, Any] = field(default_factory=dict)
    timestamp: str = field(default_factory=utc_now_iso)


class StudioEventBus:
    def __init__(self, maxlen: int = 500) -> None:
        self._history: Deque[StudioEvent] = deque(maxlen=maxlen)
        self._subscribers: List[Callable[[StudioEvent], None]] = []

    def emit(self, event_type: str, source: str, message: str, payload: Dict[str, Any] | None = None) -> StudioEvent:
        ev = StudioEvent(event_type=event_type, source=source, message=message, payload=payload or {})
        self._history.append(ev)
        for sub in list(self._subscribers):
            try:
                sub(ev)
            except Exception:
                pass
        return ev

    def subscribe(self, fn: Callable[[StudioEvent], None]) -> None:
        self._subscribers.append(fn)

    def recent(self, limit: int = 50) -> List[Dict[str, Any]]:
        items = list(self._history)[-limit:]
        return [
            {
                "event_type": e.event_type,
                "source": e.source,
                "message": e.message,
                "payload": e.payload,
                "timestamp": e.timestamp,
            }
            for e in items
        ]


GLOBAL_EVENT_BUS = StudioEventBus()
