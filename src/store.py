"""In-memory store for analyses, scans, sessions and addenda.

A hackathon demo does not need a database, but it does need the same objects to
be reachable from the HTTP API and the WebSocket call, so everything lives in
one place keyed by id, with the scans' page images kept as bytes for the
highlight overlay.
"""

from __future__ import annotations

import time
from typing import Any

MAX_ITEMS = 200


class Store:
    def __init__(self) -> None:
        self.analyses: dict[str, dict] = {}
        self.sessions: dict[str, dict] = {}
        self.scans: dict[str, dict] = {}
        self.addenda: dict[str, dict] = {}
        self.started = time.time()

    # ------------------------------------------------------------------ scans
    def put_scan(self, token: str, record: dict) -> None:
        self.scans[token] = record
        self._trim(self.scans)

    def get_scan(self, token: str) -> dict | None:
        return self.scans.get(token)

    # -------------------------------------------------------------- analyses
    def put_analysis(self, analysis: dict) -> str:
        aid = analysis["analysis_id"]
        self.analyses[aid] = analysis
        self._trim(self.analyses)
        return aid

    def get_analysis(self, aid: str) -> dict | None:
        return self.analyses.get(aid)

    # -------------------------------------------------------------- sessions
    def put_session(self, session: dict) -> str:
        self.sessions[session["id"]] = session
        self._trim(self.sessions)
        return session["id"]

    def get_session(self, sid: str) -> dict | None:
        return self.sessions.get(sid)

    def put_addendum(self, sid: str, doc: dict) -> None:
        self.addenda[sid] = doc

    def get_addendum(self, sid: str) -> dict | None:
        return self.addenda.get(sid)

    # ------------------------------------------------------------------ misc
    def stats(self) -> dict[str, Any]:
        return {
            "analyses": len(self.analyses),
            "sessions": len(self.sessions),
            "scans": len(self.scans),
            "addenda": len(self.addenda),
            "uptime_s": int(time.time() - self.started),
        }

    @staticmethod
    def _trim(container: dict) -> None:
        if len(container) > MAX_ITEMS:
            for key in list(container)[: len(container) - MAX_ITEMS]:
                container.pop(key, None)


STORE = Store()
