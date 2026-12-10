"""The lease analysis engine — pure functions, no network, no model.

Given contract text and a jurisdiction preset it
  1. splits the document into numbered clauses (English, Korean, Japanese),
  2. matches each clause against that jurisdiction's red-flag rules,
  3. grades every clause HIGH RISK / NEGOTIABLE / STANDARD,
  4. quantifies the numbers in the clause against the statute-anchored ladder,
  5. scores the document and lists the protections that are missing entirely.

Every function here is deterministic, so a judge can re-run the same contract
and get the same finding ids.
"""

from __future__ import annotations

import re
from typing import Iterable

from . import jurisdictions as J
from .localize import pick as _pick, rule_title as _rule_title
from .ladders import LANGS, LADDERS, describe, rank_with

SEVERITY_ORDER = {"high": 0, "negotiable": 1, "standard": 2}

# ---------------------------------------------------------------- segmentation

_KR_CLAUSE = re.compile(r"^\s*제\s*(\d+)\s*조")
_JP_CLAUSE = re.compile(r"^\s*第\s*(\d+)\s*条")
_EN_CLAUSE = re.compile(r"^\s*(\d{1,2})\s*[.)]\s*(?=[A-Z(])")
_EN_ARTICLE = re.compile(r"^\s*(?:ARTICLE|Article|SECTION|Section)\s+([0-9IVXLC]+)")
_BULLET = re.compile(r"^\s*[•·\-\*]\s+")


def _heading_of(line: str) -> str:
    line = line.strip()
    m = _KR_CLAUSE.match(line)
    if m:
        head = line[: m.end()]
        rest = line[m.end() :]
        paren = re.match(r"\s*[\(（]([^)）]{1,30})[\)）]", rest)
        return f"{head} ({paren.group(1)})" if paren else head
    m = _JP_CLAUSE.match(line)
    if m:
        head = line[: m.end()]
        rest = line[m.end() :]
        paren = re.match(r"\s*[\(（]([^)）]{1,30})[\)）]", rest)
        return f"{head}（{paren.group(1)}）" if paren else head
    m = _EN_ARTICLE.match(line)
    if m:
        return line.strip()[:60]
    m = _EN_CLAUSE.match(line)
    if m:
        rest = line[m.end() :].strip()
        first = re.split(r"[.;]", rest, maxsplit=1)[0]
        return f"{m.group(1)}. {first[:48]}".strip()
    return line[:60]


def _is_clause_start(line: str) -> bool:
    return bool(
        _KR_CLAUSE.match(line)
        or _JP_CLAUSE.match(line)
        or _EN_CLAUSE.match(line)
        or _EN_ARTICLE.match(line)
    )


def segment(text: str) -> list[dict]:
    """Split a contract into clauses, keeping character offsets into `text`."""
    if not text or not text.strip():
        return []
    lines: list[tuple[int, str]] = []
    pos = 0
    for raw in text.splitlines(keepends=True):
        lines.append((pos, raw.rstrip("\r\n")))
        pos += len(raw)

    clauses: list[dict] = []
    header_start, header_lines = lines[0][0] if lines else 0, []

    current: dict | None = None
    for offset, line in lines:
        stripped = line.strip()
        if not stripped:
            continue
        if _is_clause_start(stripped):
            if current:
                current["end"] = offset
                clauses.append(current)
            current = {
                "index": len(clauses) + 1,
                "heading": _heading_of(stripped),
                "start": offset,
                "end": offset + len(line),
                "lines": [stripped],
            }
        elif current is not None:
            if _BULLET.match(stripped) and len(current["lines"]) > 0 and len(stripped) > 40:
                # a bullet inside a clause is still that clause
                current["lines"].append(stripped)
            else:
                current["lines"].append(stripped)
        else:
            header_lines.append(stripped)

    if current:
        current["end"] = len(text)
        clauses.append(current)

    if not clauses:
        # No numbering at all: fall back to paragraphs.
        blocks = [b.strip() for b in re.split(r"\n\s*\n", text) if b.strip()]
        if len(blocks) <= 1:
            blocks = [s.strip() for s in re.split(r"(?<=[.。!?])\s+", text) if len(s.strip()) > 40]
        for i, block in enumerate(blocks, start=1):
            start = text.find(block)
            clauses.append(
                {
                    "index": i,
                    "heading": block[:56],
                    "start": max(start, 0),
                    "end": max(start, 0) + len(block),
                    "lines": [block],
                }
            )

    for c in clauses:
        c["text"] = " ".join(c.pop("lines")).strip()
        c["heading"] = re.sub(r"\s+", " ", c["heading"]).strip()
    return clauses


# ---------------------------------------------------------------- facts


_MONEY_PATTERNS = [
    # ₩100,000,000 / 100,000,000원 / $2,850 / £1,950 / 95,000円
    re.compile(r"[₩$£¥]\s?([\d][\d,\.]{2,})"),
    re.compile(r"([\d][\d,\.]{2,})\s?(?:원|円|won|yen)"),
]


def _to_number(raw: str) -> float | None:
    raw = raw.replace(",", "").replace(" ", "")
    if raw.count(".") == 1 and len(raw.split(".")[-1]) <= 2:
        try:
            return float(raw)
        except ValueError:
            return None
    try:
        return float(raw.replace(".", ""))
    except ValueError:
        return None


def _amounts(text: str) -> list[tuple[int, float, str]]:
    found: list[tuple[int, float, str]] = []
    for pat in _MONEY_PATTERNS:
        for m in pat.finditer(text):
            val = _to_number(m.group(1))
            if val is not None and val >= 100:
                found.append((m.start(), val, m.group(0)))
    found.sort(key=lambda x: x[0])
    # de-duplicate overlapping matches of the two patterns
    out: list[tuple[int, float, str]] = []
    for item in found:
        if out and abs(item[0] - out[-1][0]) < 4:
            continue
        out.append(item)
    return out


_RENT_WORDS = r"(?:차임|임대료|월세|rent|賃料|renta)"
_DEPOSIT_WORDS = r"(?:보증금|보증금액|security deposit|deposit|敷金|fianza)"


def extract_facts(text: str, jur: dict) -> dict:
    """Pull rent / deposit / term out of the document for exposure maths."""
    facts = {
        "rent": None,
        "deposit": None,
        "currency": jur["currency"],
        "currency_symbol": jur["currency_symbol"],
        "term_months": None,
    }
    if not text:
        return facts
    amounts = _amounts(text)

    def nearest(words: str) -> float | None:
        best = None
        for m in re.finditer(words, text, re.I):
            for pos, val, _raw in amounts:
                if 0 <= pos - m.start() < 220:
                    if best is None or abs(pos - m.start()) < best[0]:
                        best = (abs(pos - m.start()), val)
        return best[1] if best else None

    facts["deposit"] = nearest(_DEPOSIT_WORDS)
    facts["rent"] = nearest(_RENT_WORDS)
    if facts["rent"] and facts["deposit"] and facts["rent"] > facts["deposit"]:
        facts["rent"], facts["deposit"] = facts["deposit"], facts["rent"]
    if facts["rent"] is None and amounts:
        small = min(a[1] for a in amounts)
        facts["rent"] = small if small < 10_000_000 else None

    m = re.search(r"(\d{1,2})\s*(?:개월|months?|ヶ月|か月|meses)", text, re.I)
    if m:
        facts["term_months"] = int(m.group(1))
    else:
        m = re.search(r"(\d{1,2})\s*(?:년|年|years?)", text)
        if m:
            facts["term_months"] = int(m.group(1)) * 12
    return facts


# ---------------------------------------------------------------- numbers


def _value_near(text: str, words: str, unit: str) -> float | None:
    """Find a number with a unit close to a keyword (both directions)."""
    patterns = {
        "money": [r"[₩$£¥]\s?([\d][\d,]{1,})", r"([\d][\d,]{2,})\s?(?:원|円)"],
        "days": [r"(\d{1,3})\s*(?:days?|일|日)"],
        "hours": [r"(\d{1,2})\s*(?:hours?|시간|時間)"],
        "months": [r"(\d{1,2})\s*(?:months?|개월|ヶ月|か月|meses)"],
        "pct": [r"(\d{1,3}(?:\.\d+)?)\s*%"],
        "nights": [r"(\d{1,3})\s*(?:nights?|박|泊)"],
    }[unit]
    best: tuple[int, float] | None = None
    for kw in re.finditer(words, text, re.I):
        for pat in patterns:
            for m in re.finditer(pat, text, re.I):
                dist = m.start() - kw.end()
                if -160 <= dist <= 160:
                    val = _to_number(m.group(1))
                    if val is None:
                        continue
                    score = abs(dist)
                    if best is None or score < best[0]:
                        best = (score, val)
    return best[1] if best else None


_CURRENT_RULES = {
    "repair_deductible": (
        r"(?:repair|fix|maintenance|plumbing|boiler|修繕|修理|수리|배관|보일러)",
        "money",
    ),
    "deposit_return_days": (r"(?:return|refund|반환|返還|devuel)", "days"),
    "notice_days": (r"(?:notice|terminat|해지|통보|解約|予告|aviso)", "days"),
    "penalty_months": (r"(?:penalty|위약금|違約金|penaliz|forfeit)", "months"),
    "entry_notice_hours": (r"(?:enter|entry|출입|立入り|acceso)", "hours"),
    "late_fee_pct": (r"(?:late|연체|遅延|mora)", "pct"),
    "restoration_months": (r"(?:restor|renewal fee|原状回復|원상복구)", "months"),
    "consent_days": (r"(?:consent|sublet|동의|전대|承諾)", "days"),
    "guest_nights": (r"(?:guest|손님|来客|invitad)", "nights"),
    "rent_increase_pct": (r"(?:increase|raise|인상|値上げ|subida|aumento)", "pct"),
    "deposit_months": (r"(?:deposit|보증금|敷金|fianza)", "months"),
    "pet_deposit": (r"(?:pet|반려동물|ペット|mascota)", "money"),
    "guarantee_fee_months": (r"(?:guarantee|보증회사|保証会社|aval)", "months"),
    "safety_cert_days": (r"(?:certificate|성적서|証明|certificado)", "days"),
    "deposit_scheme_days": (r"(?:scheme|protective|보호제도|供託)", "days"),
}


def current_value(term_key: str, text: str) -> float | None:
    if term_key not in _CURRENT_RULES:
        return None
    words, unit = _CURRENT_RULES[term_key]
    return _value_near(text, words, unit)


# ---------------------------------------------------------------- classification


def _localized(d: dict | None, lang: str) -> str:
    return _pick(d, lang)


def _match_spans(text: str, patterns: Iterable[str]) -> list[dict]:
    spans: list[dict] = []
    for pat in patterns:
        for m in re.finditer(pat, text, re.I):
            if m.end() > m.start():
                spans.append({"start": m.start(), "end": m.end(), "text": m.group(0)})
    spans.sort(key=lambda s: (s["start"], -s["end"]))
    deduped: list[dict] = []
    for s in spans:
        if deduped and s["start"] < deduped[-1]["end"]:
            continue
        deduped.append(s)
    return deduped


def classify_clause(clause: dict, jur: dict, lang: str) -> dict:
    """Score one clause against the jurisdiction rulebook."""
    text = clause["text"]
    best = None
    for rule in jur["rules"]:
        spans = _match_spans(text, rule["patterns"])
        if not spans:
            continue
        confidence = min(0.99, 0.62 + 0.16 * min(len(spans), 3))
        score = rule["weight"] + 2 * (len(spans) - 1)
        if best is None or score > best[0]:
            best = (score, rule, spans, confidence)

    if best is None:
        return {
            "clause_index": clause["index"],
            "heading": clause["heading"],
            "text": text,
            "start": clause["start"],
            "end": clause["end"],
            "status": "standard",
            "status_label": {"en": "STANDARD", "ko": "표준", "ja": "標準", "es": "ESTÁNDAR"}.get(lang, "STANDARD"),
            "rule_id": None,
            "title": "",
            "risk": "",
            "fix": "",
            "statute": None,
            "highlights": [],
            "terms": [],
            "confidence": 0.0,
            "score": 0,
        }

    score, rule, spans, confidence = best
    terms = []
    for term_key in rule["terms"]:
        if term_key not in LADDERS:
            continue
        lad = J.term_ladder(jur, term_key)
        lad["key"] = term_key
        lad["current"] = current_value(term_key, text)
        lad["rank"] = rank_with(lad, lad["current"]) if lad["current"] is not None else None
        lad["label_text"] = lad["label"].get(lang) or lad["label"]["en"]
        lad["anchor_text"] = describe(term_key, lad["anchor"], lang, jur["currency_symbol"])
        lad["target_text"] = describe(term_key, lad["target"], lang, jur["currency_symbol"])
        lad["walk_away_text"] = describe(term_key, lad["walk_away"], lang, jur["currency_symbol"])
        terms.append(lad)

    stat = J.statute(jur, rule["statute"])
    return {
        "clause_index": clause["index"],
        "heading": clause["heading"],
        "text": text,
        "start": clause["start"],
        "end": clause["end"],
        "status": rule["severity"],
        "status_label": {
            "high": {"en": "HIGH RISK", "ko": "독소조항", "ja": "高リスク", "es": "ALTO RIESGO"},
            "negotiable": {"en": "NEGOTIABLE", "ko": "협의 필요", "ja": "交渉対象", "es": "NEGOCIABLE"},
        }[rule["severity"]].get(lang, rule["severity"]),
        "rule_id": rule["id"],
        "title": _rule_title(rule, lang),
        "risk": _localized(rule["risk"], lang),
        "fix": _localized(rule["fix"], lang),
        "statute": {
            "cite": stat["cite"],
            "plain": _localized(stat.get("plain"), lang),
            "url": stat.get("url", ""),
        },
        "highlights": spans,
        "terms": terms,
        "confidence": round(confidence, 2),
        "weight": rule["weight"],
        "score": score,
    }


# ---------------------------------------------------------------- document analysis


def _missing_protections(text: str, jur: dict, lang: str) -> list[dict]:
    """Protections that the document never mentions at all."""
    checks = {
        "us-nyc.lead": r"(?:lead[- ]based paint|납|鉛)",
        "us-nyc.bedbug": r"(?:bed ?bug|빈대|bedbug history)",
        "us-nyc.deposit-receipt": r"(?:receipt|영수증|bank where)",
        "us-ca.deposit-itemization": r"(?:itemi[sz]ed|receipt|내역서)",
        "us-ca.smoke-co": r"(?:smoke|carbon monoxide|화재경보|일산화탄소)",
        "us-ca.pest-mold-disclosure": r"(?:mold|mould|pest|곰팡이|해충)",
        "kr.itemized-inventory": r"(?:시설물 목록|목록|inventory|상태 확인)",
        "kr.guarantee": r"(?:보증보험|반환보증|HUG)",
        "kr.fixed-date-guide": r"(?:확정일자|fixed date)",
        "kr.special-terms-blank": r"(?:특약|special terms)",
        "uk.how-to-rent": r"(?:how to rent)",
        "uk.prescribed-info": r"(?:prescribed information|규정 정보)",
        "uk.right-to-rent": r"(?:right to rent|거주권)",
        "jp.important-matters": r"(?:重要事項|重要事项)",
        "jp.condition-report": r"(?:室内確認|チェックリスト|condition report)",
        "jp.contract-defect": r"(?:契約不適合|瑕疵|defect)",
    }
    out = []
    for item in jur["missing"]:
        pat = checks.get(item["id"])
        if pat and re.search(pat, text, re.I | re.S):
            continue
        out.append(
            {
                "id": item["id"],
                "severity": item["severity"],
                "title": _localized(item["title"], lang),
                "why": _localized(item["why"], lang),
                "fix": _localized(item["fix"], lang),
                "statute": {
                    "cite": J.statute(jur, item["statute"])["cite"],
                    "url": J.statute(jur, item["statute"]).get("url", ""),
                },
            }
        )
    return out


def _exposure(findings: list[dict], facts: dict, jur: dict) -> dict:
    rent = facts.get("rent") or 0
    deposit = facts.get("deposit") or 0
    penalty_months = 0.0
    deposit_flagged = False
    repair_shift = False
    for f in findings:
        if f["status"] == "standard":
            continue
        if f["rule_id"] and "deposit" in f["rule_id"]:
            deposit_flagged = True
        if f["rule_id"] and "repair" in f["rule_id"]:
            repair_shift = True
        for t in f["terms"]:
            if t["key"] == "penalty_months" and t["current"]:
                penalty_months = max(penalty_months, t["current"])
            if t["key"] == "penalty_months" and not t["current"]:
                penalty_months = max(penalty_months, t["target"])
    penalty = penalty_months * rent
    at_risk = (deposit if deposit_flagged else 0) + penalty + (rent if repair_shift else 0)
    return {
        "rent": rent,
        "deposit": deposit,
        "penalty": penalty,
        "deposit_at_risk": deposit if deposit_flagged else 0,
        "repair_year_estimate": rent if repair_shift else 0,
        "total": at_risk,
        "currency_symbol": jur["currency_symbol"],
    }


def analyze(text: str, jurisdiction: str | dict = "kr", lang: str | None = None,
            segments: list[dict] | None = None) -> dict:
    """Full document analysis. Returns clauses, findings, scores, missing items."""
    jur = jurisdiction if isinstance(jurisdiction, dict) else J.get(jurisdiction)
    lang = lang or jur["lang"]
    if lang not in LANGS:
        lang = "en"

    clauses = segments if segments is not None else segment(text)
    findings = [classify_clause(c, jur, lang) for c in clauses]
    missing_items = _missing_protections(text or "", jur, lang)

    risk_points = sum(f.get("weight", 0) for f in findings) + sum(
        12 if m["severity"] == "high" else 6 for m in missing_items
    )
    import math

    risk = 100 - round(100 * math.exp(-risk_points / 90))
    risk = max(0, min(99, risk))
    counts = {
        "high": sum(1 for f in findings if f["status"] == "high"),
        "negotiable": sum(1 for f in findings if f["status"] == "negotiable"),
        "standard": sum(1 for f in findings if f["status"] == "standard"),
        "missing": len(missing_items),
    }
    facts = extract_facts(text or "", jur)
    exposure = _exposure(findings, facts, jur)

    return {
        "jurisdiction": {
            "id": jur["id"],
            "label": jur["label"],
            "label_local": jur["label_local"],
            "currency_symbol": jur["currency_symbol"],
            "instrument": jur["instrument"],
            "deposit_label": jur["deposit_label"],
        },
        "lang": lang,
        "clauses": [
            {
                "index": f["clause_index"],
                "heading": f["heading"],
                "text": f["text"],
                "status": f["status"],
                "status_label": f["status_label"],
                "rule_id": f["rule_id"],
                "title": f["title"],
                "highlights": f["highlights"],
                "start": f["start"],
                "end": f["end"],
                "confidence": f["confidence"],
            }
            for f in findings
        ],
        "findings": findings,
        "missing": missing_items,
        "score": {
            "risk": risk,
            "readiness": 100 - risk,
            "counts": counts,
            "clauses": len(findings),
            "negotiable_total": counts["high"] + counts["negotiable"],
        },
        "facts": facts,
        "exposure": exposure,
        "analysis_id": _analysis_id(jur["id"], text or ""),
    }


def _analysis_id(jid: str, text: str) -> str:
    import hashlib

    return hashlib.sha256((jid + "\x00" + (text or "")).encode("utf-8")).hexdigest()[:16]
