"""Lease addendum generation from a finished negotiation."""

from __future__ import annotations

import hashlib
import html
import re
from datetime import datetime, timezone

from .ladders import LADDERS, describe
from .localize import rule_field, rule_title

TITLES = {
    "en": "LEASE ADDENDUM",
    "ko": "임대차계약 특약서",
    "ja": "賃貸借契約 特約書",
    "es": "ANEXO AL CONTRATO DE ARRENDAMIENTO",
}

LABELS = {
    "en": {
        "parties": "Parties",
        "premises": "Premises",
        "date": "Date",
        "session": "Negotiation reference",
        "tenant": "Tenant",
        "landlord": "Landlord / Agent",
        "clause": "Clause",
        "original": "Original wording",
        "amended": "Amended wording",
        "status": "Status",
        "agreed": "Agreed",
        "record": "Verbal agreement record",
        "record_note": "Time is measured from the start of the call; the words in quotes are the counterparty's own, captured by the voice agent.",
        "time": "Time",
        "compromised": "Settled by agreement",
        "unresolved": "Unresolved — carried forward",
        "deferred": "Deferred — wording sent for review",
        "governing": "Governing law and priority",
        "governing_body": (
            "This addendum amends the lease identified above. Where it conflicts with the lease, "
            "this addendum prevails. The lease otherwise remains in force."
        ),
        "signatures": "Signatures",
        "signature_landlord": "Landlord / Agent",
        "signature_tenant": "Tenant",
        "disclaimer": (
            "Prepared by LeaseShield Voice as a record of the conversation. It is not legal advice; "
            "the statutory references are provided so both parties can verify the wording."
        ),
        "summary": "Agreed terms at a glance",
        "open_items": "Open items",
        "transcript": "Call record",
        "hash": "Document integrity (SHA-256)",
        "none_open": "No open items.",
        "value_col": "Term",
        "no_value": "not quantified",
        "proposal": "proposal",
    },
    "ko": {
        "parties": "당사자",
        "premises": "목적물",
        "date": "작성일",
        "session": "협의 참조번호",
        "tenant": "임차인",
        "landlord": "임대인·중개인",
        "clause": "조항",
        "original": "원문",
        "amended": "수정 문구",
        "status": "상태",
        "agreed": "합의",
        "record": "구두 합의 기록",
        "record_note": "시각은 통화 시작 기준이며, 인용문은 음성 에이전트가 포착한 상대방의 실제 발화입니다.",
        "time": "시각",
        "compromised": "협의 합의",
        "unresolved": "미합의 — 이월",
        "deferred": "보류 — 문구 검토 요청",
        "governing": "준거법 및 우선순위",
        "governing_body": (
            "본 특약서는 위 임대차계약을 수정한다. 특약서와 계약서가 충돌하는 경우 특약서가 우선하며, "
            "그 외 조항은 계약서대로 유효하다."
        ),
        "signatures": "서명",
        "signature_landlord": "임대인·중개인",
        "signature_tenant": "임차인",
        "disclaimer": (
            "본 문서는 통화 내용을 기록한 것으로 법률 자문이 아니다. 인용한 법령은 양측이 문구를 확인할 수 있도록 함께 표시했다."
        ),
        "summary": "합의된 조건 요약",
        "open_items": "미합의 항목",
        "transcript": "통화 기록",
        "hash": "문서 무결성 (SHA-256)",
        "none_open": "미합의 항목 없음",
        "value_col": "조건",
        "no_value": "수치 없음",
        "proposal": "제안",
    },
}


GENERIC_TENANTS = {"the tenant", "임차인", "借主", "el inquilino"}


def _tenant_line(name: str, lang: str) -> str:
    """An unnamed tenant is a blank line to sign, not the word 'tenant'."""
    if (name or "").strip() in GENERIC_TENANTS:
        return "______________________"
    return name


def labels(lang: str) -> dict:
    return LABELS.get(lang) or LABELS["en"]


def _phrase(term_key: str, value, jur: dict, lang: str) -> str:
    text = describe(term_key, value, lang, jur["currency_symbol"])
    unit = LADDERS.get(term_key, {}).get("unit")
    if unit == "months":
        return {
            "en": f"{text} of rent",
            "ko": f"{text}분",
            "ja": f"{text}分",
            "es": f"{text} de renta",
        }[lang]
    if unit == "money" and lang == "en":
        return text
    return text


def render_fix(fix: str, values: dict, jur: dict, lang: str) -> str:
    """Fill a rule's replacement wording with the agreed numbers."""
    def repl(match: re.Match) -> str:
        key = match.group(1)
        if key == "repair_deductible_cure":
            return "7" if lang in ("en", "es") else "7"
        base = key[:-7] if key.endswith("_phrase") else key
        if base not in LADDERS:
            return ""
        value = values.get(base)
        if value is None:
            value = (jur.get("defaults", {}).get(base) or {}).get("target", LADDERS[base]["target"])
        return _phrase(base, value, jur, lang) if key.endswith("_phrase") else describe(
            base, value, lang, jur["currency_symbol"]
        )

    return re.sub(r"\{([a-z_]+)\}", repl, fix or "")


def _term_label(key: str, lang: str) -> str:
    term = LADDERS.get(key)
    if not term:
        return key
    label = term["label"].get(lang) or term["label"]["en"]
    return label


def _plan_values(plan: dict, jur: dict) -> dict:
    values = dict(plan.get("values") or {})
    if not values and plan["outcome"] in ("agreed", "compromised") and plan["terms"]:
        values = {plan["terms"][0]["key"]: plan["terms"][0]["anchor"]}
    if plan["outcome"] == "unresolved" and plan["terms"]:
        values = {plan["terms"][0]["key"]: plan["terms"][0]["target"]}
    return values


def build(session: dict, analysis: dict, jur: dict, now: datetime | None = None) -> dict:
    # The addendum is the legal document: issue it in the lease's language,
    # unless the call was held in English on a non-English lease.
    lang = session["lang"] if session["lang"] in ("en", jur["lang"]) else jur["lang"]
    if lang not in ("en", "ko", "ja"):
        lang = jur["lang"] if jur["lang"] in ("en", "ko", "ja") else "en"
    lab = labels(lang)
    now = now or datetime.now(timezone.utc)
    date_str = now.astimezone().strftime("%Y-%m-%d")

    from .localize import find_rule

    issues = []
    for plan in session["plans"]:
        values = _plan_values(plan, jur)
        rule = find_rule(jur, plan["rule_id"]) or {}
        title = rule_title(rule, lang) if rule else plan["title"]
        fix = rule_field(rule, "fix", lang) if rule else plan["fix"]
        amended = render_fix(fix, values, jur, lang)
        issues.append(
            {
                "rule_id": plan["rule_id"],
                "clause_index": plan["clause_index"],
                "title": title,
                "status": plan["status"],
                "outcome": plan["outcome"] or "pending",
                "original": _original_for(analysis, plan),
                "amended": amended,
                "statute": plan["statute"]["cite"] if plan["statute"] else "",
                "excerpt": plan.get("agreed_excerpt", ""),
                "t": plan.get("agreed_t"),
                "values": {
                    _term_label(k, lang): describe(k, v, lang, jur["currency_symbol"]) for k, v in values.items()
                },
            }
        )

    agreed = [i for i in issues if i["outcome"] in ("agreed", "compromised")]
    open_items = [i for i in issues if i["outcome"] in ("unresolved", "deferred", "pending")]

    doc = {
        "session_id": session["id"],
        "date": date_str,
        "lang": lang,
        "jurisdiction": {
            "id": jur["id"],
            "label": jur["label"],
            "instrument": jur["instrument"],
        },
        "tenant": session.get("tenant_name", "the tenant"),
        "landlord": session["counterpart"],
        "issues": issues,
        "agreed_count": len(agreed),
        "open_count": len(open_items),
        "transcript": session["transcript"],
    }
    markdown = _markdown(doc, lab)
    doc["markdown"] = markdown
    full_html = _html(doc, lab)
    doc["html"] = full_html
    body = full_html.split("<body>", 1)[1].rsplit("</body>", 1)[0] if "<body>" in full_html else full_html
    doc["fragment"] = body
    doc["sha256"] = hashlib.sha256(markdown.encode("utf-8")).hexdigest()
    doc["filename"] = f"lease-addendum-{session['id']}.md"
    return doc


def _original_for(analysis: dict, plan: dict) -> str:
    for f in analysis.get("findings", []):
        if f["rule_id"] == plan["rule_id"]:
            return f["text"]
    return ""


def _md_table_summary(issues: list[dict], lab: dict) -> list[str]:
    rows = ["| " + lab["clause"] + " | " + lab["status"] + " | " + lab["value_col"] + " |", "| --- | --- | --- |"]
    for issue in issues:
        value = ", ".join(f"{k}: {v}" for k, v in issue["values"].items()) or lab["no_value"]
        if issue["outcome"] in ("unresolved", "pending", "deferred") and issue["values"]:
            value = f"({lab.get('proposal', 'proposal')}) {value}"
        rows.append(f"| {issue['title']} | {lab.get(issue['outcome'], issue['outcome'])} | {value} |")
    return rows


def _markdown(doc: dict, lab: dict) -> str:
    out: list[str] = []
    out.append(f"# {TITLES[doc['lang']]}")
    out.append("")
    out.append(f"**{lab['date']}:** {doc['date']}  ")
    out.append(f"**{lab['session']}:** `{doc['session_id']}`  ")
    out.append(f"**{lab['tenant']}:** {_tenant_line(doc['tenant'], doc['lang'])}  ")
    out.append(f"**{lab['landlord']}:** {doc['landlord']['name']}" + (f" ({doc['landlord']['phone']})" if doc['landlord'].get('phone') else ""))
    out.append(f"**{lab['governing']}:** {doc['jurisdiction']['label']} — {doc['jurisdiction']['instrument']}")
    out.append("")
    out.append(f"## {lab['summary']}")
    out.append("")
    out.extend(_md_table_summary(doc["issues"], lab))
    out.append("")
    for i, issue in enumerate(doc["issues"], start=1):
        out.append(f"## {i}. {issue['title']}  <sub>{lab.get(issue['outcome'], issue['outcome'])}</sub>")
        out.append("")
        if issue["original"]:
            out.append(f"**{lab['original']}**")
            out.append("")
            out.append(f"> {issue['original']}")
            out.append("")
        out.append(f"**{lab['amended']}**")
        out.append("")
        out.append(issue["amended"])
        out.append("")
        out.append(f"_{issue['statute']}_")
        out.append("")
    recorded = [i for i in doc["issues"] if i.get("excerpt")]
    if recorded:
        out.append(f"## {lab['record']}")
        out.append("")
        out.append(f"_{lab['record_note']}_")
        out.append("")
        out.append(f"| {lab['time']} | {lab['clause']} | {lab['status']} | “…” |")
        out.append("| --- | --- | --- | --- |")
        for issue in recorded:
            stamp = f"{issue['t']:.1f}s" if isinstance(issue.get("t"), (int, float)) else ""
            out.append(f"| {stamp} | {issue['title']} | {issue['outcome']} | “{issue['excerpt']}” |")
        out.append("")
    if doc["open_count"]:
        out.append(f"## {lab['open_items']}")
        out.append("")
        for issue in doc["issues"]:
            if issue["outcome"] in ("unresolved", "deferred", "pending"):
                out.append(f"- **{issue['title']}** — {lab.get(issue['outcome'], issue['outcome'])}")
        out.append("")
    out.append(f"## {lab['governing']}")
    out.append("")
    out.append(lab["governing_body"])
    out.append("")
    out.append(f"## {lab['signatures']}")
    out.append("")
    out.append(f"{lab['signature_landlord']}: ______________________   {lab['signature_tenant']}: ______________________")
    out.append("")
    out.append("---")
    out.append("")
    out.append(lab["disclaimer"])
    out.append("")
    out.append(f"{lab['hash']}: `{hashlib.sha256(chr(10).join(out).encode('utf-8')).hexdigest()}`")
    return "\n".join(out)


def _html(doc: dict, lab: dict) -> str:
    e = html.escape
    parts = [
        "<!doctype html><html lang='%s'><head><meta charset='utf-8'>" % doc["lang"],
        "<title>%s — %s</title>" % (TITLES[doc["lang"]], e(doc["session_id"])),
        "<style>body{font-family:Georgia,'Noto Serif CJK KR',serif;max-width:820px;margin:40px auto;padding:0 24px;color:#18181b;line-height:1.55}"
        "h1{font-size:26px;letter-spacing:.02em;border-bottom:2px solid #18181b;padding-bottom:10px}"
        "h2{font-size:17px;margin-top:28px;border-bottom:1px solid #d4d4d8;padding-bottom:4px}"
        "table{border-collapse:collapse;width:100%;font-size:14px}th,td{border:1px solid #d4d4d8;padding:6px 8px;text-align:left}"
        "blockquote{margin:0;padding:8px 12px;background:#f4f4f5;border-left:3px solid #a1a1aa;font-size:14px}"
        ".sig{margin-top:36px;display:flex;gap:48px;font-size:14px}.sig div{flex:1;border-top:1px solid #18181b;padding-top:6px}"
        "footer{margin-top:32px;font-size:12px;color:#71717a;border-top:1px solid #e4e4e7;padding-top:10px}</style></head><body>",
        "<h1>%s</h1>" % e(TITLES[doc["lang"]]),
        "<p><b>%s:</b> %s<br><b>%s:</b> <code>%s</code><br><b>%s:</b> %s<br><b>%s:</b> %s<br><b>%s:</b> %s</p>"
        % (
            e(lab["date"]), e(doc["date"]),
            e(lab["session"]), e(doc["session_id"]),
            e(lab["tenant"]), e(_tenant_line(doc["tenant"], doc["lang"])),
            e(lab["landlord"]), e(doc["landlord"]["name"]),
            e(lab["governing"]), e(doc["jurisdiction"]["label"] + " — " + doc["jurisdiction"]["instrument"]),
        ),
        "<h2>%s</h2><table><tr><th>%s</th><th>%s</th><th>%s</th></tr>"
        % (e(lab["summary"]), e(lab["clause"]), e(lab["status"]), e(lab["value_col"]))
        + "".join(
            "<tr><td>%s</td><td>%s</td><td>%s</td></tr>"
            % (
                e(i["title"]),
                e(lab.get(i["outcome"], i["outcome"])),
                e(", ".join(f"{k}: {v}" for k, v in i["values"].items()) or lab["no_value"]),
            )
            for i in doc["issues"]
        )
        + "</table>",
    ]
    for n, issue in enumerate(doc["issues"], start=1):
        parts.append("<h2>%d. %s <small>(%s)</small></h2>" % (n, e(issue["title"]), e(lab.get(issue["outcome"], issue["outcome"]))))
        if issue["original"]:
            parts.append("<p><b>%s</b></p><blockquote>%s</blockquote>" % (e(lab["original"]), e(issue["original"])))
        parts.append("<p><b>%s</b></p><p>%s</p>" % (e(lab["amended"]), e(issue["amended"])))
        parts.append("<p><i>%s</i></p>" % e(issue["statute"]))
    recorded = [i for i in doc["issues"] if i.get("excerpt")]
    if recorded:
        parts.append("<h2>%s</h2><p><i>%s</i></p><table><tr><th>%s</th><th>%s</th><th>%s</th><th>“…”</th></tr>%s</table>" % (
            e(lab["record"]), e(lab["record_note"]), e(lab["time"]), e(lab["clause"]), e(lab["status"]),
            "".join(
                "<tr><td>%s</td><td>%s</td><td>%s</td><td>“%s”</td></tr>" % (
                    ("%.1fs" % i["t"]) if isinstance(i.get("t"), (int, float)) else "",
                    e(i["title"]), e(lab.get(i["outcome"], i["outcome"])), e(i["excerpt"]),
                )
                for i in recorded
            ),
        ))
    if doc["open_count"]:
        parts.append("<h2>%s</h2><ul>%s</ul>" % (
            e(lab["open_items"]),
            "".join("<li><b>%s</b> — %s</li>" % (e(i["title"]), e(i["outcome"])) for i in doc["issues"] if i["outcome"] in ("unresolved", "deferred", "pending")),
        ))
    parts.append("<h2>%s</h2><p>%s</p>" % (e(lab["governing"]), e(lab["governing_body"])))
    parts.append(
        "<div class='sig'><div>%s</div><div>%s</div></div>"
        % (e(lab["signature_landlord"]), e(lab["signature_tenant"]))
    )
    parts.append("<footer><p>%s</p><p>%s: <code>%s</code></p></footer>" % (e(lab["disclaimer"]), e(lab["hash"]), hashlib.sha256(doc["markdown"].encode()).hexdigest()))
    parts.append("</body></html>")
    return "".join(parts)
