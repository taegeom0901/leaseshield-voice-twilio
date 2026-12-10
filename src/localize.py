"""Language fallback for rule text.

Rules carry English and Korean prose.  Japanese and Spanish calls fall back to
the *term* the clause is about ("入居者が負担する修繕費の上限") rather than an
English sentence, which is what a caller would otherwise hear in the middle of
a Japanese conversation.
"""

from __future__ import annotations

from .ladders import LADDERS, LADDERS as _L


def pick(d: dict | None, lang: str) -> str:
    if not d:
        return ""
    return d.get(lang) or d.get("en") or d.get("ko") or ""


def rule_title(rule: dict, lang: str) -> str:
    direct = pick(rule.get("title"), lang)
    title = rule.get("title") or {}
    if title.get(lang):
        return direct
    if lang in ("ja", "es"):
        for key in rule.get("terms") or []:
            term = LADDERS.get(key)
            if term and term["label"].get(lang):
                return term["label"][lang]
    return direct


def rule_field(rule: dict, field: str, lang: str) -> str:
    return pick(rule.get(field), lang)


def find_rule(jur: dict, rule_id: str) -> dict | None:
    for rule in jur.get("rules", []):
        if rule["id"] == rule_id:
            return rule
    return None
