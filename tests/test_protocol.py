"""ConversationRelay protocol and TwiML."""

from __future__ import annotations

import json
import unittest

from src import relay_protocol as P
from src import twiml as T


class ParseTest(unittest.TestCase):
    def test_parse_json_string(self):
        msg = P.parse(json.dumps({"type": "prompt", "voicePrompt": "hello", "last": True}))
        self.assertEqual(msg["type"], "prompt")

    def test_parse_rejects_bad_json(self):
        with self.assertRaises(P.ProtocolError):
            P.parse("{not json")

    def test_parse_rejects_unknown_type(self):
        with self.assertRaises(P.ProtocolError):
            P.parse(json.dumps({"type": "shout"}))

    def test_parse_rejects_non_object(self):
        with self.assertRaises(P.ProtocolError):
            P.parse("[1,2,3]")

    def test_setup_reads_custom_parameters(self):
        setup = P.parse_setup(
            {
                "type": "setup",
                "sessionId": "VX1",
                "callSid": "CA1",
                "from": "+15550001",
                "to": "+15550002",
                "customParameters": {"session": "s_abc", "lang": "ko"},
            }
        )
        self.assertEqual(setup["session_id"], "s_abc")
        self.assertEqual(setup["call_sid"], "CA1")
        self.assertEqual(setup["direction"], "")

    def test_prompt_text_reads_voice_prompt_or_text(self):
        self.assertEqual(P.prompt_text({"type": "prompt", "voicePrompt": "hi"}), "hi")
        self.assertEqual(P.prompt_text({"type": "prompt", "text": "hi"}), "hi")

    def test_dtmf_validation(self):
        self.assertEqual(P.dtmf_digit({"type": "dtmf", "digit": "3"}), "3")
        with self.assertRaises(P.ProtocolError):
            P.dtmf_digit({"type": "dtmf", "digit": "12"})

    def test_interrupt_utterance(self):
        self.assertEqual(
            P.interrupt_utterance({"type": "interrupt", "utteranceUntilInterrupt": "wait"}), "wait"
        )

    def test_session_language(self):
        self.assertEqual(P.session_language_from_setup({"custom_parameters": {"lang": "ja"}}), "ja")
        self.assertEqual(P.session_language_from_setup({"custom_parameters": {}}, "en"), "en")


class OutboundTest(unittest.TestCase):
    def test_text_token_shape(self):
        msg = P.text("안녕하세요", last=True)
        self.assertEqual(msg["type"], "text")
        self.assertEqual(msg["token"], "안녕하세요")
        self.assertTrue(msg["last"])
        self.assertTrue(msg["interruptible"])

    def test_token_length_is_bounded(self):
        with self.assertRaises(P.ProtocolError):
            P.text("x" * 500)

    def test_chunking_preserves_the_text(self):
        text = "The deposit must be returned within fourteen days. " * 6
        chunks = P.chunk_text(text, max_chars=80)
        self.assertTrue(all(len(c) <= 80 for c in chunks))
        self.assertEqual("".join(chunks).split(), text.split())

    def test_chunking_handles_cjk_without_spaces(self):
        text = "보증금은 임대차 종료일로부터 14일 이내에 반환한다. " * 8
        chunks = P.chunk_text(text, max_chars=60)
        self.assertTrue(all(len(c) <= 60 for c in chunks))
        self.assertGreater(len(chunks), 2)

    def test_stream_marks_only_the_last_token(self):
        frames = P.stream("One sentence. Two sentences. Three sentences.", )
        self.assertTrue(frames[-1]["last"])
        self.assertTrue(all(not f["last"] for f in frames[:-1]))

    def test_language_frame_uses_locales(self):
        self.assertEqual(P.language("ko")["ttsLanguage"], "ko-KR")
        self.assertEqual(P.language("ja")["transcriptionLanguage"], "ja-JP")

    def test_end_carries_handoff_data(self):
        frame = P.end({"session": "s1"})
        self.assertEqual(json.loads(frame["handoffData"])["session"], "s1")

    def test_error_frame(self):
        self.assertEqual(P.error("boom")["type"], "error")

    def test_send_digits_validation(self):
        self.assertEqual(P.send_digits("1w2#")["digits"], "1w2#")
        with self.assertRaises(P.ProtocolError):
            P.send_digits("abc")


class TwimlTest(unittest.TestCase):
    def test_conversation_relay_is_valid_xml_with_params(self):
        doc = T.conversation_relay(
            "wss://example.com/ws/conversation?session=s1",
            welcome="Hello",
            language="ko-KR",
            params={"session": "s1", "lang": "ko"},
        )
        parsed = T.validate_conversation_relay(doc)
        self.assertEqual(parsed["language"], "ko-KR")
        self.assertEqual(parsed["params"]["session"], "s1")
        self.assertEqual(parsed["ttsProvider"], "ElevenLabs")
        self.assertTrue(parsed["interruptible"])

    def test_ws_url_upgrades_scheme(self):
        self.assertTrue(T.ws_url("https://lease.example.com", "s1").startswith("wss://lease.example.com/ws/conversation?session=s1"))
        self.assertTrue(T.ws_url("http://localhost:8080", "s2").startswith("ws://localhost:8080/ws/conversation?session=s2"))
        self.assertTrue(T.ws_url("lease.example.com", "s3").startswith("wss://"))

    def test_say_escapes_text(self):
        doc = T.say("Rent & fees < 5%")
        self.assertIn("&amp;", doc)
        self.assertIn("&lt;", doc)
        T.validate(doc)

    def test_validate_rejects_missing_connect(self):
        with self.assertRaises(ValueError):
            T.validate_conversation_relay('<?xml version="1.0"?><Response><Say>hi</Say></Response>')

    def test_validate_rejects_non_ws_url(self):
        with self.assertRaises(ValueError):
            T.validate_conversation_relay(
                '<?xml version="1.0"?><Response><Connect><ConversationRelay url="https://x" /></Connect></Response>'
            )

    def test_quotes_in_greeting_round_trip(self):
        doc = T.conversation_relay("wss://x/ws", welcome='He said "no" & left')
        parsed = T.validate_conversation_relay(doc)
        self.assertIn('"no"', parsed["welcomeGreeting"])
        self.assertIn("&", parsed["welcomeGreeting"])

    def test_hangup(self):
        T.validate(T.hangup("bye"))


if __name__ == "__main__":
    unittest.main()
