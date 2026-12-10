"""Negotiation planner and state machine.

The agent never improvises a number.  Each issue carries a ladder
(anchor → target → walk-away) taken from the statute, and the state machine
decides what to say based on where the landlord's offer lands on that ladder.

Rules the machine enforces:
  * never concede a number without naming what the tenant gets in return;
  * at most one nudge before a counter is accepted or escalated;
  * a clause that is rejected twice is marked UNRESOLVED and carried into the
    addendum as an open item, never quietly dropped;
  * the call ends when every issue has an outcome, or the landlord asks to stop.
"""

from __future__ import annotations

import hashlib
import re
from datetime import datetime, timezone
from typing import Iterable

from . import jurisdictions as J
from .ladders import describe, rank_with

# ---------------------------------------------------------------- language

PHRASES = {
    "en": {
        "greeting": (
            "{salutation}, this is LeaseShield calling on behalf of {tenant}, who has reviewed the "
            "lease for the unit. Do you have three minutes to settle a few clauses in writing?"
        ),
        "intro": "There are {n} points. I will keep it short and send everything in writing.",
        "reask": "So we are asking for {value}. Is that workable?",
        "ask": "First, clause {clause} — {issue}. Under {cite} we are asking for {value}. Does that work?",
        "ask_next": "Next, clause {clause} — {issue}. Under {cite} we are asking for {value}.",
        "ask_text": "First, clause {clause} — {issue}. We are asking to change the wording itself, not a number. Can we agree on that?",
        "accept": "Thank you — I have that as agreed.",
        "accept_counter": "That works. I will record {value} for clause {clause}.",
        "nudge": "I hear you. Could we meet at {value}? That is the line we can sign on.",
        "escalate": "I understand. I will mark {issue_topic} as unresolved and put it in writing so it is not a surprise later.",
        "defer": "Of course. I will reserve it in the addendum and send the wording for your review.",
        "question": "Good question. It comes from {cite}: {plain}",
        "question_short": "It comes from {cite}.",
        "unclear": "Sorry — do you mean you accept {value}, or would you like a different number?",
        "clarify_number": "Sorry — for this clause I need {unit_word}. Could you say it again?",
        "trade": "In exchange, we can offer {trade}.",
        "unresolved": "Noted as unresolved.",
        "closing": "That covers it. I will email the addendum with the agreed wording today. Thank you for your time.",
        "interrupt_ack": "Of course — go ahead.",
        "all_done": "That is everything on my list.",
        "language_switch": "Switching to {language}.",
        "interpreter_joined": "An interpreter has joined to relay both sides — please continue.",
        "repair_cure": "within seven days",
    },
    "ko": {
        "greeting": (
            "{salutation}, {tenant}님을 대신해 연락드린 리스실드 어시스턴트입니다. "
            "계약서를 검토했고, 조항 몇 개를 서면으로 정리하고 싶습니다. 3분 괜찮으실까요?"
        ),
        "intro": "쟁점은 {n}개입니다. 짧게 말씀드리고 전체 내용은 서면으로 보내드리겠습니다.",
        "reask": "그래서 {value}을 요청드리는 겁니다. 가능하실까요?",
        "ask": "첫 번째는 {clause}조, {issue}입니다. {cite}에 따라 {value_ro} 요청드립니다. 가능하실까요?",
        "ask_next": "다음은 {clause}조, {issue}입니다. {cite}에 따라 {value_ro} 요청드립니다.",
        "ask_text": "첫 번째는 {clause}조, {issue}입니다. 숫자가 아니라 문구 자체의 수정을 요청드립니다. 가능하실까요?",
        "accept": "감사합니다. 합의된 것으로 기록하겠습니다.",
        "accept_counter": "{clause}조는 {value_ro} 기록하겠습니다.",
        "nudge": "말씀 이해했습니다. {value}까지 맞춰주실 수 있을까요? 저희가 서명할 수 있는 선입니다.",
        "escalate": "알겠습니다. {issue_topic} 미합의로 표시하고 서면으로 남기겠습니다. 나중에 문제되지 않도록 하기 위함입니다.",
        "defer": "좋습니다. 특약서에 자리를 두고 문구를 보내드리겠습니다.",
        "question": "좋은 질문입니다. 근거는 {cite}입니다. {plain}",
        "question_short": "근거는 {cite}입니다.",
        "unclear": "죄송합니다. {value_ro} 수용하신다는 뜻인지, 다른 숫자를 원하시는지 확인해 주실 수 있을까요?",
        "clarify_number": "죄송합니다. 이 조항은 {unit_word} 말씀해 주셔야 합니다. 다시 한 번 확인해 주실 수 있을까요?",
        "trade": "대신 저희는 {trade} 제안드릴 수 있습니다.",
        "unresolved": "미합의로 기록했습니다.",
        "closing": "이상입니다. 합의된 문구로 특약서를 오늘 보내드리겠습니다. 시간 내주셔서 감사합니다.",
        "interrupt_ack": "네, 말씀하세요.",
        "all_done": "제 목록은 여기까지입니다.",
        "language_switch": "{language}로 전환하겠습니다.",
        "interpreter_joined": "통역사가 참여해 양측을 중계합니다. 계속 말씀해 주세요.",
        "repair_cure": "7일 이내",
    },
    "ja": {
        "greeting": (
            "{salutation}、{tenant}様の代理でお電話しています。"
            "契約書を確認し、いくつかの条項を書面で整理したいと考えています。3分ほどよろしいでしょうか。"
        ),
        "intro": "論点は{n}件です。簡潔に説明し、内容は書面でお送りします。",
        "reask": "{value}をお願いしたい次第です。いかがでしょうか。",
        "ask": "まず第{clause}条、{issue}についてです。{cite}に基づき{value}をお願いしたいのですが、いかがでしょうか。",
        "ask_next": "次に第{clause}条、{issue}です。{cite}に基づき{value}をお願いします。",
        "ask_text": "まず第{clause}条、{issue}についてです。数字ではなく文言の修正をお願いしたいのですが、いかがでしょうか。",
        "accept": "ありがとうございます。合意として記録します。",
        "accept_counter": "承知しました。{issue}は{value}で記録します。",
        "nudge": "お気持ちは分かります。{value}までご調整いただけませんか。こちらが署名できる線です。",
        "escalate": "承知しました。{issue_topic}は未合意として書面に残します。後日のトラブルを避けるためです。",
        "defer": "承知しました。特約書に枠を用意し、文言をお送りします。",
        "question": "良いご質問です。根拠は{cite}です。{plain}",
        "question_short": "根拠は{cite}です。",
        "unclear": "失礼しました。{value}で受け入れるという意味でしょうか、それとも別の数字をご希望でしょうか。",
        "clarify_number": "失礼しました。この条項は{unit_word}でお願いします。もう一度お願いできますか。",
        "trade": "代わりにこちらからは{trade}をご提案できます。",
        "unresolved": "未合意として記録しました。",
        "closing": "以上です。合意した文言で特約書を本日中にお送りします。お時間ありがとうございました。",
        "interrupt_ack": "はい、どうぞ。",
        "all_done": "こちらからは以上です。",
        "language_switch": "{language}に切り替えます。",
        "interpreter_joined": "通訳者が参加し、双方の内容をお伝えします。続けてください。",
        "repair_cure": "7日以内",
    },
    "es": {
        "greeting": (
            "{salutation}, le habla el asistente de {tenant}, que ha revisado el contrato del "
            "inmueble. ¿Tiene tres minutos para dejar algunas cláusulas por escrito?"
        ),
        "intro": "Hay {n} puntos. Seré breve y enviaré todo por escrito.",
        "reask": "Por eso pedimos {value}. ¿Le parece bien?",
        "ask": "Primero, cláusula {clause}: {issue}. Según {cite}, pedimos {value}. ¿Le parece bien?",
        "ask_next": "Ahora, cláusula {clause}: {issue}. Según {cite}, pedimos {value}.",
        "ask_text": "Primero, cláusula {clause}: {issue}. Pedimos cambiar la redacción, no una cifra. ¿Le parece bien?",
        "accept": "Gracias, lo dejo como acordado.",
        "accept_counter": "Perfecto. Registro {value} para la cláusula {clause}.",
        "nudge": "Le entiendo. ¿Podemos quedar en {value}? Es la línea con la que podemos firmar.",
        "escalate": "Entendido. Dejo {issue_topic} como no resuelto y por escrito, para que no sea una sorpresa después.",
        "defer": "Por supuesto. Lo reservo en el anexo y le envío la redacción.",
        "question": "Buena pregunta. La razón es {cite}: {plain}",
        "question_short": "La base es {cite}.",
        "unclear": "Perdone, ¿acepta {value} o prefiere otra cifra?",
        "clarify_number": "Perdone, para esta cláusula necesito {unit_word}. ¿Puede repetirlo?",
        "trade": "A cambio, podemos ofrecer {trade}.",
        "unresolved": "Anotado como no resuelto.",
        "closing": "Eso es todo. Le envío el anexo con lo acordado hoy. Gracias por su tiempo.",
        "interrupt_ack": "Claro, adelante.",
        "all_done": "Eso es todo por mi parte.",
        "language_switch": "Cambio a {language}.",
        "interpreter_joined": "Un intérprete se ha unido para relayar ambos lados. Continúe, por favor.",
        "repair_cure": "en siete días",
    },
}

LANGUAGE_LABEL = {"en": "English", "ko": "한국어", "ja": "日本語", "es": "español"}

UNIT_WORDS = {
    "money": {"en": "an amount", "ko": "금액", "ja": "金額", "es": "un importe"},
    "days": {"en": "a number of days", "ko": "일수", "ja": "日数", "es": "un número de días"},
    "months": {"en": "a number of months", "ko": "개월 수", "ja": "月数", "es": "un número de meses"},
    "hours": {"en": "a number of hours", "ko": "시간", "ja": "時間", "es": "un número de horas"},
    "pct": {"en": "a percentage", "ko": "비율(%)", "ja": "割合（％）", "es": "un porcentaje"},
    "nights": {"en": "a number of nights", "ko": "숙박 일수", "ja": "泊数", "es": "un número de noches"},
}

TRADES = {
    "en": ["a twelve-month term", "a larger deposit", "a earlier move-in date", "a written reference from the previous landlord"],
    "ko": ["12개월 계약 기간을", "보증금 증액을", "입주일 조정을", "이전 임대인의 추천서를"],
    "ja": ["12ヶ月の契約期間", "敷金の増額", "入居日の調整", "前の貸主の推薦状"],
    "es": ["un plazo de doce meses", "un depósito mayor", "una fecha de entrada anterior", "una referencia del arrendador anterior"],
}

_ACCEPT = [
    r"\byes\b", r"\byeah\b", r"\boka?y\b", r"\bsure\b", r"\bfine\b", r"\bdeal\b", r"\bagree\b",
    r"\bworks? (?:for me|fine)\b", r"\bthat'?s (?:ok|fine|reasonable)\b", r"\bno problem\b",
    r"좋(?:습니다|아요|죠)", r"^네\b", r"알겠", r"그렇게 하", r"수용", r"동의",
    r"はい", r"いいです", r"大丈夫", r"承知", r"了解", r"構いません",
    r"\bs[ií]\b", r"\bvale\b", r"de acuerdo", r"claro", r"perfecto", r"acepto",
]
_REJECT = [
    r"\bno\b(?! problem)", r"\bnever\b", r"\bcannot\b", r"\bcan'?t\b", r"\bwon'?t\b",
    r"\bnot possible\b", r"\bimpossible\b", r"\brefuse\b",
    r"안\s?(?:됩니다|돼|돼요|되요)", r"어렵", r"무리", r"거절", r"못 하",
    r"できません", r"無理", r"お断り", r"不可",
    r"\bno puedo\b", r"imposible", r"rechazo", r"\bno,? gracias\b",
]
_DEFER = [
    r"\bthink about\b", r"\bconsider\b", r"\blater\b", r"\breview\b", r"\bget back\b",
    r"\bcheck with\b", r"검토", r"생각해", r"나중", r"확인해 보", r"서면", r"문서로", r"메일로",
    r"検討", r"考え", r"後で", r"確認し",
    r"pensar", r"luego", r"revisar", r"consultar",
]
_QUESTION = [
    r"^(?:why|how|what|when|where|who)\b", r"\?$", r"어떻게", r"왜", r"무슨", r"어디",
    r"なぜ", r"どう", r"何", r"¿", r"c[oó]mo", r"por qu[eé]",
]
_STOP = [r"\bstop\b", r"\bhang up\b", r"\bend (?:the )?call\b", r"그만", r"끊", r"終わ", r"cortar"]

_UNIT_PATTERNS = {
    "money": [r"[₩$£¥]\s?([\d][\d,]{1,})", r"([\d][\d,]{2,})\s?(?:원|円|dollars|pounds|won|yen)"],
    "days": [r"(\d{1,3})\s*(?:days?|일|日|d[ií]as)"],
    "hours": [r"(\d{1,2})\s*(?:hours?|시간|時間|horas)"],
    "months": [r"(\d{1,2})\s*(?:months?|개월|ヶ月|か月|meses)"],
    "pct": [r"(\d{1,3}(?:\.\d+)?)\s*%"],
    "nights": [r"(\d{1,3})\s*(?:nights?|박|泊|noches)"],
}


def _num(raw: str) -> float | None:
    raw = raw.replace(",", "")
    try:
        return float(raw)
    except ValueError:
        return None


_OFFER = [
    r"\bcan do\b", r"\bcould do\b", r"\bcan(?:'t)? do \w+ (?:if|but)\b", r"\bwould do\b",
    r"\baccept\b", r"\bworks for me\b", r"\bhow about\b", r"\bwhat about\b",
    r"까지는?\s*(?:가능|됩니다|돼요)", r"가능(?:합니다|해요|하)?", r"하죠", r"하겠", r"로 하",
    r"までなら", r"で構いません", r"\bpuedo\b", r"\bpodr[ií]a\b", r"hasta",
]


def _classify(utterance: str) -> str:
    text = (utterance or "").strip().lower()
    if any(re.search(p, text, re.I) for p in _STOP):
        return "stop"
    has_number = (
        any(re.search(p, text) for pats in _UNIT_PATTERNS.values() for p in pats)
        or bool(korean_money(text))
    )
    offers = any(re.search(p, text, re.I) for p in _OFFER)
    rejects = any(re.search(p, text, re.I) for p in _REJECT)
    defers = any(re.search(p, text, re.I) for p in _DEFER)
    if defers:
        return "defer"
    question = any(re.search(p, text, re.I) for p in _QUESTION)
    if question and not offers:
        return "question"
    if has_number and (offers or not rejects):
        return "counter"
    if question:
        return "question"
    if any(re.search(p, text, re.I) for p in _ACCEPT):
        return "accept"
    if rejects:
        return "reject"
    return "unclear"


_KOR_MULT = {"억": 100_000_000, "천만": 10_000_000, "백만": 1_000_000, "만": 10_000}
_KOR_MONEY = re.compile(r"(\d+(?:\.\d+)?)\s*(억|천만|백만|만)\s*(?:원)?")


def korean_money(text: str) -> list[tuple[int, float]]:
    out: list[tuple[int, float]] = []
    for m in _KOR_MONEY.finditer(text or ""):
        try:
            out.append((m.start(), float(m.group(1)) * _KOR_MULT[m.group(2)]))
        except (TypeError, ValueError):
            continue
    return out


def parse_offer(utterance: str, plan: dict) -> dict | None:
    """Find the number in an utterance and bind it to the plan's term."""
    text = utterance or ""
    candidates: list[tuple[int, str, float]] = []
    for term in plan.get("terms", []):
        unit = term["unit"]
        found = []
        for pat in _UNIT_PATTERNS.get(unit, []):
            for m in re.finditer(pat, text, re.I):
                val = _num(m.group(1))
                if val is not None:
                    found.append((m.start(), val))
        if unit == "money":
            found.extend(korean_money(text))
        for pos, val in found:
            dist = 999
            for alias in term.get("aliases", []):
                idx = text.lower().find(alias.lower())
                if idx >= 0:
                    dist = min(dist, abs(idx - pos))
            candidates.append((dist, term["key"], val))
    if not candidates:
        return None
    candidates.sort(key=lambda c: c[0])
    dist, key, val = candidates[0]
    if dist > 60 and len(plan.get("terms", [])) > 1:
        # no alias near the number: bind to the primary term
        key = plan["terms"][0]["key"]
    return {"term": key, "value": val}


# ---------------------------------------------------------------- plans


def _josa(word: str, kind: str) -> str:
    """Attach the Korean topic/object particle for the last syllable."""
    if not word:
        return word
    last = word[-1]
    code = ord(last)
    if 0xAC00 <= code <= 0xD7A3:
        has_batchim = (code - 0xAC00) % 28 != 0
    else:
        has_batchim = True
    if kind == "topic":
        return word + ("은" if has_batchim else "는")
    return word + ("을" if has_batchim else "를")


SALUTATION = {
    "en": "Hi {name}",
    "ko": "{name}님",
    "ja": "{name}様",
    "es": "Hola {name}",
}
GENERIC_SALUTATION = {"en": "Hello", "ko": "안녕하세요", "ja": "こんにちは", "es": "Hola"}


def _salutation(session: dict, lang: str) -> str:
    name = (session["counterpart"].get("name") or "").strip()
    default = PARTY_DEFAULTS.get(lang, PARTY_DEFAULTS["en"])[0]
    if not name or name in {v[0] for v in PARTY_DEFAULTS.values()} or name == default:
        return GENERIC_SALUTATION.get(lang, "Hello")
    return SALUTATION.get(lang, "Hi {name}").format(name=name)


def _ro(value: str) -> str:
    """Korean '로' / '으로' after a value."""
    if not value:
        return value
    last = value[-1]
    code = ord(last)
    if 0xAC00 <= code <= 0xD7A3:
        jong = (code - 0xAC00) % 28
        return value + ("로" if jong in (0, 8) else "으로")
    if last.isdigit() or last in "%)":
        return value + "로"
    return value + "으로"


def _fmt(template: str, **kw) -> str:
    issue = kw.get("issue", "")
    if "issue_topic" not in kw:
        last = issue[-1] if issue else ""
        kw["issue_topic"] = _josa(issue, "topic") if "\uac00" <= last <= "\ud7a3" else issue
    if "value_ro" not in kw:
        kw["value_ro"] = _ro(str(kw.get("value", "")))
    if "clause" not in kw:
        kw["clause"] = kw.get("_clause", "")
    return template.format(**kw)


def _issue_title(plan: dict, lang: str) -> str:
    return plan.get("title") or plan.get("rule_id", "")


def build_plan(finding: dict, jur: dict, lang: str) -> dict:
    from .localize import find_rule, rule_field, rule_title

    rule = find_rule(jur, finding.get("rule_id") or "")
    title = rule_title(rule, lang) if rule else finding["title"]
    risk = rule_field(rule, "risk", lang) if rule else finding.get("risk", "")
    fix = rule_field(rule, "fix", lang) if rule else finding.get("fix", "")
    terms = []
    for t in finding.get("terms", []):
        term = dict(t)
        term["aliases"] = _aliases(term["key"])
        term["current"] = term.get("current")
        term["rank"] = term.get("rank")
        terms.append(term)
    return {
        "rule_id": finding["rule_id"],
        "clause_index": finding["clause_index"],
        "status": finding["status"],
        "title": title,
        "risk": risk,
        "fix": fix,
        "statute": finding["statute"],
        "terms": terms,
        "attempts": 0,
        "clarifies": 0,
        "outcome": None,
        "values": {},
    }


def _aliases(term_key: str) -> list[str]:
    from .ladders import LADDERS

    if term_key in LADDERS:
        return LADDERS[term_key].get("aliases", [])
    return []


def _term_by_key(plan: dict, key: str) -> dict | None:
    for t in plan["terms"]:
        if t["key"] == key:
            return t
    return None


def _value_text(term: dict, value, jur: dict, lang: str) -> str:
    return describe(term["key"], value, lang, jur["currency_symbol"])


# ---------------------------------------------------------------- session


def _sid(analysis_id: str, rules: Iterable[str], salt: str = "") -> str:
    h = hashlib.sha256(("|".join([analysis_id] + sorted(rules) + [salt])).encode()).hexdigest()
    return "s_" + h[:14]


PARTY_DEFAULTS = {
    "en": ("the landlord", "the tenant"),
    "ko": ("임대인", "임차인"),
    "ja": ("貸主", "借主"),
    "es": ("el arrendador", "el inquilino"),
}


def build_session(
    analysis: dict,
    rule_ids: list[str] | None,
    jur: dict,
    lang: str,
    counterpart: dict | None = None,
    tenant_name: str | None = None,
) -> dict:
    findings = analysis["findings"]
    chosen = []
    for f in findings:
        if f["status"] == "standard":
            continue
        if rule_ids and f["rule_id"] not in rule_ids:
            continue
        chosen.append(f)
    if rule_ids:
        order = {rid: i for i, rid in enumerate(rule_ids)}
        chosen.sort(key=lambda f: order.get(f["rule_id"], 99))
    else:
        chosen.sort(key=lambda f: (0 if f["status"] == "high" else 1, f["clause_index"]))

    plans = [build_plan(f, jur, lang) for f in chosen]
    cp = counterpart or {}
    default_landlord, default_tenant = PARTY_DEFAULTS.get(lang, PARTY_DEFAULTS["en"])
    session = {
        "id": _sid(analysis["analysis_id"], [p["rule_id"] for p in plans]),
        "analysis_id": analysis["analysis_id"],
        "jurisdiction": jur["id"],
        "lang": lang,
        "tenant_name": tenant_name or default_tenant,
        "counterpart": {
            "name": cp.get("name") or default_landlord,
            "role": cp.get("role") or "landlord",
            "phone": cp.get("phone") or "",
        },
        "plans": plans,
        "cursor": 0,
        "phase": "greeting",   # greeting -> negotiating -> closing -> ended
        "turn": 0,
        "transcript": [],
        "interrupted": False,
        "mode": "simulated",   # simulated | twilio | browser
        "created_at": None,
        "addendum": None,
        "notes": [],
    }
    return session


def _current(session: dict) -> dict | None:
    idx = session["cursor"]
    if 0 <= idx < len(session["plans"]):
        return session["plans"][idx]
    return None


def _advance(session: dict) -> None:
    session["cursor"] += 1


def _next_open(session: dict) -> dict | None:
    while session["cursor"] < len(session["plans"]):
        plan = session["plans"][session["cursor"]]
        if plan["outcome"] is None:
            return plan
        session["cursor"] += 1
    return None


def next_open(session: dict) -> dict | None:
    return _next_open(session)


def opening(session: dict, jur: dict) -> dict:
    """First agent turn: greeting + the first ask (or a close if nothing to say)."""
    lang = session["lang"]
    p = PHRASES[lang]
    first = _next_open(session)
    if first is None:
        session["phase"] = "closing"
        return {"reply": p["closing"], "events": [{"type": "closing"}]}
    term = first["terms"][0] if first["terms"] else None
    value = _value_text(term, term["anchor"], jur, lang) if term else ""
    text = p["greeting"].format(
        salutation=_salutation(session, lang), tenant=session["tenant_name"]
    )
    n = len([p for p in session["plans"] if p["outcome"] is None])
    text += " " + p["intro"].format(n=n)
    text += " " + _ask_line(session, first, jur, term["anchor"] if term else None, True)
    session["phase"] = "negotiating"
    session["turn"] = 1
    session["first_ask"] = first["rule_id"]
    _log(session, "agent", _tidy(text), first["rule_id"])
    return {
        "reply": _tidy(text),
        "events": [{"type": "ask", "rule_id": first["rule_id"], "value": value, "cursor": session["cursor"]}],
    }


def _tidy(text: str) -> str:
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\bde el\b", "del", text)
    text = re.sub(r"\bDe el\b", "Del", text)
    text = re.sub(r"\s+([.,;:!?])", r"\1", text)
    return text


def _citation(plan: dict, jur: dict, lang: str) -> dict:
    """The agent's citation is a tool call, so the wording and the forum come
    from the same place the dashboard badges do."""
    from . import tools as TOOLS

    try:
        quoted = TOOLS.quote_statute({"rule_id": plan["rule_id"], "lang": lang}, jur=jur)
    except TOOLS.ToolError:
        stat = plan.get("statute") or {}
        quoted = {"cite": stat.get("cite", ""), "plain": stat.get("plain", ""), "url": stat.get("url", ""), "forum": ""}
    return {
        "type": "citation",
        "rule_id": plan["rule_id"],
        "cite": quoted["cite"],
        "plain": quoted["plain"],
        "url": quoted.get("url", ""),
        "forum": quoted.get("forum", ""),
    }


def _escalation_line(jur: dict, lang: str) -> str:
    return (jur.get("escalation") or {}).get(lang, "")


def _trade(session: dict, plan: dict) -> str:
    lang = session["lang"]
    options = TRADES[lang]
    h = int(hashlib.sha256(plan["rule_id"].encode()).hexdigest(), 16)
    return options[h % len(options)]


def _ask_line(session: dict, plan: dict, jur: dict, value: float, first: bool) -> str:
    lang = session["lang"]
    p = PHRASES[lang]
    term = plan["terms"][0] if plan["terms"] else None
    if term is None:
        return _fmt(p["ask_text"], issue=plan["title"], _clause=plan["clause_index"])
    vtext = _value_text(term, value, jur, lang)
    tmpl = p["ask"] if first else p["ask_next"]
    return _fmt(
        tmpl,
        issue=plan["title"],
        cite=plan["statute"]["cite"] if plan["statute"] else "",
        plain=(plan["statute"]["plain"] if plan["statute"] else ""),
        value=vtext,
        _clause=plan["clause_index"],
    )


def _clock(session: dict) -> None:
    session.setdefault("started_at", datetime.now(timezone.utc))
    session.setdefault("t0", time_now())


def time_now() -> float:
    import time

    return time.time()


def _t(session: dict) -> float:
    _clock(session)
    import time

    return round(time.time() - session["t0"], 1)


def _log(session: dict, role: str, text: str, rule_id: str | None = None) -> dict:
    entry = {
        "role": role,
        "text": text,
        "t": _t(session),
        "at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    if rule_id:
        entry["rule_id"] = rule_id
    session["transcript"].append(entry)
    return entry


def _settle(
    plan: dict,
    kind: str,
    value,
    term_key: str | None,
    note: str = "",
    excerpt: str | None = None,
    t: float | None = None,
) -> None:
    plan["outcome"] = kind  # agreed | compromised | unresolved | deferred
    plan["values"] = {term_key: value} if term_key else {}
    plan["note"] = note
    if excerpt:
        plan["agreed_excerpt"] = excerpt
        plan["agreed_t"] = t
        plan["agreed_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")


def respond(session: dict, utterance: str, jur: dict) -> dict:
    """One landlord turn in, one agent turn out."""
    lang = session["lang"]
    p = PHRASES[lang]
    session["turn"] += 1
    heard_t = _t(session)
    _log(session, "counterpart", utterance, _current(session)["rule_id"] if _current(session) else None)

    if session["phase"] == "ended":
        return {"reply": p["closing"], "events": [{"type": "already_ended"}], "done": True}

    intent = _classify(utterance)
    plan = _next_open(session)

    if intent == "stop":
        session["phase"] = "closing"
        for rest in session["plans"]:
            if rest["outcome"] is None:
                _settle(rest, "unresolved", None, None, "call ended early")
        reply = p["closing"]
        entry = _log(session, "agent", reply)
        return {"reply": reply, "events": [{"type": "closing", "t": entry["t"]}], "done": True}

    if plan is None:
        session["phase"] = "closing"
        reply = p["closing"]
        entry = _log(session, "agent", reply)
        return {"reply": reply, "events": [{"type": "closing", "t": entry["t"]}], "done": True}

    term = plan["terms"][0] if plan["terms"] else None
    events: list[dict] = []
    parts: list[str] = []
    ctx: dict = {"offer": None}

    def finish(reply: str) -> dict:
        reply = _tidy(reply)
        entry = _log(session, "agent", reply, plan["rule_id"] if plan else None)
        events.insert(0, {"type": "reply_text", "text": reply, "t": entry["t"], "rule_id": entry.get("rule_id")})
        for ev in events:
            ev.setdefault("t", entry["t"])
        return {
            "reply": reply,
            "events": events,
            "done": session["phase"] in ("closing", "ended"),
            "intent": intent,
            "offer": ctx["offer"],
            "rule_id": plan["rule_id"] if plan else None,
        }

    # ---- question: answer, then re-ask the same clause
    if intent == "question":
        parts.append(
            p["question"].format(
                cite=plan["statute"]["cite"] if plan["statute"] else "",
                plain=(plan["statute"]["plain"] if plan["statute"] else ""),
            )
        )
        parts.append(p["reask"].format(value=_value_text(term, term["anchor"], jur, lang) if term else ""))
        events.append({"type": "question", "rule_id": plan["rule_id"]})
        return finish(" ".join(parts))

    # ---- defer: park it in writing, move on
    if intent == "defer":
        _settle(plan, "deferred", None, None, "landlord asked to review in writing", excerpt=utterance, t=heard_t)
        parts.append(p["defer"])
        events.append({"type": "deferred", "rule_id": plan["rule_id"]})
        _advance(session)
        nxt = _next_open(session)
        if nxt:
            parts.append(_ask_line(session, nxt, jur, nxt["terms"][0]["anchor"] if nxt["terms"] else None, False))
            events.append({
                        "type": "ask",
                        "rule_id": nxt["rule_id"],
                        "raw": nxt["terms"][0]["anchor"] if nxt["terms"] else None,
                        "cursor": session["cursor"],
                    })
        else:
            session["phase"] = "closing"
            parts.append(p["closing"])
            events.append({"type": "closing"})
        return finish(" ".join(parts))

    # ---- accept without a number
    if intent == "accept":
        value = term["anchor"] if term else None
        _settle(plan, "agreed", value, term["key"] if term else None, excerpt=utterance, t=heard_t)
        parts.append(_fmt(
            p["accept_counter"],
            issue=plan["title"],
            value=_value_text(term, value, jur, lang) if term else "",
            _clause=plan["clause_index"],
        ))
        events.append({"type": "agreed", "rule_id": plan["rule_id"], "value": value, "kind": "anchor"})
        if term:
            events.append({"type": "trade", "text": _trade(session, plan)})
            parts.append(p["trade"].format(trade=_trade(session, plan)))
        _advance(session)
        nxt = _next_open(session)
        if nxt:
            parts.append(_ask_line(session, nxt, jur, nxt["terms"][0]["anchor"] if nxt["terms"] else None, False))
            events.append({
                        "type": "ask",
                        "rule_id": nxt["rule_id"],
                        "raw": nxt["terms"][0]["anchor"] if nxt["terms"] else None,
                        "cursor": session["cursor"],
                    })
        else:
            session["phase"] = "closing"
            parts.append(p["closing"])
            events.append({"type": "closing"})
        return finish(" ".join(parts))

    # ---- a number was offered
    if intent == "counter":
        offer = parse_offer(utterance, plan)
        ctx["offer"] = offer
        if offer is None and re.search(r"\d", utterance or ""):
            plan["clarifies"] = plan.get("clarifies", 0) + 1
            if plan["clarifies"] >= 2:
                _settle(plan, "unresolved", None, None, "no number the clause could take", excerpt=utterance, t=heard_t)
                events.append({"type": "unresolved", "rule_id": plan["rule_id"]})
                events.append(_citation(plan, jur, lang))
                parts.append(_fmt(p["escalate"], issue=plan["title"]))
                _advance(session)
                nxt = _next_open(session)
                if nxt:
                    parts.append(_ask_line(session, nxt, jur, nxt["terms"][0]["anchor"] if nxt["terms"] else None, False))
                    events.append({
                        "type": "ask",
                        "rule_id": nxt["rule_id"],
                        "raw": nxt["terms"][0]["anchor"] if nxt["terms"] else None,
                        "cursor": session["cursor"],
                    })
                else:
                    session["phase"] = "closing"
                    parts.append(p["closing"])
                    events.append({"type": "closing"})
                return finish(" ".join(parts))
            unit_word = UNIT_WORDS.get(term["unit"], UNIT_WORDS["money"])[lang] if term else ""
            unit_word = _ro(unit_word) if lang == "ko" else unit_word
            parts.append(p["clarify_number"].format(unit_word=unit_word))
            events.append({"type": "clarify", "rule_id": plan["rule_id"]})
            return finish(" ".join(parts))
        if offer:
            key = offer["term"]
            value = offer["value"]
            t = _term_by_key(plan, key) or term
            r = rank_with(t, value)
            events.append({"type": "offer", "rule_id": plan["rule_id"], "term": key, "value": value, "rank": r})
            if r >= 1:
                _settle(plan, "compromised", value, key, "accepted landlord's counter", excerpt=utterance, t=heard_t)
                parts.append(_fmt(
                    p["accept_counter"],
                    issue=plan["title"],
                    value=_value_text(t, value, jur, lang) if t else "",
                    _clause=plan["clause_index"],
                ))
                events.append({"type": "agreed", "rule_id": plan["rule_id"], "value": value, "kind": "counter"})
                _advance(session)
                nxt = _next_open(session)
                if nxt:
                    parts.append(_ask_line(session, nxt, jur, nxt["terms"][0]["anchor"] if nxt["terms"] else None, False))
                    events.append({
                        "type": "ask",
                        "rule_id": nxt["rule_id"],
                        "raw": nxt["terms"][0]["anchor"] if nxt["terms"] else None,
                        "cursor": session["cursor"],
                    })
                else:
                    session["phase"] = "closing"
                    parts.append(p["closing"])
                    events.append({"type": "closing"})
                return finish(" ".join(parts))
            if r == 0:
                # tolerable but at the edge: one nudge, then accept
                if plan["attempts"] == 0:
                    plan["attempts"] += 1
                    target = t["target"] if t else None
                    parts.append(p["nudge"].format(value=_value_text(t, target, jur, lang) if t else ""))
                    events.append({"type": "nudge", "rule_id": plan["rule_id"], "value": target})
                    events.append(_citation(plan, jur, lang))
                    return finish(" ".join(parts))
                _settle(plan, "compromised", value, key, "settled at walk-away after one nudge", excerpt=utterance, t=heard_t)
                parts.append(_fmt(
                    p["accept_counter"],
                    issue=plan["title"],
                    value=_value_text(t, value, jur, lang) if t else "",
                    _clause=plan["clause_index"],
                ))
                events.append({"type": "agreed", "rule_id": plan["rule_id"], "value": value, "kind": "walk_away"})
                _advance(session)
                nxt = _next_open(session)
                if nxt:
                    parts.append(_ask_line(session, nxt, jur, nxt["terms"][0]["anchor"] if nxt["terms"] else None, False))
                    events.append({
                        "type": "ask",
                        "rule_id": nxt["rule_id"],
                        "raw": nxt["terms"][0]["anchor"] if nxt["terms"] else None,
                        "cursor": session["cursor"],
                    })
                else:
                    session["phase"] = "closing"
                    parts.append(p["closing"])
                    events.append({"type": "closing"})
                return finish(" ".join(parts))
            # worse than walk-away
            if plan["attempts"] == 0:
                plan["attempts"] += 1
                target = t["target"] if t else None
                parts.append(p["nudge"].format(value=_value_text(t, target, jur, lang) if t else ""))
                parts.append(p["trade"].format(trade=_trade(session, plan)))
                events.append({"type": "nudge", "rule_id": plan["rule_id"], "value": target, "rejected": value})
                events.append(_citation(plan, jur, lang))
                return finish(" ".join(parts))
            _settle(plan, "unresolved", None, None, f"landlord insisted on {value}", excerpt=utterance, t=heard_t)
            parts.append(_fmt(p["escalate"], issue=plan["title"]))
            parts.append(_escalation_line(jur, lang))
            events.append({"type": "unresolved", "rule_id": plan["rule_id"], "value": value})
            events.append(_citation(plan, jur, lang))
            _advance(session)
            nxt = _next_open(session)
            if nxt:
                parts.append(_ask_line(session, nxt, jur, nxt["terms"][0]["anchor"] if nxt["terms"] else None, False))
                events.append({
                        "type": "ask",
                        "rule_id": nxt["rule_id"],
                        "raw": nxt["terms"][0]["anchor"] if nxt["terms"] else None,
                        "cursor": session["cursor"],
                    })
            else:
                session["phase"] = "closing"
                parts.append(p["closing"])
                events.append({"type": "closing"})
            return finish(" ".join(parts))

    # ---- reject with no number, or unclear
    if intent == "reject":
        if plan["attempts"] == 0:
            plan["attempts"] += 1
            target = term["target"] if term else None
            parts.append(p["nudge"].format(value=_value_text(term, target, jur, lang) if term else ""))
            parts.append(p["trade"].format(trade=_trade(session, plan)))
            events.append({"type": "nudge", "rule_id": plan["rule_id"], "value": target})
            events.append(_citation(plan, jur, lang))
            return finish(" ".join(parts))
        _settle(plan, "unresolved", None, None, "landlord refused the statutory minimum", excerpt=utterance, t=heard_t)
        parts.append(_fmt(p["escalate"], issue=plan["title"]))
        parts.append(_escalation_line(jur, lang))
        events.append({"type": "unresolved", "rule_id": plan["rule_id"]})
        events.append(_citation(plan, jur, lang))
        _advance(session)
        nxt = _next_open(session)
        if nxt:
            parts.append(_ask_line(session, nxt, jur, nxt["terms"][0]["anchor"] if nxt["terms"] else None, False))
            events.append({
                        "type": "ask",
                        "rule_id": nxt["rule_id"],
                        "raw": nxt["terms"][0]["anchor"] if nxt["terms"] else None,
                        "cursor": session["cursor"],
                    })
        else:
            session["phase"] = "closing"
            parts.append(p["closing"])
            events.append({"type": "closing"})
        return finish(" ".join(parts))

    # unclear
    parts.append(_fmt(p["unclear"], value=_value_text(term, term["anchor"], jur, lang) if term else ""))
    events.append({"type": "unclear", "rule_id": plan["rule_id"]})
    return finish(" ".join(parts))


def interrupt(session: dict, utterance_until_interrupt: str) -> dict:
    """A caller talked over the agent: stop the stream, acknowledge, keep the issue."""
    session["interrupted"] = True
    session["notes"].append({"kind": "interrupt", "at": utterance_until_interrupt})
    lang = session["lang"]
    return {
        "reply": PHRASES[lang]["interrupt_ack"],
        "events": [{"type": "interrupt", "text": utterance_until_interrupt}],
        "speech_complete": True,
    }


def end(session: dict) -> None:
    session["phase"] = "ended"
    for plan in session["plans"]:
        if plan["outcome"] is None:
            _settle(plan, "unresolved", None, None, "not reached")


def summary(session: dict, jur: dict, lang: str | None = None) -> dict:
    lang = lang or session["lang"]
    counts: dict[str, int] = {}
    for plan in session["plans"]:
        counts[plan["outcome"] or "pending"] = counts.get(plan["outcome"] or "pending", 0) + 1
    return {
        "id": session["id"],
        "lang": lang,
        "phase": session["phase"],
        "turn": session["turn"],
        "counterpart": session["counterpart"],
        "totals": counts,
        "issues": [
            {
                "rule_id": p["rule_id"],
                "title": p["title"],
                "status": p["status"],
                "outcome": p["outcome"],
                "values": p["values"],
                "attempts": p["attempts"],
            }
            for p in session["plans"]
        ],
    }


# ---------------------------------------------------------------- landlord simulator


def simulate_landlord(session: dict, jur: dict, seed: int | None = None) -> str:
    """A counterpart model for the hands-free demo: counters, sometimes refuses.

    Deterministic per (session, turn) so a recorded demo replays identically.
    """
    plan = _next_open(session) or (session["plans"][-1] if session["plans"] else None)
    if plan is None:
        return "Fine."
    lang = session["lang"]
    term = plan["terms"][0] if plan["terms"] else None
    h = int(hashlib.sha256(f"{session['id']}:{session['turn']}:{seed or 0}".encode()).hexdigest(), 16)
    bucket = h % 10

    if term is None:
        return {
            "en": "We can discuss that.",
            "ko": "그 부분은 상의해 보겠습니다.",
            "ja": "その点は検討します。",
            "es": "Eso lo podemos hablar.",
        }[lang]

    def v(x) -> str:
        return describe(term["key"], x, lang, jur["currency_symbol"])

    if plan["attempts"] == 0 and bucket < 3:
        return {
            "en": f"Honestly, no. {v(term['walk_away'])} is already generous.",
            "ko": f"글쎄요, {v(term['walk_away'])}면 충분히 양보한 겁니다.",
            "ja": f"正直、{v(term['walk_away'])}で十分譲歩しています。",
            "es": f"La verdad, no. {v(term['walk_away'])} ya es generoso.",
        }[lang]
    if bucket < 6:
        # counter somewhere between target and walk-away
        value = term["walk_away"]
        return {
            "en": f"I can't do that, but I could do {v(value)}.",
            "ko": f"그건 어렵고, {v(value)}까지는 가능합니다.",
            "ja": f"それは難しいですが、{v(value)}なら可能です。",
            "es": f"Eso no puedo, pero podría dejarlo en {v(value)}.",
        }[lang]
    if bucket < 8:
        return {
            "en": f"Why? What is wrong with {v(term['current'] if term['current'] is not None else term['anchor'])}?",
            "ko": f"왜죠? {v(term['current'] if term['current'] is not None else term['anchor'])}면 문제 없지 않나요?",
            "ja": f"なぜですか。{v(term['current'] if term['current'] is not None else term['anchor'])}で問題ないのでは。",
            "es": f"¿Por qué? ¿Qué tiene de malo {v(term['current'] if term['current'] is not None else term['anchor'])}?",
        }[lang]
    if bucket < 9:
        return {
            "en": "Send it in writing and I'll look at it.",
            "ko": "서면으로 보내주시면 검토하겠습니다.",
            "ja": "書面で送ってください。検討します。",
            "es": "Mándemelo por escrito y lo reviso.",
        }[lang]
    return {
        "en": f"Alright, {v(term['target'])} works.",
        "ko": f"좋습니다, {_ro(v(term['target']))} 하죠.",
        "ja": f"わかりました、{v(term['target'])}で構いません。",
        "es": f"De acuerdo, {v(term['target'])} está bien.",
    }[lang]
