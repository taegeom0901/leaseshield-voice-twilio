"""Negotiation ladders for every negotiable number in a residential lease.

A ladder is the part of a negotiation a language model must never improvise:
the opening ask, the line we will settle on, and the point below which the
tenant is better off walking away.  Each ladder is anchored to the statute the
jurisdiction actually enforces, so the numbers move when the law moves.

`better` describes which direction helps the tenant:
    "lower"  -> a smaller number is better for the tenant (a repair deductible)
    "higher" -> a larger number is better for the tenant (days to return deposit)

Values are plain ints (or floats for percentages) in the unit given.
"""

from __future__ import annotations

LANGS = ("en", "ko", "ja", "es")

LOCALES = {
    "en": "en-US",
    "ko": "ko-KR",
    "ja": "ja-JP",
    "es": "es-ES",
}

LANGUAGE_NAMES = {
    "en": "English",
    "ko": "Korean",
    "ja": "Japanese",
    "es": "Spanish",
}


def L(en: str, ko: str, ja: str | None = None, es: str | None = None) -> dict:
    """Localized string. Missing languages stay None so callers can fall back
    to a term-level phrase instead of an English sentence in a Japanese call."""
    return {"en": en, "ko": ko, "ja": ja, "es": es}


LADDERS: dict[str, dict] = {
    "repair_deductible": {
        "unit": "money",
        "better": "lower",
        "anchor": 0,
        "target": 100,
        "walk_away": 250,
        "label": L(
            "the cap on what the tenant pays for repairs",
            "임차인이 부담하는 수리비 상한",
            "入居者が負担する修繕費の上限",
            "el límite de lo que paga el inquilino por reparaciones",
        ),
        "aliases": [
            "repair", "repairs", "fix", "plumbing", "boiler", "maintenance",
            "수리", "배관", "보일러", "누수", "하자", "보수",
            "修繕", "修理", "給湯", "配管", "原状",
            "reparaci", "fontaner", "caldera",
        ],
    },
    "deposit_return_days": {
        "unit": "days",
        "better": "lower",
        "anchor": 14,
        "target": 21,
        "walk_away": 30,
        "label": L(
            "the deadline for returning the deposit",
            "보증금 반환 기한",
            "敷金の返還期限",
            "el plazo para devolver el depósito",
        ),
        "aliases": [
            "deposit", "return", "refund", "itemiz", "security deposit",
            "보증금", "반환", "정산", "내역",
            "敷金", "返還", "精算", "明細",
            "depósito", "devoluci", "fianza",
        ],
    },
    "notice_days": {
        "unit": "days",
        "better": "lower",
        "anchor": 30,
        "target": 60,
        "walk_away": 90,
        "label": L(
            "the notice period to end the tenancy",
            "계약 해지 통보 기간",
            "解約の予告期間",
            "el preaviso para terminar el contrato",
        ),
        "aliases": [
            "notice", "terminate", "termination", "vacate", "move out", "break",
            "통보", "해지", "퇴거", "이사",
            "解約", "退去", "予告", "通知",
            "aviso", "terminar", "rescindir",
        ],
    },
    "penalty_months": {
        "unit": "months",
        "better": "lower",
        "anchor": 0,
        "target": 1,
        "walk_away": 1,
        "label": L(
            "the penalty for leaving early, in months of rent",
            "중도 해지 위약금(월세 개월 수)",
            "中途解約の違約金（賃料の月数）",
            "la penalización por salida anticipada, en mensualidades",
        ),
        "aliases": [
            "penalty", "fee", "liquidated", "forfeit", "break fee", "two months",
            "위약금", "몰취", "배상", "2개월",
            "違約金", "解約", "2ヶ月",
            "penalizaci", "indemnizaci",
        ],
    },
    "entry_notice_hours": {
        "unit": "hours",
        "better": "higher",
        "anchor": 48,
        "target": 24,
        "walk_away": 24,
        "label": L(
            "the notice before the landlord enters",
            "임대인의 출입 전 사전 통지 시간",
            "貸主が室内に入る前の事前通知",
            "el aviso antes de que entre el arrendador",
        ),
        "aliases": [
            "enter", "entry", "access", "inspect", "show", "notice",
            "출입", "점검", "방문", "열람",
            "立入", "立ち入り", "点検", "訪問",
            "entrar", "acceso", "inspecci",
        ],
    },
    "late_fee_pct": {
        "unit": "pct",
        "better": "lower",
        "anchor": 0,
        "target": 5,
        "walk_away": 5,
        "label": L(
            "the late fee, as a share of the monthly rent",
            "연체료(월세 대비 비율)",
            "遅延損害金（賃料に対する割合）",
            "el recargo por mora, como porcentaje de la renta",
        ),
        "aliases": [
            "late", "late fee", "delinquen", "overdue", "per day",
            "연체", "지연", "가산",
            "遅延", "延滞", "日割",
            "mora", "recargo", "retraso",
        ],
    },
    "deposit_months": {
        "unit": "months",
        "better": "lower",
        "anchor": 1,
        "target": 2,
        "walk_away": 2,
        "label": L(
            "the deposit, in months of rent",
            "보증금(월세 개월 수)",
            "敷金（賃料の月数）",
            "el depósito, en mensualidades",
        ),
        "aliases": [
            "deposit", "security deposit", "months", "non-refundable",
            "보증금", "개월분", "반환하지",
            "敷金", "ヶ月", "償却",
            "depósito", "mensualidades",
        ],
    },
    "restoration_months": {
        "unit": "months",
        "better": "lower",
        "anchor": 0,
        "target": 1,
        "walk_away": 1,
        "label": L(
            "the cap on move-out restoration charges, in months of rent",
            "퇴거 원상복구 비용 상한(월세 개월 수)",
            "退去時の原状回復費用の上限（賃料の月数）",
            "el límite de los cargos de restauración, en mensualidades",
        ),
        "aliases": [
            "restor", "redecora", "repaint", "carpet", "cleaning", "wear",
            "원상복구", "도배", "장판", "청소", "마모",
            "原状回復", "クロス", "張替", "クリーニング", "経年",
            "restaura", "pintura", "limpieza",
        ],
    },
    "consent_days": {
        "unit": "days",
        "better": "lower",
        "anchor": 14,
        "target": 30,
        "walk_away": 30,
        "label": L(
            "the deadline for written consent to a sublet",
            "전대·재임대 동의 회신 기한",
            "転貸の承諾を回答する期限",
            "el plazo para responder al subarriendo",
        ),
        "aliases": [
            "sublet", "assign", "consent", "lodger", "guest",
            "전대", "양도", "동의", "게스트",
            "転貸", "承諾", "同居",
            "subarriend", "cesión", "consentimiento",
        ],
    },
    "guest_nights": {
        "unit": "nights",
        "better": "higher",
        "anchor": 30,
        "target": 14,
        "walk_away": 7,
        "label": L(
            "how long a guest may stay",
            "손님이 머물 수 있는 기간",
            "来客の滞在可能日数",
            "cuánto puede quedarse un invitado",
        ),
        "aliases": [
            "guest", "nights", "consecutive", "visitor",
            "손님", "숙박", "게스트",
            "来客", "宿泊", "滞在",
            "invitad", "huésped", "noches",
        ],
    },
    "rent_increase_pct": {
        "unit": "pct",
        "better": "lower",
        "anchor": 0,
        "target": 5,
        "walk_away": 8,
        "label": L(
            "the yearly rent increase",
            "연간 임대료 인상률",
            "年間の賃料値上げ率",
            "la subida anual de la renta",
        ),
        "aliases": [
            "increase", "raise", "cpi", "anniversary", "escalat",
            "인상", "갱신", "시세",
            "値上げ", "更新", "増額",
            "subida", "aumento", "incremento",
        ],
    },
    "pet_deposit": {
        "unit": "money",
        "better": "lower",
        "anchor": 0,
        "target": 300,
        "walk_away": 500,
        "label": L(
            "the pet deposit",
            "반려동물 보증금",
            "ペットの敷金",
            "el depósito por mascota",
        ),
        "aliases": [
            "pet", "dog", "cat", "animal",
            "반려동물", "애완", "동물",
            "ペット", "動物",
            "mascota", "animal",
        ],
    },
    "deposit_scheme_days": {
        "unit": "days",
        "better": "lower",
        "anchor": 10,
        "target": 30,
        "walk_away": 30,
        "label": L(
            "the deadline to register the deposit with a protection scheme",
            "보증금 보호제도 등록 기한",
            "敷金保護制度への預託期限",
            "el plazo para depositar la fianza en un esquema de protección",
        ),
        "aliases": [
            "scheme", "tds", "dps", "mydeposits", "protect", "register",
            "보호", "등록", "예치",
            "供託", "保護", "預託",
            "esquema", "protecci", "registro",
        ],
    },
    "guarantee_fee_months": {
        "unit": "months",
        "better": "lower",
        "anchor": 0,
        "target": 1,
        "walk_away": 1,
        "label": L(
            "the guarantee-company fee, in months of rent",
            "보증회사 수수료(월세 개월 수)",
            "保証会社の保証料（賃料の月数）",
            "la comisión de la aseguradora, en mensualidades",
        ),
        "aliases": [
            "guarantee", "guarantor", "hoshou", "screening",
            "보증회사", "보증인", "수수료",
            "保証会社", "保証人", "保証料",
            "aval", "garantía", "comisión",
        ],
    },
    "renewal_fee_months": {
        "unit": "months",
        "better": "lower",
        "anchor": 0,
        "target": 1,
        "walk_away": 1,
        "label": L(
            "the renewal fee, in months of rent",
            "갱신 수수료(월세 개월 수)",
            "更新料（賃料の月数）",
            "la comisión de renovación, en mensualidades",
        ),
        "aliases": ["renewal", "更新", "갱신", "renovación"],
    },
    "safety_cert_days": {
        "unit": "days",
        "better": "lower",
        "anchor": 0,
        "target": 0,
        "walk_away": 7,
        "label": L(
            "the days allowed to produce safety certificates",
            "안전 인증서 제출 기한",
            "安全証明書の提出期限",
            "los días para entregar los certificados de seguridad",
        ),
        "aliases": [
            "gas safety", "epc", "eicr", "certificate", "cp12",
            "가스", "에너지", "전기안전", "인증",
            "ガス", "証明", "点検",
            "certificado", "gas", "seguridad",
        ],
    },
}


def ladder(term_key: str, overrides: dict | None = None) -> dict:
    """Return a copy of a ladder, with jurisdiction overrides applied."""
    if term_key not in LADDERS:
        raise KeyError(f"unknown ladder: {term_key}")
    base = {k: (dict(v) if isinstance(v, dict) else v) for k, v in LADDERS[term_key].items()}
    if overrides:
        base.update(overrides)
    return base


def describe(term_key: str, value, lang: str = "en", currency: str = "$") -> str:
    """Render a ladder value as a short noun phrase in the requested language."""
    term = LADDERS[term_key]
    unit = term["unit"]
    lang = lang if lang in LANGS else "en"
    if unit == "money":
        if currency == "₩" or (lang == "ko" and currency == "₩"):
            return f"{value:,.0f}원"
        if currency == "¥":
            return f"{value:,.0f}円"
        return f"{currency}{value:,.0f}"
    if unit == "days":
        return {
            "en": f"{value:g} days",
            "ko": f"{value:g}일",
            "ja": f"{value:g}日",
            "es": f"{value:g} días",
        }[lang]
    if unit == "hours":
        return {
            "en": f"{value:g} hours",
            "ko": f"{value:g}시간",
            "ja": f"{value:g}時間",
            "es": f"{value:g} horas",
        }[lang]
    if unit == "months":
        if value == 0 and term_key == "penalty_months":
            return {"en": "no penalty", "ko": "위약금 없음", "ja": "違約金なし", "es": "sin penalización"}[lang]
        if value == 0 and term_key == "restoration_months":
            return {"en": "no restoration charge", "ko": "원상복구 비용 없음", "ja": "原状回復費用なし", "es": "sin cargo de restauración"}[lang]
        if lang == "en":
            return f"{value:g} month" if value == 1 else f"{value:g} months"
        if lang == "ko":
            return f"{value:g}개월"
        if lang == "ja":
            return f"{value:g}か月"
        return f"{value:g} meses"
    if unit == "pct":
        return f"{value:g}%"
    if unit == "nights":
        return {
            "en": f"{value:g} nights",
            "ko": f"{value:g}박",
            "ja": f"{value:g}泊",
            "es": f"{value:g} noches",
        }[lang]
    return f"{value}"


def rank_with(term: dict, value) -> int:
    """Rank a value against a ladder that already carries its local numbers."""
    if value is None:
        return -1
    try:
        v = float(value)
    except (TypeError, ValueError):
        return -1
    anchor, target, walk = term["anchor"], term["target"], term["walk_away"]
    if term["better"] == "lower":
        if v <= anchor:
            return 2
        if v <= target:
            return 1
        if v <= walk:
            return 0
        return -1
    if v >= anchor:
        return 2
    if v >= target:
        return 1
    if v >= walk:
        return 0
    return -1


def rank(term_key: str, value) -> int:
    """Where an offered value sits on the ladder: 2 anchor-or-better, 1 acceptable,
    0 only just tolerable, -1 worse than our walk-away."""
    term = LADDERS[term_key]
    if value is None:
        return -1
    anchor, target, walk = term["anchor"], term["target"], term["walk_away"]
    try:
        v = float(value)
    except (TypeError, ValueError):
        return -1
    if term["better"] == "lower":
        if v <= anchor:
            return 2
        if v <= target:
            return 1
        if v <= walk:
            return 0
        return -1
    if v >= anchor:
        return 2
    if v >= target:
        return 1
    if v >= walk:
        return 0
    return -1


def ladder_summary(term_key: str, currency: str = "$", lang: str = "en") -> dict:
    term = LADDERS[term_key]
    return {
        "key": term_key,
        "unit": term["unit"],
        "better": term["better"],
        "label": term["label"].get(lang, term["label"]["en"]),
        "anchor": describe(term_key, term["anchor"], lang, currency),
        "target": describe(term_key, term["target"], lang, currency),
        "walk_away": describe(term_key, term["walk_away"], lang, currency),
    }
