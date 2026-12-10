"""HTTP + WebSocket surface (aiohttp).

Routes
  GET  /                          the dashboard
  GET  /api/config                presets, sample scans, reader capabilities
  POST /api/scan                  photo / PDF / bundled sample -> analysis
  POST /api/analyze               pasted text -> analysis
  POST /api/sessions              open a negotiation for chosen clauses
  POST /api/sessions/{id}/turn    one landlord utterance -> agent reply
  POST /api/sessions/{id}/auto    landlord simulator speaks, agent replies
  POST /api/sessions/{id}/call    run the whole simulated call in one request
  POST /api/sessions/{id}/end     close the call and build the addendum
  GET  /api/sessions/{id}         session state
  GET|POST /twiml/outbound        TwiML for an outbound call (ConversationRelay)
  GET|POST /twiml/inbound         TwiML for an inbound call
  POST /api/call                  place a real Twilio call (needs credentials)
  GET  /ws/conversation           ConversationRelay WebSocket
"""

from __future__ import annotations

import base64
import json
import os
import secrets
import time
from pathlib import Path

from aiohttp import WSMsgType, web

from . import addendum as AD
from . import agent as AG
from . import jurisdictions as J
from . import lease_engine as E
from . import negotiation as N
from . import ocr as OCR
from . import relay_protocol as P
from . import tools as TOOLS
from . import twiml as T
from .broker import BROKER
from .store import STORE

ROOT = Path(__file__).resolve().parents[1]
STATIC = ROOT / "static"
ASSETS = ROOT / "assets"
VERSION = "1.0.0"

LANGS = ["en", "ko", "ja", "es"]


# ---------------------------------------------------------------- helpers


def json_response(data, status: int = 200) -> web.Response:
    return web.json_response(data, status=status, dumps=lambda d: json.dumps(d, ensure_ascii=False))


def error(message: str, status: int = 400, **extra) -> web.Response:
    payload = {"ok": False, "error": message}
    payload.update(extra)
    return json_response(payload, status=status)


def base_url(request: web.Request) -> str:
    env = os.environ.get("PUBLIC_BASE_URL")
    if env:
        return env.rstrip("/")
    proto = request.headers.get("X-Forwarded-Proto", request.scheme)
    host = request.headers.get("X-Forwarded-Host") or request.host
    return f"{proto}://{host}"


def twilio_config() -> dict:
    sid = os.environ.get("TWILIO_ACCOUNT_SID", "")
    token = os.environ.get("TWILIO_AUTH_TOKEN", "")
    number = os.environ.get("TWILIO_PHONE_NUMBER", "")
    return {
        "configured": bool(sid and token and number),
        "account_sid": sid[:6] + "…" if sid else "",
        "number": number,
    }


def build_analysis_from_scan(scan: dict, preset: str | None, lang: str | None) -> dict:
    preset = preset or scan.get("preset") or "kr"
    jur = J.get(preset)
    analysis = E.analyze(scan["text"], jur, lang=lang or jur["lang"])
    analysis["scan"] = {
        "source": scan["source"],
        "engine": scan["engine"],
        "confidence": scan.get("confidence"),
        "ms": scan.get("ms"),
        "warnings": scan.get("warnings", []),
        "sample_id": scan.get("sample_id"),
        "chars": len(scan.get("text", "")),
        "lines": len(scan.get("lines", []) or []),
    }
    if scan.get("lines"):
        OCR.attach_boxes(analysis, scan["lines"])
    return analysis


# ---------------------------------------------------------------- endpoints


async def api_health(request: web.Request) -> web.Response:
    return json_response(
        {
            "ok": True,
            "version": VERSION,
            "stats": STORE.stats(),
            "capabilities": OCR.capabilities(),
            "twilio": twilio_config(),
        }
    )


async def api_config(request: web.Request) -> web.Response:
    return json_response(
        {
            "ok": True,
            "version": VERSION,
            "presets": J.presets(),
            "samples": OCR.samples(),
            "capabilities": OCR.capabilities(),
            "twilio": twilio_config(),
            "langs": LANGS,
            "tts_locales": P.TTS_LOCALES,
        }
    )


async def api_scan(request: web.Request) -> web.Response:
    ctype = request.content_type or ""
    preset: str | None = None
    lang: str | None = None
    data = b""
    filename = ""
    content_type = ""
    sample_hint = None

    if ctype.startswith("multipart/"):
        reader = await request.multipart()
        async for part in reader:
            if part.name == "file":
                data = await part.read()
                filename = part.filename or "upload"
                content_type = part.headers.get("Content-Type", "")
            elif part.name == "preset":
                preset = (await part.text()).strip() or None
            elif part.name == "lang":
                lang = (await part.text()).strip() or None
            elif part.name == "sample_id":
                sample_hint = (await part.text()).strip() or None
    else:
        raw = await request.read()
        is_json = ctype.startswith("application/json") or (
            not ctype and raw.lstrip()[:1] in (b"{", b"[")
        )
        if is_json:
            try:
                payload = json.loads(raw.decode("utf-8")) if raw else {}
            except (UnicodeDecodeError, json.JSONDecodeError):
                return error("expected multipart upload, raw image, or JSON body", 400)
            if not isinstance(payload, dict):
                return error("JSON body must be an object", 400)
            preset = payload.get("preset")
            lang = payload.get("lang")
            sample_hint = payload.get("sample_id")
        elif raw:
            # A photo or PDF sent as the raw request body (curl --data-binary).
            data = raw
            filename = "upload"
            content_type = ctype
        else:
            return error("no file received", 400, reason="empty_upload")

    if sample_hint and not data:
        sample = OCR.sample_by_id(sample_hint)
        if not sample:
            return error("unknown sample", 404)
        data = (ASSETS / "samples" / sample["file"]).read_bytes()

    if not data:
        return error("no file received", 400, reason="empty_upload")
    if len(data) > 12 * 1024 * 1024:
        return error("file larger than 12 MB", 413)

    scan = OCR.extract(data, filename, content_type, sample_hint=sample_hint)
    if not scan.get("ok"):
        return json_response(
            {
                "ok": False,
                "error": "scan_failed",
                "reason": scan.get("reason"),
                "warnings": scan.get("warnings", []),
                "capabilities": OCR.capabilities(),
            },
            status=422,
        )

    analysis = build_analysis_from_scan(scan, preset or scan.get("preset"), lang)
    STORE.put_analysis(analysis)

    token = "u_" + secrets.token_hex(8)
    pages = scan.get("pages") or []
    STORE.put_scan(
        token,
        {
            "png": pages[0]["png"] if pages else data,
            "width": pages[0].get("width") if pages else 0,
            "height": pages[0].get("height") if pages else 0,
            "created": time.time(),
        },
    )
    sample = OCR.sample_by_id(scan.get("sample_id") or "")
    page_url = f"/assets/samples/{sample['file']}" if sample else f"/api/scan/{token}/page/0"

    return json_response(
        {
            "ok": True,
            "analysis": analysis,
            "scan": {
                **analysis["scan"],
                "page_url": page_url,
                "token": token if not sample else None,
            },
        }
    )


async def api_tools(request: web.Request) -> web.Response:
    """The tool surface the call agent can invoke (schema only)."""
    return json_response({"ok": True, **TOOLS.schemas()})


async def api_tool_call(request: web.Request) -> web.Response:
    """Invoke one tool — used by the dashboard and by tests."""
    try:
        payload = await request.json()
    except json.JSONDecodeError:
        return error("invalid JSON", 400)
    name = payload.get("name")
    if not name:
        return error("tool name is required", 400)
    session = STORE.get_session(payload.get("session_id", "")) if payload.get("session_id") else None
    jur = J.get(session["jurisdiction"]) if session else (J.maybe_get(payload.get("jurisdiction")) if payload.get("jurisdiction") else None)
    analysis = STORE.get_analysis(session["analysis_id"]) if session else None
    try:
        result = TOOLS.call(name, payload.get("arguments") or {}, session, jur, analysis)
    except TOOLS.ToolError as exc:
        return error(str(exc), 400)
    return json_response({"ok": True, "tool": name, "result": result})


async def api_scan_page(request: web.Request) -> web.Response:
    token = request.match_info["token"]
    index = int(request.match_info.get("index", "0") or 0)
    if index != 0:
        return error("page not found", 404)
    record = STORE.get_scan(token)
    if not record:
        return error("scan not found", 404)
    data = record["png"]
    if data[:2] == b"\xff\xd8":
        mime = "image/jpeg"
    elif data[:4] == b"\x89PNG":
        mime = "image/png"
    elif data[:4] == b"%PDF":
        mime = "application/pdf"
    else:
        mime = record.get("mime") or "image/png"
    return web.Response(body=data, content_type=mime, headers={"Cache-Control": "private, max-age=600"})


async def api_analyze(request: web.Request) -> web.Response:
    try:
        payload = await request.json()
    except json.JSONDecodeError:
        return error("invalid JSON", 400)
    text = (payload.get("text") or "").strip()
    if len(text) < 40:
        return error("contract text is too short to analyse", 400)
    if len(text) > 120_000:
        return error("contract text is too long (120k characters max)", 413)
    preset = payload.get("jurisdiction") or payload.get("preset") or "kr"
    try:
        jur = J.get(preset)
    except KeyError:
        return error(f"unknown jurisdiction: {preset}", 400)
    lang = payload.get("lang") or jur["lang"]
    analysis = E.analyze(text, jur, lang=lang)
    analysis["scan"] = {"source": "pasted-text", "engine": "lease_engine", "confidence": 1.0, "ms": 0, "warnings": []}
    STORE.put_analysis(analysis)
    return json_response({"ok": True, "analysis": analysis, "scan": {"page_url": None}})


async def api_session_create(request: web.Request) -> web.Response:
    try:
        payload = await request.json()
    except json.JSONDecodeError:
        return error("invalid JSON", 400)

    aid = payload.get("analysis_id")
    analysis = STORE.get_analysis(aid) if aid else None
    if analysis is None and payload.get("text"):
        try:
            jur = J.get(payload.get("jurisdiction") or "kr")
        except KeyError:
            return error("unknown jurisdiction", 400)
        analysis = E.analyze(payload["text"], jur, lang=payload.get("lang") or jur["lang"])
        STORE.put_analysis(analysis)
    if analysis is None:
        return error("analysis not found — scan or paste the contract first", 404)

    try:
        jur = J.get(analysis["jurisdiction"]["id"])
    except KeyError:
        return error("unknown jurisdiction", 400)

    lang = payload.get("lang") or analysis.get("lang") or jur["lang"]
    if lang not in LANGS:
        lang = "en"
    rule_ids = payload.get("rule_ids") or None
    if isinstance(rule_ids, str):
        rule_ids = [r.strip() for r in rule_ids.split(",") if r.strip()]

    session = N.build_session(
        analysis,
        rule_ids,
        jur,
        lang,
        counterpart=payload.get("counterpart") or {},
        tenant_name=payload.get("tenant_name") or None,
    )
    if not session["plans"]:
        return error("no negotiable clauses selected", 400)
    session["created_at"] = time.time()
    STORE.put_session(session)

    return json_response(
        {
            "ok": True,
            "session": {
                "id": session["id"],
                "lang": lang,
                "counterpart": session["counterpart"],
                "plans": session["plans"],
                "phase": session["phase"],
                "totals": N.summary(session, jur)["totals"],
            },
            "jurisdiction": {"id": jur["id"], "label": jur["label"], "currency_symbol": jur["currency_symbol"]},
        }
    )


def _session_or_404(sid: str):
    session = STORE.get_session(sid)
    if not session:
        return None, error("session not found", 404)
    return session, None


def _check_lang(payload: dict, session: dict) -> str | None:
    lang = payload.get("lang")
    if lang:
        session["lang"] = lang if lang in LANGS else session["lang"]
    return session["lang"]


def _state(session: dict, jur: dict) -> dict:
    return {
        "id": session["id"],
        "phase": session["phase"],
        "turn": session["turn"],
        "lang": session["lang"],
        "cursor": session["cursor"],
        "transcript": session["transcript"],
        "totals": N.summary(session, jur)["totals"],
        "plans": [
            {
                "rule_id": p["rule_id"],
                "title": p["title"],
                "status": p["status"],
                "outcome": p["outcome"],
                "values": p["values"],
                "terms": p["terms"],
                "attempts": p["attempts"],
                "clause_index": p["clause_index"],
            }
            for p in session["plans"]
        ],
    }


async def api_session_get(request: web.Request) -> web.Response:
    session, err = _session_or_404(request.match_info["id"])
    if err:
        return err
    jur = J.get(session["jurisdiction"])
    return json_response({"ok": True, "state": _state(session, jur)})


async def api_session_turn(request: web.Request) -> web.Response:
    session, err = _session_or_404(request.match_info["id"])
    if err:
        return err
    try:
        payload = await request.json()
    except json.JSONDecodeError:
        return error("invalid JSON", 400)
    utterance = (payload.get("utterance") or payload.get("text") or "").strip()
    if not utterance:
        return error("utterance is required", 400)
    _check_lang(payload, session)
    jur = J.get(session["jurisdiction"])
    opening = None
    if session["phase"] == "greeting":
        opener = AG.CallAgent(session, jur, mode="browser")
        opening_frames = opener.open()
        opening = "".join(f.get("token", "") for f in opening_frames if f.get("type") == "text")
        call = AG.CallAgent(session, jur, mode="browser")
        frames = call.feed(utterance)
        events = opener.events + call.events
    else:
        call = AG.CallAgent(session, jur, mode="browser")
        frames = call.feed(utterance)
        events = call.events
    reply = "".join(f.get("token", "") for f in frames if f.get("type") == "text")
    return json_response(
        {
            "ok": True,
            "opening": opening,
            "reply": reply,
            "events": events,
            "frames": [f for f in frames if f.get("type") != "text"],
            "state": _state(session, jur),
        }
    )


async def api_session_interrupt(request: web.Request) -> web.Response:
    session, err = _session_or_404(request.match_info["id"])
    if err:
        return err
    try:
        payload = await request.json()
    except json.JSONDecodeError:
        payload = {}
    jur = J.get(session["jurisdiction"])
    call = AG.CallAgent(session, jur, mode="browser")
    frames = call.on_interrupt({"type": "interrupt", "utteranceUntilInterrupt": payload.get("utterance", "")})
    reply = "".join(f.get("token", "") for f in frames if f.get("type") == "text")
    return json_response({"ok": True, "reply": reply, "events": call.events, "state": _state(session, jur)})


async def api_session_transfer(request: web.Request) -> web.Response:
    """Warm transfer: an interpreter joins the live call."""
    session, err = _session_or_404(request.match_info["id"])
    if err:
        return err
    try:
        payload = await request.json()
    except json.JSONDecodeError:
        payload = {}
    jur = J.get(session["jurisdiction"])
    call = AG.CallAgent(session, jur, mode=session.get("mode", "browser"))
    target = payload.get("lang")
    announcement = call.join_interpreter(target)
    return json_response(
        {
            "ok": True,
            "announcement": announcement,
            "interp_lang": session.get("interp_lang"),
            "lang": session["lang"],
            "events": call.events,
            "state": _state(session, jur),
        }
    )


async def api_session_auto(request: web.Request) -> web.Response:
    """The landlord simulator says one line, then the agent answers."""
    session, err = _session_or_404(request.match_info["id"])
    if err:
        return err
    jur = J.get(session["jurisdiction"])
    opening = None
    if session["phase"] == "greeting":
        opener = AG.CallAgent(session, jur, mode="simulated")
        frames = opener.open()
        opening = "".join(f.get("token", "") for f in frames if f.get("type") == "text")
        first_events = opener.events
    else:
        first_events = []
    landlord_line = N.simulate_landlord(session, jur)
    call = AG.CallAgent(session, jur, mode="simulated")
    frames = call.feed(landlord_line)
    reply = "".join(f.get("token", "") for f in frames if f.get("type") == "text")
    return json_response(
        {
            "ok": True,
            "opening": opening,
            "landlord": landlord_line,
            "reply": reply,
            "events": first_events + call.events,
            "state": _state(session, jur),
        }
    )


async def api_session_call(request: web.Request) -> web.Response:
    """Run a complete simulated call, start to addendum, in one request."""
    session, err = _session_or_404(request.match_info["id"])
    if err:
        return err
    try:
        payload = await request.json()
    except json.JSONDecodeError:
        payload = {}
    _check_lang(payload, session)
    max_turns = int(payload.get("max_turns") or 10)
    jur = J.get(session["jurisdiction"])

    call = AG.CallAgent(session, jur, mode="simulated")
    opening_frames = call.open()
    opening_text = "".join(f.get("token", "") for f in opening_frames if f.get("type") == "text")

    turns = [{"role": "agent", "text": opening_text}]
    for _ in range(max_turns):
        if session["phase"] in ("closing", "ended"):
            break
        line = N.simulate_landlord(session, jur)
        frames = call.feed(line)
        reply = "".join(f.get("token", "") for f in frames if f.get("type") == "text")
        turns.append({"role": "counterpart", "text": line})
        turns.append({"role": "agent", "text": reply})
    if session["phase"] != "ended":
        N.end(session)
    doc = AD.build(session, STORE.get_analysis(session["analysis_id"]) or {"findings": []}, jur)
    STORE.put_addendum(session["id"], doc)
    return json_response(
        {
            "ok": True,
            "turns": turns,
            "state": _state(session, jur),
            "addendum": {"sha256": doc["sha256"], "agreed": doc["agreed_count"], "open": doc["open_count"]},
        }
    )


async def api_session_end(request: web.Request) -> web.Response:
    session, err = _session_or_404(request.match_info["id"])
    if err:
        return err
    jur = J.get(session["jurisdiction"])
    if session["phase"] != "ended":
        N.end(session)
    doc = AD.build(session, STORE.get_analysis(session["analysis_id"]) or {"findings": []}, jur)
    STORE.put_addendum(session["id"], doc)
    return json_response(
        {
            "ok": True,
            "addendum": {
                "sha256": doc["sha256"],
                "agreed": doc["agreed_count"],
                "open": doc["open_count"],
                "date": doc["date"],
                "issues": doc["issues"],
                "markdown": doc["markdown"],
            },
            "state": _state(session, jur),
        }
    )


async def api_addendum(request: web.Request) -> web.Response:
    sid = request.match_info["id"]
    doc = STORE.get_addendum(sid)
    if not doc:
        session = STORE.get_session(sid)
        if not session:
            return error("session not found", 404)
        jur = J.get(session["jurisdiction"])
        doc = AD.build(session, STORE.get_analysis(session["analysis_id"]) or {"findings": []}, jur)
        STORE.put_addendum(sid, doc)
    fmt = request.query.get("format", "json")
    if fmt == "html" and request.query.get("fragment") == "1":
        return web.Response(text=doc.get("fragment", ""), content_type="text/html", charset="utf-8")
    if fmt == "md":
        return web.Response(text=doc["markdown"], content_type="text/markdown", charset="utf-8")
    if fmt == "html":
        return web.Response(text=doc["html"], content_type="text/html", charset="utf-8")
    return json_response({"ok": True, "addendum": {k: v for k, v in doc.items() if k != "html"}})


# ---------------------------------------------------------------- TwiML


async def twiml_outbound(request: web.Request) -> web.Response:
    session, err = _session_or_404(request.query.get("session", ""))
    if err:
        return web.Response(status=404, text="unknown session", content_type="text/plain")
    lang = request.query.get("lang", session["lang"])
    session["lang"] = lang if lang in LANGS else session["lang"]
    base = base_url(request)
    xml = AG.build_twiml_for_call(base, session, welcome=None)
    return web.Response(text=xml, content_type="text/xml")


async def twiml_inbound(request: web.Request) -> web.Response:
    sid = request.query.get("session", "")
    session = STORE.get_session(sid) if sid else None
    if session is None:
        session = demo_session()
    lang = request.query.get("lang", session["lang"])
    session["lang"] = lang if lang in LANGS else session["lang"]
    welcome = AG.inbound_welcome(session["lang"], len(session["plans"]))
    base = base_url(request)
    xml = AG.build_twiml_for_call(base, session, welcome=welcome)
    return web.Response(text=xml, content_type="text/xml")


async def api_call(request: web.Request) -> web.Response:
    """Place a real outbound call through Twilio's REST API."""
    cfg = twilio_config()
    if not cfg["configured"]:
        return json_response(
            {
                "ok": False,
                "error": "twilio_not_configured",
                "message": "Set TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN and TWILIO_PHONE_NUMBER to place a real call. The simulated call works without them.",
                "simulation": True,
            },
            status=503,
        )
    try:
        payload = await request.json()
    except json.JSONDecodeError:
        return error("invalid JSON", 400)
    session, err = _session_or_404(payload.get("session_id", ""))
    if err:
        return err
    to = (payload.get("to") or "").strip()
    if not to.startswith("+"):
        return error("`to` must be in E.164 form, e.g. +821012345678", 400)

    from urllib.parse import urlencode
    import urllib.request

    twiml_url = f"{base_url(request)}/twiml/outbound?{urlencode({'session': session['id'], 'lang': session['lang']})}"
    body = urlencode(
        {
            "To": to,
            "From": cfg["number"],
            "Url": twiml_url,
            "StatusCallback": f"{base_url(request)}/api/twilio/status",
            "MachineDetection": "Enable",
            "Timeout": "25",
        }
    ).encode()
    req = urllib.request.Request(
        f"https://api.twilio.com/2010-04-01/Accounts/{os.environ['TWILIO_ACCOUNT_SID']}/Calls.json",
        data=body,
        headers={"Content-Type": "application/x-www-form-urlencoded"},
    )
    auth = base64.b64encode(
        f"{os.environ['TWILIO_ACCOUNT_SID']}:{os.environ['TWILIO_AUTH_TOKEN']}".encode()
    ).decode()
    req.add_header("Authorization", f"Basic {auth}")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read())
    except Exception as exc:
        detail = getattr(exc, "read", lambda: b"")()
        return json_response(
            {"ok": False, "error": "twilio_call_failed", "detail": str(exc), "twilio": detail.decode(errors="ignore")[:400]},
            status=502,
        )
    session["mode"] = "twilio"
    session["call_sid"] = data.get("sid")
    return json_response({"ok": True, "call_sid": data.get("sid"), "status": data.get("status"), "twiml": twiml_url})


async def api_twilio_status(request: web.Request) -> web.Response:
    form = await request.post()
    sid = request.query.get("session") or form.get("CallSid", "")
    for session in STORE.sessions.values():
        if session.get("call_sid") == form.get("CallSid"):
            session["notes"].append({"kind": "status", "status": form.get("CallStatus"), "at": time.time()})
    return json_response({"ok": True, "call_sid": form.get("CallSid", ""), "status": form.get("CallStatus", "")})


# ---------------------------------------------------------------- demo session


def demo_session(preset: str = "kr") -> dict:
    """A session built from a bundled scan, for an inbound call with no session id."""
    sample = OCR.demo_text(preset)
    scan = OCR.extract(b"", sample_hint=sample["id"])
    analysis = build_analysis_from_scan(scan, sample["preset"], sample["lang"])
    STORE.put_analysis(analysis)
    jur = J.get(sample["preset"])
    session = N.build_session(analysis, None, jur, sample["lang"])
    session["created_at"] = time.time()
    session["demo"] = True
    STORE.put_session(session)
    return session


# ---------------------------------------------------------------- WebSocket


async def ws_conversation(request: web.Request) -> web.WebSocketResponse:
    ws = web.WebSocketResponse(heartbeat=25, max_msg_size=4 * 1024 * 1024)
    await ws.prepare(request)

    query_session = request.query.get("session", "")
    session = STORE.get_session(query_session) if query_session else None
    lang = request.query.get("lang")
    if session is None:
        session = demo_session(request.query.get("preset", "kr"))
    if lang in LANGS:
        session["lang"] = lang
    jur = J.get(session["jurisdiction"])
    call = AG.CallAgent(session, jur, mode="twilio")

    async def send_frames(frames: list[dict]) -> None:
        for frame in frames:
            if session.get("interrupted") and frame.get("type") == "text" and not frame.get("last"):
                session["interrupted"] = False
                break
            if frame.get("type") == "text":
                await ws.send_str(P.encode(frame))
                await __import__("asyncio").sleep(0.035)
            else:
                await ws.send_str(P.encode(frame))

    try:
        async for msg in ws:
            if msg.type == WSMsgType.TEXT:
                try:
                    parsed = P.parse(msg.data)
                except P.ProtocolError as exc:
                    await ws.send_str(P.encode(P.error(str(exc))))
                    continue
                if parsed.get("type") == "setup":
                    frames = call.on_setup(parsed)
                else:
                    frames = call.on_message(parsed)
                await send_frames(frames)
            elif msg.type == WSMsgType.ERROR:
                break
    finally:
        session["notes"].append({"kind": "ws_closed", "at": time.time()})
    return ws


async def ws_live(request: web.Request) -> web.WebSocketResponse:
    """Dashboard listener: every turn, outcome, citation and interpreter line."""
    sid = request.match_info["id"]
    session = STORE.get_session(sid)
    ws = web.WebSocketResponse(heartbeat=25)
    await ws.prepare(request)
    if session is None:
        await ws.send_str(json.dumps({"type": "error", "error": "session not found"}))
        await ws.close()
        return ws

    queue = BROKER.subscribe(sid)
    jur = J.get(session["jurisdiction"])
    await ws.send_str(json.dumps({
        "type": "hello",
        "session": sid,
        "lang": session["lang"],
        "interpreter": bool(session.get("interpreter")),
        "state": _state(session, jur),
    }, ensure_ascii=False))

    role = request.query.get("role", "viewer")
    try:
        while True:
            getter = __import__("asyncio").wait_for(queue.get(), timeout=15)
            try:
                event = await getter
            except __import__("asyncio").TimeoutError:
                await ws.send_str(json.dumps({"type": "ping"}))
                continue
            await ws.send_str(json.dumps(event, ensure_ascii=False))
    except Exception:
        pass
    finally:
        BROKER.unsubscribe(sid, queue)
    return ws


# ---------------------------------------------------------------- app


async def index(request: web.Request) -> web.StreamResponse:
    return web.FileResponse(STATIC / "index.html")


async def favicon(request: web.Request) -> web.StreamResponse:
    return web.FileResponse(STATIC / "favicon.svg")


def create_app() -> web.Application:
    app = web.Application(client_max_size=16 * 1024 * 1024)
    app.router.add_get("/", index)
    app.router.add_get("/api/health", api_health)
    app.router.add_get("/api/tools", api_tools)
    app.router.add_post("/api/tools", api_tool_call)
    app.router.add_get("/api/config", api_config)
    app.router.add_post("/api/scan", api_scan)
    app.router.add_get("/api/scan/{token}/page/{index}", api_scan_page)
    app.router.add_post("/api/analyze", api_analyze)
    app.router.add_post("/api/sessions", api_session_create)
    app.router.add_get("/api/sessions/{id}", api_session_get)
    app.router.add_post("/api/sessions/{id}/turn", api_session_turn)
    app.router.add_post("/api/sessions/{id}/interrupt", api_session_interrupt)
    app.router.add_post("/api/sessions/{id}/transfer", api_session_transfer)
    app.router.add_get("/ws/live/{id}", ws_live)
    app.router.add_post("/api/sessions/{id}/auto", api_session_auto)
    app.router.add_post("/api/sessions/{id}/call", api_session_call)
    app.router.add_post("/api/sessions/{id}/end", api_session_end)
    app.router.add_get("/api/sessions/{id}/addendum", api_addendum)
    app.router.add_post("/api/call", api_call)
    app.router.add_post("/api/twilio/status", api_twilio_status)
    # Twilio fetches TwiML with POST by default, so both verbs answer with the same TwiML
    # (GET stays for browsers and manual checks). Registering only GET answered 405 to Twilio.
    for path, handler in (("/twiml/outbound", twiml_outbound), ("/twiml/inbound", twiml_inbound)):
        app.router.add_get(path, handler)
        app.router.add_post(path, handler)
    app.router.add_get("/ws/conversation", ws_conversation)
    app.router.add_get("/favicon.svg", favicon)
    app.router.add_get("/favicon.ico", favicon)
    app.router.add_static("/static/", STATIC, show_index=False)
    app.router.add_static("/assets/", ASSETS, show_index=False)
    return app
