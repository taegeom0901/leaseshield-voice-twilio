"""Call orchestration: ConversationRelay frames in, ConversationRelay frames out.

Two audiences listen to the same call:
  * Twilio, which gets ConversationRelay JSON frames (`text` tokens, `language`,
    `end`);
  * the dashboard, which subscribes to `/ws/live/{session}` and gets turn
    events, negotiation outcomes, statute citations and interpreter lines as
    they happen.
"""

from __future__ import annotations

import re
import time

from . import interpret as I
from . import negotiation as N
from . import relay_protocol as P
from . import twiml as T
from .broker import BROKER
from .ladders import LANGUAGE_NAMES

_LANG_SWITCH = [
    (r"\b(?:speak|in|switch to)\s+(?:in\s+)?korean\b|\b한국어(?:로)?\b|\b한국말\b", "ko"),
    (r"\b(?:speak|in|switch to)\s+(?:in\s+)?english\b|\b영어(?:로)?\b", "en"),
    (r"\b(?:speak|in|switch to)\s+(?:in\s+)?japanese\b|\b日本語(?:で)?\b|\bにほんご\b", "ja"),
    (r"\b(?:speak|in|switch to)\s+(?:in\s+)?spanish\b|\bespañol\b|\bespanol\b", "es"),
]


class CallAgent:
    """One live call: binds a session, a jurisdiction and a transport mode."""

    def __init__(self, session: dict, jur: dict, analysis: dict | None = None, mode: str = "twilio"):
        self.session = session
        self.jur = jur
        self.analysis = analysis or {"findings": []}
        self.mode = mode
        self.session["mode"] = mode
        self.started = time.time()
        self.events: list[dict] = []
        # A session that already left the greeting has been opened; a fresh
        # agent on a live call must not greet twice.
        self._opened = session.get("phase") not in ("greeting", None)

    # ------------------------------------------------------------ events
    def _emit(self, event: dict) -> None:
        event.setdefault("t", round(time.time() - self.started, 2))
        self.events.append(event)
        BROKER.publish(self.session["id"], event)

    def _sync_transcript(self, before: int) -> None:
        for entry in self.session["transcript"][before:]:
            if entry.get("role") == "agent":
                continue  # agent turns are emitted with their rule id, once
            self._emit({"type": "turn", **entry})

    def _publish_state(self) -> None:
        self._emit(
            {
                "type": "state",
                "phase": self.session["phase"],
                "cursor": self.session["cursor"],
                "totals": N.summary(self.session, self.jur)["totals"],
                "lang": self.session["lang"],
            }
        )

    def _relay(self, result: dict, utterance: str) -> None:
        if not self.session.get("interpreter"):
            return
        target = self.session.get("interp_lang") or I.interpreter_lang(self.session["lang"])
        plan = None
        for p in self.session["plans"]:
            if p["rule_id"] == result.get("rule_id"):
                plan = p
                break
        counterpart_line = I.relay_counterpart(
            utterance, result.get("intent", "unclear"), self.session["lang"], target,
            result.get("offer"), plan, self.jur,
        )
        self._emit({"type": "interpreter", "text": counterpart_line, "lang": target, "side": "counterpart"})
        for event in result.get("events", []):
            line = I.relay_event(event, self.session["lang"], target, self.session, self.jur, self.session["plans"])
            if line:
                self._emit({"type": "interpreter", "text": line, "lang": target, "side": "agent"})
        fluent = I.llm_translate(result.get("reply", ""), self.session["lang"], target)
        if fluent:
            self._emit({"type": "interpreter", "text": fluent, "lang": target, "side": "agent", "engine": "llm"})

    # ------------------------------------------------------------ helpers
    def _phrase(self, key: str, **kw) -> str:
        lang = self.session["lang"]
        return N.PHRASES[lang][key].format(**kw)

    def _frames(self, text: str, extra: list[dict] | None = None) -> list[dict]:
        frames = list(extra or [])
        chunks = P.chunk_text(text)
        for i, chunk in enumerate(chunks):
            frames.append(P.text(chunk, last=(i == len(chunks) - 1)))
        return frames

    # ------------------------------------------------------------ lifecycle
    def open(self) -> list[dict]:
        if self._opened:
            return []
        self._opened = True
        lang = self.session["lang"]
        result = N.opening(self.session, self.jur)
        for event in result["events"]:
            self._emit(event)
        self._sync_transcript(0)
        self._emit({"type": "turn", "role": "agent", "text": result["reply"], "t": round(time.time() - self.started, 2)})
        self._publish_state()
        if self.session.get("interpreter"):
            target = self.session.get("interp_lang") or I.interpreter_lang(lang)
            self._emit({"type": "interpreter", "text": I.RELAY[target]["joined"], "lang": target, "side": "system"})
        return [P.language(lang)] + self._frames(result["reply"])

    def on_setup(self, msg: dict) -> list[dict]:
        setup = P.parse_setup(msg)
        if setup["session_id"] and setup["session_id"] != self.session["id"]:
            self.session["notes"].append({"kind": "session_mismatch", "setup": setup["session_id"]})
        lang = P.session_language_from_setup(setup, self.session["lang"])
        if lang != self.session["lang"]:
            self.session["lang"] = lang
        self.session["call_sid"] = setup["call_sid"]
        self._emit({"type": "setup", "call_sid": setup["call_sid"], "from": setup["from"], "to": setup["to"]})
        return self.open()

    def on_message(self, msg: dict) -> list[dict]:
        mtype = msg.get("type")
        if mtype == "setup":
            return self.on_setup(msg)
        if mtype == "prompt":
            if not P.prompt_is_final(msg):
                self._emit({"type": "partial", "text": P.prompt_text(msg)})
                return []
            return self.feed(P.prompt_text(msg))
        if mtype == "interrupt":
            return self.on_interrupt(msg)
        if mtype == "dtmf":
            return self.on_dtmf(msg)
        if mtype == "error":
            self.session["notes"].append({"kind": "twilio_error", "description": msg.get("description", "")})
            self._emit({"type": "error", "description": msg.get("description", "")})
            return []
        return [P.error(f"unsupported message type {mtype}")]

    # ------------------------------------------------------------ turns
    def _language_switch(self, utterance: str) -> str | None:
        low = (utterance or "").lower()
        for pattern, lang in _LANG_SWITCH:
            if re.search(pattern, low, re.I):
                if lang != self.session["lang"]:
                    return lang
        return None

    def feed(self, utterance: str) -> list[dict]:
        if not self._opened:
            frames = self.open()
            frames.extend(self.feed(utterance))
            return frames

        target = self._language_switch(utterance)
        if target:
            before = len(self.session["transcript"])
            self.session["lang"] = target
            self.session["transcript"].append(
                {"role": "counterpart", "text": utterance, "t": round(time.time() - self.started, 2), "note": "language switch"}
            )
            self._sync_transcript(before)
            text = self._phrase("language_switch", language=LANGUAGE_NAMES[target])
            plan = N.next_open(self.session)
            if plan:
                term = plan["terms"][0] if plan["terms"] else None
                text += " " + N._ask_line(self.session, plan, self.jur, term["anchor"] if term else None, False)
            self._emit({"type": "language", "lang": target})
            self._emit({"type": "turn", "role": "agent", "text": text, "t": round(time.time() - self.started, 2)})
            return [P.language(target)] + self._frames(text)

        before = len(self.session["transcript"])
        result = N.respond(self.session, utterance, self.jur)
        self._sync_transcript(before)
        for event in result["events"]:
            if event.get("type") != "reply_text":
                self._emit(event)
        self._emit(
            {
                "type": "turn",
                "role": "agent",
                "text": result["reply"],
                "t": round(time.time() - self.started, 2),
                "rule_id": result.get("rule_id"),
            }
        )
        self._relay(result, utterance)
        self._publish_state()
        frames = self._frames(result["reply"])
        if result.get("done") or self.session["phase"] in ("closing", "ended"):
            frames.append(P.end({"session": self.session["id"], "phase": self.session["phase"]}))
        return frames

    def on_interrupt(self, msg: dict) -> list[dict]:
        text = P.interrupt_utterance(msg)
        result = N.interrupt(self.session, text)
        self._emit({"type": "interrupt", "text": text})
        self._emit({"type": "turn", "role": "agent", "text": result["reply"], "t": round(time.time() - self.started, 2)})
        return self._frames(result["reply"])

    def on_dtmf(self, msg: dict) -> list[dict]:
        digit = P.dtmf_digit(msg)
        lang = self.session["lang"]
        self._emit({"type": "dtmf", "digit": digit})
        if digit == "#":
            N.end(self.session)
            self._emit({"type": "closing"})
            return self._frames(N.PHRASES[lang]["closing"]) + [P.end({"session": self.session["id"], "reason": "dtmf_hash"})]
        if digit == "*":
            plan = N.next_open(self.session)
            if not plan:
                return self._frames(N.PHRASES[lang]["closing"])
            term = plan["terms"][0] if plan["terms"] else None
            text = N._ask_line(self.session, plan, self.jur, term["anchor"] if term else None, False)
            return self._frames(text)
        if digit.isdigit():
            idx = int(digit) - 1
            if 0 <= idx < len(self.session["plans"]):
                self.session["cursor"] = idx
                plan = self.session["plans"][idx]
                term = plan["terms"][0] if plan["terms"] else None
                text = N._ask_line(self.session, plan, self.jur, term["anchor"] if term else None, True)
                self._emit({"type": "focus", "rule_id": plan["rule_id"], "clause": plan["clause_index"]})
                return self._frames(text)
        return self._frames(N.PHRASES[lang]["unclear"].format(value=""))

    # ------------------------------------------------------------ warm transfer
    def join_interpreter(self, lang: str | None = None) -> str:
        target = lang or I.interpreter_lang(self.session["lang"])
        self.session["interpreter"] = True
        self.session["interp_lang"] = target
        self.session["participants"] = self.session.get("participants", []) + [
            {"role": "interpreter", "lang": target, "joined_at": time.strftime("%H:%M:%S")}
        ]
        announcement = self._phrase("interpreter_joined")
        self._emit({"type": "participant", "role": "interpreter", "lang": target, "joined": True})
        self._emit({"type": "interpreter", "text": I.RELAY[target]["joined"], "lang": target, "side": "system"})
        plan = N.next_open(self.session)
        if plan:
            term = plan["terms"][0] if plan["terms"] else None
            relay = I.relay_event(
                {"type": "ask", "rule_id": plan["rule_id"], "value": term["anchor"] if term else None},
                self.session["lang"], target, self.session, self.jur, self.session["plans"],
            )
            if relay:
                self._emit({"type": "interpreter", "text": relay, "lang": target, "side": "agent"})
        self._emit({"type": "turn", "role": "agent", "text": announcement, "t": round(time.time() - self.started, 2)})
        return announcement

    # ------------------------------------------------------------ info
    def state(self) -> dict:
        return {
            "session": self.session["id"],
            "phase": self.session["phase"],
            "turn": self.session["turn"],
            "lang": self.session["lang"],
            "cursor": self.session["cursor"],
            "totals": N.summary(self.session, self.jur)["totals"],
            "mode": self.mode,
            "interpreter": bool(self.session.get("interpreter")),
        }


def inbound_welcome(lang: str, issue_count: int) -> str:
    return {
        "en": f"You've reached the LeaseShield negotiation line. {issue_count} clauses are ready to discuss. You are speaking as the landlord or agent.",
        "ko": f"리스실드 협의 라인입니다. 조항 {issue_count}개가 준비되어 있습니다. 임대인 또는 중개인 역할로 말씀하시면 됩니다.",
        "ja": f"リースシールド交渉ラインです。{issue_count}件の条項を準備しています。貸主または仲介業者としてお話しください。",
        "es": f"Ha llamado a la línea de negociación de LeaseShield. Hay {issue_count} cláusulas listas. Usted habla como arrendador o agente.",
    }[lang]


def build_twiml_for_call(public_base: str, session: dict, welcome: str | None = None) -> str:
    lang = session["lang"]
    url = T.ws_url(public_base, session["id"], {"lang": lang})
    return T.conversation_relay(
        ws_url=url,
        welcome=welcome or "",
        language=P.TTS_LOCALES.get(lang, "en-US"),
        params={
            "session": session["id"],
            "lang": lang,
            "jurisdiction": session["jurisdiction"],
            "interpreter": "1" if session.get("interpreter") else "0",
        },
        languages=list(P.TTS_LOCALES.values()),
    )
