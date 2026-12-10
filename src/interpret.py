"""Third-party interpretation for the live call.

An interpreter on a three-way lease negotiation does not translate word for
word; they relay *what was decided*.  That is what this module does: each turn
is reduced to its negotiation meaning (offer, refusal, question, agreement) and
re-stated in the other language, with the numbers carried across exactly.

If an LLM key is configured the same events are also given a fluent rendering,
but the structured relay always runs first, so the interpreter column keeps
working with no key and no network.
"""

from __future__ import annotations

import json
import os
import re

from .ladders import describe

RELAY = {
    "en": {
        "offers": "The landlord offers {value} on clause {clause}.",
        "refuses": "The landlord refuses clause {clause}.",
        "asks": "The landlord asks why clause {clause} is needed.",
        "defers": "The landlord wants clause {clause} in writing.",
        "agrees": "The landlord accepts {value} on clause {clause}.",
        "agent_asks": "The tenant's assistant asks for {value} on clause {clause}.",
        "agent_accepts": "Agreed: {value} on clause {clause}.",
        "agent_escalates": "The tenant's assistant records clause {clause} as unresolved.",
        "agent_cites": "Legal basis: {cite}.",
        "agent_closes": "The call closes and the addendum follows in writing.",
        "joined": "An interpreter has joined the call.",
    },
    "ko": {
        "offers": "임대인이 {clause}조에 {value}을 제시했습니다.",
        "refuses": "임대인이 {clause}조를 거절했습니다.",
        "asks": "임대인이 {clause}조의 이유를 묻습니다.",
        "defers": "임대인이 {clause}조를 서면으로 받겠다고 합니다.",
        "agrees": "임대인이 {clause}조를 {value}로 수락했습니다.",
        "agent_asks": "임차인 대리인이 {clause}조에 {value}을 요청합니다.",
        "agent_accepts": "{clause}조는 {value}로 합의되었습니다.",
        "agent_escalates": "임차인 대리인이 {clause}조를 미합의로 기록합니다.",
        "agent_cites": "법적 근거: {cite}.",
        "agent_closes": "통화를 마치고 특약서를 서면으로 보냅니다.",
        "joined": "통역사가 통화에 참여했습니다.",
    },
    "ja": {
        "offers": "貸主が第{clause}条に{value}を提示しました。",
        "refuses": "貸主が第{clause}条を拒否しました。",
        "asks": "貸主が第{clause}条の理由を尋ねています。",
        "defers": "貸主は第{clause}条を書面で欲しいと述べました。",
        "agrees": "貸主が第{clause}条を{value}で承諾しました。",
        "agent_asks": "借主の代理人が第{clause}条に{value}を求めています。",
        "agent_accepts": "第{clause}条は{value}で合意しました。",
        "agent_escalates": "借主の代理人が第{clause}条を未合意として記録しました。",
        "agent_cites": "法的根拠：{cite}。",
        "agent_closes": "通話を終え、特約書を書面で送付します。",
        "joined": "通訳者が通話に参加しました。",
    },
    "es": {
        "offers": "El arrendador ofrece {value} en la cláusula {clause}.",
        "refuses": "El arrendador rechaza la cláusula {clause}.",
        "asks": "El arrendador pregunta por qué la cláusula {clause}.",
        "defers": "El arrendador pide la cláusula {clause} por escrito.",
        "agrees": "El arrendador acepta {value} en la cláusula {clause}.",
        "agent_asks": "El asistente del inquilino pide {value} en la cláusula {clause}.",
        "agent_accepts": "Acordado: {value} en la cláusula {clause}.",
        "agent_escalates": "El asistente del inquilino deja la cláusula {clause} sin resolver.",
        "agent_cites": "Base legal: {cite}.",
        "agent_closes": "La llamada termina y el anexo se envía por escrito.",
        "joined": "Un intérprete se ha unido a la llamada.",
    },
}


def interpreter_lang(call_lang: str) -> str:
    return "en" if call_lang != "en" else "ko"


def _num_text(term: dict | None, value, lang: str, symbol: str) -> str:
    if value is None:
        return ""
    if isinstance(value, str):
        return value
    if term and term.get("key"):
        try:
            return describe(term["key"], value, lang, symbol)
        except KeyError:
            pass
    return f"{value:g}" if isinstance(value, (int, float)) else str(value)


def relay_event(event: dict, call_lang: str, target_lang: str, session: dict, jurisdiction: dict,
                plans: list[dict]) -> str | None:
    """Turn one negotiation event into an interpreter line, or None to skip."""
    table = RELAY.get(target_lang) or RELAY["en"]
    etype = event.get("type")
    plan = None
    for p in plans:
        if p["rule_id"] == event.get("rule_id"):
            plan = p
            break
    clause = plan["clause_index"] if plan else "?"
    term = plan["terms"][0] if plan and plan.get("terms") else None
    symbol = jurisdiction.get("currency_symbol", "$")

    value = event.get("raw", event.get("value"))
    if etype == "ask":
        return table["agent_asks"].format(clause=clause, value=_num_text(term, value, target_lang, symbol))
    if etype == "offer":
        return table["offers"].format(clause=clause, value=_num_text(term, event.get("value"), target_lang, symbol))
    if etype == "nudge":
        return table["agent_asks"].format(clause=clause, value=_num_text(term, event.get("value"), target_lang, symbol))
    if etype == "agreed":
        return table["agent_accepts"].format(clause=clause, value=_num_text(term, value, target_lang, symbol))
    if etype == "unresolved":
        return table["agent_escalates"].format(clause=clause)
    if etype == "deferred":
        return table["defers"].format(clause=clause)
    if etype == "citation":
        return table["agent_cites"].format(cite=event.get("cite", ""))
    if etype == "closing":
        return table["agent_closes"]
    if etype == "question":
        return table["asks"].format(clause=clause)
    if etype == "unclear":
        return table["asks"].format(clause=clause)
    return None


def relay_counterpart(text: str, intent: str, call_lang: str, target_lang: str, offer: dict | None,
                      plan: dict | None, jurisdiction: dict) -> str:
    table = RELAY.get(target_lang) or RELAY["en"]
    clause = plan["clause_index"] if plan else "?"
    term = plan["terms"][0] if plan and plan.get("terms") else None
    symbol = jurisdiction.get("currency_symbol", "$")
    value = _num_text(term, (offer or {}).get("value"), target_lang, symbol)
    if intent == "counter" and offer:
        return table["offers"].format(clause=clause, value=value)
    if intent == "accept":
        return table["agrees"].format(clause=clause, value=value or "")
    if intent == "reject":
        return table["refuses"].format(clause=clause)
    if intent == "defer":
        return table["defers"].format(clause=clause)
    if intent == "question":
        return table["asks"].format(clause=clause)
    return table["asks"].format(clause=clause)


# ---------------------------------------------------------------- optional LLM


def llm_translate(text: str, src: str, dst: str) -> str | None:
    key = os.environ.get("OPENAI_API_KEY")
    if not key or not text:
        return None
    import urllib.request

    body = {
        "model": os.environ.get("OPENAI_TRANSLATE_MODEL", "gpt-4o-mini"),
        "temperature": 0,
        "messages": [
            {
                "role": "system",
                "content": "You are a simultaneous interpreter on a residential lease call. "
                f"Translate the line from {src} to {dst}. Keep numbers, dates and statute names exact. "
                "Reply with the translation only.",
            },
            {"role": "user", "content": text},
        ],
    }
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"},
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read())
        return data["choices"][0]["message"]["content"].strip()
    except Exception:
        return None
