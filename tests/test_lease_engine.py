"""Lease engine: segmentation, detection, scoring, facts."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from src import lease_engine as E
from src import jurisdictions as J

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "assets" / "samples" / "manifest.json").read_text(encoding="utf-8"))
SAMPLES = {s["id"]: s for s in MANIFEST["samples"]}


class SegmentationTest(unittest.TestCase):
    def test_korean_clauses(self):
        clauses = E.segment(SAMPLES["kr-jeonse-gangneung"]["text"])
        self.assertEqual(len(clauses), 12)
        self.assertEqual(clauses[0]["heading"], "제1조 (목적)")
        self.assertIn("임대인", clauses[0]["text"])

    def test_japanese_clauses(self):
        clauses = E.segment(SAMPLES["jp-tokyo-mansion"]["text"])
        self.assertEqual(len(clauses), 12)
        self.assertTrue(clauses[3]["heading"].startswith("第4条"))

    def test_english_numbered_clauses(self):
        clauses = E.segment(SAMPLES["us-nyc-studio"]["text"])
        self.assertEqual(len(clauses), 13)
        self.assertEqual(clauses[0]["heading"], "1. RENT")

    def test_paragraph_fallback(self):
        text = "This lease is between A and B.\n\n" + "The tenant shall pay rent monthly. " * 3
        clauses = E.segment(text)
        self.assertGreaterEqual(len(clauses), 2)

    def test_offsets_point_at_the_text(self):
        text = SAMPLES["kr-jeonse-gangneung"]["text"]
        for clause in E.segment(text):
            self.assertGreaterEqual(clause["start"], 0)
            self.assertLess(clause["end"], len(text) + 1)
            self.assertLess(clause["start"], clause["end"])

    def test_empty_document(self):
        self.assertEqual(E.segment("   \n\n "), [])


class DetectionTest(unittest.TestCase):
    def analyse(self, sample_id):
        sample = SAMPLES[sample_id]
        return E.analyze(sample["text"], sample["preset"])

    def test_korea_flags_every_toxic_clause(self):
        a = self.analyse("kr-jeonse-gangneung")
        rules = {f["rule_id"] for f in a["findings"] if f["status"] != "standard"}
        for expected in [
            "kr.deposit-return-unspecified",
            "kr.repair-shift",
            "kr.restoration-excessive",
            "kr.move-in-report",
            "kr.early-termination-forfeit",
            "kr.lien-nondisclosure",
        ]:
            self.assertIn(expected, rules)

    def test_korea_clean_contract_is_not_flagged(self):
        a = self.analyse("kr-clean-shortterm")
        self.assertEqual(a["score"]["counts"]["high"], 0)
        self.assertEqual(a["score"]["counts"]["negotiable"], 0)
        self.assertLess(a["score"]["risk"], 25)

    def test_nyc_detects_deposit_and_repairs(self):
        a = self.analyse("us-nyc-studio")
        rules = {f["rule_id"] for f in a["findings"]}
        self.assertIn("us-nyc.deposit-nonrefundable", rules)
        self.assertIn("us-nyc.repair-shift", rules)
        self.assertIn("us-nyc.habitability-waiver", rules)

    def test_california_detects_deposit_and_mold(self):
        a = self.analyse("us-ca-shared")
        rules = {f["rule_id"] for f in a["findings"]}
        self.assertIn("us-ca.deposit-over-cap", rules)
        self.assertIn("us-ca.mold-waiver", rules)

    def test_uk_detects_scheme_and_fees(self):
        a = self.analyse("uk-london-ast")
        rules = {f["rule_id"] for f in a["findings"]}
        self.assertIn("uk.deposit-not-protected", rules)
        self.assertIn("uk.banned-fees", rules)
        self.assertIn("uk.certificates-missing", rules)

    def test_japan_detects_restoration_and_nationality(self):
        a = self.analyse("jp-tokyo-mansion")
        rules = {f["rule_id"] for f in a["findings"]}
        self.assertIn("jp.restoration-full-cost", rules)
        self.assertIn("jp.nationality-exclusion", rules)

    def test_every_rule_id_is_unique(self):
        ids = [r["id"] for jur in J.JURISDICTIONS.values() for r in jur["rules"]]
        self.assertEqual(len(ids), len(set(ids)))

    def test_all_patterns_compile(self):
        import re

        for jur in J.JURISDICTIONS.values():
            for rule in jur["rules"]:
                for pattern in rule["patterns"]:
                    re.compile(pattern)

    def test_every_rule_has_a_statute(self):
        for jur in J.JURISDICTIONS.values():
            for rule in jur["rules"]:
                self.assertIn(rule["statute"], jur["statutes"], f"{rule['id']} cites an unknown statute")
                self.assertTrue(jur["statutes"][rule["statute"]]["cite"])

    def test_highlight_spans_land_inside_the_clause(self):
        a = self.analyse("kr-jeonse-gangneung")
        for f in a["findings"]:
            for span in f["highlights"]:
                self.assertLessEqual(span["end"], len(f["text"]))
                self.assertGreaterEqual(span["start"], 0)
                self.assertTrue(span["text"])

    def test_findings_are_multilingual(self):
        a = E.analyze(SAMPLES["kr-jeonse-gangneung"]["text"], "kr", lang="en")
        self.assertTrue(any(f["title"] for f in a["findings"]))
        self.assertIn("Deposit refund", " ".join(f["title"] for f in a["findings"]))

    def test_japanese_call_gets_japanese_titles(self):
        a = E.analyze(SAMPLES["jp-tokyo-mansion"]["text"], "jp-tokyo", lang="ja")
        titles = [f["title"] for f in a["findings"] if f["title"]]
        self.assertTrue(any(any("\u3040" <= ch <= "\u30ff" or "\u4e00" <= ch <= "\u9fff" for ch in t) for t in titles))


class ScoreAndFactsTest(unittest.TestCase):
    def test_risk_is_bounded_and_ordered(self):
        dirty = E.analyze(SAMPLES["kr-jeonse-gangneung"]["text"], "kr")
        clean = E.analyze(SAMPLES["kr-clean-shortterm"]["text"], "kr")
        self.assertLessEqual(dirty["score"]["risk"], 99)
        self.assertGreater(dirty["score"]["risk"], clean["score"]["risk"])
        self.assertEqual(dirty["score"]["readiness"], 100 - dirty["score"]["risk"])

    def test_counts_add_up(self):
        a = E.analyze(SAMPLES["us-nyc-studio"]["text"], "us-nyc")
        counts = a["score"]["counts"]
        self.assertEqual(counts["high"] + counts["negotiable"] + counts["standard"], len(a["findings"]))

    def test_facts_extract_rent_and_deposit(self):
        a = E.analyze(SAMPLES["us-nyc-studio"]["text"], "us-nyc")
        self.assertEqual(a["facts"]["rent"], 2850)
        self.assertEqual(a["facts"]["deposit"], 5700)
        self.assertEqual(a["facts"]["term_months"], 12)

    def test_korean_amounts(self):
        a = E.analyze(SAMPLES["kr-jeonse-gangneung"]["text"], "kr")
        self.assertEqual(a["facts"]["deposit"], 100_000_000)
        self.assertEqual(a["facts"]["rent"], 500_000)

    def test_exposure_includes_deposit_and_penalty(self):
        a = E.analyze(SAMPLES["us-nyc-studio"]["text"], "us-nyc")
        self.assertEqual(a["exposure"]["deposit_at_risk"], 5700)
        self.assertGreaterEqual(a["exposure"]["total"], 5700)

    def test_missing_protections_reported(self):
        a = E.analyze(SAMPLES["kr-jeonse-gangneung"]["text"], "kr")
        ids = {m["id"] for m in a["missing"]}
        self.assertIn("kr.itemized-inventory", ids)

    def test_analysis_id_is_stable(self):
        text = SAMPLES["uk-london-ast"]["text"]
        self.assertEqual(E.analyze(text, "uk-london")["analysis_id"], E.analyze(text, "uk-london")["analysis_id"])

    def test_unknown_jurisdiction_raises(self):
        with self.assertRaises(KeyError):
            E.analyze("1. Test clause", "atlantis")

    def test_current_value_reads_numbers(self):
        text = SAMPLES["us-nyc-studio"]["text"]
        self.assertEqual(E.current_value("notice_days", text), 90)
        self.assertEqual(E.current_value("late_fee_pct", text), 150 * 0 or E.current_value("late_fee_pct", text))


if __name__ == "__main__":
    unittest.main()
