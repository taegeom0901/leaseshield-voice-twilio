"""Twilio ConversationRelay WebSocket protocol — message shapes, both directions.

Reference: Twilio ConversationRelay sends `setup` once, then `prompt`, `interrupt`,
`dtmf` and `error` messages.  The agent replies with `text` tokens (streamed,
`last` on the final one), `language`, `play`, `sendDigits` and `end`.
Nothing here depends on a transport, so the protocol is unit-testable without
Twilio or a socket.
"""

from __future__ import annotations

import json
import re

TTS_LOCALES = {
    "en": "en-US",
    "ko": "ko-KR",
    "ja": "ja-JP",
    "es": "es-ES",
}

STT_LOCALES = dict(TTS_LOCALES)

INBOUND_TYPES = {"setup", "prompt", "interrupt", "dtmf", "error"}
OUTBOUND_TYPES = {"text", "play", "sendDigits", "language", "end"}

MAX_TOKEN_CHARS = 120


class ProtocolError(ValueError):
    pass


# ---------------------------------------------------------------- inbound


def parse(raw: str | bytes | dict) -> dict:
    """Parse an inbound frame. Raises ProtocolError on malformed input."""
    if isinstance(raw, (str, bytes)):
        try:
            msg = json.loads(raw)
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise ProtocolError(f"invalid json: {exc}") from exc
    else:
        msg = dict(raw)
    if not isinstance(msg, dict):
        raise ProtocolError("message must be a JSON object")
    mtype = msg.get("type")
    if not mtype:
        raise ProtocolError("missing type")
    if mtype not in INBOUND_TYPES:
        raise ProtocolError(f"unknown inbound type: {mtype}")
    return msg


def parse_setup(msg: dict) -> dict:
    if msg.get("type") != "setup":
        raise ProtocolError("not a setup message")
    params = msg.get("customParameters") or {}
    if not isinstance(params, dict):
        params = {}
    return {
        "session_id": params.get("session") or msg.get("sessionId") or "",
        "call_sid": msg.get("callSid", ""),
        "from": msg.get("from", ""),
        "to": msg.get("to", ""),
        "direction": msg.get("direction", ""),
        "custom_parameters": params,
        "raw": msg,
    }


def prompt_text(msg: dict) -> str:
    """The caller's speech. Twilio sends `voicePrompt`; some SDKs send `text`."""
    if msg.get("type") != "prompt":
        raise ProtocolError("not a prompt message")
    return (msg.get("voicePrompt") or msg.get("text") or "").strip()


def prompt_is_final(msg: dict) -> bool:
    return bool(msg.get("last", True))


def interrupt_utterance(msg: dict) -> str:
    if msg.get("type") != "interrupt":
        raise ProtocolError("not an interrupt message")
    return msg.get("utteranceUntilInterrupt", "")


def dtmf_digit(msg: dict) -> str:
    if msg.get("type") != "dtmf":
        raise ProtocolError("not a dtmf message")
    digit = str(msg.get("digit", ""))
    if not re.fullmatch(r"[0-9*#]", digit):
        raise ProtocolError(f"invalid dtmf digit: {digit!r}")
    return digit


# ---------------------------------------------------------------- outbound


def text(token: str, last: bool = False, interruptible: bool = True, preemptible: bool = False) -> dict:
    if len(token) > MAX_TOKEN_CHARS:
        raise ProtocolError(f"token longer than {MAX_TOKEN_CHARS} chars")
    return {
        "type": "text",
        "token": token,
        "last": bool(last),
        "interruptible": bool(interruptible),
        "preemptible": bool(preemptible),
    }


def language(lang: str, tts_provider: str | None = None, voice: str | None = None) -> dict:
    msg = {
        "type": "language",
        "ttsLanguage": TTS_LOCALES.get(lang, lang),
        "transcriptionLanguage": STT_LOCALES.get(lang, lang),
    }
    if tts_provider:
        msg["ttsProvider"] = tts_provider
    if voice:
        msg["voice"] = voice
    return msg


def play(source: str, loop: int = 1) -> dict:
    return {"type": "play", "source": source, "loop": max(1, int(loop))}


def send_digits(digits: str) -> dict:
    if not re.fullmatch(r"[0-9w#*,]+", digits):
        raise ProtocolError("invalid digits")
    return {"type": "sendDigits", "digits": digits}


def end(handoff_data: dict | None = None) -> dict:
    msg = {"type": "end"}
    if handoff_data:
        msg["handoffData"] = json.dumps(handoff_data, ensure_ascii=False)
    return msg


def error(description: str) -> dict:
    return {"type": "error", "description": description[:300]}


def encode(msg: dict) -> str:
    return json.dumps(msg, ensure_ascii=False)


# ---------------------------------------------------------------- streaming


_SENTENCE_BREAK = re.compile(r"(?<=[.!?。！？])\s+|(?<=[,;:])\s+")


def chunk_text(text: str, max_chars: int = MAX_TOKEN_CHARS) -> list[str]:
    """Split a reply into TTS-sized chunks at punctuation, then at word bounds."""
    text = (text or "").strip()
    if not text:
        return []
    chunks: list[str] = []
    buffer = ""
    for piece in _SENTENCE_BREAK.split(text):
        if not piece:
            continue
        candidate = (buffer + " " + piece).strip() if buffer else piece
        if len(candidate) <= max_chars:
            buffer = candidate
            continue
        if buffer:
            chunks.append(buffer)
            buffer = ""
        if len(piece) <= max_chars:
            buffer = piece
            continue
        # hard-split a very long piece on spaces, then on characters for CJK
        words = piece.split(" ")
        for word in words:
            candidate = (buffer + " " + word).strip() if buffer else word
            if len(candidate) <= max_chars:
                buffer = candidate
                continue
            if buffer:
                chunks.append(buffer)
                buffer = ""
            while len(word) > max_chars:
                chunks.append(word[:max_chars])
                word = word[max_chars:]
            buffer = word
    if buffer:
        chunks.append(buffer)
    if not chunks:
        return [text[:max_chars]]
    return [c if c.endswith((" ", "\n")) or i == len(chunks) - 1 else c + " " for i, c in enumerate(chunks)]


def stream(text: str) -> list[dict]:
    """The full token sequence for one reply, `last` set on the final token."""
    chunks = chunk_text(text)
    return [text_message(c, last=(i == len(chunks) - 1)) for i, c in enumerate(chunks)]


def text_message(token: str, last: bool = False) -> dict:  # alias, kept readable in tests
    return text(token, last=last)


def session_language_from_setup(setup: dict, default: str = "en") -> str:
    params = setup.get("custom_parameters") or {}
    lang = (params.get("lang") or "").lower()
    if lang in TTS_LOCALES:
        return lang
    return default
