#!/usr/bin/env python3
"""Render the bundled lease scans that ship with the demo.

Judges should be able to open the app with no API key and still scan a real
document.  These pages are generated once (deterministically, from the texts
below), saved as PNG, and shipped with a sidecar manifest that carries the
text lines and their pixel boxes.  The offline scanner reads that manifest, so
the highlight overlay lands on the exact printed line — the same contract a
real OCR engine would have to produce.
"""

from __future__ import annotations

import hashlib
import json
import os
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets" / "samples"

W, H = 1240, 1754  # A4 at 150 dpi
MARGIN_X, MARGIN_TOP = 96, 92
BODY_SIZE = 26
LINE_H = 45
TITLE_SIZE = 38

FONT_SERIF = "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf"
FONT_SERIF_BOLD = "/usr/share/fonts/truetype/liberation/LiberationSerif-Bold.ttf"
FONT_CJK = "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.otf"
FONT_CJK_BOLD = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf"


def font(lang: str, size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    if lang in ("ko", "ja"):
        return ImageFont.truetype(FONT_CJK_BOLD if bold else FONT_CJK, size)
    return ImageFont.truetype(FONT_SERIF_BOLD if bold else FONT_SERIF, size)


# --------------------------------------------------------------------------
# the documents
# --------------------------------------------------------------------------
# block = (clause_index or None for header, [line, ...])

SAMPLES: list[dict] = [
    {
        "id": "kr-jeonse-gangneung",
        "preset": "kr",
        "lang": "ko",
        "label": "전세 1억 · 강릉 교동 (외국인 거주)",
        "label_en": "Jeonse ₩100M · Gangneung (foreign tenant)",
        "title": "주택임대차계약서",
        "subtitle": "임대차 목적물: 강원도 강릉시 교동 000-0 ○○아파트 101동 502호",
        "blocks": [
            (None, ["임대인: 김○수 (820101-1○○○○○○)   임차인: A. NOVAK (외국인등록번호 000000-0000000)"]),
            (None, ["보증금 금 일억 원정(₩100,000,000)   월 차임 금 오십만 원정(₩500,000)"]),
            (None, ["계약기간: 2027년 1월 1일 ~ 2027년 12월 31일 (12개월)"]),
            (1, ["제1조 (목적) 임대인은 위 부동산을 임차인에게 주거용으로 임대하고, 임차인은 이를 인도받아 사용·수익한다."]),
            (2, ["제2조 (차임) 월 차임은 금 500,000원으로 하며 매월 1일까지 임대인 계좌로 지급한다. 지급이 지체되는 경우 월 3%의 연체료를 가산한다."]),
            (3, ["제3조 (보증금의 반환) 보증금은 임대차 종료 시 반환한다. 임대인은 반환의 시기와 방법을 별도로 정하지 아니하며, 임차인은 이에 이의를 제기하지 않는다."]),
            (4, ["제4조 (수선 및 관리) 임대차기간 중 발생하는 모든 수리비, 배관·보일러·누수·곰팡이 등 시설의 하자 보수비는 임차인이 전액 부담한다. 관리비와 수선충당금은 별도로 임차인이 부담한다."]),
            (5, ["제5조 (원상복구) 임차인은 퇴거 시 도배·장판 및 모든 시설을 신규로 교체하여 원상복구하여야 하며, 이를 이행하지 아니하는 경우 그 비용을 보증금에서 전액 공제한다."]),
            (6, ["제6조 (전입신고·확정일자) 임차인은 전입신고 및 확정일자에 관하여 임대인의 협조가 필요한 경우 임대인이 지정하는 일정에 따라야 한다."]),
            (7, ["제7조 (해지 및 위약금) 임차인이 중도 해지하는 경우 2개월분 차임 상당의 위약금을 지급하고 보증금은 반환받지 못한다. 임대인은 언제든지 계약을 해지할 수 있다."]),
            (8, ["제8조 (출입 및 점검) 임대인은 사전 통지 없이 임차 주택에 출입하여 점검할 수 있다."]),
            (9, ["제9조 (반려동물) 임차인은 반려동물을 사육할 수 없으며, 위반 시 즉시 계약이 해지되고 보증금은 몰수된다."]),
            (10, ["제10조 (고지의무) 임대인은 근저당권 설정 여부 및 전세보증금 반환보증 가입 여부를 고지하지 아니하며, 임차인은 이에 관하여 이의를 제기하지 아니한다."]),
            (11, ["제11조 (갱신) 갱신 시 임대인은 시세에 따라 차임을 인상할 수 있으며 임차인은 이를 수락한다."]),
            (12, ["제12조 (비용) 분쟁 발생 시 중개보수 및 소송비용은 임차인이 부담한다."]),
            (None, ["2026년 12월 8일"]),
            (None, ["임대인 (인) ____________________        임차인 (서명) ____________________"]),
        ],
        "seal": True,
    },
    {
        "id": "us-nyc-studio",
        "preset": "us-nyc",
        "lang": "en",
        "label": "NYC studio · international student",
        "label_en": "NYC studio · international student",
        "title": "RESIDENTIAL LEASE AGREEMENT",
        "subtitle": "Premises: 245 East 24th Street, Apt 4C, New York, NY 10010",
        "blocks": [
            (None, ["Landlord: KIPS BAY HOLDINGS LLC    Tenant: M. OKAFOR (F-1 visa)"]),
            (None, ["Term: 12 months, commencing February 1, 2027    Rent: $2,850 per month"]),
            (1, ["1. RENT. Tenant shall pay rent on the first day of each month. A late charge of $150 is due if rent is not received within two days of the due date."]),
            (2, ["2. SECURITY DEPOSIT. Tenant shall deposit $5,700 with Landlord. The deposit is non-refundable and may be retained for any damage, cleaning or unpaid rent. No itemization or return deadline applies."]),
            (3, ["3. REPAIRS. Tenant shall be responsible for all repairs and maintenance in the apartment, including plumbing, heating and appliances. Tenant shall not withhold rent for any reason."]),
            (4, ["4. ENTRY. Landlord or its agent may enter the apartment at any time without prior notice to inspect or show the premises."]),
            (5, ["5. SUBLETTING. Tenant may not sublet or assign the apartment under any circumstances. Any guest staying more than three consecutive nights requires written approval."]),
            (6, ["6. EARLY TERMINATION. Tenant may terminate only by written notice at least 90 days before the move-out date and shall pay a penalty equal to two months' rent."]),
            (7, ["7. HOLDOVER. If Tenant remains after expiration, Tenant shall pay double rent for each month of holdover."]),
            (8, ["8. LIABILITY. Landlord shall not be liable for any injury, loss or damage in the apartment or building, whether caused by Landlord's negligence or otherwise. Tenant waives all claims."]),
            (9, ["9. ATTORNEY FEES. In any dispute, Tenant shall pay Landlord's reasonable attorney fees, expert fees and court costs."]),
            (10, ["10. PETS. No pets of any kind. Landlord may terminate this lease immediately upon discovery of a pet."]),
            (11, ["11. CONDITION. Tenant accepts the apartment \"as is\" and waives any claim that the apartment is not habitable."]),
            (12, ["12. RENT INCREASE. Landlord may increase rent at any time upon thirty (30) days' notice."]),
            (13, ["13. GOVERNING LAW. This agreement is governed by the laws of the State of New York."]),
            (None, ["Signed: ______________________  (Landlord)          ______________________  (Tenant)"]),
            (None, ["Date: December 8, 2026"]),
        ],
        "seal": False,
    },
    {
        "id": "us-ca-shared",
        "preset": "us-ca",
        "lang": "en",
        "label": "Los Angeles 1-bed · shared lease",
        "label_en": "Los Angeles 1-bed · shared lease",
        "title": "CALIFORNIA RESIDENTIAL LEASE",
        "subtitle": "Premises: 1200 Sawtelle Blvd, Unit 12, Los Angeles, CA 90025",
        "blocks": [
            (None, ["Landlord: SAWTELLE 12 LP    Tenants: J. PARK, L. MEYER    Term: 12 months from March 1, 2027"]),
            (None, ["Rent: $2,400 per month    Parking space: one (1), included"]),
            (1, ["1. SECURITY DEPOSIT. Tenant shall pay a security deposit of $7,200 (three months' rent). The deposit is non-refundable and may be applied to cleaning, painting, carpet replacement or unpaid rent at Landlord's sole discretion. Any refund will be made within 60 days of move-out."]),
            (2, ["2. MAINTENANCE. Tenant is responsible for all repairs, including plumbing, electrical, heating and appliance repair, except structural repairs. Tenant accepts the unit \"as is\" and waives the implied warranty of habitability."]),
            (3, ["3. ENTRY. Landlord may enter the unit at any time without notice to inspect, repair or show the unit."]),
            (4, ["4. DEDUCTIONS. At move-out Tenant shall pay for replacement of carpet and full repainting, in addition to ordinary wear and tear."]),
            (5, ["5. LATE FEES. A late fee of $200 is due on the second day of delinquency, plus $25 for each additional day rent remains unpaid."]),
            (6, ["6. RENT INCREASES. Landlord may increase rent by any amount with thirty (30) days' notice."]),
            (7, ["7. ATTORNEY FEES. In any action arising from this lease, Tenant shall pay Landlord's attorney fees and costs."]),
            (8, ["8. SUBLETTING. Tenant may not sublet or assign the unit under any circumstances."]),
            (9, ["9. MOLD. Tenant acknowledges that the unit may contain mold and waives all claims relating thereto."]),
            (10, ["10. PETS. No pets. Landlord may terminate immediately upon discovery of a pet."]),
            (11, ["11. UTILITIES. Tenant pays water, gas and electricity. Landlord pays nothing."]),
            (12, ["12. NOTICES. Notices may be delivered by email or by posting on the door."]),
            (None, ["Executed at Los Angeles, California on December 8, 2026."]),
            (None, ["Landlord: ______________________           Tenant: ______________________"]),
        ],
        "seal": False,
    },
    {
        "id": "uk-london-ast",
        "preset": "uk-london",
        "lang": "en",
        "label": "London AST · 6-week deposit",
        "label_en": "London AST · 6-week deposit",
        "title": "ASSURED SHORTHOLD TENANCY AGREEMENT",
        "subtitle": "Property: Flat 6, 12 Bethnal Green Road, London E1 6GY",
        "blocks": [
            (None, ["Landlord: BETHNAL GREEN PROPERTIES LTD    Tenant: S. HUSSAIN    Term: 12 months from 1 February 2027"]),
            (None, ["Rent: £1,950 per calendar month, payable in advance"]),
            (1, ["1. DEPOSIT. The Tenant shall pay a deposit of £5,850 (six weeks' rent). The deposit will be held by the Landlord and is partly non-refundable (£600 will be retained for professional cleaning). The deposit need not be registered with a tenancy deposit scheme."]),
            (2, ["2. FEES. The Tenant shall pay an administration fee of £180, a referencing fee of £95 and an inventory fee of £120 on signing. A renewal fee of £90 is payable at renewal."]),
            (3, ["3. REPAIRS. The Tenant is responsible for all minor and major repairs, including all appliances, plumbing and the boiler, up to a maximum of £500 per item."]),
            (4, ["4. ENTRY. The Landlord may enter the property at any time and without notice for inspection, repairs or viewings."]),
            (5, ["5. CERTIFICATES. The Landlord confirms that no gas safety certificate, EPC or EICR will be provided, as the Tenant arranges these directly."]),
            (6, ["6. BREAK CLAUSE. The Tenant may break the tenancy after six months on two months' written notice and payment of a break fee equal to two months' rent. The Landlord may break at any time on seven days' notice."]),
            (7, ["7. RENT INCREASES. The Landlord may increase the rent by 8% on each anniversary of the tenancy."]),
            (8, ["8. SUBLETTING. Subletting is strictly prohibited. The Tenant may not take in a lodger."]),
            (9, ["9. END OF TENANCY. The Tenant shall pay the full cost of redecoration on vacating, whether or not the decoration has been damaged."]),
            (10, ["10. COUNCIL TAX. The Tenant is liable for council tax, water, gas and electricity."]),
            (11, ["11. PETS. No pets without the Landlord's consent, which may be withheld at the Landlord's absolute discretion."]),
            (12, ["12. NOTICES. Notices to the Tenant may be served by email or by posting on the door."]),
            (13, ["13. GOVERNING LAW. This tenancy is governed by the laws of England and Wales."]),
            (None, ["Signed by the Landlord: ____________________     Signed by the Tenant: ____________________"]),
        ],
        "seal": False,
    },
    {
        "id": "jp-tokyo-mansion",
        "preset": "jp-tokyo",
        "lang": "ja",
        "label": "東京 1K · 敷金2ヶ月",
        "label_en": "Tokyo 1K · 2-month deposit",
        "title": "賃貸借契約書（普通借家）",
        "subtitle": "物件: 東京都荒川区西日暮里3-2-1 コーポ田中 202号室",
        "blocks": [
            (None, ["賃貸人: 田中不動産株式会社   賃借人: R. SILVA   期間: 2027年4月1日〜2029年3月31日"]),
            (None, ["賃料 月額95,000円   管理費 月額8,000円   敷金 190,000円   礼金 95,000円"]),
            (1, ["第1条（賃料）賃料は月額95,000円とし、毎月末日までに翌月分を支払う。支払を遅延した場合は年18%の遅延損害金を支払う。"]),
            (2, ["第2条（敷金）敷金は賃料の2ヶ月分とし、うち1ヶ月分は償却され、返還しない。残額は退去後相当期間を経過した後に返還する。"]),
            (3, ["第3条（保証会社）賃借人は保証会社の利用を必須とし、保証料は賃借人負担とする。連帯保証人を1名設定すること。"]),
            (4, ["第4条（原状回復）賃借人は退去時に、ハウスクリーニング代、クロス全張替え、床の張替え、エアコンクリーニング代を全て実費負担する。経年劣化による損耗も含む。"]),
            (5, ["第5条（修繕）室内の水回り、給湯器、エアコンその他設備の修繕費は全て賃借人が負担する。"]),
            (6, ["第6条（解約）賃借人は解約の2ヶ月以上前に書面で通知しなければならない。1年未満で解約する場合、違約金として賃料2ヶ月分を支払う。"]),
            (7, ["第7条（禁止事項）ペットの飼育、楽器の演奏、外国人の同居を禁止する。違反した場合、直ちに契約を解除し、敷金は返還しない。"]),
            (8, ["第8条（立入り）賃貸人は賃借人に断りなく室内に立ち入ることができる。"]),
            (9, ["第9条（退去立会い）退去時は立会いを必須とし、現金にて精算する。金額は賃貸人が指定する業者の見積りによる。"]),
            (10, ["第10条（更新）更新料は賃料の1ヶ月分とし、更新事務手数料10,000円を要する。"]),
            (11, ["第11条（保険）賃借人は賃貸人が指定する火災保険に加入しなければならない。"]),
            (12, ["第12条（特約）本契約に定めのない事項は、賃貸人の指示に従うものとする。"]),
            (None, ["2026年12月8日  賃貸人 印 ／ 賃借人 署名 ____________________"]),
        ],
        "seal": True,
    },
    {
        "id": "kr-clean-shortterm",
        "preset": "kr",
        "lang": "ko",
        "label": "단기 6개월 · 표준 조항 (대조군)",
        "label_en": "6-month short let · fair clauses (control)",
        "title": "주택임대차계약서 (단기)",
        "subtitle": "임대차 목적물: 서울특별시 마포구 성산동 00-0 ○○빌라 302호",
        "blocks": [
            (None, ["임대인: 이○영    임차인: D. KIM (재외국민)    기간: 2027년 1월 1일 ~ 2027년 6월 30일"]),
            (None, ["보증금 ₩20,000,000    월 차임 ₩900,000    관리비 ₩70,000 (수선충당금 없음)"]),
            (1, ["제1조 (목적) 임대인은 위 주택을 임차인에게 주거용으로 임대한다."]),
            (2, ["제2조 (보증금 반환) 임대인은 임대차 종료일로부터 14일 이내에 보증금 전액을 임차인 명의 계좌로 반환한다. 반환 지연 시 지연일수에 따라 연 12%의 지연이자를 가산한다."]),
            (3, ["제3조 (수선) 임차인의 고의·과실이 없는 누수, 배관, 보일러, 곰팡이 등 주요 설비의 하자 보수는 임대인이 부담한다. 전구·필터 등 소모품은 임차인이 부담한다."]),
            (4, ["제4조 (전입신고 및 확정일자) 임대인은 임차인의 전입신고에 협조하고, 확정일자 및 임차권등기명령 절차를 안내한다. 근저당권 설정 사실을 계약 체결 전에 고지한다."]),
            (5, ["제5조 (원상복구) 임차인은 통상의 마모를 제외하고 입주 당시 상태로 원상복구한다. 퇴거 시 시설물 목록과 대조하여 정산하며, 항목별 내역서를 교부한다."]),
            (6, ["제6조 (출입) 임대인은 수리·점검을 위하여 24시간 전에 서면 또는 문자로 통지한 후 출입한다. 긴급한 경우는 예외로 한다."]),
            (7, ["제7조 (갱신) 계약 갱신 시 차임 인상은 주택임대차보호법이 정한 5% 범위를 초과하지 아니한다."]),
            (8, ["제8조 (반려동물) 반려동물 사육은 임대인의 서면 동의를 받아 가능하며, 동의 없이 사육한 경우 14일의 시정 기간을 부여한다."]),
            (9, ["제9조 (해지) 임차인은 30일 전 통지로 계약을 해지할 수 있으며, 이 경우 위약금은 부과하지 아니한다."]),
            (None, ["2026년 12월 8일   임대인 (인) ______________   임차인 (서명) ______________"]),
        ],
        "seal": True,
    },
]


# --------------------------------------------------------------------------
# rendering
# --------------------------------------------------------------------------
def wrap(draw: ImageDraw.ImageDraw, text: str, fnt, max_width: int) -> list[str]:
    """Wrap on spaces for latin text, on characters for CJK."""
    if not text:
        return [""]
    cjk = any("\u4e00" <= ch <= "\u9fff" or "\u3040" <= ch <= "\u30ff" for ch in text)
    if cjk:
        lines, cur = [], ""
        for ch in text:
            trial = cur + ch
            if draw.textlength(trial, font=fnt) > max_width and cur:
                lines.append(cur)
                cur = ch
            else:
                cur = trial
        if cur:
            lines.append(cur)
        return lines
    words = text.split(" ")
    lines, cur = [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=fnt) > max_width and cur:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    return lines


def render(sample: dict, rng: random.Random) -> tuple[Image.Image, list[dict]]:
    page = Image.new("RGB", (W, H), (250, 249, 245))
    draw = ImageDraw.Draw(page)

    # paper grain
    grain = np.array(page).astype(np.int16)
    noise = np.random.default_rng(rng.randint(0, 2**31)).normal(0, 4.5, (H, W, 1))
    grain = np.clip(grain + noise, 0, 255).astype(np.uint8)
    page = Image.fromarray(grain)
    draw = ImageDraw.Draw(page)

    # faint double rule border, like a printed form
    draw.rectangle([38, 38, W - 38, H - 38], outline=(206, 202, 192), width=1)
    draw.rectangle([44, 44, W - 44, H - 44], outline=(214, 210, 200), width=1)

    f_title = font(sample["lang"], TITLE_SIZE, bold=True)
    f_sub = font(sample["lang"], 21)
    f_body = font(sample["lang"], BODY_SIZE)

    y = MARGIN_TOP
    title_w = draw.textlength(sample["title"], font=f_title)
    draw.text(((W - title_w) / 2, y), sample["title"], font=f_title, fill=(28, 28, 30))
    y += TITLE_SIZE + 14
    sub_w = draw.textlength(sample["subtitle"], font=f_sub)
    draw.text(((W - sub_w) / 2, y), sample["subtitle"], font=f_sub, fill=(70, 70, 74))
    y += 30
    draw.line([MARGIN_X, y, W - MARGIN_X, y], fill=(120, 120, 124), width=1)
    y += 26

    lines: list[dict] = []
    for clause, text_lines in sample["blocks"]:
        for raw in text_lines:
            fnt = f_body
            for piece in wrap(draw, raw, fnt, W - 2 * MARGIN_X):
                draw.text((MARGIN_X, y), piece, font=fnt, fill=(34, 34, 38))
                w = draw.textlength(piece, font=fnt)
                lines.append(
                    {
                        "text": piece,
                        "bbox": [MARGIN_X, int(y), int(MARGIN_X + w), int(y + LINE_H - 6)],
                        "clause": clause,
                    }
                )
                y += LINE_H
        y += 6

    if sample.get("seal"):
        # a red seal, like a Korean/Japanese inkan
        cx, cy, r = W - 210, H - 300, 54
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(178, 34, 34), width=4)
        f_seal = font("ko", 30, bold=True)
        seal_text = "인"
        tw = draw.textlength(seal_text, font=f_seal)
        draw.text((cx - tw / 2, cy - 22), seal_text, font=f_seal, fill=(178, 34, 34))

    # scanner shadow at the edges + soften
    page = page.filter(ImageFilter.GaussianBlur(0.4))
    edge = Image.new("L", (W, H), 0)
    ed = ImageDraw.Draw(edge)
    ed.rectangle([0, 0, W, 26], fill=90)
    ed.rectangle([0, H - 26, W, H], fill=70)
    ed.rectangle([0, 0, 20, H], fill=60)
    page = Image.composite(Image.new("RGB", (W, H), (238, 236, 230)), page, edge.point(lambda v: int(v * 0.55)))
    return page, lines


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = {"generated_by": "tools/make_samples.py", "page": [W, H], "samples": []}
    for i, sample in enumerate(SAMPLES):
        rng = random.Random(1000 + i)
        page, lines = render(sample, rng)
        path = OUT / f"{sample['id']}.jpg"
        page.save(path, "JPEG", quality=78, optimize=True, progressive=True)
        raw = path.read_bytes()
        text = "\n".join(l["text"] for l in lines)
        manifest["samples"].append(
            {
                "id": sample["id"],
                "preset": sample["preset"],
                "lang": sample["lang"],
                "label": sample["label"],
                "label_en": sample["label_en"],
                "file": path.name,
                "mime": "image/jpeg",
                "width": W,
                "height": H,
                "bytes": len(raw),
                "sha256": hashlib.sha256(raw).hexdigest(),
                "text": text,
                "lines": lines,
            }
        )
        print(f"{path.name:28s} {len(raw)/1024:7.1f} KB  {len(lines):3d} lines  {len(text):5d} chars")

    (OUT / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    print("wrote", OUT / "manifest.json")


if __name__ == "__main__":
    main()
