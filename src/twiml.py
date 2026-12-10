"""TwiML for the inbound and outbound legs, built as escaped XML."""

from __future__ import annotations

import xml.etree.ElementTree as ET
from urllib.parse import urlencode
from xml.sax.saxutils import escape, quoteattr


def _attr(name: str, value: str | None) -> str:
    if value is None or value == "":
        return ""
    return f" {name}={quoteattr(str(value))}"


def conversation_relay(
    ws_url: str,
    welcome: str = "",
    language: str = "en-US",
    tts_provider: str = "ElevenLabs",
    voice: str | None = None,
    transcription_provider: str = "Deepgram",
    speech_model: str | None = "nova-2-phonecall",
    interruptible: bool = True,
    dtmf_detection: bool = True,
    debug: bool = False,
    params: dict | None = None,
    languages: list[str] | None = None,
) -> str:
    """One `<Connect><ConversationRelay>` document.

    `params` become <Parameter> children and arrive in the session's
    `customParameters`, which is how the session id and language reach the
    WebSocket server without trusting the URL alone.
    """
    attrs = (
        _attr("url", ws_url)
        + _attr("welcomeGreeting", welcome)
        + _attr("language", language)
        + _attr("ttsProvider", tts_provider)
        + _attr("voice", voice)
        + _attr("transcriptionProvider", transcription_provider)
        + _attr("speechModel", speech_model)
        + _attr("interruptible", "true" if interruptible else "false")
        + _attr("dtmfDetection", "true" if dtmf_detection else "false")
        + _attr("debug", "true" if debug else None)
    )
    children = ""
    for code in languages or []:
        children += f"<Language code={quoteattr(code)} />"
    for key, value in (params or {}).items():
        children += f"<Parameter name={quoteattr(str(key))} value={quoteattr(str(value))} />"
    inner = f"<ConversationRelay{attrs}>{children}</ConversationRelay>" if children else f"<ConversationRelay{attrs} />"
    return f'<?xml version="1.0" encoding="UTF-8"?><Response><Connect>{inner}</Connect></Response>'


def say(text: str, language: str | None = None, voice: str | None = None) -> str:
    attrs = _attr("language", language) + _attr("voice", voice)
    return f'<?xml version="1.0" encoding="UTF-8"?><Response><Say{attrs}>{escape(text)}</Say></Response>'


def hangup(text: str | None = None, language: str | None = None) -> str:
    body = ""
    if text:
        body = f"<Say{_attr('language', language)}>{escape(text)}</Say>"
    return f'<?xml version="1.0" encoding="UTF-8"?><Response>{body}<Hangup /></Response>'


def dial(number: str, caller_id: str | None = None) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?><Response><Dial'
        + _attr("callerId", caller_id)
        + ">"
        + escape(number)
        + "</Dial></Response>"
    )


def ws_url(base: str, session_id: str, extra: dict | None = None) -> str:
    """Turn a public base URL into the ConversationRelay wss URL."""
    base = (base or "").rstrip("/")
    if base.startswith("https://"):
        base = "wss://" + base[len("https://"):]
    elif base.startswith("http://"):
        base = "ws://" + base[len("http://"):]
    elif not base.startswith(("ws://", "wss://")):
        base = "wss://" + base
    query = {"session": session_id}
    query.update(extra or {"lang": "en"})
    return f"{base}/ws/conversation?{urlencode(query)}"


def validate(document: str) -> ET.Element:
    """Parse the TwiML, so a malformed document fails in tests, not in a call."""
    root = ET.fromstring(document)
    if root.tag != "Response":
        raise ValueError("TwiML root must be <Response>")
    return root


def validate_conversation_relay(document: str) -> dict:
    root = validate(document)
    connect = root.find("Connect")
    if connect is None:
        raise ValueError("missing <Connect>")
    relay = connect.find("ConversationRelay")
    if relay is None:
        raise ValueError("missing <ConversationRelay>")
    url = relay.get("url", "")
    if not url.startswith(("wss://", "ws://")):
        raise ValueError("ConversationRelay url must be a websocket URL")
    params = {
        child.get("name"): child.get("value")
        for child in relay.findall("Parameter")
        if child.get("name")
    }
    return {
        "url": url,
        "language": relay.get("language"),
        "ttsProvider": relay.get("ttsProvider"),
        "transcriptionProvider": relay.get("transcriptionProvider"),
        "interruptible": relay.get("interruptible"),
        "dtmfDetection": relay.get("dtmfDetection"),
        "welcomeGreeting": relay.get("welcomeGreeting"),
        "params": params,
    }
