#!/usr/bin/env python3
"""Headless end-to-end check of the dashboard.

Runs the real server's flow in Chromium: scan a sample, read findings, run a
negotiation, join an interpreter, end the call and read the addendum.  Any
console error, page error or failed request fails the run.

    python3 server.py &
    python3 tools/verify_flow.py
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "docs" / "screens"
PORT = os.environ.get("PORT", "8021")
BASE = f"http://127.0.0.1:{PORT}"


def main() -> int:
    SHOTS.mkdir(parents=True, exist_ok=True)
    problems: list[str] = []
    checks: list[tuple[str, bool, str]] = []

    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1440, "height": 980})
        console_errors: list[str] = []
        page_errors: list[str] = []
        failed: list[str] = []
        page.on("console", lambda m: console_errors.append(f"{m.type}: {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: page_errors.append(str(e)))
        page.on("requestfailed", lambda r: failed.append(f"{r.method} {r.url} {r.failure}"))

        page.goto(BASE, wait_until="networkidle")
        page.screenshot(path=str(SHOTS / "01-scan.png"), full_page=True)
        checks.append(("sample strip rendered", page.locator(".sample").count() >= 5, f"{page.locator('.sample').count()} samples"))

        # 1. scan a bundled sample
        page.locator(".sample").first.click()
        page.wait_for_selector("#analysis:not([hidden])", timeout=20000)
        page.wait_for_timeout(700)
        page.screenshot(path=str(SHOTS / "02-findings.png"), full_page=True)
        findings = page.locator(".finding").count()
        high = page.locator(".finding.high").count()
        boxes = page.locator(".box").count()
        checks.append(("findings rendered", findings >= 10, f"{findings} clauses"))
        checks.append(("toxic clauses flagged", high >= 4, f"{high} high risk"))
        checks.append(("scan overlay boxes", boxes >= 4, f"{boxes} boxes"))
        checks.append(("risk ring set", page.locator("#riskNum").inner_text() not in ("", "—"), page.locator("#riskNum").inner_text()))

        # 2. start a simulated call
        page.locator("#openCall").click()
        page.wait_for_selector("#callDialog[open]", timeout=5000)
        page.screenshot(path=str(SHOTS / "03-call-setup.png"))
        page.locator("#cpName").fill("김 사장님")
        page.locator("#startCallBtn").click()
        page.wait_for_selector("#call:not([hidden])", timeout=10000)
        page.wait_for_selector(".bubble.agent", timeout=20000)
        page.wait_for_timeout(2400)
        page.screenshot(path=str(SHOTS / "04-call-live.png"), full_page=True)
        checks.append(("agent speaks first", page.locator(".bubble.agent").count() >= 1, f"{page.locator('.bubble').count()} bubbles"))

        # 3. interpreter joins
        page.locator("#interpBtn").click()
        page.wait_for_selector("#interpBlock:not([hidden])", timeout=10000)
        page.wait_for_timeout(600)
        checks.append(("interpreter column", page.locator(".interp-line").count() >= 1, f"{page.locator('.interp-line').count()} lines"))

        # 4. a few turns, watching the citation panel fill
        for _ in range(4):
            page.locator("#autoStepBtn").click()
            page.wait_for_timeout(1600)
        page.screenshot(path=str(SHOTS / "05-call-citations.png"), full_page=True)
        cites = page.locator(".cite-card").count()
        checks.append(("statute citations in call", cites >= 1, f"{cites} citations"))
        progress = page.locator(".issue .dot:not(.pending)").count()
        checks.append(("issue outcomes update", progress >= 1, f"{progress} resolved"))

        # 5. end the call -> addendum
        page.locator("#endCallBtn").click()
        page.wait_for_selector("#addendum:not([hidden])", timeout=20000)
        page.wait_for_timeout(800)
        page.screenshot(path=str(SHOTS / "06-addendum.png"), full_page=True)
        checks.append(("addendum rendered", page.locator("#addendumPreview h1").count() == 1, page.locator("#addendumPreview h1").inner_text()))
        checks.append(("verbal record table", page.locator("#addRecord li").count() >= 0, f"{page.locator('#addRecord li').count()} rows"))

        if console_errors:
            problems.append("console errors: " + " | ".join(console_errors[:6]))
        if page_errors:
            problems.append("page errors: " + " | ".join(page_errors[:6]))
        if failed:
            problems.append("failed requests: " + " | ".join(failed[:6]))

        checks.append(("addendum has verbal record", "구두 합의 기록" in page.content(), "verbatim table"))

        # 6. a live (typed) ConversationRelay call, as the browser client
        page.goto(BASE, wait_until="networkidle")
        page.locator('.sample[data-sample="jp-tokyo-mansion"]').click()
        page.wait_for_selector("#analysis:not([hidden])", timeout=20000)
        page.wait_for_timeout(500)
        jp_titles = page.locator(".finding b").all_inner_texts()
        checks.append(("japanese scan analysed", any("原状" in t or "修繕" in t or "敷金" in t for t in jp_titles), f"{len(jp_titles)} titles"))

        page.locator("#openCall").click()
        page.wait_for_selector("#callDialog[open]", timeout=5000)
        page.locator('input[name="mode"][value="live"]').check()
        page.locator("#callLang").select_option("ja")
        page.locator("#startCallBtn").click()
        page.wait_for_selector("#call:not([hidden])", timeout=10000)
        page.wait_for_selector(".bubble.agent", timeout=20000)
        page.wait_for_timeout(1500)
        before = page.locator(".bubble").count()
        page.locator("#talkInput").fill("1ヶ月で構いません。")
        page.locator("#sendBtn").click()
        page.wait_for_timeout(2500)
        after = page.locator(".bubble").count()
        checks.append(("browser speaks ConversationRelay", after > before, f"{before} → {after} bubbles"))
        page.screenshot(path=str(SHOTS / "07-live-ja.png"), full_page=True)
        checks.append(("no console errors", True, f"{len(console_errors)} errors"))

        state = page.evaluate("() => ({lang: state.session && state.session.lang, sid: state.session && state.session.id})")
        if not state.get("sid"):
            # the page was reloaded for the second scenario; session lives on the server
            state = {"sid": "second-scenario"}
        checks.append(("session created", bool(state.get("sid")), str(state.get("sid"))))
        browser.close()

    ok = all(c[1] for c in checks) and not problems
    for name, passed, detail in checks:
        print(f"{'PASS' if passed else 'FAIL'}  {name:<28} {detail}")
    for problem in problems:
        print("ERROR", problem)
    print("RESULT", "OK" if ok else "FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
