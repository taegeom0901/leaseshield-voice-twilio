"""Japan (Tokyo 普通借家) rules."""

from __future__ import annotations

from .rules_common import L, missing, rule

from .i18n_jp import JA_FIXES, JA_PLAIN, JA_TITLES

JP = {
    "id": "jp-tokyo",
    "label": "Tokyo 普通借家",
    "label_local": "일본 · 도쿄 맨션",
    "country": "Japan",
    "city": "Tokyo",
    "lang": "ja",
    "locale": "ja-JP",
    "currency": "JPY",
    "currency_symbol": "¥",
    "instrument": "賃貸借契約書",
    "deposit_label": "敷金",
    "sample": "jp-tokyo-mansion",
    "statutes": {
        "minpo-606": {
            "cite": "民法 §606（賃貸人の修繕義務）",
            "plain": L(
                "The landlord must repair what is needed for the tenant's use and income.",
                "賃貸人は賃貸物の使用収益に必要な修繕をする義務を負います。",
            ),
            "url": "https://elaws.e-gov.go.jp/document?lawid=129AC0000000089",
        },
        "minpo-621": {
            "cite": "民法 §621（原状回復義務）",
            "plain": L(
                "The tenant returns the property in the condition it was received, allowing for ordinary wear.",
                "賃借人は通常の損耗を除き、受け取った状態に復して返還します。",
            ),
            "url": "https://elaws.e-gov.go.jp/document?lawid=129AC0000000089",
        },
        "mlit-guideline": {
            "cite": "国土交通省「原状回復をめぐるトラブルとガイドライン」",
            "plain": L(
                "Wear from ordinary living and ageing is the landlord's cost; the tenant pays for damage beyond that.",
                "通常の生活による損耗や経年劣化は貸主負担、それを超える損傷は借主負担です。",
            ),
            "url": "https://www.mlit.go.jp/jutakukentiku/house/torikumi/honbun.pdf",
        },
        "shohi-10": {
            "cite": "消費者契約法 §10（過大な違約金）",
            "plain": L(
                "A penalty far above actual loss is void.",
                "実際の損害に比べて過大な違約金は無効です。",
            ),
            "url": "https://elaws.e-gov.go.jp/document?lawid=412AC0000000061",
        },
        "shohi-9": {
            "cite": "消費者契約法 §9（免責条項）",
            "plain": L(
                "A clause that exempts the business from all liability is void.",
                "事業者の責任を全部免責する条項は無効です。",
            ),
            "url": "https://elaws.e-gov.go.jp/document?lawid=412AC0000000061",
        },
        "minpo-90": {
            "cite": "民法 §90（公序良俗）",
            "plain": L(
                "A term that excludes people by nationality without a reasonable basis offends public order.",
                "合理的理由なく国籍を理由に排除する条項は公序良俗に反します。",
            ),
            "url": "https://elaws.e-gov.go.jp/document?lawid=129AC0000000089",
        },
        "takken-35": {
            "cite": "宅地建物取引業法 §35（重要事項説明）",
            "plain": L(
                "Before signing, the agent must explain the important matters in a written document.",
                "契約前に宅建士が重要事項を書面で説明する義務があります。",
            ),
            "url": "https://elaws.e-gov.go.jp/document?lawid=327AC0000000176",
        },
        "takken-37": {
            "cite": "宅地建物取引業法 §37（契約書面の交付）",
            "plain": L(
                "The contract document must be delivered to the tenant.",
                "契約書面は借主に交付されなければなりません。",
            ),
            "url": "https://elaws.e-gov.go.jp/document?lawid=327AC0000000176",
        },
        "minpo-611": {
            "cite": "民法 §611（賃借物の一部滅失）",
            "plain": L(
                "If part of the property is lost, the rent is reduced proportionally.",
                "賃借物の一部が滅失した場合、賃料は割合に応じて減額されます。",
            ),
            "url": "https://elaws.e-gov.go.jp/document?lawid=129AC0000000089",
        },
        "interest-limit": {
            "cite": "利息制限法 §1",
            "plain": L(
                "Interest above the statutory ceiling cannot be enforced.",
                "法定上限を超える利息は請求できません。",
            ),
            "url": "https://elaws.e-gov.go.jp/document?lawid=329AC0000000100",
        },
    },
    "escalation": {
        "en": "If we cannot settle it here, the tenant can pursue 国交省の相談窓口または少額訴訟.",
        "ko": "여기서 합의되지 않으면 임차인은 국토교통성 상담창구 또는 소액소송을 진행할 수 있습니다.",
        "ja": "ここで合意できない場合、借主は国交省の相談窓口または少額訴訟を進めることができます。",
        "es": "Si no lo acordamos aquí, el inquilino puede acudir a la oficina de consulta del ministerio o un juicio de pequeña cuantía.",
    },
    "rules": [
        rule(
            "jp.restoration-full-cost",
            "high",
            "mlit-guideline",
            L("Full-cost restoration including ageing", "経年劣化まで全額実費の原状回復"),
            L(
                "The national guideline is explicit: wear from ordinary living and ageing is the landlord's cost, and wallpaper or flooring is prorated by the years used. A clause that charges all of it, including ageing, is the most common dispute in Tokyo rentals.",
                "国のガイドラインは明確です。通常の生活による損耗と経年劣化は貸主負担で、クロスや床は使用年数で按分します。経年劣化まで含めて全額を請求する条項は、東京の賃貸で最も多いトラブルです。",
            ),
            L(
                "退去時の原状回復は、通常の損耗および経年劣化を除いた損傷のみを対象とし、クロス・床・設備は使用年数に応じて按分する。ハウスクリーニングは貸主負担とし、借主負担は {restoration_months} を上限とする。",
                "退去時の原状回復は、通常の損耗および経年劣化を除いた損傷のみを対象とし、クロス・床・設備は使用年数に応じて按分する。ハウスクリーニングは貸主負担とし、借主負担は {restoration_months} を上限とする。",
            ),
            [
                r"原状回復[^。]{0,60}実費負担",
                r"経年劣化による損耗も含む",
                r"クロス全張替",
                r"ハウスクリーニング代[^。]{0,40}負担",
            ],
            ["restoration_months"],
            weight=27,
        ),
        rule(
            "jp.repair-shift",
            "high",
            "minpo-606",
            L("All repairs, plumbing and water heater, on the tenant", "水回り・給湯器の修繕も借主負担"),
            L(
                "Repairing what the tenant needs to use the flat is the landlord's statutory duty, and a water heater or a blocked pipe is not the tenant's fault. Shifting all of it is void, but it is exactly what gets deducted from the deposit.",
                "使用収益に必要な修繕は貸主の法定義務で、給湯器や配管つまりは借主の責めではありません。全部を負担させる条項は無効ですが、実際には敷金から引かれます。",
            ),
            L(
                "水回り、給湯器、エアコンその他設備の修繕は貸主が負担する。借主の故意・過失による損傷のみ借主負担とし、その上限は1件あたり {repair_deductible} とする。",
                "水回り、給湯器、エアコンその他設備の修繕は貸主が負担する。借主の故意・過失による損傷のみ借主負担とし、その上限は1件あたり {repair_deductible} とする。",
            ),
            [r"修繕費は全て賃借人", r"水回り[^。]{0,40}賃借人[^。]{0,10}負担", r"responsible for all repairs"],
            ["repair_deductible"],
            weight=26,
        ),
        rule(
            "jp.deposit-amortization",
            "negotiable",
            "shohi-10",
            L("One month of the deposit is written off on day one", "敷金1ヶ月分の償却"),
            L(
                "In Tokyo a 敷引 is tolerated only when it is small, explained in writing before signing, and proportionate. One month of a two-month deposit, taken before anything happens, is close to a penalty for signing.",
                "東京では敷引は、金額が小さく、契約前に書面で説明され、相当である場合に限り許容されます。2ヶ月のうち1ヶ月を何も起きる前に取るのは、契約したことへの制裁に近いものです。",
            ),
            L(
                "敷金は全額返還し、償却（敷引）は行わない。退去時に損傷がある場合は、ガイドラインに基づき項目ごとに精算し、明細を交付する。",
                "敷金は全額返還し、償却（敷引）は行わない。退去時に損傷がある場合は、ガイドラインに基づき項目ごとに精算し、明細を交付する。",
            ),
            [r"敷金[^。]{0,30}償却", r"返還しない", r"non-?refundable"],
            ["deposit_months"],
            weight=22,
        ),
        rule(
            "jp.early-termination",
            "high",
            "shohi-10",
            L("Two months' notice plus a two-month penalty under one year", "2ヶ月前解約 + 1年未満違約金2ヶ月"),
            L(
                "Two months' notice and a two-month penalty means a tenant who leaves at month ten pays four months of rent to leave. Courts and the consumer contract act cut penalties that are disproportionate to re-letting cost.",
                "2ヶ月前通知に違約金2ヶ月分だと、10ヶ月で退去する借主は4ヶ月分を払うことになります。裁判所と消費者契約法は、再募集費用に比べて過大な違約金を減額します。",
            ),
            L(
                "解約は {notice_days} 前の書面通知により行う。1年未満の解約でも違約金は {penalty_months} を超えない。",
                "解約は {notice_days} 前の書面通知により行う。1年未満の解約でも違約金は {penalty_months} を超えない。",
            ),
            [r"解約の2ヶ月以上前", r"違約金として賃料2ヶ月分", r"penalty equal to two months"],
            ["notice_days", "penalty_months"],
            weight=25,
        ),
        rule(
            "jp.nationality-exclusion",
            "high",
            "minpo-90",
            L("Foreign co-residents banned, deposit forfeited", "外国人の同居禁止・敷金没収"),
            L(
                "A blanket ban on a foreign co-resident has no reasonable basis and is the kind of term a foreign tenant is most likely to be caught by — a partner staying over becomes a breach and a forfeiture. Replace it with occupancy notice and an income test applied to anyone.",
                "外国人の同居を一律に禁じる条項には合理的理由がなく、外国人借主が最も巻き込まれやすい条項です。パートナーの滞在が違反になり敷金没収になります。居住の届出と、誰にでも適用される収入審査に置き換えるべきです。",
            ),
            L(
                "同居する者は国籍を問わず、入居前に貸主へ届け出るものとし、貸主は同一の審査基準を適用する。違反があっても14日の是正期間を置き、敷金の全額没収は行わない。",
                "同居する者は国籍を問わず、入居前に貸主へ届け出るものとし、貸主は同一の審査基準を適用する。違反があっても14日の是正期間を置き、敷金の全額没収は行わない。",
            ),
            [r"外国人の同居を禁止", r"国籍[^。]{0,20}(?:禁止|不可)", r"直ちに契約を解除し、敷金は返還しない"],
            [],
            weight=27,
        ),
        rule(
            "jp.entry-no-notice",
            "negotiable",
            "minpo-606",
            L("Landlord may enter without asking", "断りなく室内に立ち入り"),
            L(
                "Entry for repairs is allowed, but not without notice: advance notice is the practice and a tenant's quiet use of the flat is protected. No-notice entry also makes any deposit deduction unverifiable.",
                "修繕のための立入りは認められますが、無断では認められません。事前通知が実務で、借主の平穏な使用は保護されます。無断立入りは敷金控除の検証も不可能にします。",
            ),
            L(
                "貸主は修繕・点検のため、{entry_notice_hours}前までに書面またはメールで通知した上で立ち入る。緊急時はこの限りでない。",
                "貸主は修繕・点検のため、{entry_notice_hours}前までに書面またはメールで通知した上で立ち入る。緊急時はこの限りでない。",
            ),
            [r"断りなく室内に立ち入り", r"立入り[^。]{0,20}断りなく", r"enter[^.]{0,30}without (?:prior )?notice"],
            ["entry_notice_hours"],
        ),
        rule(
            "jp.checkout-cash",
            "negotiable",
            "mlit-guideline",
            L("Mandatory inspection, cash settlement, landlord's contractor", "退去立会い必須・現金精算・指定業者"),
            L(
                "The guideline does not require cash at check-out, and the price must be based on the actual condition, not a single contractor's estimate chosen by the landlord. Photos and an itemised statement protect both sides.",
                "ガイドラインは退去時の現金精算を求めておらず、金額は貸主指定の1社見積りではなく実際の状態に基づくべきです。写真と項目別明細が双方を守ります。",
            ),
            L(
                "退去時の精算は、立会いの有無にかかわらず写真と項目別明細により行い、支払いは精算書交付後14日以内とする。見積りは借主が取得したものを含め、複数比較する。",
                "退去時の精算は、立会いの有無にかかわらず写真と項目別明細により行い、支払いは精算書交付後14日以内とする。見積りは借主が取得したものを含め、複数比較する。",
            ),
            [r"立会いを必須", r"現金にて精算", r"指定する業者の見積り"],
            [],
        ),
        rule(
            "jp.guarantee-company",
            "negotiable",
            "shohi-10",
            L("Guarantee company plus a joint guarantor", "保証会社必須 + 連帯保証人"),
            L(
                "A guarantee company alone is normal in Tokyo, but requiring both a guarantor and a company, with the fee on the tenant, doubles the security without adding cover. Foreign tenants rarely have a Japanese guarantor, so the company is the workable route.",
                "東京では保証会社のみが一般的ですが、連帯保証人と保証会社の両方を求め、費用を借主負担にすると保証が二重になるだけで安心は増えません。外国人は日本人保証人を立てにくいため、保証会社が現実的な手段です。",
            ),
            L(
                "保証会社の利用をもって足り、連帯保証人は不要とする。保証料は初回のみ {guarantee_fee_months} を上限とし、更新時の保証料は徴収しない。",
                "保証会社の利用をもって足り、連帯保証人は不要とする。保証料は初回のみ {guarantee_fee_months} を上限とし、更新時の保証料は徴収しない。",
            ),
            [r"保証会社の利用を必須", r"連帯保証人", r"guarantee company required"],
            ["guarantee_fee_months"],
        ),
        rule(
            "jp.renewal-fee",
            "negotiable",
            "shohi-10",
            L("One month renewal fee plus an admin fee", "更新料1ヶ月 + 事務手数料"),
            L(
                "A renewal fee is a Kanto custom, not a statutory right, and it sits alongside a 10,000 yen handling charge. If it is paid, it should buy a fixed two-year rent, which is a trade worth making.",
                "更新料は関東の慣行で法定の権利ではなく、事務手数料1万円も重なります。支払うのであれば、2年間の賃料固定と引き換える価値があります。",
            ),
            L(
                "更新料は賃料の {renewal_fee_months} とし、事務手数料はこれに含む。更新後の2年間は賃料を変更しない。",
                "更新料は賃料の {renewal_fee_months} とし、事務手数料はこれに含む。更新後の2年間は賃料を変更しない。",
            ),
            [r"更新料は賃料の1ヶ月分", r"更新事務手数料"],
            [],
        ),
        rule(
            "jp.late-damage",
            "negotiable",
            "interest-limit",
            L("18% a year late damages", "年18%の遅延損害金"),
            L(
                "18% is inside the statutory ceiling but far above a bank late fee; 14.6% is the common contract figure for consumers. On a 95,000 yen rent the difference is small per month and large over a year.",
                "年18%は法定上限内ですが銀行の遅延利息より高く、消費者契約では年14.6%が一般的です。賃料95,000円では月々の差は小さくても年間では大きくなります。",
            ),
            L(
                "遅延損害金は年14.6%とする。",
                "遅延損害金は年14.6%とする。",
            ),
            [r"年18%の遅延損害金", r"遅延損害金[^。]{0,10}1[5-9]%"],
            ["late_fee_pct"],
        ),
        rule(
            "jp.catch-all",
            "negotiable",
            "shohi-10",
            L("'Anything not stated follows the landlord's instructions'", "「定めのない事項は貸主の指示に従う」"),
            L(
                "A catch-all that makes the landlord the author of every unstated term is the clause that lets a new fee appear later. Unstated matters should follow the Civil Code and the guideline, not one party's instruction.",
                "定めのない事項をすべて貸主の指示に委ねる条項は、後から新しい費用を生み出す土台になります。定めのない事項は民法とガイドラインによるべきで、一方の指示ではありません。",
            ),
            L(
                "本契約に定めのない事項は、民法、借地借家法および原状回復ガイドラインに従う。",
                "本契約に定めのない事項は、民法、借地借家法および原状回復ガイドラインに従う。",
            ),
            [r"賃貸人の指示に従う", r"定めのない事項[^。]{0,20}指示"],
            [],
        ),
    ],
    "missing": [
        missing(
            "jp.important-matters",
            "high",
            "takken-35",
            L("No 重要事項説明 (pre-contract explanation)", "重要事項説明書なし"),
            L("The agent must explain the important matters in writing before signing; without it the tenant has no record of the building's condition or the contract terms.", "契約前に宅建士の書面説明が必須です。なければ建物の状態や契約条件の記録が残りません。"),
            L("Add: 重要事項説明 delivered and explained by a licensed agent, with the document kept.", "宅建士の重要事項説明を実施し、書面を保管する。"),
        ),
        missing(
            "jp.condition-report",
            "negotiable",
            "mlit-guideline",
            L("No move-in condition report", "入居時チェックリストなし"),
            L("Photos and a signed room check at move-in are what turn a disputed check-out into a comparison.", "入居時の写真と署名済みチェックリストがあれば、退去時の争いが比較で済みます。"),
            L("Add: a photographed condition report signed by both parties at move-in.", "入居時に写真付きの室内確認書を双方署名で作成する。"),
        ),
        missing(
            "jp.contract-defect",
            "negotiable",
            "minpo-606",
            L("No 契約不適合責任 wording", "契約不適合責任の定めなし"),
            L("If the flat has a defect the tenant could not see, the landlord's liability should be stated rather than left to the catch-all.", "見えない瑕疵があった場合の貸主責任は、包括条項に委ねず明記すべきです。"),
            L("Add: the landlord is liable for latent defects for two years and repairs them promptly.", "貸主は引渡し後2年間、隠れた瑕疵について責任を負い、速やかに修繕する。"),
        ),
    ],
    "defaults": {
        "restoration_months": {"anchor": 0, "target": 1, "walk_away": 1},
        "repair_deductible": {"anchor": 0, "target": 10000, "walk_away": 30000},
        "deposit_months": {"anchor": 1, "target": 2, "walk_away": 2},
        "notice_days": {"anchor": 30, "target": 60, "walk_away": 60},
        "penalty_months": {"anchor": 0, "target": 0, "walk_away": 1},
        "entry_notice_hours": {"anchor": 48, "target": 24, "walk_away": 24},
        "guarantee_fee_months": {"anchor": 0, "target": 1, "walk_away": 1},
        "late_fee_pct": {"anchor": 5, "target": 14.6, "walk_away": 14.6},
        "renewal_fee_months": {"anchor": 0, "target": 1, "walk_away": 1},
    },
}

# Japanese text for a Japanese call: titles, replacement wording, statute summaries.
for _rule in JP["rules"]:
    if _rule["id"] in JA_TITLES:
        _rule["title"]["ja"] = JA_TITLES[_rule["id"]]
    if _rule["id"] in JA_FIXES:
        _rule["fix"]["ja"] = JA_FIXES[_rule["id"]]
for _sid, _plain in JA_PLAIN.items():
    if _sid in JP["statutes"]:
        JP["statutes"][_sid]["plain"]["ja"] = _plain
