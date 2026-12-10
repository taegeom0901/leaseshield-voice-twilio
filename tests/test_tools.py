"""The agent's tool layer."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from src import jurisdictions as J
from src import lease_engine as E
from src import negotiation as N
from src import tools as T

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "assets" / "samples" / "manifest.json").read_text(encoding="utf-8"))
SAMPLES = {s["id"]: s for s in MANIFEST["samples"]}


def kr_session():
    sample = SAMPLES["kr-jeonse-gangneung"]
    analysis = E.analyze(sample["text"], "kr")
    jur = J.get("kr")
    session = N.build_session(analysis, None, jur, "ko")
    N.opening(session, jur)
    return session, jur, analysis


class SchemaTest(unittest.TestCase):
    def test_four_tools_are_published(self):
        data = T.schemas()
        self.assertEqual(data["count"], 4)
        names = {t["name"] for t in data["tools"]}
        self.assertEqual(names, {"quote_statute", "agree_term", "draft_addendum", "warm_transfer"})

    def test_every_tool_has_a_description_and_parameters(self):
        for tool in T.TOOL_SCHEMA:
            self.assertTrue(tool["description"])
            self.assertEqual(tool["parameters"]["type"], "object")
            self.assertIn("required", tool["parameters"])


class QuoteTest(unittest.TestCase):
    def test_quote_returns_statute_and_forum(self):
        jur = J.get("kr")
        out = T.call("quote_statute", {"rule_id": "kr.repair-shift"}, jur=jur)
        self.assertIn("민법", out["cite"])
        self.assertIn("주택임대차", out["forum"])
        self.assertTrue(out["plain"])

    def test_quote_in_english(self):
        jur = J.get("us-nyc")
        out = T.call("quote_statute", {"rule_id": "us-nyc.repair-shift", "lang": "en"}, jur=jur)
        self.assertIn("235-b", out["cite"])
        self.assertIn("HPD", out["forum"])

    def test_unknown_rule_is_an_error(self):
        with self.assertRaises(T.ToolError):
            T.call("quote_statute", {"rule_id": "kr.nope"}, jur=J.get("kr"))

    def test_missing_rule_id(self):
        with self.assertRaises(T.ToolError):
            T.call("quote_statute", {}, jur=J.get("kr"))


class SessionToolsTest(unittest.TestCase):
    def test_agree_term_records_verbatim_and_value(self):
        session, jur, _ = kr_session()
        rule_id = session["plans"][0]["rule_id"]
        out = T.call(
            "agree_term",
            {"rule_id": rule_id, "outcome": "compromised", "term": "deposit_return_days", "value": 21,
             "excerpt": "21일까지는 가능합니다."},
            session,
            jur,
        )
        self.assertEqual(out["outcome"], "compromised")
        self.assertEqual(out["values"]["deposit_return_days"], 21)
        self.assertEqual(out["excerpt"], "21일까지는 가능합니다.")
        self.assertIn("agree_term", [c["name"] for c in session["tool_calls"]])

    def test_agree_term_rejects_unknown_clause(self):
        session, jur, _ = kr_session()
        with self.assertRaises(T.ToolError):
            T.call("agree_term", {"rule_id": "kr.nope", "outcome": "agreed"}, session, jur)

    def test_agree_term_rejects_bad_outcome(self):
        session, jur, _ = kr_session()
        rule_id = session["plans"][0]["rule_id"]
        with self.assertRaises(T.ToolError):
            T.call("agree_term", {"rule_id": rule_id, "outcome": "maybe"}, session, jur)

    def test_draft_addendum_returns_markdown(self):
        session, jur, analysis = kr_session()
        out = T.call("draft_addendum", {}, session, jur, analysis)
        self.assertIn("# ", out["markdown"])
        self.assertEqual(len(out["sha256"]), 64)

    def test_warm_transfer_sets_the_interpreter(self):
        session, jur, _ = kr_session()
        out = T.call("warm_transfer", {"lang": "en"}, session, jur)
        self.assertTrue(session["interpreter"])
        self.assertEqual(session["interp_lang"], "en")
        self.assertTrue(out["announcement"])

    def test_tools_need_a_session(self):
        with self.assertRaises(T.ToolError):
            T.call("agree_term", {}, None, None)

    def test_unknown_tool(self):
        session, jur, _ = kr_session()
        with self.assertRaises(T.ToolError):
            T.call("delete_everything", {}, session, jur)

    def test_citations_in_a_call_come_through_the_tool(self):
        session, jur, _ = kr_session()
        result = N.respond(session, "안 됩니다.", jur)
        result = N.respond(session, "절대 안 됩니다.", jur)
        cites = [e for e in result["events"] if e["type"] == "citation"]
        self.assertTrue(cites)
        self.assertIn("주택임대차", cites[0]["forum"])


if __name__ == "__main__":
    unittest.main()
