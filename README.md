# 🏠 LeaseShield Voice

**Photograph a lease. A voice agent calls your landlord, cites local tenancy law live when pushed back, and turns timestamped verbal agreements into a signed-ready Lease Addendum.**

**Unlike passive PDF-summary tools, it does not stop at explaining the clause — it negotiates it on a call, with the statute in hand and the landlord's own words on the record.**

**Live demo:** https://leaseshield-voice-twilio.onrender.com
**Call:** +1 737-250-8034 — _Twilio number attached, webhook wired to `/twiml/inbound` (GET+POST). Live-call testing is waiting on Twilio credit (as of 2026-12-10); until it lands, the dashboard runs the same ConversationRelay session._

Built for the **Twilio Voice AI Hackathon — Track 1: The Voice AI Agent**
(Twilio ConversationRelay). Global rental contracts, one phone call, one
addendum.

A first-generation immigrant signs a lease in a language they half-read. The
deposit is two months' rent, every repair is theirs, the deposit is
"non-refundable", and the notice period is 90 days with a two-month penalty.
Nothing here is unusual — which is exactly the problem: the terms are legal
enough to sign and expensive enough to ruin a year.

LeaseShield Voice does the part that normally needs a lawyer and a fluent
speaker: it reads the paper, names the clause, cites the statute that limits
it, **calls the landlord**, negotiates each clause against a written ladder,
and turns the verbal agreement into an addendum with timecodes and verbatim
quotes.

---

## What a judge sees in 30 seconds

1. **Scan** — drop a photo/PDF, or press one of six bundled scans. The page
   appears with red boxes drawn on the exact printed lines.
2. **Findings** — every clause graded `HIGH RISK / NEGOTIABLE / STANDARD`,
   with the statute, the risk in plain language, and before/after wording.
3. **Call** — the agent dials (or the judge role-plays the landlord). When the
   landlord pushes back, the agent cites the statute mid-sentence and names the
   forum the tenant can escalate to.
4. **Addendum** — call ends, the lease addendum is generated with the agreed
   numbers, the unresolved items carried forward, and a **verbal agreement
   record** with timecodes and the landlord's own words.

Screenshots: [`docs/screens/`](docs/screens) — scan, findings, live call with
citations, addendum.

---

## Why this is not a demo wrapper

| Usually | Here |
| --- | --- |
| An LLM decides the numbers | Numbers come from a **statute-anchored ladder** (`src/ladders.py`): anchor → target → walk-away per clause. The language model (if used at all) only rephrases; it can never invent a term. |
| One generic jurisdiction | Five real rulebooks: **NYC, California, Korea, England (AST), Japan (Tokyo 普通借家)** — 59 red-flag rules, 53 statute citations, 16 missing-protection checks. |
| The agent talks, nothing is recorded | Every settled clause stores the **counterparty's verbatim utterance + call timecode** and renders into the addendum. |
| Interrupt handling is "stop audio" | `interrupt` cancels the in-flight token stream; the state machine keeps the clause open and acknowledges. |
| Multilingual = a TTS voice | Language, transcription locale, statute text and rule titles switch **mid-call** (`{"type":"language"}`), and the interpreter column relays meaning, not words. |

---

## Architecture

```mermaid
flowchart LR
  subgraph Client
    U[Browser / judge] -->|photo · PDF · sample| SCAN[Scan panel]
    U -->|mic · typing| WS2[/ws/conversation/]
    U -.->|live transcript| WS3[/ws/live/:id/]
  end

  subgraph Server["aiohttp server (server.py)"]
    SCAN --> OCR[ocr.py<br/>bundled scan · PyMuPDF · vision key · rapidocr]
    OCR --> ENGINE[lease_engine.py<br/>segment · classify · score]
    ENGINE --> API[REST API]
    API --> NEG[negotiation.py<br/>state machine + ladders]
    NEG --> ADD[addendum.py<br/>addendum + verbal record]
    NEG --> RELAY[relay_protocol.py<br/>ConversationRelay frames]
    NEG --> BROKER[broker.py<br/>per-session pub/sub]
    BROKER --> WS3
    INT[interpret.py<br/>meaning relay] --> NEG
  end

  subgraph Twilio
    TW[Twilio Voice] -->|TwiML| T1[/twiml/outbound/]
    TW -->|TwiML| T2[/twiml/inbound/]
    T1 --> RELAY
    T2 --> RELAY
    RELAY <-->|WebSocket JSON| WS1[/ws/conversation/]
  end

  RELAY --> ADD
  NEG -.->|GET| LAW[(statute presets<br/>rules_kr/uk/jp/us_*.py)]
```

**One WebSocket protocol, three clients.** Twilio, the browser microphone and
the judge's dashboard all speak the same ConversationRelay JSON, so the demo
path and the phone path cannot drift apart.

---

## The call, in detail

### Twilio ConversationRelay compliance

| Direction | Message | Where |
| --- | --- | --- |
| Twilio → app | `setup` (sessionId, callSid, customParameters) | `relay_protocol.parse_setup` |
| Twilio → app | `prompt` (`voicePrompt` / `text`, `last`) | `prompt_text`, `prompt_is_final` |
| Twilio → app | `interrupt` (`utteranceUntilInterrupt`) | `interrupt_utterance` |
| Twilio → app | `dtmf` (`digit`) | `dtmf_digit` — `1-9` focus a clause, `*` repeat, `#` end |
| app → Twilio | `text` (`token`, `last`, `interruptible`, `preemptible`) | streamed in ≤120-char chunks, `last` on the final |
| app → Twilio | `language` (`ttsLanguage`, `transcriptionLanguage`) | sent on connect and on every mid-call switch |
| app → Twilio | `play`, `sendDigits`, `end` (`handoffData`) | `relay_protocol` |
| app → Twilio | `error` | unknown/malformed frames are rejected without dropping the call |

**Tool calling.** The agent does not reach into modules directly: four typed
tools (`quote_statute`, `agree_term`, `draft_addendum`, `warm_transfer`) in
`src/tools.py` are what the citation badges, the recorded agreements and the
addendum come from. `GET /api/tools` publishes the schema; `POST /api/tools`
invokes one.

TwiML is built and **validated as XML** before it leaves the server
(`src/twiml.py`, tested): `<Connect><ConversationRelay url=… language=…
ttsProvider=… transcriptionProvider=… interruptible="true" dtmfDetection="true">
<Language/>… <Parameter/>…`.

### Negotiation state machine

```
greeting → ask(anchor) → [accept | counter | reject | question | defer] → settle → next clause → closing
```

* **accept** → agreed at the anchor, a trade is named ("we'll take a 12-month
  term"), next clause.
* **counter** → the offer is ranked on the ladder: at/above target = accepted;
  at walk-away = one nudge, then accepted; worse than walk-away = one nudge with
  a trade, then **UNRESOLVED** and carried into the addendum.
* **reject** → statute + escalation forum are cited, one nudge, then
  **UNRESOLVED**.
* **question** → the statute is quoted, then the same clause is re-asked.
* **defer** → parked in the addendum for written review.
* Never more than one concession per clause without something in return.

Example (Korean lease, 1억 전세): `7일` requested → landlord "30일까지는
가능합니다" → ranked *walk-away* → agent nudges `14일` → still 30 → settled at 30
**with the landlord's sentence and the 12.4s timecode stored**.

### Statute citations during the call

Each rule points at a statute in its jurisdiction preset, and each jurisdiction
carries an escalation forum:

| Jurisdiction | Example citation | Escalation named to the landlord |
| --- | --- | --- |
| NYC | N.Y. Real Property Law § 235-b, GOL § 7-108 | HPD complaint / HP action in Housing Court |
| California | Civ. Code § 1950.5, § 1941.1, § 1954 | repair-and-deduct notice / rent board |
| Korea | 주택임대차보호법 §3·§3-2·§6·§7, 민법 §618·§623·§398 | 주택임대차분쟁조정위원회 / 임차권등기명령 |
| England | Housing Act 2004 s.213, Tenant Fees Act 2019, LTA 1985 s.11 | county court deposit claim / council enforcement |
| Japan | 民法 §606·§621, 国交省 原状回復ガイドライン, 消費者契約法 §10 | 国交省相談窓口 / 少額訴訟 |

### 3-way interpretation (warm transfer)

Pressing **통역사 합류** flips the session into interpreter mode. From then on
every turn is relayed in the second language as *meaning* — "임대인이 3조에
30일을 제시했습니다" / "The landlord offers 30 days on clause 3" — derived from
the negotiation event, not a word-for-word guess, so it works with no key and no
network. With `OPENAI_API_KEY` set the same events also get a fluent rendering
(`interpret.llm_translate`).

### Verbal agreement → addendum

```text
| 시각  | 조항                  | 상태       | “…”                              |
| 12.4s | 보증금 반환 시기·방법 미정 | compromised | “그건 어렵고, 30일까지는 가능합니다.”   |
| 21.8s | 배관·보일러 수리비       | unresolved  | “그건 우리가 못 합니다.”              |
```

The document carries the clause number, the original wording, the amended
wording with the agreed numbers filled in, the statute, the unresolved list,
signature blocks and a SHA-256 of the text (so both sides can prove the copy).

---

## The lease engine

Pure functions, no network, no model — `src/lease_engine.py`.

1. **Segment** — Korean `제N조`, Japanese `第N条`, English `1.` / `ARTICLE I`,
   with a paragraph fallback for unnumbered text; character offsets preserved so
   OCR line boxes can be mapped back.
2. **Classify** — every clause against the jurisdiction's rules
   (regex over the clause text, case-insensitive, Korean/Japanese included);
   the highest-weight match wins; unmatched clauses are `STANDARD`.
3. **Quantify** — each term is compared to its ladder
   (`deposit_return_days`, `repair_deductible`, `notice_days`, `penalty_months`,
   `entry_notice_hours`, `late_fee_pct`, `restoration_months`, `consent_days`,
   `guest_nights`, `rent_increase_pct`, `pet_deposit`, `deposit_scheme_days`,
   `guarantee_fee_months`, `renewal_fee_months`, `safety_cert_days`).
4. **Score** — weighted risk 0–99, readiness = 100 − risk, exposure estimate
   (deposit at risk + penalty + a year of shifted repairs).

### Bundled scans

Six generated pages (`assets/samples`, produced by `tools/make_samples.py`)
come with a sidecar manifest of text lines **and their pixel boxes**, so the
offline demo draws highlights exactly on the printed line:

| Sample | Preset | What it shows |
| --- | --- | --- |
| `kr-jeonse-gangneung` | Korea | 1억 전세, 반환 기한 없음, 수리비 전액, 도배·장판 전면, 근저당 미고지 |
| `kr-clean-shortterm` | Korea | 6개월 단기, 표준 조항 — **대조군, 0건 판정** |
| `us-nyc-studio` | NYC | non-refundable deposit, all repairs, 90일+2개월 위약금 |
| `us-ca-shared` | California | 3개월 보증금, mould waiver, ordinary wear 청구 |
| `uk-london-ast` | England | deposit scheme 미가입, 금지 수수료, no gas/EPC/EICR |
| `jp-tokyo-mansion` | Japan | 敷金償却, 経年劣化 포함 원상복구, 外国人同居禁止 |

---

## Scan intake: four readers, one interface

```text
photo ─┬─ bundled sample (SHA-256 match)  → text + line boxes   (no key, no network)
       ├─ OPENAI_API_KEY / GEMINI_API_KEY → vision transcription (any language)
       └─ rapidocr-onnxruntime installed → local OCR  (no key, any photo)
PDF ───────── PyMuPDF text extraction ─── → text (+ page image for preview)
```

`GET /api/config` reports which readers are live; the UI shows it as
`reader: …` and never fails silently — a scan that cannot be read comes back
with the reason and the install hint.

---

## API

| Method | Path | Purpose |
| --- | --- | --- |
| GET | `/api/config` | presets, sample scans, reader capabilities, Twilio status |
| GET / POST | `/api/tools` | the call agent's tool schema / invoke one tool |
| POST | `/api/scan` | multipart photo/PDF, a raw image/PDF body, **or** `{sample_id}` → analysis + overlay boxes |
| POST | `/api/analyze` | pasted text → analysis |
| POST | `/api/sessions` | open a negotiation for the selected clauses |
| POST | `/api/sessions/{id}/turn` | one landlord utterance → agent reply + events |
| POST | `/api/sessions/{id}/auto` | landlord simulator speaks, agent answers |
| POST | `/api/sessions/{id}/call` | whole simulated call in one request |
| POST | `/api/sessions/{id}/transfer` | warm transfer: interpreter joins |
| POST | `/api/sessions/{id}/end` | close the call, build the addendum |
| GET | `/api/sessions/{id}/addendum?format=md\|html\|json` | the document |
| GET | `/twiml/outbound`, `/twiml/inbound` | ConversationRelay TwiML |
| POST | `/api/call` | place a real Twilio call (503 with a clear message when unconfigured) |
| WS | `/ws/conversation` | ConversationRelay — Twilio or the browser |
| WS | `/ws/live/{id}` | dashboard stream: turns, outcomes, citations, interpreter |

---

## Run it

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt            # aiohttp only
python3 server.py                          # http://localhost:8080
```

Optional, and what each unlocks:

```bash
pip install -r requirements-ocr.txt        # photo OCR (rapidocr) + PDF (PyMuPDF)
export OPENAI_API_KEY=…                    # read any contract photo with a vision model
export GEMINI_API_KEY=…                    # …or Gemini
export TWILIO_ACCOUNT_SID=… TWILIO_AUTH_TOKEN=… TWILIO_PHONE_NUMBER=+1…
export PUBLIC_BASE_URL=https://your-app.onrender.com   # must be public https
```

Nothing above is required for the full flow: the bundled scans, the engine, the
call, the interpreter and the addendum all work offline.

### Twilio setup (5 minutes)

1. Deploy (Render blueprint below, or any host with a public HTTPS URL).
2. Set `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_PHONE_NUMBER`,
   `PUBLIC_BASE_URL`.
3. In Twilio, point the number's **A call comes in** webhook at
   `https://your-app/twiml/inbound` — a judge can call it and role-play the
   landlord.
4. Outbound: `POST /api/call {session_id, to}` → the agent dials, and
   `/twiml/outbound` hands the call to ConversationRelay.

### Deploy

```bash
docker build -t leaseshield . && docker run -p 8080:8080 leaseshield
```

`render.yaml` is a one-click blueprint (free plan, health check `/api/health`,
Python 3.12). Free instances sleep after 15 idle minutes and take ~30 s to wake,
so open the URL once before a judging session. The build installs the optional
local OCR/PDF readers too; without them the bundled scans still work and
`/api/config` says so.

The live instance above runs this blueprint (free plan, health check `/api/health`) and reports
`local_ocr: false`: Render's native Python runtime has no libGL/libgomp for OpenCV, so the six
bundled scans and PDF text (PyMuPDF) are the working readers there. A photo of your own lease
needs a vision key, or the Dockerfile on a host that can install those libraries. It sleeps after
15 idle minutes, so the first visit of a session takes ~30 s to wake.

Measured with the OCR libraries installed (Python 3.12): 130 MB resident when idle, ~215 MB after a
photo of a Korean lease. The free instance stays inside 512 MB; if the OCR build feels heavy, install
only `requirements.txt` — bundled scans and PDF text still work, and `/api/config` reports it.

---

## Tests

```bash
python3 -m unittest discover -t . -s tests     # 151 tests
python3 tools/verify_flow.py                    # headless Chromium, 0 console errors
```

* `tests/test_lease_engine.py` — segmentation in three scripts, per-country
  detection, the clean control contract, scoring, facts, exposure, highlight spans.
* `tests/test_negotiation.py` — ladders in local currency, plan building,
  accept/counter/reject/defer/question, concession limits, verbatim + timecode
  capture, language switch, DTMF, interrupt, warm transfer, intent parsing.
* `tests/test_protocol.py` — ConversationRelay frames both directions, chunking,
  `last` semantics, token limits, TwiML validity and escaping.
* `tests/test_addendum.py` — placeholder rendering per language, counts, hash,
  verbal record, HTML escaping, scan layer + box mapping.
* `tests/test_tools.py` — the agent's tool layer: statute quoting, agreement
  recording with verbatim, addendum drafting, warm transfer, error paths.
* `tests/test_api.py` — HTTP + WebSocket against the real app: scan (bundled,
  upload, local OCR), sessions, full simulated call, addendum, TwiML, 503 without
  Twilio credentials, live event stream.

`tools/verify_flow.py` drives the dashboard in Chromium and fails on any console
error, page error or failed request (12 checks: samples, findings, overlay
boxes, risk ring, first turn, interpreter column, citations, issue outcomes,
addendum, verbal record, session).

---

## Privacy and limits

* Scan images and sessions live **in memory only** and are dropped when the
  process restarts; page images are served to the same browser that uploaded
  them, with `Cache-Control: private`.
* Outbound calls only happen when Twilio credentials are present **and** the
  user presses call — `/api/call` refuses without them.
* The statutory text is reference material, not legal advice. Every citation
  links to the source so both parties can check it, and the addendum says so
  in its footer.
* Figures that change by year (rent caps, deposit caps, fees) are stated with
  their statute and a "verify the current figure" note where the law is in flux.

---

## Repo layout

```
server.py                 entry point (aiohttp)
src/
  lease_engine.py         segment · classify · score · exposure
  rules_us_nyc.py …       5 jurisdiction rulebooks (59 rules, 53 statutes)
  ladders.py              negotiation ladders, locale-aware number phrasing
  negotiation.py          plans, state machine, 4-language phrases, simulator
  agent.py                ConversationRelay orchestration, warm transfer
  relay_protocol.py       protocol frames both directions
  twiml.py                TwiML builders + validators
  interpret.py            meaning-level interpreter relay
  addendum.py             addendum + verbal agreement record
  ocr.py                  bundled scans, PDF, vision, local OCR, box mapping
  broker.py               per-session pub/sub for the dashboard
  http_api.py             REST + WebSocket routes
static/                   dashboard (no build step)
assets/samples/           six generated lease scans + manifest
tools/make_samples.py     regenerates the scans
tools/verify_flow.py      headless end-to-end check
tests/                    151 unit + integration tests
docs/screens/             dashboard screenshots
```

MIT licensed.
