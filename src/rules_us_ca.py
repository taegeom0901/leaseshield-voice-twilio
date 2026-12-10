"""California (Los Angeles) residential lease rules."""

from __future__ import annotations

from .rules_common import L, missing, rule

CA = {
    "id": "us-ca",
    "label": "California lease",
    "label_local": "캘리포니아 · LA 월세",
    "country": "United States",
    "city": "Los Angeles",
    "lang": "en",
    "locale": "en-US",
    "currency": "USD",
    "currency_symbol": "$",
    "instrument": "Residential Lease",
    "deposit_label": "Security Deposit",
    "sample": "us-ca-shared",
    "statutes": {
        "civ-1950-5": {
            "cite": "Cal. Civ. Code § 1950.5",
            "plain": L(
                "Deposit capped at two months' rent (unfurnished), refundable within 21 days with an itemized statement; ordinary wear and tear cannot be charged.",
                "보증금은 비가구 주택 기준 2개월분이 상한이며, 21일 이내 항목별 내역서와 함께 반환해야 합니다. 통상 마모는 청구할 수 없습니다.",
            ),
            "url": "https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?sectionNum=1950.5&lawCode=CIV",
        },
        "civ-1941-1": {
            "cite": "Cal. Civ. Code § 1941.1",
            "plain": L(
                "Defines habitable housing: plumbing, hot water, heating, weatherproofing, no mould or vermin.",
                "주거적합성 기준: 배관·온수·난방·방수, 곰팡이·해충 없음.",
            ),
            "url": "https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?sectionNum=1941.1&lawCode=CIV",
        },
        "civ-1954": {
            "cite": "Cal. Civ. Code § 1954",
            "plain": L(
                "Landlord may enter only with 24 hours' written notice (except emergencies), during normal hours.",
                "임대인은 긴급 상황을 제외하고 24시간 전 서면 통지 후 정상 시간대에만 출입할 수 있습니다.",
            ),
            "url": "https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?sectionNum=1954&lawCode=CIV",
        },
        "civ-1671": {
            "cite": "Cal. Civ. Code § 1671",
            "plain": L(
                "Liquidated damages must be a reasonable estimate of actual loss; punitive penalties are void.",
                "위약금은 실제 손해의 합리적 추정이어야 하며, 징벌적 성격은 무효입니다.",
            ),
            "url": "https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?sectionNum=1671&lawCode=CIV",
        },
        "civ-1717": {
            "cite": "Cal. Civ. Code § 1717",
            "plain": L(
                "An attorney-fee clause is reciprocal: whoever wins recovers fees.",
                "변호사비 조항은 상호적이어서 승소자가 회수합니다.",
            ),
            "url": "https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?sectionNum=1717&lawCode=CIV",
        },
        "civ-1947-12": {
            "cite": "Cal. Civ. Code § 1947.12 (AB 1482)",
            "plain": L(
                "Statewide rent cap for covered units: 5% plus regional CPI, never more than 10% in a year.",
                "적용 대상 주택의 임대료 상한: 5% + 지역 CPI, 연 10% 초과 불가.",
            ),
            "url": "https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?sectionNum=1947.12&lawCode=CIV",
        },
        "civ-1995-230": {
            "cite": "Cal. Civ. Code § 1995.230",
            "plain": L(
                "A restriction on transfer must be reasonable; an absolute ban is not.",
                "양도 제한은 합리적이어야 하며 절대 금지는 허용되지 않습니다.",
            ),
            "url": "https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?sectionNum=1995.230&lawCode=CIV",
        },
        "hsc-17920-3": {
            "cite": "Cal. Health & Safety Code § 17920.3",
            "plain": L(
                "Dampness, mould and vermin make a dwelling substandard — a notice to repair, not a waiver.",
                "습기·곰팡이·해충은 주택을 '기준 미달'로 만듭니다. 면책이 아니라 수선 사유입니다.",
            ),
            "url": "https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?sectionNum=17920.3&lawCode=HSC",
        },
        "hsc-13113-8": {
            "cite": "Cal. Health & Safety Code § 13113.8",
            "plain": L(
                "Smoke detectors are required in every dwelling and the landlord must maintain them.",
                "모든 주택에 화재경보기가 필요하며 임대인이 유지해야 합니다.",
            ),
            "url": "https://leginfo.legislature.ca.gov/faces/codes_displaySection.xhtml?sectionNum=13113.8&lawCode=HSC",
        },
    },
    "escalation": {
        "en": "If we cannot settle it here, the tenant can pursue a repair-and-deduct notice under Civil Code § 1953 or a petition to the local rent board.",
        "ko": "여기서 합의되지 않으면 임차인은 민법 §1953의 수선 후 공제 통지 또는 임대료위원회 청구을 진행할 수 있습니다.",
        "ja": "ここで合意できない場合、借主は民法§1953の修繕・控除通知または家賃委員会への申立てを進めることができます。",
        "es": "Si no lo acordamos aquí, el inquilino puede acudir a un aviso de reparar y deducir del artículo 1953 o una petición a la junta de alquileres.",
    },
    "rules": [
        rule(
            "us-ca.deposit-over-cap",
            "high",
            "civ-1950-5",
            L("Deposit is three months' rent and non-refundable", "보증금 3개월분 + 반환 불가"),
            L(
                "Two months is the statutory ceiling for an unfurnished unit, the deposit stays the tenant's money, and 21 days is the refund deadline. 'Non-refundable' plus 60 days plus three months' rent is three separate breaches in one clause.",
                "비가구 주택의 법정 상한은 2개월분이고, 보증금은 임차인의 돈이며, 반환 기한은 21일입니다. '반환 불가'에 60일, 3개월분은 한 조항에 세 가지 위반이 겹친 것입니다.",
            ),
            L(
                "Security deposit shall not exceed {deposit_months_phrase} and shall be returned with an itemized statement and receipts within {deposit_return_days} of move-out, less documented damage beyond ordinary wear and tear.",
                "보증금은 {deposit_months_phrase}을 초과하지 아니하며, 퇴거 후 {deposit_return_days}일 이내에 통상 마모를 초과하는 입증된 손해를 제외하고 항목별 내역서·영수증과 함께 반환한다.",
            ),
            [r"non-?refundable", r"three months' rent", r"within (?:sixty|60) days of move-out"],
            ["deposit_months", "deposit_return_days"],
            weight=27,
        ),
        rule(
            "us-ca.habitability-waiver",
            "high",
            "civ-1941-1",
            L("Waiver of the warranty of habitability", "주거적합성 보증 포기"),
            L(
                "California does not let a tenant waive habitability. A clause that says so is void but reveals that mould, heat or plumbing complaints will be answered with the clause itself.",
                "캘리포니아에서는 주거적합성을 포기할 수 없습니다. 이런 조항은 무효이지만, 곰팡이·난방·배관 문제를 이 조항으로 막겠다는 뜻입니다.",
            ),
            L(
                "Landlord warrants the unit is habitable under Civil Code § 1941.1 and will repair any condition reported in writing within 30 days (24 hours for heat, water or sewage).",
                "임대인은 민법 §1941.1에 따른 거주적합성을 보증하고, 서면 통지된 하자를 30일 내(난방·급수·하수는 24시간 내) 수선한다.",
            ),
            [r"as is", r"waives? the implied warranty", r"not habitable"],
            [],
        ),
        rule(
            "us-ca.repair-shift",
            "high",
            "civ-1941-1",
            L("Tenant pays for all repairs including plumbing and electrical", "배관·전기 포함 모든 수리비 임차인 부담"),
            L(
                "Plumbing, electrical and heating are habitability items, not tenant maintenance. A $400 drain repair is the tenant's problem only if the tenant caused it.",
                "배관·전기·난방은 임차인 관리 항목이 아니라 주거적합성 항목입니다. 배관 400달러 수리는 임차인이 원인을 제공한 경우에만 임차인 부담입니다.",
            ),
            L(
                "Landlord shall repair and maintain plumbing, electrical, heating and appliances. Tenant pays only for damage caused by Tenant's negligence, capped at {repair_deductible} per incident.",
                "임대인은 배관·전기·난방·가전을 수선·유지한다. 임차인은 자신의 과실로 인한 손해만 회당 {repair_deductible}까지 부담한다.",
            ),
            [
                r"responsible for all repairs[^.]{0,80}(?:plumbing|electrical)",
                r"including plumbing, electrical, heating",
                r"tenant is responsible for all (?:minor and )?major repairs",
            ],
            ["repair_deductible"],
            weight=26,
        ),
        rule(
            "us-ca.entry-no-notice",
            "negotiable",
            "civ-1954",
            L("Entry at any time without notice", "통지 없는 상시 출입"),
            L(
                "Section 1954 requires 24 hours' written notice and normal hours, with narrow exceptions. 'Any time without notice' is unenforceable and makes the unit feel unsecured.",
                "§1954는 예외를 좁게 정하고 24시간 전 서면 통지와 정상 시간대를 요구합니다. '언제든 통지 없이'는 무효이며 거주 안정성을 해칩니다.",
            ),
            L(
                "Landlord may enter only with {entry_notice_hours} written notice, between 8 a.m. and 6 p.m., except for an emergency or with Tenant's consent.",
                "임대인은 긴급 상황이나 임차인 동의가 없는 한 {entry_notice_hours}시간 전 서면 통지 후 오전 8시~오후 6시에만 출입한다.",
            ),
            [r"enter the unit at any time", r"without notice to inspect"],
            ["entry_notice_hours"],
        ),
        rule(
            "us-ca.wear-and-tear",
            "high",
            "civ-1950-5",
            L("Tenant pays for carpet and repainting including ordinary wear", "통상 마모까지 도배·카펫 비용 부담"),
            L(
                "Ordinary wear and tear cannot be deducted in California, and repainting or carpet replacement must be prorated by useful life. A two-year tenant paying for a full repaint is paying for the landlord's depreciation.",
                "캘리포니아에서는 통상 마모를 공제할 수 없고, 도배·카펫 교체는 내용연수에 따라 안분해야 합니다. 2년 거주 임차인이 전체 도배비를 내는 것은 임대인의 감가상각을 대신 내는 것입니다.",
            ),
            L(
                "Tenant is responsible only for damage beyond ordinary wear and tear; repainting and carpet replacement are prorated by the useful life of the item.",
                "임차인은 통상 마모를 초과하는 손해만 부담하며, 도배·카펫 교체비는 내용연수에 따라 안분한다.",
            ),
            [r"ordinary wear and tear[^.]{0,60}(?:pay|replace|in addition)", r"replacement of carpet and (?:full )?repainting"],
            ["restoration_months"],
            weight=25,
        ),
        rule(
            "us-ca.late-fee",
            "negotiable",
            "civ-1671",
            L("$200 late fee plus $25 a day", "연체료 200달러 + 일 25달러"),
            L(
                "$200 on day two plus $25 a day reaches $950 a month, which is a penalty rather than an estimate of loss, and California courts strike those. A single fee of 5% after a five-day grace period is defensible.",
                "이틀째 200달러에 하루 25달러면 한 달 950달러로, 손해 추정이 아닌 위약금이며 법원은 이를 배척합니다. 5일 유예 후 5% 1회 부과가 방어 가능합니다.",
            ),
            L(
                "A one-time late fee of {late_fee_pct} of rent applies only after a five-day grace period. No per-day charges.",
                "5일 유예 후 1회에 한하여 월세의 {late_fee_pct}를 연체료로 부과하며, 일할 부과는 하지 않는다.",
            ),
            [r"late fee of \$", r"per (?:additional )?day", r"\$\d+ for each additional day"],
            ["late_fee_pct"],
        ),
        rule(
            "us-ca.rent-increase",
            "negotiable",
            "civ-1947-12",
            L("Rent may rise by any amount on 30 days' notice", "30일 통보로 임의 인상"),
            L(
                "Covered units fall under the statewide cap (5% plus CPI, max 10%), and a fixed term cannot be raised mid-term at all. The clause asks for more than the law allows.",
                "적용 대상 주택은 주 전체 상한(5% + CPI, 최대 10%)의 적용을 받고, 고정 기간 중에는 인상 자체가 불가합니다. 법이 허용하는 범위를 넘는 조항입니다.",
            ),
            L(
                "Rent is fixed for the term. Any renewal increase follows the cap in Civil Code § 1947.12 and requires 60 days' written notice.",
                "임대료는 계약기간 중 고정된다. 갱신 인상은 민법 §1947.12의 상한을 따르며 60일 전 서면 통지가 필요하다.",
            ),
            [r"increase rent by any amount", r"any amount with (?:thirty|30) days"],
            ["rent_increase_pct"],
        ),
        rule(
            "us-ca.attorney-fees",
            "negotiable",
            "civ-1717",
            L("One-sided attorney fees", "임차인만 변호사비 부담"),
            L(
                "Section 1717 makes a fee clause reciprocal whoever wrote it, so the landlord gives nothing away by agreeing to a mutual clause — which makes it a clean test of good faith.",
                "§1717은 누가 작성했든 변호사비 조항을 상호적으로 만듭니다. 상호 조항에 동의해도 임대인은 잃는 것이 없으므로, 선의를 확인하는 간단한 시험대입니다.",
            ),
            L(
                "In any action arising from this lease, the prevailing party recovers reasonable attorney fees and costs.",
                "이 계약으로 인한 소송에서 승소한 당사자는 합리적인 변호사비와 비용을 회수한다.",
            ),
            [r"tenant shall pay landlord'?s attorney fees"],
            [],
        ),
        rule(
            "us-ca.sublet-ban",
            "negotiable",
            "civ-1995-230",
            L("Absolute ban on subletting", "전대 절대 금지"),
            L(
                "A transfer restriction must be reasonable; an absolute ban is not, and a shared lease often needs one roommate replaced mid-term. A 30-day consent standard protects both sides.",
                "양도 제한은 합리적이어야 하며 절대 금지는 허용되지 않습니다. 공동 계약에서는 중도에 한 명이 나가는 일이 흔합니다. 30일 회신 기준이 양측을 보호합니다.",
            ),
            L(
                "Tenant may sublet or replace a co-tenant with Landlord's written consent, not to be unreasonably withheld, answered within {consent_days}.",
                "임차인은 임대인의 서면 동의로 전대하거나 공동임차인을 교체할 수 있으며, 임대인은 합리적 이유 없이 거절할 수 없고 {consent_days}일 내 회신한다.",
            ),
            [r"may not sublet[^.]{0,40}(?:any circumstances|under any)", r"may not sublet or assign"],
            ["consent_days"],
        ),
        rule(
            "us-ca.mold-waiver",
            "high",
            "hsc-17920-3",
            L("Tenant waives all mould claims", "곰팡이 관련 일체 권리 포기"),
            L(
                "Mould and dampness make a unit substandard; a blanket waiver cannot shift that duty, and it is the clause that leaves an asthmatic tenant with no remedy.",
                "곰팡이와 습기는 주택을 기준 미달로 만듭니다. 포괄적 면책으로 의무를 넘길 수 없고, 천식이 있는 임차인에게 구제 수단을 없애는 조항입니다.",
            ),
            L(
                "Landlord shall investigate and remediate mould or dampness reported in writing within 14 days, and the tenant's report is not a waiver of any right.",
                "임대인은 서면으로 보고된 곰팡이·습기를 14일 내 조사·제거하며, 임차인의 보고는 권리 포기가 아니다.",
            ),
            [r"may contain mold", r"waives all claims relating"],
            [],
            weight=25,
        ),
        rule(
            "us-ca.pet-termination",
            "negotiable",
            "civ-1671",
            L("No pets, immediate termination", "반려동물 금지·즉시 해지"),
            L(
                "An immediate-termination pet rule turns a minor breach into losing the home and the deposit. A cure period and a refundable deposit are the fair version.",
                "즉시 해지 조항은 사소한 위반을 집과 보증금 상실로 만듭니다. 시정 기간과 반환 가능한 보증금이 공정한 형태입니다.",
            ),
            L(
                "Pets are permitted with written consent and a refundable pet deposit of {pet_deposit}; any breach carries a 14-day cure period.",
                "반려동물은 서면 동의와 {pet_deposit}의 반환 가능한 보증금으로 허용되며, 위반 시 14일의 시정 기간을 둔다.",
            ),
            [r"no pets", r"terminate immediately upon discovery of a pet"],
            ["pet_deposit"],
        ),
    ],
    "missing": [
        missing(
            "us-ca.deposit-itemization",
            "high",
            "civ-1950-5",
            L("No 21-day itemized refund with receipts", "21일 내 내역서·영수증 반환 조항 없음"),
            L("Without the statutory 21-day itemization the tenant has no paper trail, and deductions become the landlord's word.", "법정 21일 내역서가 없으면 임차인에게 기록이 남지 않고 공제는 임대인 주장만 남습니다."),
            L("Add: itemized statement with receipts within 21 days, plus the right to a pre-move-out inspection.", "21일 내 영수증 첨부 내역서와 퇴거 전 점검 요구권을 추가한다."),
        ),
        missing(
            "us-ca.smoke-co",
            "negotiable",
            "hsc-13113-8",
            L("No smoke/CO alarm certification", "화재·CO 경보기 확인 없음"),
            L("The landlord must maintain smoke and carbon monoxide alarms and disclose their status.", "임대인은 화재·일산화탄소 경보기를 유지하고 상태를 고지해야 합니다."),
            L("Add a signed alarm certification and the tenant's maintenance note.", "경보기 확인서와 임차인 유지 안내를 첨부한다."),
        ),
        missing(
            "us-ca.pest-mold-disclosure",
            "negotiable",
            "civ-1941-1",
            L("No pest or moisture history", "해충·습기 이력 없음"),
            L("A unit with a leak history usually has a mould history; asking for both in writing is standard before signing.", "누수 이력이 있는 집은 곰팡이 이력도 있습니다. 서명 전 서면으로 확인하는 것이 표준입니다."),
            L("Add a disclosure of past leaks, mould remediation and pest treatment in the last 12 months.", "최근 12개월 누수·곰팡이 제거·방충 이력을 고지한다."),
        ),
    ],
    "defaults": {
        "repair_deductible": {"anchor": 0, "target": 100, "walk_away": 250},
        "deposit_return_days": {"anchor": 21, "target": 21, "walk_away": 30},
        "entry_notice_hours": {"anchor": 48, "target": 24, "walk_away": 24},
        "late_fee_pct": {"anchor": 0, "target": 5, "walk_away": 5},
        "deposit_months": {"anchor": 1, "target": 2, "walk_away": 2},
        "consent_days": {"anchor": 14, "target": 30, "walk_away": 30},
        "rent_increase_pct": {"anchor": 0, "target": 5, "walk_away": 8},
        "pet_deposit": {"anchor": 0, "target": 300, "walk_away": 500},
        "restoration_months": {"anchor": 0, "target": 1, "walk_away": 1},
    },
}
