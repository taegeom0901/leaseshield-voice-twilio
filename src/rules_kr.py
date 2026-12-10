"""Korea (전월세) rules — written for a foreign tenant signing in Korean."""

from __future__ import annotations

from .rules_common import L, missing, rule

from .i18n_kr import ES_TITLES

KR = {
    "id": "kr",
    "label": "Korea 전월세",
    "label_local": "한국 · 외국인 전월세",
    "country": "Korea",
    "city": "Seoul / Gangneung",
    "lang": "ko",
    "locale": "ko-KR",
    "currency": "KRW",
    "currency_symbol": "₩",
    "instrument": "주택임대차계약서",
    "deposit_label": "보증금",
    "sample": "kr-jeonse-gangneung",
    "statutes": {
        "ha-3": {
            "cite": "주택임대차보호법 §3 (대항력)",
            "plain": L(
                "Delivery plus move-in registration gives the tenant rights against a later buyer of the building.",
                "인도와 전입신고를 마치면 이후 건물 매수인에게도 임차권을 주장할 수 있습니다.",
            ),
            "url": "https://www.law.go.kr/법령/주택임대차보호법",
        },
        "ha-3-2": {
            "cite": "주택임대차보호법 §3-2 (우선변제·확정일자)",
            "plain": L(
                "A fixed date (확정일자) ranks the deposit ahead of later creditors in the auction proceeds.",
                "확정일자를 받으면 경매 배당에서 후순위 채권자보다 우선합니다.",
            ),
            "url": "https://www.law.go.kr/법령/주택임대차보호법",
        },
        "ha-3-3": {
            "cite": "주택임대차보호법 §3-3 (임차권등기명령)",
            "plain": L(
                "If the deposit is not returned, the tenant can register the lease and keep priority while moving out.",
                "보증금을 돌려받지 못하면 임차권등기명령으로 우선순위를 유지한 채 이사할 수 있습니다.",
            ),
            "url": "https://www.law.go.kr/법령/주택임대차보호법",
        },
        "ha-6": {
            "cite": "주택임대차보호법 §6 (계약갱신요구권)",
            "plain": L(
                "The tenant may demand one renewal for two years unless a statutory ground applies.",
                "법정 사유가 없으면 임차인은 2년 갱신을 요구할 수 있습니다.",
            ),
            "url": "https://www.law.go.kr/법령/주택임대차보호법",
        },
        "ha-7": {
            "cite": "주택임대차보호법 §7 (증액 상한 5%)",
            "plain": L(
                "Rent and deposit may be raised by at most 5% per year.",
                "차임과 보증금은 연 5%를 초과해 올릴 수 없습니다.",
            ),
            "url": "https://www.law.go.kr/법령/주택임대차보호법",
        },
        "civil-618": {
            "cite": "민법 §618 (임대차 종료와 반환)",
            "plain": L(
                "When the lease ends the deposit is returned; the tenant returns the property.",
                "임대차가 끝나면 보증금은 반환되고 목적물은 임차인이 반환합니다.",
            ),
            "url": "https://www.law.go.kr/법령/민법",
        },
        "civil-623": {
            "cite": "민법 §623 (임대인의 수선의무)",
            "plain": L(
                "The landlord must repair what the tenant cannot use as agreed, unless wear is the tenant's fault.",
                "임차인이 약정대로 사용할 수 없는 부분은 임대인이 수선해야 하며, 임차인 과실에 의한 마모는 제외됩니다.",
            ),
            "url": "https://www.law.go.kr/법령/민법",
        },
        "civil-626": {
            "cite": "민법 §626 (해지통고)",
            "plain": L(
                "Either side may end a lease without a fixed term by notice with reasonable lead time.",
                "기간을 정하지 않은 임대차는 상당한 기간을 두고 통고하면 해지할 수 있습니다.",
            ),
            "url": "https://www.law.go.kr/법령/민법",
        },
        "civil-398": {
            "cite": "민법 §398 (손해배상액의 예정)",
            "plain": L(
                "A pre-agreed penalty can be reduced by a court if it is excessive.",
                "미리 정한 위약금이 부당하게 과다하면 법원이 감액할 수 있습니다.",
            ),
            "url": "https://www.law.go.kr/법령/민법",
        },
        "interest-2": {
            "cite": "이자제한법 §2 (최고이자율 20%)",
            "plain": L(
                "Interest and late charges above 20% a year are void.",
                "연 20%를 넘는 이자·지연배상금은 무효입니다.",
            ),
            "url": "https://www.law.go.kr/법령/이자제한법",
        },
        "broker-25": {
            "cite": "공인중개사법 §25 (중개보수)",
            "plain": L(
                "The brokerage fee is paid by the party who requested the brokerage, in the published rate.",
                "중개보수는 개업공인중개사에게 의뢰한 자가 고시 요율 범위에서 부담합니다.",
            ),
            "url": "https://www.law.go.kr/법령/공인중개사법",
        },
        "hug-guarantee": {
            "cite": "HUG 전세보증금반환보증 (주택도시기금)",
            "plain": L(
                "With a guarantee the deposit is refunded by the insurer if the landlord defaults; the lease must meet the guarantee's conditions.",
                "보증에 가입하면 임대인이 보증금을 반환하지 못할 때 보증기관이 대신 지급합니다. 계약이 보증 요건을 충족해야 합니다.",
            ),
            "url": "https://www.khug.or.kr/",
        },
    },
    "escalation": {
        "en": "If we cannot settle it here, the tenant can pursue 주택임대차분쟁조정위원회 조정 또는 임차권등기명령.",
        "ko": "여기서 합의되지 않으면 임차인은 주택임대차분쟁조정위원회 조정 또는 임차권등기명령을 진행할 수 있습니다.",
        "ja": "ここで合意できない場合、借主は住宅賃貸借紛争調停委員会または賃借権登記命令を進めることができます。",
        "es": "Si no lo acordamos aquí, el inquilino puede acudir a la junta de mediación de arrendamientos o el registro del derecho de arrendamiento.",
    },
    "rules": [
        rule(
            "kr.deposit-return-unspecified",
            "high",
            "civil-618",
            L("Deposit refund has no date or method", "보증금 반환 시기·방법 미정"),
            L(
                "The deposit is the tenant's money and the return date is the one term a foreign tenant cannot litigate from abroad. With no date, the tenant carries the burden of proving when it was due.",
                "보증금은 임차인의 돈이고, 외국인 임차인은 반환일을 두고 한국에서 소송하기 어렵습니다. 반환일이 없으면 기한을 임차인이 입증해야 합니다.",
            ),
            L(
                "임대인은 임대차 종료일로부터 {deposit_return_days} 이내에 보증금 전액을 임차인 명의 계좌로 반환한다. 지연 시 연 12%의 지연이자를 가산하며, 미반환 시 임차인은 임차권등기명령을 신청할 수 있다.",
                "임대인은 임대차 종료일로부터 {deposit_return_days} 이내에 보증금 전액을 임차인 명의 계좌로 반환한다. 지연 시 연 12%의 지연이자를 가산하며, 미반환 시 임차인은 임차권등기명령을 신청할 수 있다.",
            ),
            [
                r"보증금은 임대차 종료 시 반환",
                r"반환의 시기와 방법을 (?:별도로 )?정하지",
                r"보증금[^.]{0,40}(?:반환(?:한다|합니다))[^.]{0,20}$",
                r"return(?:ed)? (?:at|upon) (?:the )?end of the (?:lease|tenancy)",
            ],
            ["deposit_return_days"],
            weight=27,
        ),
        rule(
            "kr.repair-shift",
            "high",
            "civil-623",
            L("Every repair, pipe and boiler included, is on the tenant", "배관·보일러까지 모든 수리비 임차인 부담"),
            L(
                "The landlord's duty to repair covers whatever stops the tenant using the home as agreed — a leaking pipe, a dead boiler, mould from a building defect. Charging all of it to the tenant is the single most expensive clause in a Korean lease.",
                "임차인이 약정대로 사용할 수 없는 부분을 고치는 것은 임대인의 의무입니다. 누수·보일러 고장·건물 결함에서 생긴 곰팡이가 여기 해당합니다. 이를 전부 임차인에게 물리는 조항이 한국 계약에서 가장 비싼 조항입니다.",
            ),
            L(
                "임차인의 고의·과실이 없는 누수, 배관, 보일러, 곰팡이 등 주요 설비의 하자 보수는 임대인이 부담한다. 임차인은 자신의 과실로 인한 손해만 회당 {repair_deductible}까지 부담하며, 전구·필터 등 소모품은 임차인이 부담한다.",
                "임차인의 고의·과실이 없는 누수, 배관, 보일러, 곰팡이 등 주요 설비의 하자 보수는 임대인이 부담한다. 임차인은 자신의 과실로 인한 손해만 회당 {repair_deductible}까지 부담하며, 전구·필터 등 소모품은 임차인이 부담한다.",
            ),
            [
                r"모든 수리비[^.]{0,40}전액 부담",
                r"수선충당금[^.]{0,30}(?:별도|부담)",
                r"수리비[^.]{0,30}임차인[^.]{0,10}부담",
                r"tenant (?:shall be|is) responsible for all repairs",
            ],
            ["repair_deductible"],
            weight=27,
        ),
        rule(
            "kr.restoration-excessive",
            "high",
            "civil-618",
            L("Move-out restoration means replacing wallpaper and flooring", "퇴거 시 도배·장판 전면 교체"),
            L(
                "Korean courts treat ordinary wear from living as the landlord's cost: full re-papering and re-flooring after two years of living is not 'restoration', it is renovation. A clause that takes it all from the deposit rarely survives, but you must object in writing.",
                "한국 판례는 통상적인 거주 마모를 임대인 부담으로 봅니다. 2년 거주 후 도배·장판 전체 교체는 원상복구가 아니라 새 단장입니다. 보증금에서 전액 공제하는 조항은 유지되기 어렵지만, 서면 이의가 필요합니다.",
            ),
            L(
                "임차인은 통상의 마모를 제외하고 입주 당시 상태로 원상복구한다. 도배·장판 교체는 거주기간과 내용연수에 따라 안분하며, 퇴거 시 시설물 목록과 대조한 항목별 정산 내역서를 교부한다. 원상복구 비용은 {restoration_months}을 초과하지 않는다.",
                "임차인은 통상의 마모를 제외하고 입주 당시 상태로 원상복구한다. 도배·장판 교체는 거주기간과 내용연수에 따라 안분하며, 퇴거 시 시설물 목록과 대조한 항목별 정산 내역서를 교부한다. 원상복구 비용은 {restoration_months}을 초과하지 않는다.",
            ),
            [
                r"도배[·,\s]*장판[^.]{0,30}교체",
                r"신규로 교체[^.]{0,40}원상복구",
                r"보증금에서 전액 공제",
                r"full (?:cost of )?redecoration",
            ],
            ["restoration_months"],
            weight=26,
        ),
        rule(
            "kr.move-in-report",
            "high",
            "ha-3",
            L("Move-in registration only on the landlord's schedule", "전입신고·확정일자를 임대인 일정에 종속"),
            L(
                "Move-in registration plus delivery is what gives a Korean tenant priority over the building's creditors and a later buyer. Making it conditional on the landlord's schedule can cost the tenant the entire deposit in a foreclosure.",
                "인도와 전입신고가 있어야 건물 채권자와 이후 매수인에게 우선할 수 있습니다. 임대인 일정에 종속시키면 경매에서 보증금 전액을 잃을 수 있습니다.",
            ),
            L(
                "임대인은 임차인의 전입신고에 즉시 협조하고, 확정일자·임차권등기명령 절차를 안내한다. 임대인은 계약 체결 전 근저당권·가압류 등 권리관계를 서면으로 고지한다.",
                "임대인은 임차인의 전입신고에 즉시 협조하고, 확정일자·임차권등기명령 절차를 안내한다. 임대인은 계약 체결 전 근저당권·가압류 등 권리관계를 서면으로 고지한다.",
            ),
            [
                r"임대인이 지정하는 일정",
                r"전입신고[^.]{0,40}협조가 필요한 경우",
                r"확정일자[^.]{0,50}(?:협조가 필요한|따라야|임대인의 일정)",
            ],
            ["consent_days"],
            weight=26,
        ),
        rule(
            "kr.early-termination-forfeit",
            "high",
            "civil-398",
            L("Two months' penalty and the deposit forfeited", "위약금 2개월 + 보증금 몰취"),
            L(
                "Losing a two-month penalty plus the deposit for an early move is far beyond the landlord's actual loss (re-letting cost and a vacant month), and courts reduce such penalties. A 30–60 day notice with one month or nothing is the norm.",
                "중도 퇴거에 위약금 2개월에 보증금까지 몰취하는 것은 임대인의 실제 손해(재임대 비용·공실 한 달)를 크게 넘고, 법원은 이런 위약금을 감액합니다. 30~60일 통보에 1개월 또는 무위약금이 일반적입니다.",
            ),
            L(
                "임차인은 {notice_days} 전 서면 통지로 계약을 해지할 수 있다. 위약금은 {penalty_months}을 초과하지 아니하며, 보증금은 위약금을 공제한 후 반환한다.",
                "임차인은 {notice_days} 전 서면 통지로 계약을 해지할 수 있다. 위약금은 {penalty_months}을 초과하지 아니하며, 보증금은 위약금을 공제한 후 반환한다.",
            ),
            [
                r"2개월분 차임 상당의 위약금",
                r"보증금은 반환받지 못한다",
                r"penalty equal to two months",
            ],
            ["notice_days", "penalty_months"],
            weight=25,
        ),
        rule(
            "kr.landlord-unilateral-termination",
            "high",
            "ha-6",
            L("The landlord may terminate at any time", "임대인은 언제든 해지 가능"),
            L(
                "A fixed-term lease cannot be ended at the landlord's will; the tenant also holds a statutory right to renew for two more years. This clause would let the landlord empty the apartment the week the tenant arrives.",
                "기간을 정한 임대차는 임대인 마음대로 해지할 수 없고, 임차인에게는 2년 갱신요구권도 있습니다. 이 조항이 있으면 입주 첫 주에 집을 비워야 할 수도 있습니다.",
            ),
            L(
                "계약기간 중 임대인은 해지할 수 없다. 임대차 종료 3개월 전까지 갱신 거절을 서면 통지하지 않으면 임차인은 2년 갱신을 요구할 수 있다.",
                "계약기간 중 임대인은 해지할 수 없다. 임대차 종료 3개월 전까지 갱신 거절을 서면 통지하지 않으면 임차인은 2년 갱신을 요구할 수 있다.",
            ),
            [r"임대인은 언제든지 계약을 해지", r"landlord may (?:terminate|end)[^.]{0,20}at any time"],
            [],
            weight=25,
        ),
        rule(
            "kr.lien-nondisclosure",
            "high",
            "ha-3-2",
            L("No disclosure of mortgage or guarantee status", "근저당·보증보험 고지 거부"),
            L(
                "A mortgage larger than the deposit means the tenant is an unsecured creditor if the building is auctioned. Asking for the registry record and the guarantee status before paying is the difference between a deposit and a loss.",
                "보증금보다 큰 근저당이 있으면 경매 시 임차인은 무담보 채권자가 됩니다. 잔금 전에 등기부와 보증 가입 여부를 확인하는 것이 보증금과 손실을 가릅니다.",
            ),
            L(
                "임대인은 계약 전 등기부등본상 근저당·가압류 내역과 전세보증금반환보증 가입 가능 여부를 서면 고지하고, 보증 가입에 필요한 서류를 협조한다.",
                "임대인은 계약 전 등기부등본상 근저당·가압류 내역과 전세보증금반환보증 가입 가능 여부를 서면 고지하고, 보증 가입에 필요한 서류를 협조한다.",
            ),
            [
                r"근저당권[^.]{0,40}고지하지",
                r"반환보증 가입 여부를 고지하지",
                r"이의를 제기하지 아니한다",
            ],
            [],
            weight=26,
        ),
        rule(
            "kr.entry-no-notice",
            "negotiable",
            "civil-623",
            L("Entry without notice", "사전 통지 없는 출입"),
            L(
                "A landlord may enter to repair, but not unannounced: Korean practice and the lease's quiet-enjoyment duty require advance notice, with emergencies excepted.",
                "수선을 위한 출입은 가능하지만 예고 없는 출입은 안 됩니다. 한국 실무와 주거의 평온 의무상 긴급 상황을 제외하고 사전 통지가 필요합니다.",
            ),
            L(
                "임대인은 수리·점검을 위하여 {entry_notice_hours} 전에 서면 또는 문자로 통지한 후 출입한다. 긴급한 경우는 예외로 한다.",
                "임대인은 수리·점검을 위하여 {entry_notice_hours} 전에 서면 또는 문자로 통지한 후 출입한다. 긴급한 경우는 예외로 한다.",
            ),
            [r"사전 통지 없이[^.]{0,20}출입", r"enter[^.]{0,30}without (?:prior )?notice"],
            ["entry_notice_hours"],
        ),
        rule(
            "kr.pet-forfeit",
            "negotiable",
            "civil-398",
            L("No pets, deposit forfeited", "반려동물 금지·보증금 몰취"),
            L(
                "Forfeiting the whole deposit over a pet is a penalty unrelated to any damage, and courts cut it. Written consent plus a cure period keeps the rule workable.",
                "반려동물로 보증금 전액을 몰취하는 것은 손해와 무관한 위약금이며 법원이 감액합니다. 서면 동의와 시정 기간이면 규칙이 유지됩니다.",
            ),
            L(
                "반려동물 사육은 임대인의 서면 동의를 받아 가능하며, 위반 시 14일의 시정 기간을 부여한다. 손해가 있는 경우에만 실제 수리비를 정산한다.",
                "반려동물 사육은 임대인의 서면 동의를 받아 가능하며, 위반 시 14일의 시정 기간을 부여한다. 손해가 있는 경우에만 실제 수리비를 정산한다.",
            ),
            [r"반려동물[^.]{0,40}(?:사육할 수 없|금지)", r"보증금은 몰수"],
            [],
        ),
        rule(
            "kr.renewal-market-increase",
            "negotiable",
            "ha-7",
            L("Renewal at market rate, no cap", "갱신 시 시세 인상·상한 없음"),
            L(
                "Rent and deposit may rise at most 5% a year, and the tenant can demand a two-year renewal. 'Market rate' is the landlord's number, not a legal one.",
                "차임과 보증금은 연 5%를 넘겨 올릴 수 없고, 임차인은 2년 갱신을 요구할 수 있습니다. '시세'는 임대인의 숫자이지 법정 기준이 아닙니다.",
            ),
            L(
                "갱신 시 차임 인상은 주택임대차보호법 §7의 5% 범위를 초과하지 아니하며, 3개월 전 서면 통지로 정한다.",
                "갱신 시 차임 인상은 주택임대차보호법 §7의 5% 범위를 초과하지 아니하며, 3개월 전 서면 통지로 정한다.",
            ),
            [r"시세에 따라 차임을 인상", r"인상할 수 있으며 임차인은 이를 수락", r"increase rent[^.]{0,20}market"],
            ["rent_increase_pct"],
        ),
        rule(
            "kr.cost-shift",
            "negotiable",
            "broker-25",
            L("Brokerage and litigation costs moved to the tenant", "중개보수·소송비용 임차인 부담"),
            L(
                "The brokerage fee is owed by whoever asked for the brokerage, in the published rate, and each side normally pays its own legal costs. A blanket cost-shift clause is negotiating hygiene, not law.",
                "중개보수는 의뢰한 자가 고시 요율로 부담하고, 소송비용은 통상 각자 부담합니다. 포괄적 비용 전가 조항은 법리보다 협상 위생의 문제입니다.",
            ),
            L(
                "중개보수는 각 의뢰인이 고시 요율에 따라 각자 부담하며, 분쟁 비용은 법령 또는 법원의 판단에 따른다.",
                "중개보수는 각 의뢰인이 고시 요율에 따라 각자 부담하며, 분쟁 비용은 법령 또는 법원의 판단에 따른다.",
            ),
            [r"중개보수 및 소송비용은 임차인", r"소송비용[^.]{0,30}임차인[^.]{0,10}부담"],
            [],
        ),
        rule(
            "kr.late-fee",
            "negotiable",
            "interest-2",
            L("3% monthly late charge", "월 3% 연체료"),
            L(
                "3% a month is 36% a year, above the 20% ceiling for interest and delay damages. A 1–2% monthly charge after a grace period is the market practice.",
                "월 3%는 연 36%로, 이자·지연배상금 상한 20%를 넘습니다. 유예기간 후 월 1~2%가 시장 관행입니다.",
            ),
            L(
                "차임이 5일 이상 연체된 경우 월 1%의 연체료를 부과한다. 연체료는 이자제한법이 정한 최고이자율을 초과하지 아니한다.",
                "차임이 5일 이상 연체된 경우 월 1%의 연체료를 부과한다. 연체료는 이자제한법이 정한 최고이자율을 초과하지 아니한다.",
            ),
            [r"월 3%의 연체료", r"연체료[^.]{0,20}\d+%", r"late (?:charge|fee) of \d+%"],
            ["late_fee_pct"],
        ),
    ],
    "missing": [
        missing(
            "kr.itemized-inventory",
            "high",
            "civil-618",
            L("No inventory or condition report", "시설물 목록·입주 상태 확인서 없음"),
            L("Without a photo inventory signed at move-in, every later deduction is the landlord's estimate. This is the cheapest protection a foreign tenant can ask for.", "입주 시 사진 목록에 서명이 없으면 이후 공제는 모두 임대인의 추정이 됩니다. 외국인 임차인이 가장 쉽게 얻을 수 있는 보호입니다."),
            L("Add: a photographed inventory and meter readings signed by both parties at move-in.", "입주 시 촬영한 시설물 목록과 계량기 수치를 쌍방 서명으로 첨부한다."),
        ),
        missing(
            "kr.guarantee",
            "negotiable",
            "hug-guarantee",
            L("No deposit guarantee (전세보증금반환보증)", "전세보증금반환보증 없음"),
            L("Where the deposit is large relative to the building's value, a guarantee turns a total loss into an insurance claim.", "보증금이 건물 가액에 비해 크면 보증 가입이 전액 손실을 보험 청구로 바꿉니다."),
            L("Add the landlord's cooperation with a HUG guarantee and the registry documents it needs.", "HUG 보증 가입 협조와 필요한 등기 서류 제공을 특약에 넣는다."),
        ),
        missing(
            "kr.fixed-date-guide",
            "negotiable",
            "ha-3-2",
            L("No fixed-date (확정일자) step", "확정일자 절차 안내 없음"),
            L("The fixed date is what ranks the deposit in an auction; it is taken at the 주민센터 with the stamped contract.", "확정일자는 경매 배당 순위를 정합니다. 날인된 계약서로 주민센터에서 받습니다."),
            L("Add: both parties confirm the tenant will take the fixed date within 14 days of moving in.", "입주 14일 내 확정일자를 받는다는 확인 조항을 넣는다."),
        ),
        missing(
            "kr.special-terms-blank",
            "negotiable",
            "civil-618",
            L("Special-terms section left blank", "특약란 공란"),
            L("The 특약란 is where a foreign tenant writes the repairs, restoration and refund terms that override the printed clauses.", "특약란은 인쇄 조항을 덮어쓰는 수리·원상복구·반환 조건을 적는 자리입니다."),
            L("Fill the special-terms box with the agreed numbers from this addendum and initial it.", "이 특약서에서 합의한 숫자를 특약란에 기재하고 날인한다."),
        ),
    ],
    "defaults": {
        "repair_deductible": {"anchor": 0, "target": 100000, "walk_away": 300000},
        "deposit_return_days": {"anchor": 7, "target": 14, "walk_away": 30},
        "restoration_months": {"anchor": 0, "target": 1, "walk_away": 1},
        "notice_days": {"anchor": 30, "target": 60, "walk_away": 90},
        "penalty_months": {"anchor": 0, "target": 1, "walk_away": 1},
        "entry_notice_hours": {"anchor": 48, "target": 24, "walk_away": 24},
        "rent_increase_pct": {"anchor": 0, "target": 5, "walk_away": 5},
        "late_fee_pct": {"anchor": 1, "target": 2, "walk_away": 2},
        "consent_days": {"anchor": 7, "target": 14, "walk_away": 30},
    },
}

for _rule in KR["rules"]:
    if _rule["id"] in ES_TITLES:
        _rule["title"]["es"] = ES_TITLES[_rule["id"]]
