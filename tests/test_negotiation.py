"""Negotiation state machine: ladders, turns, outcomes, interpreter."""

from __future__ import annotations

import json
import unittest
from pathlib import Path

from src import jurisdictions as J
from src import lease_engine as E
from src import negotiation as N
from src.agent import CallAgent

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = json.loads((ROOT / "assets" / "samples" / "manifest.json").read_text(encoding="utf-8"))
SAMPLES = {s["id"]: s for s in MANIFEST["samples"]}


def analysis_for(sample_id: str) -> dict:
    s = SAMPLES[sample_id]
    return E.analyze(s["text"], s["preset"])


def session_for(sample_id: str, lang: str | None = None, rule_ids=None):
    a = analysis_for(sample_id)
    jur = J.get(SAMPLES[sample_id]["preset"])
    session = N.build_session(a, rule_ids, jur, lang or jur["lang"])
    return session, jur, a


class LadderTest(unittest.TestCase):
    def test_lower_is_better_ranking(self):
        term = {"anchor": 0, "target": 100, "walk_away": 250, "better": "lower"}
        self.assertEqual(N.rank_with(term, 0), 2)
        self.assertEqual(N.rank_with(term, 100), 1)
        self.assertEqual(N.rank_with(term, 200), 0)
        self.assertEqual(N.rank_with(term, 400), -1)

    def test_higher_is_better_ranking(self):
        term = {"anchor": 48, "target": 24, "walk_away": 24, "better": "higher"}
        self.assertEqual(N.rank_with(term, 72), 2)
        self.assertEqual(N.rank_with(term, 24), 1)
        self.assertEqual(N.rank_with(term, 6), -1)

    def test_none_and_garbage(self):
        term = {"anchor": 0, "target": 100, "walk_away": 250, "better": "lower"}
        self.assertEqual(N.rank_with(term, None), -1)
        self.assertEqual(N.rank_with(term, "lots"), -1)

    def test_korean_ladder_uses_won_not_dollars(self):
        jur = J.get("kr")
        lad = J.term_ladder(jur, "repair_deductible")
        self.assertEqual(lad["walk_away"], 300000)
        self.assertEqual(N.rank_with(lad, 300000), 0)
        self.assertEqual(N.rank_with(lad, 400000), -1)


class SessionTest(unittest.TestCase):
    def test_only_non_standard_clauses_are_negotiated(self):
        session, _, _ = session_for("us-nyc-studio")
        statuses = {p["status"] for p in session["plans"]}
        self.assertEqual(statuses, {"high", "negotiable"})
        self.assertEqual(len(session["plans"]), 12)

    def test_rule_order_is_respected(self):
        session, _, _ = session_for("us-nyc-studio", rule_ids=["us-nyc.entry-no-notice", "us-nyc.repair-shift"])
        self.assertEqual([p["rule_id"] for p in session["plans"]], ["us-nyc.entry-no-notice", "us-nyc.repair-shift"])

    def test_plans_carry_ladders_and_statutes(self):
        session, _, _ = session_for("kr-jeonse-gangneung")
        plan = session["plans"][0]
        self.assertTrue(plan["statute"]["cite"])
        self.assertTrue(plan["terms"] or plan["rule_id"])

    def test_opening_names_the_clause_and_the_number(self):
        session, jur, _ = session_for("kr-jeonse-gangneung")
        result = N.opening(session, jur)
        self.assertIn("3조", result["reply"])
        self.assertIn("가능하실까요", result["reply"])
        self.assertEqual(session["phase"], "negotiating")
        self.assertEqual(result["events"][0]["type"], "ask")

    def test_english_opening(self):
        session, jur, _ = session_for("us-nyc-studio", lang="en")
        result = N.opening(session, jur)
        self.assertIn("clause", result["reply"].lower())
        self.assertIn("lease", result["reply"].lower())


class TurnTest(unittest.TestCase):
    def setUp(self):
        self.session, self.jur, _ = session_for("kr-jeonse-gangneung")
        N.opening(self.session, self.jur)

    def test_accept_marks_agreed_and_moves_on(self):
        result = N.respond(self.session, "네, 그렇게 하죠.", self.jur)
        self.assertEqual(self.session["plans"][0]["outcome"], "agreed")
        self.assertEqual(result["intent"], "accept")
        self.assertEqual(self.session["cursor"], 1)
        self.assertGreaterEqual(len(self.session["transcript"]), 3)

    def test_verbatim_and_time_are_captured(self):
        utterance = "좋습니다, 14일로 하죠."
        N.respond(self.session, utterance, self.jur)
        plan = self.session["plans"][0]
        self.assertEqual(plan["agreed_excerpt"], utterance)
        self.assertIn("agreed_t", plan)
        self.assertIn("agreed_at", plan)
        self.assertTrue(plan["agreed_at"].endswith("+00:00"))

    def test_counter_at_walk_away_is_nudged_then_accepted(self):
        first = N.respond(self.session, "30일까지는 가능합니다.", self.jur)
        self.assertEqual(first["intent"], "counter")
        self.assertEqual(self.session["plans"][0]["attempts"], 1)
        second = N.respond(self.session, "그래도 30일까지는 가능합니다.", self.jur)
        plan = self.session["plans"][0]
        self.assertEqual(plan["outcome"], "compromised")
        self.assertEqual(plan["values"]["deposit_return_days"], 30)
        self.assertTrue(second["reply"])

    def test_counter_beyond_walk_away_gets_one_nudge_then_escalates(self):
        first = N.respond(self.session, "90일까지는 가능합니다.", self.jur)
        self.assertEqual(first["intent"], "counter")
        self.assertEqual(self.session["plans"][0]["attempts"], 1)
        self.assertIsNone(self.session["plans"][0]["outcome"])
        self.assertEqual([e["type"] for e in first["events"]].count("nudge"), 1)
        second = N.respond(self.session, "90일 아니면 안 됩니다.", self.jur)
        self.assertEqual(self.session["plans"][0]["outcome"], "unresolved")
        self.assertTrue(any(e["type"] == "citation" for e in second["events"]))

    def test_refusal_escalates_with_statute_and_forum(self):
        N.respond(self.session, "안 됩니다.", self.jur)
        result = N.respond(self.session, "절대 안 됩니다.", self.jur)
        self.assertEqual(self.session["plans"][0]["outcome"], "unresolved")
        citations = [e for e in result["events"] if e["type"] == "citation"]
        self.assertTrue(citations)
        self.assertIn("주택임대차", citations[0]["cite"] + citations[0]["forum"])

    def test_defer_is_parked_in_writing(self):
        result = N.respond(self.session, "서면으로 주시면 검토하겠습니다.", self.jur)
        self.assertEqual(self.session["plans"][0]["outcome"], "deferred")
        self.assertEqual(result["intent"], "defer")

    def test_question_answers_with_the_statute(self):
        result = N.respond(self.session, "왜죠? 그게 왜 필요하죠?", self.jur)
        self.assertEqual(result["intent"], "question")
        self.assertIn("민법", result["reply"])
        self.assertIsNone(self.session["plans"][0]["outcome"])

    def test_unclear_asks_a_question_and_keeps_the_clause(self):
        result = N.respond(self.session, "mmmm", self.jur)
        self.assertEqual(result["intent"], "unclear")
        self.assertIn("죄송", result["reply"])

    def test_stop_ends_and_marks_rest_unresolved(self):
        result = N.respond(self.session, "그만 합시다. 끊겠습니다.", self.jur)
        self.assertTrue(result["done"])
        self.assertEqual(self.session["phase"], "closing")
        self.assertTrue(all(p["outcome"] == "unresolved" for p in self.session["plans"]))

    def test_parse_offer_binds_the_number_to_the_right_term(self):
        plan = self.session["plans"][0]
        offer = N.parse_offer("보증금은 20일까지 가능합니다", plan)
        self.assertEqual(offer["term"], "deposit_return_days")
        self.assertEqual(offer["value"], 20)

    def test_landlord_simulator_is_deterministic(self):
        s2, jur2, _ = session_for("kr-jeonse-gangneung")
        N.opening(s2, jur2)
        a = N.simulate_landlord(self.session, self.jur)
        b = N.simulate_landlord(s2, jur2)
        self.assertEqual(a, b)
        self.assertTrue(a)


class AgentTest(unittest.TestCase):
    def test_open_sends_language_then_tokens(self):
        session, jur, _ = session_for("kr-jeonse-gangneung", lang="ko")
        call = CallAgent(session, jur)
        frames = call.open()
        self.assertEqual(frames[0]["type"], "language")
        self.assertEqual(frames[0]["ttsLanguage"], "ko-KR")
        self.assertTrue(all(f["type"] == "text" for f in frames[1:]))
        self.assertTrue(frames[-1]["last"])

    def test_setup_selects_language_from_parameters(self):
        session, jur, _ = session_for("kr-jeonse-gangneung", lang="ko")
        call = CallAgent(session, jur)
        frames = call.on_setup(
            {
                "type": "setup",
                "sessionId": session["id"],
                "callSid": "CA123",
                "customParameters": {"session": session["id"], "lang": "en"},
            }
        )
        self.assertEqual(session["lang"], "en")
        self.assertEqual(frames[0]["ttsLanguage"], "en-US")

    def test_language_switch_mid_call(self):
        session, jur, _ = session_for("kr-jeonse-gangneung", lang="ko")
        call = CallAgent(session, jur)
        call.open()
        frames = call.feed("Can we speak English please?")
        self.assertEqual(session["lang"], "en")
        text = "".join(f["token"] for f in frames if f["type"] == "text")
        self.assertIn("English", text)

    def test_interrupt_is_acknowledged(self):
        session, jur, _ = session_for("kr-jeonse-gangneung", lang="ko")
        call = CallAgent(session, jur)
        call.open()
        frames = call.on_interrupt({"type": "interrupt", "utteranceUntilInterrupt": "잠깐만"})
        self.assertTrue(session["interrupted"])
        self.assertTrue(frames[-1]["last"])

    def test_dtmf_jumps_to_a_clause(self):
        session, jur, _ = session_for("kr-jeonse-gangneung", lang="ko")
        call = CallAgent(session, jur)
        call.open()
        call.on_dtmf({"type": "dtmf", "digit": "3"})
        self.assertEqual(session["cursor"], 2)

    def test_dtmf_hash_ends_the_call(self):
        session, jur, _ = session_for("kr-jeonse-gangneung", lang="ko")
        call = CallAgent(session, jur)
        call.open()
        frames = call.on_dtmf({"type": "dtmf", "digit": "#"})
        self.assertEqual(session["phase"], "ended")
        self.assertEqual(frames[-1]["type"], "end")

    def test_warm_transfer_adds_an_interpreter(self):
        session, jur, _ = session_for("kr-jeonse-gangneung", lang="ko")
        call = CallAgent(session, jur)
        call.open()
        announcement = call.join_interpreter()
        self.assertTrue(session["interpreter"])
        self.assertEqual(session["interp_lang"], "en")
        self.assertIn("통역", announcement)
        self.assertTrue(any(e["type"] == "participant" for e in call.events))
        self.assertTrue(any(e["type"] == "interpreter" for e in call.events))

    def test_interpreter_relays_both_sides(self):
        session, jur, _ = session_for("kr-jeonse-gangneung", lang="ko")
        call = CallAgent(session, jur)
        call.open()
        call.join_interpreter()
        call.feed("30일까지는 가능합니다.")
        lines = [e for e in call.events if e["type"] == "interpreter"]
        self.assertTrue(lines)
        self.assertTrue(any(e.get("side") == "counterpart" for e in lines))

    def test_events_are_timestamped(self):
        session, jur, _ = session_for("kr-jeonse-gangneung", lang="ko")
        call = CallAgent(session, jur)
        call.open()
        call.feed("네, 좋습니다.")
        turns = [e for e in call.events if e["type"] == "turn"]
        self.assertTrue(turns)
        self.assertTrue(all("t" in e for e in turns))


class IntentTest(unittest.TestCase):
    def test_korean_accept(self):
        self.assertEqual(N._classify("좋습니다, 그렇게 하죠"), "accept")

    def test_korean_counter(self):
        self.assertEqual(N._classify("30일까지는 가능합니다"), "counter")

    def test_english_reject(self):
        self.assertEqual(N._classify("No, that is not possible"), "reject")

    def test_english_question(self):
        self.assertEqual(N._classify("Why do you need 14 days?"), "question")

    def test_defer(self):
        self.assertEqual(N._classify("I need to think about it"), "defer")

    def test_stop(self):
        self.assertEqual(N._classify("Please stop, end the call"), "stop")


if __name__ == "__main__":
    unittest.main()
