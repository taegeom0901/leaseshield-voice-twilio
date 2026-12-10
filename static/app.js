/* LeaseShield Voice — dashboard.
   No framework, no build step: the page talks to the same HTTP and WebSocket
   endpoints a Twilio call uses, so what a judge clicks is what a phone does. */

const $ = (sel, root = document) => root.querySelector(sel);
const $$ = (sel, root = document) => Array.from(root.querySelectorAll(sel));

const TTS_LOCALE = { ko: "ko-KR", en: "en-US", ja: "ja-JP", es: "es-ES" };
const LANG_NAME = { ko: "한국어", en: "English", ja: "日本語", es: "Español" };

const state = {
  lang: "ko",
  preset: "kr",
  config: null,
  analysis: null,
  selected: new Set(),
  session: null,
  mode: "auto",
  ws: null,
  liveWs: null,
  recog: null,
  listening: false,
  busy: false,
  filter: "all",
  streaming: null,
  addendumHtml: "",
  sampleThumbs: {},
};

/* ─────────────────────────────── boot ─────────────────────────────── */

async function boot() {
  try {
    const cfg = await getJSON("/api/config");
    state.config = cfg;
    const reader = cfg.capabilities.vision
      ? `reader: ${cfg.capabilities.vision} vision`
      : cfg.capabilities.local_ocr
        ? "reader: local OCR"
        : "reader: bundled scans";
    $("#readerChip").textContent = reader;
    $("#readerChip").classList.toggle("ok", Boolean(cfg.capabilities.vision || cfg.capabilities.local_ocr));
    const tw = $("#twilioChip");
    tw.textContent = cfg.twilio.configured ? `twilio: ${cfg.twilio.number}` : "twilio: 시뮬레이션";
    tw.classList.add(cfg.twilio.configured ? "ok" : "warn");

    const preset = $("#presetSelect");
    preset.innerHTML = "";
    cfg.presets.forEach((p) => {
      const o = document.createElement("option");
      o.value = p.id;
      o.textContent = `${p.label_local} · ${p.rules} rules · ${p.instrument}`;
      preset.appendChild(o);
    });
    preset.value = state.preset;
    preset.addEventListener("change", () => {
      state.preset = preset.value;
      const match = cfg.samples.find((s) => s.preset === state.preset);
      highlightSamples(match ? match.id : null);
    });

    const callLang = $("#callLang");
    callLang.innerHTML = "";
    Object.entries(LANG_NAME).forEach(([k, v]) => {
      const o = document.createElement("option");
      o.value = k;
      o.textContent = v;
      callLang.appendChild(o);
    });
    callLang.value = state.lang;

    renderSamples(cfg.samples);
    wireLangSwitch();
    wireScan();
    wireTabs();
    wireFilters();
    wireCall();
    wireStepper();
    step("scan");
  } catch (err) {
    showScanError(`서버 연결 실패: ${err.message}`);
  }
}

function wireLangSwitch() {
  $$(".lang-switch button").forEach((b) =>
    b.addEventListener("click", () => {
      $$(".lang-switch button").forEach((x) => x.classList.remove("on"));
      b.classList.add("on");
      state.lang = b.dataset.lang;
      $("#callLang").value = state.lang;
    })
  );
}

function renderSamples(samples) {
  const strip = $("#sampleStrip");
  strip.innerHTML = "";
  samples.forEach((s) => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "sample";
    btn.dataset.sample = s.id;
    btn.dataset.preset = s.preset;
    btn.innerHTML = `<img src="${s.url}" alt="" loading="lazy"><span><b>${esc(s.label)}</b>${esc(s.label_en && s.label_en !== s.label ? s.label_en : "")}<br>${s.lines} lines · ${Math.round(s.bytes / 1024)}KB</span>`;
    btn.addEventListener("click", () => scanSample(s));
    strip.appendChild(btn);
  });
}

function highlightSamples(id) {
  $$(".sample").forEach((b) => {
    b.style.borderColor = b.dataset.sample === id ? "var(--accent)" : "";
    b.style.background = b.dataset.sample === id ? "#0f1a15" : "";
  });
}

/* ─────────────────────────────── scanning ─────────────────────────────── */

function wireScan() {
  const dz = $("#dropzone");
  const input = $("#fileInput");
  $("#cameraBtn").addEventListener("click", (e) => {
    e.stopPropagation();
    input.setAttribute("capture", "environment");
    input.click();
  });
  $("#pickBtn").addEventListener("click", (e) => {
    e.stopPropagation();
    input.removeAttribute("capture");
    input.click();
  });
  dz.addEventListener("click", () => input.click());
  dz.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); input.click(); }
  });
  input.addEventListener("change", () => {
    if (input.files && input.files[0]) uploadFile(input.files[0]);
  });
  ["dragenter", "dragover"].forEach((ev) =>
    dz.addEventListener(ev, (e) => { e.preventDefault(); dz.classList.add("over"); })
  );
  ["dragleave", "drop"].forEach((ev) =>
    dz.addEventListener(ev, (e) => { e.preventDefault(); dz.classList.remove("over"); })
  );
  dz.addEventListener("drop", (e) => {
    const f = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
    if (f) uploadFile(f);
  });
  $("#pasteAnalyze").addEventListener("click", analyzeText);
}

function wireTabs() {
  $$(".tab").forEach((t) =>
    t.addEventListener("click", () => {
      $$(".tab").forEach((x) => { x.classList.remove("on"); x.setAttribute("aria-selected", "false"); });
      t.classList.add("on");
      t.setAttribute("aria-selected", "true");
      $("#tab-upload").hidden = t.dataset.tab !== "upload";
      $("#tab-paste").hidden = t.dataset.tab !== "paste";
    })
  );
}

function progress(pct, stepName, meta) {
  $("#scanProgress").hidden = false;
  $(".bar i").style.width = `${pct}%`;
  $$(".scan-steps span").forEach((s) => {
    const order = ["upload", "ocr", "clauses", "statutes"];
    const idx = order.indexOf(s.dataset.s);
    const cur = order.indexOf(stepName);
    s.classList.toggle("on", s.dataset.s === stepName);
    s.classList.toggle("done", idx < cur);
  });
  if (meta) $("#scanMeta").textContent = meta;
}

function showScanError(msg) {
  const box = $("#scanError");
  box.hidden = false;
  box.innerHTML = `<b>스캔 실패</b><br>${esc(msg)}`;
}

async function uploadFile(file) {
  const form = new FormData();
  form.append("file", file);
  form.append("preset", state.preset);
  form.append("lang", state.preset === "kr" ? "ko" : state.lang);
  await runScan(form, `${file.name} · ${(file.size / 1024).toFixed(0)}KB`);
}

async function scanSample(sample) {
  highlightSamples(sample.id);
  state.preset = sample.preset;
  $("#presetSelect").value = sample.preset;
  await runScan(
    JSON.stringify({ sample_id: sample.id, preset: sample.preset, lang: sample.lang }),
    `샘플 스캔 · ${sample.label}`
  );
}

async function runScan(body, label) {
  $("#scanError").hidden = true;
  progress(12, "upload", label);
  state.busy = true;
  const t0 = performance.now();
  try {
    setTimeout(() => progress(46, "ocr"), 180);
    const res = await fetch("/api/scan", {
      method: "POST",
      body: body instanceof FormData ? body : body,
      headers: body instanceof FormData ? {} : { "Content-Type": "application/json" },
    });
    const data = await res.json();
    if (!res.ok || !data.ok) {
      showScanError(explainScanError(data));
      $("#scanProgress").hidden = true;
      return;
    }
    progress(72, "clauses");
    await sleep(160);
    progress(90, "statutes");
    await sleep(120);
    progress(100, "statutes", `${data.scan.engine} · ${data.scan.chars} chars · ${Math.round(performance.now() - t0)}ms`);
    state.analysis = data.analysis;
    state.selected.clear();
    data.analysis.findings.forEach((f) => {
      if (f.status !== "standard") state.selected.add(f.rule_id);
    });
    renderAnalysis(data.analysis, data.scan);
    step("analysis");
  } catch (err) {
    showScanError(err.message);
  } finally {
    state.busy = false;
  }
}

function explainScanError(data) {
  const caps = data.capabilities || {};
  const lines = [data.reason ? `reason: ${data.reason}` : (data.error || "unknown")];
  (data.warnings || []).forEach((w) => lines.push(`· ${w}`));
  if (data.reason === "no_reader") {
    lines.push(
      `판독 엔진이 없습니다. OPENAI_API_KEY 또는 GEMINI_API_KEY를 설정하거나 rapidocr-onnxruntime을 설치하면 사진을 직접 읽습니다. 지금은 아래 샘플 스캔으로 전체 흐름을 확인할 수 있습니다.`
    );
  }
  if (caps.bundled_samples) lines.push(`번들 샘플 ${caps.bundled_samples}종 사용 가능`);
  return lines.join("<br>");
}

async function analyzeText() {
  const text = $("#pasteText").value.trim();
  if (text.length < 40) { showScanError("계약서 원문을 40자 이상 입력해 주세요."); return; }
  $("#scanError").hidden = true;
  try {
    const data = await postJSON("/api/analyze", { text, jurisdiction: state.preset, lang: state.lang });
    state.analysis = data.analysis;
    state.selected.clear();
    data.analysis.findings.forEach((f) => { if (f.status !== "standard") state.selected.add(f.rule_id); });
    renderAnalysis(data.analysis, { source: "pasted-text", engine: "lease_engine", page_url: null, chars: text.length, ms: 0 });
    step("analysis");
  } catch (err) {
    showScanError(err.message);
  }
}

/* ─────────────────────────────── analysis ─────────────────────────────── */

function renderAnalysis(a, scan) {
  $("#analysis").hidden = false;
  const s = a.score;
  $("#riskNum").textContent = s.risk;
  $("#riskRing").style.setProperty("--p", Math.max(4, s.risk));
  $("#riskRing").style.setProperty("--high", s.risk > 66 ? "var(--high)" : s.risk > 33 ? "var(--neg)" : "var(--accent)");
  $("#statHigh").textContent = s.counts.high;
  $("#statNeg").textContent = s.counts.negotiable;
  $("#statMissing").textContent = s.counts.missing;
  const ex = a.exposure;
  $("#statExposure").textContent = ex.total ? `${ex.currency_symbol}${Math.round(ex.total).toLocaleString()}` : "—";
  $("#statExposure").parentElement.title =
    `보증금 ${ex.currency_symbol}${Math.round(ex.deposit_at_risk).toLocaleString()} + 위약금 ${ex.currency_symbol}${Math.round(ex.penalty).toLocaleString()} + 수리 리스크 ${ex.currency_symbol}${Math.round(ex.repair_year_estimate).toLocaleString()}`;
  $("#engineBadge").innerHTML = [
    `<span class="chip">${esc(a.jurisdiction.label_local)}</span>`,
    `<span class="chip">${esc(scan.engine || a.scan?.engine || "—")}</span>`,
    `<span class="chip">${scan.source || a.scan?.source || "—"}</span>`,
    `<span class="chip">${a.clauses.length} clauses · ${a.score.clauses} scanned</span>`,
    a.scan?.confidence ? `<span class="chip">confidence ${(a.scan.confidence * 100).toFixed(0)}%</span>` : "",
  ].join("");

  $("#docMeta").textContent = `${a.jurisdiction.instrument} · ${a.lang.toUpperCase()} · ${a.facts.rent ? `rent ${ex.currency_symbol}${Math.round(a.facts.rent).toLocaleString()}` : ""}`;
  const img = $("#pageImg");
  const boxes = $("#pageBoxes");
  boxes.innerHTML = "";
  if (scan.page_url) {
    img.src = scan.page_url;
    img.style.display = "block";
    img.onload = () => drawBoxes(a);
    if (img.complete) drawBoxes(a);
  } else {
    img.removeAttribute("src");
    img.style.display = "none";
    boxes.innerHTML = `<div style="position:absolute;inset:0;display:grid;place-items:center;color:#6b6255;font-family:var(--sans);font-size:13px">텍스트 입력 — 스캔 이미지 없음</div>`;
  }
  renderFindings(a);
  renderMissing(a);
  updateStartBar();
}

function drawBoxes(a) {
  const img = $("#pageImg");
  const boxes = $("#pageBoxes");
  boxes.innerHTML = "";
  if (!img.naturalWidth) return;
  const useNat = img.naturalWidth > 20;
  const W = useNat ? img.naturalWidth : 1240;
  const H = useNat ? img.naturalHeight : 1754;
  a.findings.forEach((f) => {
    if (!f.bbox || f.status === "standard") return;
    const [x0, y0, x1, y1] = f.bbox;
    const d = document.createElement("div");
    d.className = "box" + (f.status === "negotiable" ? " neg" : "");
    d.dataset.rule = f.rule_id;
    d.style.left = `${(x0 / W) * 100}%`;
    d.style.top = `${(y0 / H) * 100}%`;
    d.style.width = `${((x1 - x0) / W) * 100}%`;
    d.style.height = `${((y1 - y0) / H) * 100}%`;
    d.title = f.title;
    boxes.appendChild(d);
  });
}

function renderFindings(a) {
  const root = $("#findings");
  root.innerHTML = "";
  a.findings.forEach((f) => {
    const el = document.createElement("div");
    el.className = `finding ${f.status}`;
    el.dataset.rule = f.rule_id;
    el.dataset.status = f.status;
    const checked = state.selected.has(f.rule_id) ? "checked" : "";
    const quote = markQuote(f);
    const terms = (f.terms || [])
      .filter((t) => t.current !== null && t.current !== undefined)
      .map((t) => `<span class="term">${esc(t.label_text)}: <b>${esc(t.current_text || String(t.current))}</b> → ${esc(t.target_text)}</span>`)
      .join("");
    el.innerHTML = `
      <div class="f-top">
        <input type="checkbox" class="f-check" ${checked} ${f.status === "standard" ? "disabled" : ""} aria-label="협의 대상 선택">
        <div class="f-main">
          <div class="f-title">
            <span class="badge clause">${esc(f.heading)}</span>
            <b>${esc(f.title || (f.status === "standard" ? "표준 조항" : ""))}</b>
            <span class="badge ${f.status}">${esc(f.status_label)}</span>
            ${f.statute ? `<span class="badge statute" title="${esc(f.statute.plain)}">${esc(f.statute.cite)}</span>` : ""}
          </div>
          <div class="quote">${quote}</div>
          ${f.risk ? `<p class="risk">${esc(f.risk)}</p>` : ""}
          ${terms ? `<div class="f-terms">${terms}</div>` : ""}
          ${f.fix ? `
            <button class="diff-toggle" type="button">수정 전 / 후 보기 ↕</button>
            <div class="diff" hidden>
              <div class="before"><span class="lbl">before</span><span>${esc(f.text)}</span></div>
              <div class="after"><span class="lbl">after</span><span>${esc(f.fix)}</span></div>
            </div>` : ""}
          ${f.statute?.url ? `<a href="${esc(f.statute.url)}" target="_blank" rel="noopener" class="tiny">법령 원문 ↗</a>` : ""}
        </div>
      </div>`;
    const check = $(".f-check", el);
    if (f.status !== "standard") {
      check.addEventListener("change", () => {
        if (check.checked) state.selected.add(f.rule_id);
        else state.selected.delete(f.rule_id);
        updateStartBar();
      });
    }
    const dt = $(".diff-toggle", el);
    if (dt) {
      dt.addEventListener("click", () => {
        const d = $(".diff", el);
        d.hidden = !d.hidden;
        dt.textContent = d.hidden ? "수정 전 / 후 보기 ↕" : "수정 전 / 후 접기 ↕";
      });
    }
    el.addEventListener("mouseenter", () => litBox(f.rule_id, true));
    el.addEventListener("mouseleave", () => litBox(f.rule_id, false));
    root.appendChild(el);
  });
  applyFilter();
}

function markQuote(f) {
  const text = f.text || "";
  const marks = (f.highlights || []).slice().sort((a, b) => a.start - b.start);
  if (!marks.length) return esc(text);
  let out = "";
  let pos = 0;
  marks.forEach((m) => {
    if (m.start < pos) return;
    out += esc(text.slice(pos, m.start));
    out += `<mark>${esc(text.slice(m.start, m.end))}</mark>`;
    pos = m.end;
  });
  out += esc(text.slice(pos));
  return out;
}

function litBox(ruleId, on) {
  const b = $(`.box[data-rule="${cssEsc(ruleId)}"]`);
  if (b) b.classList.toggle("lit", on);
  const f = $(`.finding[data-rule="${cssEsc(ruleId)}"]`);
  if (f) f.classList.toggle("lit", on);
}

function renderMissing(a) {
  const block = $("#missingBlock");
  const list = $("#missingList");
  if (!a.missing.length) { block.hidden = true; return; }
  block.hidden = false;
  list.innerHTML = a.missing
    .map(
      (m) => `<div class="missing-item">
        <b>${esc(m.title)}</b> <span class="badge ${m.severity}">${m.severity === "high" ? "필수" : "권장"}</span>
        <span class="badge statute">${esc(m.statute.cite)}</span>
        <p>${esc(m.why)}</p>
        <p class="muted tiny">추가 문구: ${esc(m.fix)}</p>
      </div>`
    )
    .join("");
}

function wireFilters() {
  $$(".chip-btn[data-filter]").forEach((b) =>
    b.addEventListener("click", () => {
      $$(".chip-btn[data-filter]").forEach((x) => x.classList.remove("on"));
      b.classList.add("on");
      state.filter = b.dataset.filter;
      applyFilter();
    })
  );
  $("#selectAll").addEventListener("change", (e) => {
    state.selected.clear();
    if (e.target.checked) {
      (state.analysis?.findings || []).forEach((f) => { if (f.status !== "standard") state.selected.add(f.rule_id); });
    }
    $$(".finding").forEach((el) => {
      const c = $(".f-check", el);
      if (c && !c.disabled) c.checked = e.target.checked;
    });
    updateStartBar();
  });
}

function applyFilter() {
  $$(".finding").forEach((el) => {
    el.hidden = state.filter !== "all" && el.dataset.status !== state.filter;
  });
}

function updateStartBar() {
  const n = state.selected.size;
  $("#selCount").textContent = n;
  $("#startBar").hidden = n === 0;
}

/* ─────────────────────────────── call ─────────────────────────────── */

function wireCall() {
  $("#openCall").addEventListener("click", () => {
    if (!state.analysis) return;
    $("#callDialog").showModal();
  });
  $("#startCallBtn").addEventListener("click", async (e) => {
    e.preventDefault();
    const mode = ($$('input[name="mode"]').find((r) => r.checked) || {}).value || "auto";
    state.mode = mode;
    const lang = $("#callLang").value;
    state.lang = lang;
    await startCall(mode, lang);
    $("#callDialog").close();
  });
  $("#sendBtn").addEventListener("click", () => sendUtterance($("#talkInput").value));
  $("#talkInput").addEventListener("keydown", (e) => {
    if (e.key === "Enter") { e.preventDefault(); sendUtterance($("#talkInput").value); }
  });
  $("#micBtn").addEventListener("click", toggleMic);
  $("#autoStepBtn").addEventListener("click", () => autoStep());
  $("#autoAllBtn").addEventListener("click", () => autoAll());
  $("#interpBtn").addEventListener("click", warmTransfer);
  $("#endCallBtn").addEventListener("click", endCall);
  $("#dlMd").addEventListener("click", () => downloadAddendum("md"));
  $("#dlHtml").addEventListener("click", () => downloadAddendum("html"));
  $("#newSession").addEventListener("click", () => location.reload());
}

async function startCall(mode, lang) {
  const counterpart = {
    name: $("#cpName").value.trim(),
    phone: $("#cpPhone").value.trim(),
    role: "landlord",
  };
  try {
    const data = await postJSON("/api/sessions", {
      analysis_id: state.analysis.analysis_id,
      rule_ids: Array.from(state.selected),
      lang,
      counterpart,
    });
    state.session = data.session;
    $("#call").hidden = false;
    $("#transcript").innerHTML = "";
    $("#citations").innerHTML = "";
    $("#interpBlock").hidden = true;
    $("#interpLines").innerHTML = "";
    $("#counterpartName").textContent =
      counterpart.name || ({ ko: "임대인", en: "The landlord", ja: "貸主", es: "El arrendador" }[lang] || "The landlord");
    $("#counterpartRole").textContent = `${counterpart.phone || "no number"} · ${mode}`;
    $("#callModeChip").textContent = `mode: ${mode}`;
    $("#callLangChip").textContent = `lang: ${lang.toUpperCase()}`;
    renderIssues(state.session.plans, 0);
    step("call");
    $("#call").scrollIntoView({ behavior: "smooth", block: "start" });

    if (mode === "twilio") {
      const r = await fetch(`/api/call`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ session_id: state.session.id, to: counterpart.phone }),
      });
      const d = await r.json();
      if (!r.ok) {
        addSystem(`실제 통화를 걸 수 없습니다 (${d.error || r.status}). ${d.message || ""} 자동 시연으로 전환합니다.`);
        state.mode = "auto";
        watchLive(state.session.id);
        await autoOpen();
      } else {
        addSystem(`Twilio 통화 생성 · ${d.call_sid} · ${d.status}`);
        watchLive(state.session.id);
      }
    } else if (mode === "live") {
      connectConversationRelay();
    } else {
      watchLive(state.session.id);
      await autoOpen();
    }
  } catch (err) {
    addSystem(`통화 시작 실패: ${err.message}`);
  }
}

/* ── transcript ── */

function bubble(role, text, t, ruleId) {
  const el = document.createElement("div");
  el.className = `bubble ${role}`;
  el.dataset.rule = ruleId || "";
  el.innerHTML = `<div class="who"><span>${role === "agent" ? "LeaseShield" : "임대인"}</span><span class="t">${t != null ? t + "s" : ""}</span></div><div class="body"></div><div class="cites"></div>`;
  $(".body", el).textContent = text;
  if (role === "counterpart") {
    el.querySelector(".who span").textContent = state.session?.counterpart?.name || "임대인";
  }
  $("#transcript").appendChild(el);
  scrollTranscript();
  return el;
}

function addSystem(text) {
  const el = document.createElement("div");
  el.className = "bubble agent";
  el.style.background = "#0f1722";
  el.style.borderColor = "#26364a";
  el.innerHTML = `<div class="body" style="font-size:12px;color:var(--muted)">${esc(text)}</div>`;
  $("#transcript").appendChild(el);
  scrollTranscript();
}

function scrollTranscript() {
  const t = $("#transcript");
  t.scrollTop = t.scrollHeight;
}

function streamBubble(role, text, t, ruleId) {
  const el = bubble(role, "", t, ruleId);
  const body = $(".body", el);
  el.classList.add("pending");
  let i = 0;
  const stepChars = Math.max(2, Math.round(text.length / 40));
  return new Promise((resolve) => {
    const timer = setInterval(() => {
      i = Math.min(text.length, i + stepChars);
      body.textContent = text.slice(0, i);
      scrollTranscript();
      if (i >= text.length) {
        clearInterval(timer);
        el.classList.remove("pending");
        resolve(el);
      }
    }, 28);
  });
}

async function speak(text) {
  if (!("speechSynthesis" in window) || !text) return;
  try {
    const u = new SpeechSynthesisUtterance(text.slice(0, 600));
    u.lang = TTS_LOCALE[state.session?.lang || state.lang] || "ko-KR";
    u.rate = 1.02;
    window.speechSynthesis.cancel();
    window.speechSynthesis.speak(u);
  } catch (e) { /* TTS is a nicety, never fatal */ }
}

/* ── issue rail / citations / interpreter ── */

function renderIssues(plans, cursor) {
  const ul = $("#issueList");
  ul.innerHTML = "";
  plans.forEach((p, i) => {
    const li = document.createElement("li");
    li.className = "issue" + (i === cursor ? " current" : "");
    li.dataset.rule = p.rule_id;
    const outcome = p.outcome || "pending";
    li.innerHTML = `<span class="dot ${outcome}"></span><span class="nm">${esc(p.title)}</span><span class="st">${outcome}</span>`;
    ul.appendChild(li);
  });
}

function updateIssue(ruleId, outcome, valueText) {
  const li = $(`.issue[data-rule="${cssEsc(ruleId)}"]`);
  if (li) {
    const dot = $(".dot", li);
    dot.className = `dot ${outcome}`;
    $(".st", li).textContent = valueText ? `${outcome} ${valueText}` : outcome;
  }
  const b = $(`.bubble[data-rule="${cssEsc(ruleId)}"]`);
  if (b && outcome === "agreed") b.style.borderColor = "#2f6b47";
  if (b && outcome === "unresolved") b.style.borderColor = "#6b2b2b";
}

function addCitation(ev) {
  const box = $("#citations");
  const card = document.createElement("div");
  card.className = "cite-card";
  card.innerHTML = `<b>${esc(ev.cite || "")}</b><p>${esc(truncate(ev.plain || "", 190))}</p>${ev.forum ? `<em>${esc(ev.forum)}</em>` : ""}`;
  if (ev.url) {
    const a = document.createElement("a");
    a.href = ev.url;
    a.target = "_blank";
    a.rel = "noopener";
    a.className = "tiny";
    a.textContent = "법령 원문 ↗";
    card.appendChild(a);
  }
  box.prepend(card);
}

function addInterp(ev) {
  $("#interpBlock").hidden = false;
  const box = $("#interpLines");
  const el = document.createElement("div");
  el.className = "interp-line";
  el.innerHTML = `<span class="lang">${esc((ev.lang || "").toUpperCase())} · ${esc(ev.side || "")}</span><div>${esc(ev.text)}</div>`;
  box.appendChild(el);
  box.scrollTop = box.scrollHeight;
}

/* ── server event handling ── */

function handleEvents(events, opts = {}) {
  (events || []).forEach((ev) => {
    switch (ev.type) {
      case "offer":
      case "nudge":
        break;
      case "agreed":
        updateIssue(ev.rule_id, ev.kind === "anchor" ? "agreed" : "compromised", ev.value != null ? String(ev.value) : "");
        break;
      case "unresolved":
        updateIssue(ev.rule_id, "unresolved");
        break;
      case "deferred":
        updateIssue(ev.rule_id, "deferred");
        break;
      case "citation":
        addCitation(ev);
        break;
      case "interpreter":
        addInterp(ev);
        break;
      case "participant":
        if (ev.role === "interpreter") {
          $("#interpBlock").hidden = false;
          addInterp({ text: "통역사가 참여했습니다 · interpreter joined", lang: ev.lang, side: "system" });
        }
        break;
      case "state":
        if (state.session) renderIssues(state.session.plans, ev.cursor || 0);
        break;
      case "turn":
        if (opts.fromWs) {
          streamBubble(ev.role === "agent" ? "agent" : "counterpart", ev.text, ev.t, ev.rule_id);
          if (ev.role === "agent") speak(ev.text);
        }
        break;
      default:
        break;
    }
  });
}

/* ── auto demo ── */

async function autoOpen() {
  // The first turn of a simulated call is the agent's greeting: ask the server
  // for one landlord line, which also produces the opening in the state.
  const data = await postJSON(`/api/sessions/${state.session.id}/auto`, {});
  if (data.opening) await streamBubble("agent", data.opening, 0);
  state.session.plans = data.state.plans;
  renderIssues(data.state.plans, data.state.cursor);
  addBubbleTurn("counterpart", data.landlord);
  await streamBubble("agent", data.reply, data.state.turn);
  handleEvents(data.events || []);
  updateFromState(data.state);
  speak(data.reply);
}

async function autoStep() {
  if (!state.session) return;
  if (state.busy) return;
  state.busy = true;
  try {
    const data = await postJSON(`/api/sessions/${state.session.id}/auto`, {});
    if (data.opening) await streamBubble("agent", data.opening, 0);
    addBubbleTurn("counterpart", data.landlord);
    await streamBubble("agent", data.reply, data.state.turn);
    handleEvents(data.events || []);
    updateFromState(data.state);
    speak(data.reply);
    if (data.state.phase === "closing" || data.state.phase === "ended") {
      addSystem("통화가 종료되었습니다. 특약서를 생성합니다…");
      await endCall();
    }
  } catch (err) {
    addSystem(`턴 실패: ${err.message}`);
  } finally {
    state.busy = false;
  }
}

async function autoAll() {
  if (!state.session || state.busy) return;
  state.busy = true;
  try {
    addSystem("전체 통화를 자동 재생합니다 (집주인 시뮬레이터).");
    const r = await fetch(`/api/sessions/${state.session.id}/call`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ max_turns: 9 }),
    });
    const data = await r.json();
    if (!r.ok) throw new Error(data.error || r.status);
    for (const turn of data.turns) {
      addBubbleTurn(turn.role === "agent" ? "agent" : "counterpart", turn.text);
      await sleep(140);
    }
    const st = await getJSON(`/api/sessions/${state.session.id}`);
    updateFromState(st.state);
    addSystem(`통화 종료 · 합의 ${data.addendum.agreed}건 · 미합의 ${data.addendum.open}건`);
    await endCall();
  } catch (err) {
    addSystem(`자동 통화 실패: ${err.message}`);
  } finally {
    state.busy = false;
  }
}

function addBubbleTurn(role, text, t) {
  const el = bubble(role, text, t);
  return el;
}

function updateFromState(st) {
  if (!st) return;
  state.session.plans = st.plans;
  renderIssues(st.plans, st.cursor);
  st.plans.forEach((p) => {
    if (p.outcome) updateIssue(p.rule_id, p.outcome, Object.values(p.values || {})[0] ?? "");
  });
}

/* ── live microphone over ConversationRelay ── */

function connectConversationRelay() {
  const proto = location.protocol === "https:" ? "wss:" : "ws:";
  const url = `${proto}//${location.host}/ws/conversation?session=${encodeURIComponent(state.session.id)}&lang=${state.session.lang}`;
  const ws = new WebSocket(url);
  state.ws = ws;
  let current = null;
  ws.onopen = () => {
    ws.send(JSON.stringify({
      type: "setup",
      sessionId: state.session.id,
      callSid: "browser-" + Date.now(),
      from: "browser",
      to: "leaseshield",
      customParameters: { session: state.session.id, lang: state.session.lang },
    }));
    addSystem("ConversationRelay 연결됨 · 마이크 또는 타이핑으로 임대인 역할을 하세요");
  };
  ws.onmessage = (msg) => {
    let frame;
    try { frame = JSON.parse(msg.data); } catch { return; }
    if (frame.type === "text") {
      if (!current) {
        current = bubble("agent", "", null, "");
        current.classList.add("pending");
      }
      $(".body", current).textContent += frame.token;
      scrollTranscript();
      $("#wave").classList.add("on");
      if (frame.last) {
        current.classList.remove("pending");
        speak($(".body", current).textContent);
        current = null;
        setTimeout(() => $("#wave").classList.remove("on"), 400);
      }
    } else if (frame.type === "language") {
      $("#callLangChip").textContent = `lang: ${String(frame.ttsLanguage || "").toUpperCase()}`;
    } else if (frame.type === "end") {
      addSystem("에이전트가 통화를 종료했습니다.");
      setTimeout(() => endCall(), 600);
    }
  };
  ws.onerror = () => addSystem("WebSocket 오류 — 자동 시연으로 전환할 수 있습니다.");
  watchLive(state.session.id);
  connectMic();
}

function sendUtterance(text) {
  const value = (text || "").trim();
  if (!value) return;
  $("#talkInput").value = "";
  bubble("counterpart", value);
  if (state.ws && state.ws.readyState === 1) {
    state.ws.send(JSON.stringify({ type: "prompt", voicePrompt: value, last: true }));
  } else {
    // HTTP fallback keeps the same negotiation state
    postJSON(`/api/sessions/${state.session.id}/turn`, { utterance: value })
      .then(async (data) => {
        if (data.opening) await streamBubble("agent", data.opening, 0);
        await streamBubble("agent", data.reply, data.state.turn);
        handleEvents(data.events || []);
        updateFromState(data.state);
        speak(data.reply);
        if (data.state.phase === "closing" || data.state.phase === "ended") {
          addSystem("통화가 종료되었습니다. 특약서를 생성합니다…");
          await endCall();
        }
      })
      .catch((e) => addSystem(e.message));
  }
}

function connectMic() {
  const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (!SR) {
    $("#micHint").textContent = "이 브라우저는 음성인식을 지원하지 않습니다. 타이핑으로 동일하게 진행됩니다.";
    return;
  }
  const recog = new SR();
  recog.lang = TTS_LOCALE[state.session.lang] || "ko-KR";
  recog.interimResults = false;
  recog.continuous = false;
  recog.onresult = (e) => {
    const text = Array.from(e.results).map((r) => r[0].transcript).join(" ");
    sendUtterance(text);
  };
  recog.onend = () => {
    state.listening = false;
    $("#micBtn").classList.remove("on");
    $("#wave").classList.remove("on");
  };
  recog.onerror = (e) => {
    state.listening = false;
    $("#micBtn").classList.remove("on");
    if (e.error === "not-allowed") $("#micHint").textContent = "마이크 권한이 거부되었습니다. 타이핑으로 계속하세요.";
  };
  state.recog = recog;
}

function toggleMic() {
  if (!state.session) return;
  if (!state.recog) connectMic();
  if (!state.recog) return;
  if (state.listening) {
    state.recog.stop();
    state.listening = false;
    $("#micBtn").classList.remove("on");
    return;
  }
  try {
    state.recog.start();
    state.listening = true;
    $("#micBtn").classList.add("on");
    $("#wave").classList.add("on");
  } catch (e) {
    $("#micHint").textContent = "마이크를 시작할 수 없습니다. 타이핑으로 계속하세요.";
  }
}

/* ── warm transfer ── */

async function warmTransfer() {
  if (!state.session) return;
  const btn = $("#interpBtn");
  btn.disabled = true;
  try {
    const data = await postJSON(`/api/sessions/${state.session.id}/transfer`, {});
    $("#interpBlock").hidden = false;
    addSystem(`${data.announcement} (통역 언어: ${(data.interp_lang || "en").toUpperCase()})`);
    handleEvents(data.events || []);
    btn.textContent = "🎧 통역 중";
  } catch (err) {
    addSystem(`통역사 합류 실패: ${err.message}`);
  } finally {
    btn.disabled = false;
  }
}

/* ── live observer (Twilio calls and interpreters) ── */

function watchLive(sid) {
  if (state.liveWs) { try { state.liveWs.close(); } catch {} }
  const proto = location.protocol === "https:" ? "wss:" : "ws:";
  const ws = new WebSocket(`${proto}//${location.host}/ws/live/${encodeURIComponent(sid)}`);
  state.liveWs = ws;
  ws.onmessage = (msg) => {
    let ev;
    try { ev = JSON.parse(msg.data); } catch { return; }
    if (ev.type === "hello") {
      updateFromState(ev.state);
      if (ev.interpreter) $("#interpBlock").hidden = false;
      return;
    }
    if (ev.type === "ping") return;
    if (state.mode === "twilio" && ev.type === "turn") {
      streamBubble(ev.role === "agent" ? "agent" : "counterpart", ev.text, ev.t, ev.rule_id);
      return;
    }
    if (ev.type === "state" && ev.state) updateFromState(ev.state);
    handleEvents([ev]);
  };
  ws.onerror = () => {};
}

/* ── end + addendum ── */

async function endCall() {
  if (!state.session) return;
  try {
    const data = await postJSON(`/api/sessions/${state.session.id}/end`, {});
    await populateAddendum(data);
    if (state.ws) { try { state.ws.close(); } catch {} }
    $("#call").hidden = true;
    $("#addendum").hidden = false;
    step("addendum");
    $("#addendum").scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (err) {
    addSystem(`특약서 생성 실패: ${err.message}`);
  }
}

async function populateAddendum(data) {
  const a = data.addendum;
  const sid = state.session.id;
  const [fragment, full] = await Promise.all([
    fetch(`/api/sessions/${sid}/addendum?format=html&fragment=1`).then((r) => r.text()).catch(() => ""),
    fetch(`/api/sessions/${sid}/addendum?format=html`).then((r) => r.text()).catch(() => ""),
  ]);
  state.addendumHtml = fragment || "";
  state.addendumFullHtml = full || "";
  $("#addendumPreview").innerHTML = fragment || "<p>문서를 불러오지 못했습니다.</p>";
  const issues = a.issues || [];
  const agreed = issues.filter((i) => i.outcome === "agreed" || i.outcome === "compromised");
  const open = issues.filter((i) => ["unresolved", "deferred", "pending"].includes(i.outcome));
  $("#addSummary").innerHTML = `
    <li><span>합의</span><b>${agreed.length}건</b></li>
    <li><span>미합의</span><b>${open.length}건</b></li>
    <li><span>작성일</span><b>${esc(a.date)}</b></li>
    <li><span>문서 해시</span><code title="${esc(a.sha256)}">${esc(a.sha256.slice(0, 12))}…</code></li>`;
  $("#addRecord").innerHTML = issues
    .filter((i) => i.excerpt)
    .map(
      (i) => `<li><span class="t">${i.t != null ? i.t + "s" : ""} · ${esc(i.outcome)}</span><br>
        <span class="q">“${esc(i.excerpt)}”</span><br>
        <span class="muted tiny">${esc(i.title)}</span></li>`
    )
    .join("") || `<li class="muted tiny">기록된 구두 합의가 없습니다.</li>`;
}

function downloadAddendum(fmt) {
  if (!state.session) return;
  const a = document.getElementById("addendumPreview");
  if (fmt === "md") {
    fetch(`/api/sessions/${state.session.id}/addendum?format=md`)
      .then((r) => r.text())
      .then((text) => saveFile(text, `lease-addendum-${state.session.id}.md`, "text/markdown"));
    return;
  }
  saveFile(state.addendumFullHtml || a.innerHTML, `lease-addendum-${state.session.id}.html`, "text/html");
}

function saveFile(text, name, mime) {
  const blob = new Blob([text], { type: `${mime};charset=utf-8` });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = name;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}

/* ─────────────────────────────── helpers ─────────────────────────────── */

const PANELS = { scan: "#scan", analysis: "#analysis", call: "#call", addendum: "#addendum" };
const STEP_ORDER = ["scan", "analysis", "call", "addendum"];

function canShow(name) {
  if (name === "analysis") return !!state.analysis;
  if (name === "call") return !!state.session;
  if (name === "addendum") return !!state.addendumHtml;
  return true;
}

function step(name) {
  STEP_ORDER.forEach((n, i) => {
    const cur = STEP_ORDER.indexOf(name);
    const li = $(`.stepper li[data-step="${n}"]`);
    if (li) {
      li.classList.toggle("active", i === cur);
      li.classList.toggle("done", i < cur);
      li.classList.toggle("locked", !canShow(n));
    }
    const panel = $(PANELS[n]);
    if (panel) panel.hidden = n !== name;
  });
  try { history.replaceState(null, "", `#${name}`); } catch (e) { /* file:// */ }
}

function wireStepper() {
  $$(".stepper li").forEach((li) =>
    li.addEventListener("click", () => {
      const name = li.dataset.step;
      if (!canShow(name)) return;
      step(name);
      window.scrollTo({ top: 0, behavior: "smooth" });
    })
  );
}

async function getJSON(url) {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${url} → ${r.status}`);
  return r.json();
}

async function postJSON(url, body) {
  const r = await fetch(url, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body || {}),
  });
  const data = await r.json().catch(() => ({ error: r.status }));
  if (!r.ok) throw new Error(data.error || data.message || `${url} → ${r.status}`);
  return data;
}

function esc(s) {
  return String(s == null ? "" : s)
    .replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function cssEsc(s) {
  return String(s).replace(/["\\]/g, "\\$&");
}

function truncate(s, n) {
  return s.length > n ? s.slice(0, n - 1) + "…" : s;
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

document.addEventListener("DOMContentLoaded", boot);
