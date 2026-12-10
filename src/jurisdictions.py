"""Registry of jurisdiction presets."""

from __future__ import annotations

from .ladders import LADDERS, LOCALES, ladder
from .rules_jp import JP
from .rules_kr import KR
from .rules_uk import UK
from .rules_us_ca import CA
from .rules_us_nyc import NYC

JURISDICTIONS = {j["id"]: j for j in (NYC, CA, KR, UK, JP)}

ALIASES = {
    "nyc": "us-nyc",
    "new-york": "us-nyc",
    "us": "us-nyc",
    "usa": "us-nyc",
    "ca": "us-ca",
    "california": "us-ca",
    "los-angeles": "us-ca",
    "ko": "kr",
    "korea": "kr",
    "seoul": "kr",
    "uk": "uk-london",
    "london": "uk-london",
    "england": "uk-london",
    "jp": "jp-tokyo",
    "japan": "jp-tokyo",
    "tokyo": "jp-tokyo",
}


def get(jid: str | None) -> dict:
    """Resolve a preset id (or alias). Unknown ids raise KeyError."""
    if not jid:
        return JURISDICTIONS["kr"]
    key = jid.strip().lower()
    key = ALIASES.get(key, key)
    if key not in JURISDICTIONS:
        raise KeyError(f"unknown jurisdiction: {jid}")
    return JURISDICTIONS[key]


def maybe_get(jid: str | None) -> dict | None:
    try:
        return get(jid)
    except KeyError:
        return None


def term_ladder(jur: dict, term_key: str) -> dict:
    """Ladder for a term inside a jurisdiction, with its local overrides."""
    overrides = (jur.get("defaults") or {}).get(term_key) or {}
    return ladder(term_key, overrides)


def presets(lang: str = "en") -> list[dict]:
    out = []
    for jur in JURISDICTIONS.values():
        out.append(
            {
                "id": jur["id"],
                "label": jur["label"],
                "label_local": jur["label_local"],
                "country": jur["country"],
                "city": jur["city"],
                "lang": jur["lang"],
                "locale": jur["locale"],
                "currency": jur["currency"],
                "currency_symbol": jur["currency_symbol"],
                "instrument": jur["instrument"],
                "deposit_label": jur["deposit_label"],
                "sample": jur["sample"],
                "rules": len(jur["rules"]),
                "missing": len(jur["missing"]),
                "statutes": len(jur["statutes"]),
            }
        )
    return out


def statute(jur: dict, sid: str) -> dict:
    return jur["statutes"].get(sid, {"cite": sid, "plain": {"en": "", "ko": ""}, "url": ""})


__all__ = [
    "JURISDICTIONS",
    "ALIASES",
    "LADDERS",
    "LOCALES",
    "get",
    "maybe_get",
    "presets",
    "statute",
    "term_ladder",
]
