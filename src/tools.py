"""The agent's tool layer.

A voice agent that can only talk is a speakerphone.  These are the four things
the call can *do*, each with a schema and a single entry point, so the
ConversationRelay side never reaches into a module directly:

    quote_statute    — the exact statute + escalation forum for a clause
    agree_term       — record a settled number with the counterparty's words
    draft_addendum   — render the lease addendum from the call record
    warm_transfer    — bring an interpreter into the live session

Twilio's ConversationRelay carries the results back to the caller as speech and
to the dashboard as events; `/api/tools` publishes the same schema so a judge
can see the tool surface.
"""

from __future__ import annotations

import time
from datetime import datetime, timezone

from . import addendum as AD
from . import interpret as I
from . import jurisdictions as J
from .ladders import describe

TOOL_SCHEMA = [
    {
        "name": "quote_statute",
        "description": "Return the statute that limits a clause, its plain-language meaning, and where the tenant can escalate.",
        "parameters": {
            "type": "object",
            "properties": {
                "rule_id": {"type": "string", "description": "e.g. kr.repair-shift"},
                "lang": {"type": "string", "enum": ["en", "ko", "ja", "es"]},
            },
            "required": ["rule_id"],
        },
    },
    {
        "name": "agree_term",
        "description": "Record a settled clause with the number agreed and the counterparty's verbatim words.",
        "parameters": {
            "type": "object",
            "properties": {
                "rule_id": {"type": "string"},
                "term": {"type": "string"},
                "value": {"type": "number"},
                "excerpt": {"type": "string"},
                "outcome": {"type": "string", "enum": ["agreed", "compromised", "unresolved", "deferred"]},
            },
            "required": ["rule_id", "outcome"],
        },
    },
    {
        "name": "draft_addendum",
        "description": "Assemble the lease addendum, including the verbal agreement record with timecodes.",
        "parameters": {
            "type": "object",
            "properties": {"session_id": {"type": "string"}},
            "required": ["session_id"],
        },
    },
    {
        "name": "warm_transfer",
        "description": "Add a third participant speaking another language, and announce it on the call.",
        "parameters": {
            "type": "object",
            "properties": {
                "session_id": {"type": "string"},
                "lang": {"type": "string", "enum": ["en", "ko", "ja", "es"]},
            },
            "required": ["session_id"],
        },
    },
]


class ToolError(ValueError):
    pass


def schemas() -> dict:
    return {"tools": TOOL_SCHEMA, "count": len(TOOL_SCHEMA)}


def _find_plan(session: dict, rule_id: str) -> dict | None:
    for plan in session.get("plans", []):
        if plan["rule_id"] == rule_id:
            return plan
    return None


def quote_statute(args: dict, session: dict | None = None, jur: dict | None = None) -> dict:
    rule_id = args.get("rule_id")
    if not rule_id:
        raise ToolError("rule_id is required")
    lang = args.get("lang") or (session or {}).get("lang") or "en"
    if jur is None and session:
        jur = J.get(session["jurisdiction"])
    if jur is None:
        raise ToolError("jurisdiction is not known")
    from .localize import find_rule

    rule = find_rule(jur, rule_id)
    if rule is None:
        raise ToolError(f"unknown rule: {rule_id}")
    stat = J.statute(jur, rule["statute"])
    plain = stat.get("plain") or {}
    return {
        "rule_id": rule_id,
        "cite": stat["cite"],
        "plain": plain.get(lang) or plain.get("en") or plain.get("ko") or "",
        "url": stat.get("url", ""),
        "forum": (jur.get("escalation") or {}).get(lang, ""),
        "severity": rule["severity"],
    }


def agree_term(args: dict, session: dict, jur: dict) -> dict:
    rule_id = args.get("rule_id")
    outcome = args.get("outcome")
    if not rule_id or outcome not in ("agreed", "compromised", "unresolved", "deferred"):
        raise ToolError("rule_id and a valid outcome are required")
    plan = _find_plan(session, rule_id)
    if plan is None:
        raise ToolError(f"clause is not in this call: {rule_id}")
    plan["outcome"] = outcome
    if args.get("term") and args.get("value") is not None:
        plan["values"] = {args["term"]: args["value"]}
    if args.get("excerpt"):
        plan["agreed_excerpt"] = args["excerpt"]
        plan["agreed_t"] = round(time.time() - session.get("t0", time.time()), 1)
        plan["agreed_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    session.setdefault("tool_calls", []).append({"name": "agree_term", "args": args, "at": time.time()})
    return {
        "rule_id": rule_id,
        "outcome": outcome,
        "values": plan.get("values", {}),
        "excerpt": plan.get("agreed_excerpt", ""),
        "t": plan.get("agreed_t"),
    }


def draft_addendum(args: dict, session: dict, jur: dict, analysis: dict | None = None) -> dict:
    if not session:
        raise ToolError("session is required")
    doc = AD.build(session, analysis or {"findings": []}, jur)
    session.setdefault("tool_calls", []).append({"name": "draft_addendum", "at": time.time()})
    return {
        "session_id": session["id"],
        "sha256": doc["sha256"],
        "agreed": doc["agreed_count"],
        "open": doc["open_count"],
        "markdown": doc["markdown"],
    }


def warm_transfer(args: dict, session: dict) -> dict:
    lang = args.get("lang") or I.interpreter_lang(session.get("lang", "en"))
    session["interpreter"] = True
    session["interp_lang"] = lang
    session.setdefault("tool_calls", []).append({"name": "warm_transfer", "lang": lang, "at": time.time()})
    return {"interpreter": True, "lang": lang, "announcement": I.RELAY[lang]["joined"]}


def call(name: str, args: dict | None = None, session: dict | None = None,
         jur: dict | None = None, analysis: dict | None = None) -> dict:
    """Single entry point used by the API and by the call."""
    args = args or {}
    if name == "quote_statute":
        return quote_statute(args, session, jur)
    if not session:
        raise ToolError("this tool needs a live session")
    if jur is None:
        jur = J.get(session["jurisdiction"])
    if name == "agree_term":
        return agree_term(args, session, jur)
    if name == "draft_addendum":
        return draft_addendum(args, session, jur, analysis)
    if name == "warm_transfer":
        return warm_transfer(args, session)
    raise ToolError(f"unknown tool: {name}")


def describe_value(term: str, value, lang: str = "en", symbol: str = "$") -> str:
    try:
        return describe(term, value, lang, symbol)
    except KeyError:
        return str(value)
