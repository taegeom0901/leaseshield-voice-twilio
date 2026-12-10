"""Per-session pub/sub so the dashboard can watch a call as it happens.

The Twilio leg and the dashboard are two listeners on the same event stream;
the WebSocket handler publishes, and any number of `/ws/live/{sid}` clients
read.  Nothing is buffered for long: a late joiner gets the tail it needs from
the session state, not from replay.
"""

from __future__ import annotations

import asyncio
from typing import Any


class Broker:
    def __init__(self, backlog: int = 200) -> None:
        self._subs: dict[str, list[asyncio.Queue]] = {}
        self._log: dict[str, list[dict]] = {}
        self._backlog = backlog

    def subscribe(self, sid: str) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=512)
        self._subs.setdefault(sid, []).append(q)
        return q

    def unsubscribe(self, sid: str, q: asyncio.Queue) -> None:
        subs = self._subs.get(sid, [])
        if q in subs:
            subs.remove(q)
        if not subs:
            self._subs.pop(sid, None)

    def publish(self, sid: str, event: dict[str, Any]) -> None:
        events = self._log.setdefault(sid, [])
        events.append(event)
        if len(events) > self._backlog:
            del events[: len(events) - self._backlog]
        for q in list(self._subs.get(sid, [])):
            try:
                q.put_nowait(event)
            except asyncio.QueueFull:
                pass

    def recent(self, sid: str) -> list[dict]:
        return list(self._log.get(sid, []))


BROKER = Broker()
