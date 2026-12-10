"""Japanese titles, replacement wording and statute summaries for the JP rules.

The rule modules carry English and Korean prose.  A call held in Japanese should
not read an English heading to a landlord, so the acceptable substitute is
supplied here and applied when the JP preset is imported.
"""

JA_TITLES = {
    "jp.restoration-full-cost": "経年劣化まで含めた原状回復の全額負担",
    "jp.repair-shift": "水回り・給湯器の修繕費まで借主負担",
    "jp.deposit-amortization": "敷金1ヶ月分の償却（返還しない）",
    "jp.early-termination": "2ヶ月前解約と1年未満の違約金2ヶ月",
    "jp.nationality-exclusion": "外国人の同居禁止と敷金没収",
    "jp.entry-no-notice": "断りなく室内に立ち入ることができる",
    "jp.checkout-cash": "退去立会い必須・現金精算・指定業者",
    "jp.guarantee-company": "保証会社と連帯保証人の二重要求",
    "jp.renewal-fee": "更新料1ヶ月と事務手数料",
    "jp.late-damage": "年18%の遅延損害金",
    "jp.catch-all": "定めのない事項は貸主の指示に従う",
}

JA_FIXES = {
    "jp.restoration-full-cost": "退去時の原状回復は、通常の損耗および経年劣化を除いた損傷のみを対象とし、クロス・床・設備は使用年数に応じて按分する。ハウスクリーニングは貸主負担とし、借主負担は {restoration_months} を上限とする。",
    "jp.repair-shift": "水回り、給湯器、エアコンその他設備の修繕は貸主が負担する。借主の故意・過失による損傷のみ借主負担とし、その上限は1件あたり {repair_deductible} とする。",
    "jp.deposit-amortization": "敷金は全額返還し、償却（敷引）は行わない。退去時に損傷がある場合は、ガイドラインに基づき項目ごとに精算し、明細を交付する。",
    "jp.early-termination": "解約は {notice_days} 前の書面通知により行う。1年未満の解約でも違約金は {penalty_months} を超えない。",
    "jp.nationality-exclusion": "同居する者は国籍を問わず、入居前に貸主へ届け出るものとし、貸主は同一の審査基準を適用する。違反があっても14日の是正期間を置き、敷金の全額没収は行わない。",
    "jp.entry-no-notice": "貸主は修繕・点検のため、{entry_notice_hours}前までに書面またはメールで通知した上で立ち入る。緊急時はこの限りでない。",
    "jp.checkout-cash": "退去時の精算は、立会いの有無にかかわらず写真と項目別明細により行い、支払いは精算書交付後14日以内とする。見積りは借主が取得したものを含め、複数比較する。",
    "jp.guarantee-company": "保証会社の利用をもって足り、連帯保証人は不要とする。保証料は初回のみ {guarantee_fee_months} を上限とし、更新時の保証料は徴収しない。",
    "jp.renewal-fee": "更新料は賃料の {renewal_fee_months} とし、事務手数料はこれに含む。更新後の2年間は賃料を変更しない。",
    "jp.late-damage": "遅延損害金は年14.6%とする。",
    "jp.catch-all": "本契約に定めのない事項は、民法、借地借家法および原状回復ガイドラインに従う。",
}

JA_PLAIN = {
    "minpo-606": "賃貸人は、賃借人が使用収益するために必要な修繕をする義務を負います。",
    "minpo-621": "賃借人は、通常の損耗を除き、受け取った状態に復して返還します。",
    "mlit-guideline": "通常の生活による損耗と経年劣化は貸主負担、それを超える損傷が借主負担です。",
    "shohi-10": "実際の損害に比べて過大な違約金は無効です。",
    "shohi-9": "事業者の責任を全部免責する条項は無効です。",
    "minpo-90": "合理的理由なく国籍を理由に排除する条項は公序良俗に反します。",
    "takken-35": "契約前に宅建士が重要事項を書面で説明する義務があります。",
    "takken-37": "契約書面は借主に交付されなければなりません。",
    "minpo-611": "賃借物の一部が滅失した場合、賃料は割合に応じて減額されます。",
    "interest-limit": "法定上限を超える利息は請求できません。",
}
