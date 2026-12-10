"""England (London AST) rules."""

from __future__ import annotations

from .rules_common import L, missing, rule

UK = {
    "id": "uk-london",
    "label": "London AST",
    "label_local": "영국 · 런던 AST",
    "country": "United Kingdom",
    "city": "London",
    "lang": "en",
    "locale": "en-GB",
    "currency": "GBP",
    "currency_symbol": "£",
    "instrument": "Assured Shorthold Tenancy Agreement",
    "deposit_label": "Tenancy Deposit",
    "sample": "uk-london-ast",
    "statutes": {
        "ha2004-213": {
            "cite": "Housing Act 2004, s.213",
            "plain": L(
                "A deposit must be protected in a government-approved scheme and the prescribed information given within 30 days.",
                "보증금은 정부 승인 보호제도에 30일 내 예치하고 규정 정보를 교부해야 합니다.",
            ),
            "url": "https://www.legislation.gov.uk/ukpga/2004/34/section/213",
        },
        "ha2004-214": {
            "cite": "Housing Act 2004, s.214",
            "plain": L(
                "A landlord who fails to protect the deposit can be ordered to pay one to three times its value.",
                "보증금을 예치하지 않은 임대인은 보증금의 1~3배를 배상하라는 명령을 받을 수 있습니다.",
            ),
            "url": "https://www.legislation.gov.uk/ukpga/2004/34/section/214",
        },
        "tfa2019": {
            "cite": "Tenant Fees Act 2019",
            "plain": L(
                "Deposits are capped at five weeks' rent and most letting fees are banned.",
                "보증금은 5주분 임대료가 상한이고 대부분의 중개 수수료는 금지됩니다.",
            ),
            "url": "https://www.legislation.gov.uk/ukpga/2019/4/contents",
        },
        "lta1985-11": {
            "cite": "Landlord and Tenant Act 1985, s.11",
            "plain": L(
                "The landlord must repair structure, installations and heating — a duty that cannot be contracted out of (s.12).",
                "임대인은 구조·설비·난방을 수선해야 하며, 이 의무는 계약으로 배제할 수 없습니다(s.12).",
            ),
            "url": "https://www.legislation.gov.uk/ukpga/1985/70/section/11",
        },
        "gas-regs-1998": {
            "cite": "Gas Safety (Installation and Use) Regulations 1998, reg.36",
            "plain": L(
                "A gas safety certificate is required every 12 months and must be given to the tenant.",
                "가스안전성적서는 12개월마다 필요하고 임차인에게 교부해야 합니다.",
            ),
            "url": "https://www.legislation.gov.uk/uksi/1998/2451/regulation/36",
        },
        "eicr-2020": {
            "cite": "Electrical Safety Standards Regulations 2020",
            "plain": L(
                "An EICR is required every five years, with a copy to the tenant.",
                "전기안전성적서(EICR)는 5년마다 필요하고 사본을 임차인에게 주어야 합니다.",
            ),
            "url": "https://www.legislation.gov.uk/uksi/2020/647/contents",
        },
        "epc-regs": {
            "cite": "Energy Efficiency (Private Rented Property) Regulations 2015",
            "plain": L(
                "An EPC at band E or better is required to let a property.",
                "임대하려면 E등급 이상의 EPC가 필요합니다.",
            ),
            "url": "https://www.legislation.gov.uk/uksi/2015/962/contents",
        },
        "ha1988-21": {
            "cite": "Housing Act 1988, s.21",
            "plain": L(
                "A landlord ends an AST with two months' written notice on a prescribed form, not immediately.",
                "임대인은 AST를 즉시 종료할 수 없고 법정 서식으로 2개월 전 서면 통지해야 합니다.",
            ),
            "url": "https://www.legislation.gov.uk/ukpga/1988/50/section/21",
        },
        "cra2015": {
            "cite": "Consumer Rights Act 2015, Part 2",
            "plain": L(
                "Tenancy terms must be fair; a term that lets one side keep a disproportionate fee is open to challenge.",
                "임대차 조건은 공정해야 하며, 과도한 수수료를 한쪽이 보유하는 조항은 이의 대상입니다.",
            ),
            "url": "https://www.legislation.gov.uk/ukpga/2015/15/part/2",
        },
        "pfea1977": {
            "cite": "Protection from Eviction Act 1977, s.1",
            "plain": L(
                "Evicting without a court order is a criminal offence.",
                "법원 명령 없는 퇴거는 형사범죄입니다.",
            ),
            "url": "https://www.legislation.gov.uk/ukpga/1977/43/section/1",
        },
        "lta1985-11-6": {
            "cite": "Landlord and Tenant Act 1985, s.11(6)",
            "plain": L(
                "Entry for repairs needs at least 24 hours' notice at a reasonable time.",
                "수선을 위한 출입은 합리적 시간대에 최소 24시간 전 통지가 필요합니다.",
            ),
            "url": "https://www.legislation.gov.uk/ukpga/1985/70/section/11",
        },
    },
    "escalation": {
        "en": "If we cannot settle it here, the tenant can pursue a deposit claim in the county court under s.214 or a council enforcement complaint.",
        "ko": "여기서 합의되지 않으면 임차인은 지방법원의 §214 보증금 청구 또는 지자체 단속 민원을 진행할 수 있습니다.",
        "ja": "ここで合意できない場合、借主は地方裁判所の§214供託金請求または自治体への通報を進めることができます。",
        "es": "Si no lo acordamos aquí, el inquilino puede acudir a una reclamación de la fianza ante el tribunal del condado o una queja al ayuntamiento.",
    },
    "rules": [
        rule(
            "uk.deposit-not-protected",
            "high",
            "ha2004-213",
            L("Deposit need not be registered with a protection scheme", "보증금 보호제도 미가입"),
            L(
                "England's deposit protection is not optional: 30 days, a scheme, and the prescribed information. A landlord who writes 'need not be registered' has just told you where your deposit will be if there is a dispute — and s.214 pays one to three times the deposit when it is not protected.",
                "영국의 보증금 보호는 선택이 아닙니다. 30일 내 제도 가입과 규정 정보 교부가 필수입니다. '가입 불필요'라고 적은 임대인은 분쟁 시 보증금이 어디에 있을지 알려준 것이며, 미가입 시 §214에 따라 보증금의 1~3배를 배상받을 수 있습니다.",
            ),
            L(
                "Landlord shall protect the deposit in a government-approved scheme and serve the prescribed information within {deposit_scheme_days}, providing the scheme name and reference number.",
                "임대인은 보증금을 정부 승인 보호제도에 예치하고 {deposit_scheme_days}일 내 규정 정보를 교부하며, 제도명과 참조번호를 제공한다.",
            ),
            [r"need not be registered", r"deposit[^.]{0,40}not (?:be )?(?:registered|protected)", r"held by the landlord"],
            ["deposit_scheme_days"],
            weight=28,
        ),
        rule(
            "uk.deposit-over-cap",
            "high",
            "tfa2019",
            L("Deposit is six weeks' rent with a non-refundable slice", "보증금 6주분 + 일부 반환 불가"),
            L(
                "Since 2019 a deposit over five weeks' rent is unlawful, and no part of a deposit may be 'non-refundable' — a £600 cleaning retention is a banned fee wearing a deposit's clothes.",
                "2019년부터 5주분을 넘는 보증금은 위법이고, 보증금의 어떤 부분도 '반환 불가'일 수 없습니다. 청소비 600파운드 예약은 금지된 수수료를 보증금으로 위장한 것입니다.",
            ),
            L(
                "The deposit shall not exceed five weeks' rent ({deposit_months_phrase} equivalent) and is refundable in full except for sums agreed in writing for damage beyond fair wear and tear.",
                "보증금은 5주분 임대료(약 {deposit_months_phrase})를 넘지 않으며, 공정 마모를 넘는 손해에 대해 서면 합의된 금액을 제외하고 전액 반환된다.",
            ),
            [r"six weeks'? rent", r"partly non-refundable", r"retained for professional cleaning"],
            ["deposit_months"],
            weight=26,
        ),
        rule(
            "uk.banned-fees",
            "high",
            "tfa2019",
            L("Admin, referencing, inventory and renewal fees", "행정·신원조회·인벤토리·갱신 수수료"),
            L(
                "These fees were banned in England in 2019 except for a holding deposit, a late-rent fee after 14 days and a few statutory items. Asking for £485 of them is the clearest sign the landlord is working from a pre-2019 template.",
                "이 수수료들은 2019년 잉글랜드에서 금지되었습니다. 예외는 홀딩 디파짓, 14일 이후 연체료, 소수 법정 항목뿐입니다. 485파운드를 요구하는 것은 2019년 이전 서식을 쓰고 있다는 가장 명확한 신호입니다.",
            ),
            L(
                "No administration, referencing, inventory or renewal fee shall be charged. A holding deposit, if any, is capped at one week's rent and offset against the first rent payment.",
                "행정·신원조회·인벤토리·갱신 수수료는 부과하지 않는다. 홀딩 디파짓은 1주분 임대료를 넘지 않고 첫 임대료에서 정산한다.",
            ),
            [r"(?:administration|referencing|inventory|renewal) fee", r"fee of £\d+"],
            [],
            weight=26,
        ),
        rule(
            "uk.repair-shift",
            "high",
            "lta1985-11",
            L("Tenant repairs the boiler and appliances up to £500", "보일러·가전 수리 임차인 500파운드 부담"),
            L(
                "Section 11 puts structure, installations and heating on the landlord and section 12 makes that duty impossible to sign away. A £500-per-item deductible is not a repair clause, it is a second rent.",
                "§11은 구조·설비·난방을 임대인 의무로 정하고 §12는 이를 계약으로 배제할 수 없게 합니다. 항목당 500파운드 자기부담은 수리 조항이 아니라 두 번째 임대료입니다.",
            ),
            L(
                "Landlord shall keep the structure, installations, heating and appliances in repair under LTA 1985 s.11. Tenant reports faults; the tenant's own liability is limited to damage caused by the tenant, capped at {repair_deductible} per incident.",
                "임대인은 LTA 1985 §11에 따라 구조·설비·난방·가전을 수선한다. 임차인은 하자를 통지하고, 임차인 과실로 인한 손해만 회당 {repair_deductible}까지 부담한다.",
            ),
            [r"responsible for all (?:minor and )?major repairs", r"maximum of £\d+ per item", r"including all appliances, plumbing and the boiler"],
            ["repair_deductible"],
            weight=27,
        ),
        rule(
            "uk.certificates-missing",
            "high",
            "gas-regs-1998",
            L("No gas safety certificate, EPC or EICR", "가스안전·EPC·EICR 미제공"),
            L(
                "A landlord cannot let without a current gas safety certificate, an EPC at band E or better, and an EICR every five years. Without them a section 21 notice is invalid and the tenant's safety is unverified.",
                "임대인은 유효한 가스안전성적서, E등급 이상 EPC, 5년 주기 EICR 없이 임대할 수 없습니다. 없으면 §21 통지가 무효이고 안전이 확인되지 않습니다.",
            ),
            L(
                "Landlord shall provide a current gas safety certificate, EPC (band E or better) and EICR before the tenancy starts and on each renewal, with copies kept by the tenant.",
                "임대인은 임대 시작 전과 갱신 시 유효한 가스안전성적서, EPC(E등급 이상), EICR을 제공하고 사본을 임차인이 보관한다.",
            ),
            [r"no gas safety certificate", r"\bEPC\b", r"\bEICR\b", r"tenant arranges these"],
            ["safety_cert_days"],
            weight=27,
        ),
        rule(
            "uk.entry-no-notice",
            "negotiable",
            "lta1985-11-6",
            L("Entry any time without notice", "통지 없는 상시 출입"),
            L(
                "A tenant's quiet enjoyment is a term of every AST; section 11(6) requires 24 hours' notice for repairs, and viewings need the tenant's agreement. 'Any time' also makes the deposit dispute unwinnable.",
                "임차인의 평온한 사용은 모든 AST의 조건이고, §11(6)은 수선에 24시간 통지를 요구하며 열람에는 임차인 동의가 필요합니다. '언제든' 출입은 보증금 분쟁에서도 불리합니다.",
            ),
            L(
                "Landlord may enter with at least {entry_notice_hours} written notice at reasonable times, and viewings in the last two months require the tenant's agreement.",
                "임대인은 {entry_notice_hours}시간 전 서면 통지 후 합리적 시간대에 출입하며, 종료 전 2개월의 열람은 임차인 동의가 필요하다.",
            ),
            [r"enter the property at any time", r"without notice for inspection"],
            ["entry_notice_hours"],
        ),
        rule(
            "uk.break-clause",
            "negotiable",
            "cra2015",
            L("Two-month break fee, landlord breaks in seven days", "임차인 2개월 위약금, 임대인 7일 해지"),
            L(
                "A break fee equal to two months' rent is close to what the Tenant Fees Act forbids in other clothing, and a seven-day landlord break makes the twelve-month term meaningless. Symmetry is the ask: the same notice, no fee.",
                "2개월분 위약금은 임차인 수수료 금지법이 다른 옷을 입은 것에 가깝고, 임대인의 7일 해지는 12개월 기간을 무의미하게 만듭니다. 요구는 대칭입니다. 같은 통지 기간, 위약금 없음.",
            ),
            L(
                "Either party may break after month six on {notice_days} written notice with no break fee. The landlord's break is not available in the first six months.",
                "양 당사자는 6개월 경과 후 {notice_days}일 전 서면 통지로 위약금 없이 해지할 수 있다. 임대인의 해지는 최초 6개월간 행사할 수 없다.",
            ),
            [r"break fee equal to two months", r"landlord may break at any time"],
            ["notice_days", "penalty_months"],
        ),
        rule(
            "uk.rent-increase",
            "negotiable",
            "cra2015",
            L("8% increase each year by the landlord alone", "매년 8% 일방 인상"),
            L(
                "Rent can only rise by the section 13 procedure or a clause both sides signed, and 8% a year is far above wage growth. A CPI-linked clause with a ceiling keeps the second year predictable.",
                "임대료 인상은 §13 절차나 쌍방이 서명한 조항으로만 가능하며, 연 8%는 임금 상승률을 크게 웃돕니다. 상한이 있는 CPI 연동 조항이 2년차 예산을 예측 가능하게 합니다.",
            ),
            L(
                "Rent may increase once a year by no more than {rent_increase_pct}, on 60 days' written notice, and not in the first 12 months.",
                "임대료는 연 1회 {rent_increase_pct}를 넘지 않게, 60일 전 서면 통지로만 인상할 수 있으며 최초 12개월간은 인상하지 않는다.",
            ),
            [r"increase the rent by \d+%", r"on each anniversary of the tenancy"],
            ["rent_increase_pct"],
        ),
        rule(
            "uk.redecoration-cost",
            "high",
            "cra2015",
            L("Tenant pays for full redecoration regardless of damage", "손해 여부와 무관한 전체 도배 비용"),
            L(
                "Paying for redecoration whether or not anything was damaged is a term the Consumer Rights Act treats as unfair: it charges for the landlord's depreciation. Fair wear and tear is the tenant's right, not a concession.",
                "손해가 없어도 도배비를 내게 하는 조항은 소비자권리법상 불공정합니다. 임대인의 감가상각을 임차인에게 청구하는 것입니다. 공정 마모는 임차인의 권리이지 양보가 아닙니다.",
            ),
            L(
                "Tenant is responsible only for damage beyond fair wear and tear, evidenced by a signed inventory and check-out report, with redecoration costs prorated by the life of the decoration.",
                "임차인은 서명된 인벤토리와 퇴거 점검표로 입증된, 공정 마모를 넘는 손해만 부담하며, 도배 비용은 도배 내용연수에 따라 안분한다.",
            ),
            [r"full cost of redecoration", r"whether or not the decoration has been damaged"],
            ["restoration_months"],
            weight=25,
        ),
        rule(
            "uk.sublet-ban",
            "negotiable",
            "cra2015",
            L("Subletting prohibited, no lodger", "전대 금지·하숙 불가"),
            L(
                "An absolute sublet ban with no consent test is a blunt restriction; a lodger ban also ignores that a lodger is not a sublet. A consent standard answered in 14 days is the balanced version.",
                "동의 기준 없는 절대 금지는 지나치게 경직되어 있고, 하숙객 금지는 하숙이 전대가 아니라는 점도 무시합니다. 14일 내 회신하는 동의 기준이 균형안입니다.",
            ),
            L(
                "The tenant may take a lodger, and may sublet with the landlord's written consent, not to be unreasonably withheld and answered within {consent_days}.",
                "임차인은 하숙객을 둘 수 있고, 임대인의 서면 동의(합리적 이유 없이 거절 불가, {consent_days}일 내 회신)로 전대할 수 있다.",
            ),
            [r"subletting is strictly prohibited", r"may not take in a lodger"],
            ["consent_days"],
        ),
        rule(
            "uk.pet-discretion",
            "negotiable",
            "cra2015",
            L("Pets at the landlord's absolute discretion", "반려동물 임대인 전권 재량"),
            L(
                "'Absolute discretion' is not a standard — it is a refusal with extra words. A consent standard with insurance or a refundable deposit is what landlords now accept.",
                "'전권 재량'은 기준이 아니라 거절을 길게 쓴 것입니다. 보험이나 반환 가능한 보증금을 붙인 동의 기준이 지금 임대인들이 수용하는 형태입니다.",
            ),
            L(
                "Pets are permitted with the landlord's written consent, which shall not be unreasonably withheld where the tenant holds pet damage insurance or pays a refundable pet deposit of {pet_deposit}.",
                "반려동물은 임대인의 서면 동의로 허용되며, 임차인이 반려동물 손해보험에 가입하거나 {pet_deposit}의 반환 가능한 보증금을 내는 경우 합리적 이유 없이 거절할 수 없다.",
            ),
            [r"absolute discretion", r"no pets without the landlord'?s consent"],
            ["pet_deposit"],
        ),
    ],
    "missing": [
        missing(
            "uk.how-to-rent",
            "high",
            "ha1988-21",
            L("No How to Rent guide", "How to Rent 안내서 미교부"),
            L("The guide must be given at the start of the tenancy; without it a section 21 notice cannot be served.", "임대 시작 시 안내서를 교부해야 하며, 없으면 §21 통지를 할 수 없습니다."),
            L("Add: the current How to Rent guide is served with this agreement and receipt is acknowledged.", "현행 How to Rent 안내서를 계약과 함께 교부하고 수령을 확인한다."),
        ),
        missing(
            "uk.prescribed-info",
            "high",
            "ha2004-213",
            L("No prescribed information for the deposit", "보증금 규정 정보 미교부"),
            L("Protecting the deposit is only half the duty; the prescribed information must be served within 30 days.", "예치만으로는 부족하고 30일 내 규정 정보를 교부해야 합니다."),
            L("Add: scheme name, reference, and the prescribed information served within 30 days.", "제도명·참조번호와 규정 정보를 30일 내 교부한다."),
        ),
        missing(
            "uk.right-to-rent",
            "negotiable",
            "tfa2019",
            L("No right-to-rent check record", "거주권 확인 기록 없음"),
            L("The landlord must check the tenant's right to rent; a foreign tenant should keep the dated copy as proof the check was done.", "임대인은 임차인의 거주권을 확인해야 하고, 외국인 임차인은 확인 사실을 입증할 날짜 있는 사본을 보관해야 합니다."),
            L("Add: right-to-rent check completed on a stated date, copy given to the tenant.", "거주권 확인을 날짜와 함께 완료하고 사본을 임차인에게 교부한다."),
        ),
    ],
    "defaults": {
        "deposit_scheme_days": {"anchor": 10, "target": 30, "walk_away": 30},
        "deposit_months": {"anchor": 1, "target": 1, "walk_away": 1},
        "repair_deductible": {"anchor": 0, "target": 100, "walk_away": 250},
        "safety_cert_days": {"anchor": 0, "target": 0, "walk_away": 7},
        "entry_notice_hours": {"anchor": 48, "target": 24, "walk_away": 24},
        "notice_days": {"anchor": 30, "target": 60, "walk_away": 60},
        "penalty_months": {"anchor": 0, "target": 0, "walk_away": 1},
        "rent_increase_pct": {"anchor": 0, "target": 3, "walk_away": 5},
        "consent_days": {"anchor": 7, "target": 14, "walk_away": 30},
        "pet_deposit": {"anchor": 0, "target": 200, "walk_away": 400},
        "restoration_months": {"anchor": 0, "target": 0, "walk_away": 1},
    },
}
