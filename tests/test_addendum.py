"""Addendum rendering and the scan intake layer."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from src import addendum as AD
from src import jurisdictions as J
from src import lease_engine as E
from src import negotiation as N
from src import ocr as OCR

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "assets" / "samples" / "manifest.json").read_text(encoding="utf-8"))
SAMPLES = {s["id"]: s for s in MANIFEST["samples"]}


def finished_session(sample_id: str = "kr-jeonse-gangneung", turns: int = 8):
    s = SAMPLES[sample_id]
    analysis = E.analyze(s["text"], s["preset"])
    jur = J.get(s["preset"])
    session = N.build_session(analysis, None, jur, jur["lang"])
    N.opening(session, jur)
    for _ in range(turns):
        if session["phase"] in ("closing", "ended"):
            break
        N.respond(session, N.simulate_landlord(session, jur), jur)
    N.end(session)
    return session, analysis, jur


class RenderFixTest(unittest.TestCase):
    def test_money_placeholder_in_korean(self):
        text = AD.render_fix("회당 {repair_deductible}까지 부담한다.", {"repair_deductible": 100000}, J.get("kr"), "ko")
        self.assertIn("100,000원", text)
        self.assertNotIn("{", text)

    def test_english_unit_phrasing(self):
        text = AD.render_fix(
            "returned within {deposit_return_days} of move-out", {"deposit_return_days": 14}, J.get("us-nyc"), "en"
        )
        self.assertIn("14 days", text)

    def test_months_phrase(self):
        text = AD.render_fix("deposit of {deposit_months_phrase}", {"deposit_months": 1}, J.get("us-nyc"), "en")
        self.assertIn("1 month of rent", text)

    def test_missing_value_falls_back_to_the_ladder_target(self):
        text = AD.render_fix("cap {repair_deductible}", {}, J.get("kr"), "ko")
        self.assertIn("100,000", text)

    def test_unknown_placeholder_is_removed(self):
        text = AD.render_fix("a {not_a_real_term} b", {}, J.get("kr"), "ko")
        self.assertNotIn("{", text)


class AddendumTest(unittest.TestCase):
    def setUp(self):
        self.session, self.analysis, self.jur = finished_session()

    def test_build_returns_markdown_html_json(self):
        doc = AD.build(self.session, self.analysis, self.jur)
        self.assertIn("# ", doc["markdown"])
        self.assertIn("<html", doc["html"])
        self.assertTrue(doc["sha256"])
        self.assertEqual(len(doc["sha256"]), 64)

    def test_counts_match_outcomes(self):
        doc = AD.build(self.session, self.analysis, self.jur)
        settled = [i for i in doc["issues"] if i["outcome"] in ("agreed", "compromised")]
        self.assertEqual(doc["agreed_count"], len(settled))

    def test_verbal_record_is_present(self):
        doc = AD.build(self.session, self.analysis, self.jur)
        recorded = [i for i in doc["issues"] if i["excerpt"]]
        self.assertTrue(recorded)
        self.assertIn("구두 합의 기록", doc["markdown"])
        self.assertIn(recorded[0]["excerpt"], doc["markdown"])
        self.assertIn("s |", doc["markdown"])

    def test_original_clause_is_quoted(self):
        doc = AD.build(self.session, self.analysis, self.jur)
        issue = next(i for i in doc["issues"] if i["original"])
        self.assertIn(issue["original"][:20], doc["markdown"])

    def test_hash_is_stable_for_the_same_call(self):
        a = AD.build(self.session, self.analysis, self.jur)
        b = AD.build(self.session, self.analysis, self.jur)
        self.assertEqual(a["sha256"], b["sha256"])

    def test_html_escapes_dangerous_text(self):
        self.session["counterpart"]["name"] = "<script>alert(1)</script>"
        doc = AD.build(self.session, self.analysis, self.jur)
        self.assertNotIn("<script>alert(1)</script>", doc["html"])
        self.assertIn("&lt;script&gt;", doc["html"])

    def test_document_language_follows_the_lease(self):
        ja = finished_session("jp-tokyo-mansion")
        doc = AD.build(*ja)
        self.assertIn("特約書", doc["markdown"])

    def test_unresolved_are_listed(self):
        doc = AD.build(self.session, self.analysis, self.jur)
        if doc["open_count"]:
            self.assertIn("미합의 항목", doc["markdown"])


class ScanLayerTest(unittest.TestCase):
    def test_samples_are_listed_with_urls(self):
        items = OCR.samples()
        self.assertEqual(len(items), 6)
        self.assertTrue(all(i["url"].startswith("/assets/samples/") for i in items))

    def test_sample_lookup_by_hash(self):
        sample = MANIFEST["samples"][0]
        self.assertEqual(OCR.sample_by_hash(sample["sha256"])["id"], sample["id"])
        self.assertIsNone(OCR.sample_by_hash("deadbeef"))

    def test_extract_from_bundled_scan(self):
        result = OCR.extract(b"", sample_hint="us-nyc-studio")
        self.assertTrue(result["ok"])
        self.assertEqual(result["source"], "sample")
        self.assertGreater(len(result["lines"]), 15)

    def test_uploaded_copy_matches_by_hash(self):
        sample = MANIFEST["samples"][1]
        data = (ROOT / "assets" / "samples" / sample["file"]).read_bytes()
        result = OCR.extract(data, sample["file"], "image/jpeg")
        self.assertEqual(result["source"], "sample")
        self.assertEqual(result["sample_id"], sample["id"])

    def test_capabilities_shape(self):
        caps = OCR.capabilities()
        for key in ("vision", "local_ocr", "pdf_text", "bundled_samples"):
            self.assertIn(key, caps)

    def test_attach_boxes_maps_clauses_to_lines(self):
        sample = SAMPLES["kr-jeonse-gangneung"]
        analysis = E.analyze(sample["text"], "kr")
        OCR.attach_boxes(analysis, sample["lines"])
        boxed = [f for f in analysis["findings"] if f.get("bbox")]
        self.assertGreaterEqual(len(boxed), 5)
        x0, y0, x1, y1 = boxed[0]["bbox"]
        self.assertLess(x0, x1)
        self.assertLess(y0, y1)
        self.assertGreaterEqual(x0, 0)

    def test_demo_text_per_preset(self):
        for preset in ("kr", "us-nyc", "uk-london", "jp-tokyo"):
            self.assertEqual(OCR.demo_text(preset)["preset"], preset)


if __name__ == "__main__":
    unittest.main()
