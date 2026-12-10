"""Jurisdiction presets: the statutes, the red-flag rules and the fix wording.

Everything here is reference material, not legal advice.  Each rule carries the
statute it leans on so a judge can check the claim, the phrase patterns that
identify the clause in a real contract, and the replacement wording that goes
into the addendum once the landlord agrees to a number.
"""

from __future__ import annotations

from .ladders import L

# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------


def rule(
    rid,
    severity,
    statute,
    title,
    risk,
    fix,
    patterns,
    terms=None,
    weight=None,
):
    return {
        "id": rid,
        "severity": severity,
        "weight": weight if weight is not None else (24 if severity == "high" else 10),
        "statute": statute,
        "title": title,
        "risk": risk,
        "fix": fix,
        "patterns": patterns,
        "terms": terms or [],
    }


def missing(mid, severity, statute, title, why, fix):
    return {
        "id": mid,
        "severity": severity,
        "statute": statute,
        "title": title,
        "why": why,
        "fix": fix,
    }


def statutes(items):
    return {k: v for k, v in items}


# --------------------------------------------------------------------------
# 1. New York City
# --------------------------------------------------------------------------

NYC = {
    "id": "us-nyc",
    "label": "New York City lease",
    "label_local": "뉴욕 · 유학생·주재원 월세",
    "country": "United States",
    "city": "New York City",
    "lang": "en",
    "locale": "en-US",
    "currency": "USD",
    "currency_symbol": "$",
    "instrument": "Residential Lease Agreement",
    "deposit_label": "Security Deposit",
    "sample": "us-nyc-studio",
    "statutes": {
        "rpl-235b": {
            "cite": "N.Y. Real Property Law § 235-b",
            "plain": L(
                "Warranty of habitability: the landlord must keep the apartment fit to live in; the tenant cannot waive it.",
                "주거적합성 보증: 임대인은 거주 가능한 상태를 유지할 의무가 있고, 임차인은 이를 포기할 수 없습니다.",
            ),
            "url": "https://www.nysenate.gov/legislation/laws/RPP/235-B",
        },
        "gol-7-103": {
            "cite": "N.Y. Gen. Oblig. Law § 7-103",
            "plain": L(
                "A security deposit may not exceed one month's rent.",
                "보증금은 월세 1개월분을 초과할 수 없습니다.",
            ),
            "url": "https://www.nysenate.gov/legislation/laws/GOB/7-103",
        },
        "gol-7-108": {
            "cite": "N.Y. Gen. Oblig. Law § 7-108",
            "plain": L(
                "The deposit must be returned with an itemized statement within 14 days of move-out.",
                "보증금은 퇴거 후 14일 이내에 항목별 내역서와 함께 반환되어야 합니다.",
            ),
            "url": "https://www.nysenate.gov/legislation/laws/GOB/7-108",
        },
        "rpl-226b": {
            "cite": "N.Y. Real Property Law § 226-b",
            "plain": L(
                "A sublet may not be refused unreasonably.",
                "전대는 합리적인 이유 없이 거절할 수 없습니다.",
            ),
            "url": "https://www.nysenate.gov/legislation/laws/RPP/226-B",
        },
        "gol-5-323": {
            "cite": "N.Y. Gen. Oblig. Law § 5-323",
            "plain": L(
                "A residential lease cannot exempt the landlord from liability for its own negligence.",
                "주거용 임대차에서 임대인은 자신의 과실에 대한 책임을 면제받을 수 없습니다.",
            ),
            "url": "https://www.nysenate.gov/legislation/laws/GOB/5-323",
        },
        "rpl-234": {
            "cite": "N.Y. Real Property Law § 234",
            "plain": L(
                "Attorney-fee clauses run both ways: the tenant can recover fees too.",
                "변호사비 조항은 쌍방에 적용되어 임차인도 변호사비를 청구할 수 있습니다.",
            ),
            "url": "https://www.nysenate.gov/legislation/laws/RPP/234",
        },
        "adm-27-2029": {
            "cite": "NYC Admin. Code § 27-2029",
            "plain": L(
                "Heat and hot water are the landlord's duty during the heating season.",
                "난방기간의 난방과 온수 공급은 임대인의 의무입니다.",
            ),
            "url": "https://www.nyc.gov/site/hpd/services-and-information/heat-hot-water.page",
        },
        "gol-7-107": {
            "cite": "N.Y. Gen. Oblig. Law § 7-107 (rent-regulated)",
            "plain": L(
                "Late charges in regulated units are capped at 5% of rent or $50.",
                "규제 대상 주택의 연체료는 월세의 5% 또는 50달러로 제한됩니다.",
            ),
            "url": "https://www.nysenate.gov/legislation/laws/GOB/7-107",
        },
        "lead-4852d": {
            "cite": "42 U.S.C. § 4852d (lead paint disclosure)",
            "plain": L(
                "Pre-1978 buildings need a lead-paint disclosure and pamphlet.",
                "1978년 이전 건물은 납페인트 고지서와 안내 책자를 제공해야 합니다.",
            ),
            "url": "https://www.epa.gov/lead/lead-disclosure-rule-section-1018-title-x",
        },
        "adm-bedbug": {
            "cite": "NYC Admin. Code § 27-2018.1",
            "plain": L(
                "Landlords must give an annual bedbug infestation history.",
                "임대인은 매년 빈대 발생 이력을 고지해야 합니다.",
            ),
            "url": "https://www.nyc.gov/site/hpd/services-and-information/bedbugs.page",
        },
        "rpap-711": {
            "cite": "RPAPL § 711",
            "plain": L(
                "Holdover rent is a penalty clause; courts test it for reasonableness.",
                "홀도버 배액 배상은 위약적 성격이어서 법원이 합리성을 심사합니다.",
            ),
            "url": "https://www.nysenate.gov/legislation/laws/RPA/711",
        },
    },
    "escalation": {
        "en": "If we cannot settle it here, the tenant can pursue an HPD complaint or an HP action in Housing Court.",
        "ko": "여기서 합의되지 않으면 임차인은 HPD 민원 또는 주택법원 HP 소송을 진행할 수 있습니다.",
        "ja": "ここで合意できない場合、借主はHPDへの申立てまたは住宅裁判所のHP訴訟を進めることができます。",
        "es": "Si no lo acordamos aquí, el inquilino puede acudir a una denuncia ante HPD o una acción HP en el tribunal de vivienda.",
    },
    "rules": [
        rule(
            "us-nyc.deposit-nonrefundable",
            "high",
            "gol-7-108",
            L("Security deposit is non-refundable and has no return deadline", "보증금 반환 불가·반환 기한 없음"),
            L(
                "New York law treats the deposit as the tenant's money: it must come back with an itemized statement within 14 days, and it may never exceed one month's rent. 'Non-refundable' language is unenforceable and usually signals a landlord who expects to keep it.",
                "뉴욕법상 보증금은 임차인의 돈입니다. 14일 이내 항목별 내역서와 함께 반환해야 하고, 1개월분을 넘을 수 없습니다. '반환 불가' 문구는 효력이 없으며, 보증금을 돌려주지 않을 의도로 읽힙니다.",
            ),
            L(
                "Landlord shall hold the security deposit of {deposit_months_phrase} in a separate account and return it with an itemized statement within {deposit_return_days} of the tenant vacating, less only documented damage beyond ordinary wear and tear.",
                "임대인은 보증금 {deposit_months_phrase}을 별도 계좌에 보관하고, 임차인 퇴거 후 {deposit_return_days}일 이내에 통상 마모를 초과하는 입증된 손해를 제외한 전액을 항목별 내역서와 함께 반환한다.",
            ),
            [
                r"non-?refundable",
                r"no (?:written )?itemi[sz]ation",
                r"no (?:deadline|return deadline)",
                r"forfeit(?:ed|ure)? (?:of )?(?:the )?(?:security )?deposit",
                r"보증금[^.]{0,20}(?:반환하지|몰수|반환받지)",
            ],
            ["deposit_months", "deposit_return_days"],
            weight=26,
        ),
        rule(
            "us-nyc.deposit-over-cap",
            "high",
            "gol-7-103",
            L("Deposit exceeds the one-month statutory cap", "보증금이 법정 1개월 상한 초과"),
            L(
                "In New York the deposit may not exceed one month's rent. A deposit above that is recoverable in court, and it is the first number to renegotiate.",
                "뉴욕에서 보증금은 월세 1개월분을 초과할 수 없습니다. 초과분은 소송으로 회수 가능하며, 가장 먼저 협상할 숫자입니다.",
            ),
            L(
                "The security deposit shall not exceed one month's rent ({deposit_months_phrase}).",
                "보증금은 월세 1개월분({deposit_months_phrase})을 초과하지 아니한다.",
            ),
            [
                r"(?:security )?deposit of [₩$£¥]",
                r"(?:two|three|four|2|3|4) months'? rent",
                r"deposit[^.]{0,40}(?:two|three|2|3) months",
            ],
            ["deposit_months"],
        ),
        rule(
            "us-nyc.repair-shift",
            "high",
            "rpl-235b",
            L("Every repair is pushed onto the tenant", "모든 수리비를 임차인에게 전가"),
            L(
                "Structure, plumbing, heating and appliances are the landlord's duty under the warranty of habitability. Shifting 'all repairs' to the tenant is the clause that costs international students the most, because a single boiler failure can exceed a month's rent.",
                "구조·배관·난방·설비는 주거적합성 보증에 따라 임대인의 의무입니다. '모든 수리'를 임차인에게 넘기는 조항은 유학생에게 가장 큰 비용 위험입니다. 보일러 한 번 고장으로 월세를 넘는 청구가 나옵니다.",
            ),
            L(
                "Landlord shall maintain the building systems and appliances in good repair. Tenant shall be responsible only for damage caused by Tenant's negligence, and not more than {repair_deductible} per incident.",
                "임대인은 건물 설비와 가전을 정상 상태로 유지·수선한다. 임차인은 자신의 과실로 인한 손해만 부담하며, 그 상한은 회당 {repair_deductible}이다.",
            ),
            [
                r"(?:all|every|any) repairs?[^.]{0,60}(?:tenant|lessee)",
                r"tenant shall be responsible for all repairs",
                r"responsible for all (?:minor and )?major repairs",
                r"including plumbing, heating and appliances",
                r"수리비[^.]{0,30}전액 부담",
            ],
            ["repair_deductible"],
            weight=27,
        ),
        rule(
            "us-nyc.habitability-waiver",
            "high",
            "rpl-235b",
            L("'As is' waiver of habitability", "거주적합성 포기('as is') 조항"),
            L(
                "A tenant cannot waive the warranty of habitability in New York, so the clause is void — but it tells you the landlord will not fix heat, water or mould without pressure. Keep the repair obligation on paper before signing.",
                "뉴욕에서 임차인은 주거적합성 보증을 포기할 수 없으므로 이 조항은 무효입니다. 다만 임대인이 난방·온수·곰팡이를 스스로 고치지 않을 것임을 보여줍니다. 서명 전에 수선 의무를 문서로 남겨야 합니다.",
            ),
            L(
                "Tenant accepts the apartment in its present condition, except that Landlord warrants it is fit for human habitation under Real Property Law § 235-b and will cure any condition that is not within {repair_deductible_cure} days of written notice.",
                "임차인은 현 상태로 임차하되, 임대인은 주택임대차법 §235-b에 따른 거주적합성을 보증하고 서면 통지 후 합리적 기간 내에 하자를 치유한다.",
            ),
            [r"as is", r"waives? (?:any )?(?:claim|the implied warranty)", r"not habitable"],
            ["repair_deductible"],
        ),
        rule(
            "us-nyc.entry-no-notice",
            "negotiable",
            "rpl-235b",
            L("Landlord may enter at any time without notice", "사전 통지 없는 임대인 출입"),
            L(
                "New York does not set a single entry statute for all units, but 'any time without notice' goes beyond what courts accept for a residential tenant's quiet enjoyment. 24 hours' written notice, emergencies excepted, is the market standard.",
                "뉴욕에 모든 주택에 적용되는 단일 출입 조항은 없지만, '언제든 통지 없이'는 주거의 평온을 침해하는 수준입니다. 긴급 상황을 제외하고 24시간 전 서면 통지가 시장 표준입니다.",
            ),
            L(
                "Landlord may enter only after at least {entry_notice_hours} written notice, except in an emergency, and only between 9 a.m. and 6 p.m. on weekdays.",
                "임대인은 긴급 상황을 제외하고 최소 {entry_notice_hours}시간 전 서면 통지 후 평일 오전 9시~오후 6시에만 출입할 수 있다.",
            ),
            [r"enter[^.]{0,40}without (?:prior )?notice", r"at any time[^.]{0,30}enter", r"사전 통지 없이[^.]{0,20}출입"],
            ["entry_notice_hours"],
        ),
        rule(
            "us-nyc.early-termination",
            "high",
            "rpap-711",
            L("90-day notice plus a two-month penalty to leave", "90일 통보 + 2개월 위약금"),
            L(
                "A 90-day notice period plus two months' rent is roughly a four-month exit cost on a twelve-month lease. New York courts reduce penalties that are disproportionate to actual loss, and a 30–60 day notice with no penalty is normal for a student lease.",
                "90일 통보에 위약금 2개월이면 12개월 계약에서 약 4개월분의 퇴거 비용이 됩니다. 뉴욕 법원은 실제 손해에 비해 과도한 위약금을 감액하며, 유학생 계약에서는 30~60일 통보·위약금 없음이 일반적입니다.",
            ),
            L(
                "Tenant may terminate on {notice_days} written notice. If Tenant leaves before the first six months, the penalty shall not exceed {penalty_months}. No penalty applies after month six.",
                "임차인은 {notice_days}일 전 서면 통지로 해지할 수 있다. 최초 6개월 이전 퇴거 시 위약금은 {penalty_months}을 초과하지 아니하며, 6개월 경과 후에는 위약금이 없다.",
            ),
            [r"90 days[^.]{0,40}(?:notice|terminate)", r"penalty equal to two months", r"two months' rent[^.]{0,30}penalty"],
            ["notice_days", "penalty_months"],
            weight=25,
        ),
        rule(
            "us-nyc.liability-waiver",
            "high",
            "gol-5-323",
            L("Landlord waives all liability, including for its own negligence", "임대인 과실까지 면책"),
            L(
                "In a residential lease, New York voids clauses that exempt the landlord from liability for its own negligence. The clause is unenforceable, but it also removes any incentive to fix the loose railing or the leaking ceiling.",
                "주거용 임대차에서 뉴욕은 임대인의 과실 책임을 면제하는 조항을 무효로 합니다. 효력은 없지만, 난간이나 천장 누수 같은 하자를 고칠 유인을 없앱니다.",
            ),
            L(
                "Landlord remains liable for injury or damage caused by Landlord's negligence or by a condition Landlord had notice of and failed to repair. Tenant's renters insurance covers Tenant's own property.",
                "임대인은 자신의 과실 또는 통지를 받고도 수선하지 않은 하자로 인한 손해에 대하여 책임을 진다. 임차인의 가재도구는 임차인의 임차인보험으로 보상한다.",
            ),
            [r"not be liable for any", r"waives? all claims", r"whether caused by landlord'?s negligence"],
            [],
            weight=26,
        ),
        rule(
            "us-nyc.attorney-fees",
            "negotiable",
            "rpl-234",
            L("One-sided attorney fees", "임차인만 변호사비 부담"),
            L(
                "Under Real Property Law § 234 a lease that gives fees to the landlord gives the same right to the tenant. A one-sided clause is a red flag about how disputes will be handled, and a reciprocal clause costs the landlord nothing to concede.",
                "뉴욕 부동산법 §234에 따라 임대인에게 변호사비를 주는 조항은 임차인에게도 같은 권리를 줍니다. 일방적 조항은 분쟁 대응 방식을 보여주며, 상호 조항은 임대인에게 비용이 들지 않아 양보받기 쉽습니다.",
            ),
            L(
                "In any dispute arising from this lease, the prevailing party shall recover reasonable attorney fees and costs.",
                "이 계약으로 인한 분쟁에서 승소한 당사자는 합리적인 변호사비와 비용을 상대방에게 청구할 수 있다.",
            ),
            [r"tenant shall pay landlord'?s[^.]{0,40}(?:attorney|legal)", r"attorney fees[^.]{0,30}tenant shall pay"],
            [],
        ),
        rule(
            "us-nyc.sublet-ban",
            "negotiable",
            "rpl-226b",
            L("Absolute ban on subletting", "전대 절대 금지"),
            L(
                "New York tenants have a statutory right to sublet with consent that cannot be unreasonably withheld. Students who go home for a semester rely on this. Replace 'never' with a 30-day consent standard.",
                "뉴욕 임차인은 합리적 이유 없이 거절될 수 없는 동의를 조건으로 전대할 권리가 있습니다. 방학에 귀국하는 유학생에게 중요한 권리입니다. '절대 금지'를 30일 내 회신 기준으로 바꾸세요.",
            ),
            L(
                "Tenant may sublet or assign with Landlord's prior written consent, which shall not be unreasonably withheld and shall be answered within {consent_days}.",
                "임차인은 임대인의 사전 서면 동의를 받아 전대 또는 양도할 수 있으며, 임대인은 합리적 이유 없이 거절할 수 없고 {consent_days}일 내에 회신한다.",
            ),
            [r"may not sublet[^.]{0,40}(?:any circumstances|under any)", r"sublet(?:ting)? (?:is )?strictly prohibited"],
            ["consent_days", "guest_nights"],
        ),
        rule(
            "us-nyc.guest-limit",
            "negotiable",
            "rpl-235b",
            L("Guests limited to three nights", "손님 3박 제한"),
            L(
                "A three-night guest limit is unreasonably tight for family visits and is used as a pretext for termination. Most New York leases allow 14–30 consecutive days before a guest becomes an occupant.",
                "3박 제한은 가족 방문에도 지나치게 좁고 해지의 구실로 쓰입니다. 대부분의 뉴욕 계약은 14~30일 연속 체류까지 손님으로 봅니다.",
            ),
            L(
                "A guest may stay up to {guest_nights} consecutively without Landlord's consent; longer stays require notice, and no additional rent applies.",
                "손님은 임대인의 동의 없이 최대 {guest_nights}박까지 머무를 수 있으며, 그 이상은 통지만 하면 되고 추가 차임은 없다.",
            ),
            [r"guest staying more than (?:three|3) (?:consecutive )?nights", r"guests?[^.]{0,30}(?:three|3) nights"],
            ["guest_nights"],
        ),
        rule(
            "us-nyc.late-fee",
            "negotiable",
            "gol-7-107",
            L("Late fee of $150 after two days", "이틀 지연에 150달러 연체료"),
            L(
                "$150 after two days is 5.3% of this rent and hits before any grace period. Regulated units cap late charges at 5% or $50, and a one-time fee after a five-day grace period is the fair standard.",
                "이틀 지연에 150달러는 월세의 5.3%로 유예기간도 없습니다. 규제 주택은 5% 또는 50달러가 상한이며, 5일 유예 후 1회 부과가 공정한 기준입니다.",
            ),
            L(
                "A one-time late fee of {late_fee_pct} of the monthly rent applies only if rent is more than five days late.",
                "월세가 5일 이상 연체된 경우에만 월세의 {late_fee_pct}에 해당하는 연체료를 1회 부과한다.",
            ),
            [r"late (?:charge|fee) of \$", r"if rent is not received within (?:two|2) days"],
            ["late_fee_pct"],
        ),
        rule(
            "us-nyc.holdover-double",
            "negotiable",
            "rpap-711",
            L("Double rent for holdover", "홀도버 시 배액 임대료"),
            L(
                "Double rent for a holdover is a penalty, not a rent. Courts require it to be reasonable and give notice first, and a tenant stuck waiting for a deposit refund can trip it accidentally.",
                "홀도버 배액 임대료는 임대료가 아니라 위약금입니다. 법원은 합리성과 사전 통지를 요구하며, 보증금 반환을 기다리던 임차인이 실수로 걸리기 쉽습니다.",
            ),
            L(
                "If Tenant remains after expiration with Landlord's written consent, rent continues at the monthly rate. Holdover rent of 150% applies only after a written notice to vacate.",
                "임대인의 서면 동의로 기간 만료 후 거주하는 경우 월 임대료가 계속 적용된다. 150%의 홀도버 임대료는 퇴거 통지를 받은 이후에만 적용된다.",
            ),
            [r"double rent", r"holdover[^.]{0,40}(?:double|200%)"],
            [],
        ),
        rule(
            "us-nyc.pet-ban",
            "negotiable",
            "gol-5-323",
            L("No pets, immediate termination", "반려동물 금지·즉시 해지"),
            L(
                "An absolute pet ban with immediate termination is a termination lever, not a house rule. A cure period and a refundable pet deposit keep the rule enforceable without costing the tenant the apartment.",
                "즉시 해지가 붙은 절대적 반려동물 금지는 가사 규칙이 아니라 해지 수단입니다. 시정 기간과 반환 가능한 보증금을 두면 규칙은 지켜지면서 임차인이 집을 잃지 않습니다.",
            ),
            L(
                "Pets are allowed with Landlord's written consent and a refundable pet deposit of {pet_deposit}. A violation triggers a 14-day cure period before any termination.",
                "반려동물은 임대인의 서면 동의와 {pet_deposit}의 반환 가능한 보증금으로 사육할 수 있다. 위반 시 해지 전 14일의 시정 기간을 둔다.",
            ),
            [r"no pets of any kind", r"terminate[^.]{0,30}immediately[^.]{0,30}pet"],
            ["pet_deposit"],
        ),
        rule(
            "us-nyc.rent-increase-anytime",
            "negotiable",
            "rpl-235b",
            L("Rent may rise at any time on 30 days' notice", "언제든 30일 통보로 임대료 인상"),
            L(
                "During a fixed term the rent cannot change; the clause only matters at renewal, where it removes any ceiling. Cap the renewal increase and give 60 days' notice so a student's second year is predictable.",
                "기간 중에는 임대료를 바꿀 수 없고, 이 조항은 갱신 시 상한을 없앱니다. 갱신 인상률 상한과 60일 통지를 정하면 유학생의 2년차 예산이 예측 가능해집니다.",
            ),
            L(
                "Rent is fixed for the term. At renewal, rent may increase by no more than {rent_increase_pct} with 60 days' written notice.",
                "임대료는 계약기간 중 고정된다. 갱신 시 인상률은 60일 전 서면 통지로 {rent_increase_pct}를 초과할 수 없다.",
            ),
            [r"increase rent at any time", r"upon (?:thirty|30) \(?30\)? days'? notice[^.]{0,20}increase"],
            ["rent_increase_pct"],
        ),
    ],
    "missing": [
        missing(
            "us-nyc.lead",
            "high",
            "lead-4852d",
            L("No lead-paint disclosure", "납페인트 고지서 없음"),
            L("Buildings built before 1978 must disclose known lead paint; without it the tenant has no record of a hazard that affects children.", "1978년 이전 건물은 납페인트 고지가 필수입니다. 없으면 아동 건강에 영향을 주는 위험의 기록이 남지 않습니다."),
            L("Add the EPA lead-paint disclosure and pamphlet, signed by both parties.", "EPA 납페인트 고지서와 안내 책자를 첨부하고 쌍방 서명한다."),
        ),
        missing(
            "us-nyc.bedbug",
            "negotiable",
            "adm-bedbug",
            L("No bedbug infestation history", "빈대 발생 이력 없음"),
            L("New York landlords must give a one-year bedbug history; missing it usually means it was never prepared.", "뉴욕 임대인은 1년 빈대 이력을 제공해야 합니다. 없다는 것은 준비된 적이 없다는 뜻입니다."),
            L("Attach the annual bedbug disclosure with the filing date.", "연간 빈대 고지서를 신고일과 함께 첨부한다."),
        ),
        missing(
            "us-nyc.deposit-receipt",
            "negotiable",
            "gol-7-103",
            L("No deposit receipt or bank details", "보증금 영수증·예치 계좌 없음"),
            L("Without a receipt and the bank where the deposit is held, proving the deposit exists is the tenant's burden later.", "영수증과 예치 은행이 없으면 나중에 보증금 존재를 임차인이 입증해야 합니다."),
            L("Landlord issues a receipt naming the bank and account holding the deposit.", "임대인은 보증금을 예치한 은행과 계좌를 명시한 영수증을 발급한다."),
        ),
    ],
    "defaults": {
        "repair_deductible": {"anchor": 0, "target": 100, "walk_away": 250},
        "deposit_return_days": {"anchor": 14, "target": 14, "walk_away": 30},
        "notice_days": {"anchor": 30, "target": 60, "walk_away": 90},
        "penalty_months": {"anchor": 0, "target": 1, "walk_away": 1},
        "entry_notice_hours": {"anchor": 48, "target": 24, "walk_away": 24},
        "late_fee_pct": {"anchor": 0, "target": 5, "walk_away": 5},
        "deposit_months": {"anchor": 1, "target": 1, "walk_away": 2},
        "consent_days": {"anchor": 14, "target": 30, "walk_away": 30},
        "guest_nights": {"anchor": 30, "target": 14, "walk_away": 7},
        "rent_increase_pct": {"anchor": 0, "target": 5, "walk_away": 8},
        "pet_deposit": {"anchor": 0, "target": 300, "walk_away": 500},
    },
}
