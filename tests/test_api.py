"""HTTP and WebSocket integration against the real aiohttp app."""

from __future__ import annotations

import json
import unittest

from aiohttp import WSMsgType
from aiohttp.test_utils import TestClient, TestServer

from src.http_api import create_app
from src.store import STORE


class ApiTest(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        STORE.sessions.clear()
        STORE.analyses.clear()
        STORE.addenda.clear()
        self.server = TestServer(create_app())
        await self.server.start_server()
        self.client = TestClient(self.server)
        await self.client.start_server()

    async def asyncTearDown(self):
        await self.client.close()

    async def scan(self, sample_id="kr-jeonse-gangneung", preset=None):
        resp = await self.client.post("/api/scan", json={"sample_id": sample_id, "preset": preset})
        self.assertEqual(resp.status, 200)
        return await resp.json()

    async def make_session(self, sample_id="kr-jeonse-gangneung", lang="ko"):
        scan = await self.scan(sample_id)
        resp = await self.client.post(
            "/api/sessions",
            json={"analysis_id": scan["analysis"]["analysis_id"], "lang": lang},
        )
        self.assertEqual(resp.status, 200)
        return scan, await resp.json()

    # ------------------------------------------------------------ basic

    async def test_health(self):
        resp = await self.client.get("/api/health")
        data = await resp.json()
        self.assertTrue(data["ok"])
        self.assertIn("capabilities", data)
        self.assertIn("twilio", data)

    async def test_config_lists_presets_and_samples(self):
        resp = await self.client.get("/api/config")
        data = await resp.json()
        self.assertEqual(len(data["presets"]), 5)
        self.assertEqual(len(data["samples"]), 6)
        self.assertIn("ko", data["langs"])

    async def test_index_is_served(self):
        resp = await self.client.get("/")
        text = await resp.text()
        self.assertIn("LeaseShield Voice", text)
        self.assertIn('capture="environment"', text)

    # ------------------------------------------------------------ scanning

    async def test_scan_bundled_sample(self):
        data = await self.scan()
        self.assertEqual(data["scan"]["source"], "sample")
        self.assertEqual(data["analysis"]["score"]["counts"]["high"], 6)
        self.assertTrue(data["scan"]["page_url"].startswith("/assets/samples/"))

    async def test_scan_unknown_sample(self):
        resp = await self.client.post("/api/scan", json={"sample_id": "nope"})
        self.assertEqual(resp.status, 404)

    async def test_scan_requires_a_file(self):
        resp = await self.client.post("/api/scan", json={"preset": "kr"})
        self.assertEqual(resp.status, 400)

    async def test_uploading_a_bundled_file_resolves_to_its_scan(self):
        with open("assets/samples/us-ca-shared.jpg", "rb") as fh:
            data = fh.read()
        form = __import__("aiohttp").FormData()
        form.add_field("file", data, filename="lease.jpg", content_type="image/jpeg")
        form.add_field("preset", "us-ca")
        resp = await self.client.post("/api/scan", data=form)
        body = await resp.json()
        self.assertTrue(body["ok"])
        self.assertEqual(body["analysis"]["jurisdiction"]["id"], "us-ca")
        self.assertTrue(body["scan"]["page_url"].startswith("/assets/samples/"))

    async def test_raw_image_body_is_accepted(self):
        with open("assets/samples/us-ca-shared.jpg", "rb") as fh:
            data = fh.read()
        resp = await self.client.post(
            "/api/scan", data=data, headers={"Content-Type": "image/jpeg"}
        )
        self.assertEqual(resp.status, 200)
        body = await resp.json()
        self.assertTrue(body["ok"])
        self.assertEqual(body["analysis"]["jurisdiction"]["id"], "us-ca")

    async def test_malformed_json_is_a_400_not_a_traceback(self):
        resp = await self.client.post(
            "/api/scan",
            data=b"{not json",
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(resp.status, 400)
        body = await resp.json()
        self.assertFalse(body["ok"])

    async def test_pdf_upload_is_read_by_text_extraction(self):
        import pymupdf

        doc = pymupdf.open()
        page = doc.new_page()
        page.insert_text(
            (50, 70),
            "RESIDENTIAL LEASE\n\n1. RENT. Tenant pays $2,400 monthly.\n"
            "2. REPAIRS. Tenant shall be responsible for all repairs and maintenance,\n"
            "   including plumbing and heating.\n"
            "3. ENTRY. Landlord may enter the apartment at any time without prior notice.",
            fontsize=11,
        )
        data = doc.tobytes()
        form = __import__("aiohttp").FormData()
        form.add_field("file", data, filename="lease.pdf", content_type="application/pdf")
        form.add_field("preset", "us-nyc")
        resp = await self.client.post("/api/scan", data=form)
        body = await resp.json()
        self.assertTrue(body["ok"], body)
        self.assertEqual(body["scan"]["source"], "pdf-text")
        rules = {f["rule_id"] for f in body["analysis"]["findings"]}
        self.assertIn("us-nyc.repair-shift", rules)

    async def test_scan_of_a_new_photo_uses_local_ocr(self):
        from src import ocr as OCR

        if not OCR.local_ocr_available():
            self.skipTest("local OCR engine not installed")
        from PIL import Image, ImageDraw, ImageFont

        img = Image.new("RGB", (900, 320), (252, 251, 247))
        draw = ImageDraw.Draw(img)
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf", 22
        )
        lines = [
            "1. RENT. Tenant shall pay rent on the first day of each month.",
            "2. REPAIRS. Tenant shall be responsible for all repairs and maintenance,",
            "   including plumbing and heating.",
            "3. ENTRY. Landlord may enter the apartment at any time without prior notice.",
        ]
        for i, line in enumerate(lines):
            draw.text((40, 40 + i * 46), line, font=font, fill=(30, 30, 34))
        buf = __import__("io").BytesIO()
        img.save(buf, "PNG")
        form = __import__("aiohttp").FormData()
        form.add_field("file", buf.getvalue(), filename="photo.png", content_type="image/png")
        form.add_field("preset", "us-nyc")
        resp = await self.client.post("/api/scan", data=form)
        body = await resp.json()
        self.assertTrue(body["ok"], body)
        self.assertEqual(body["scan"]["source"], "local-ocr")
        self.assertTrue(body["scan"]["page_url"].startswith("/api/scan/"))
        token = body["scan"]["token"]
        page = await self.client.get(f"/api/scan/{token}/page/0")
        self.assertEqual(page.status, 200)
        self.assertEqual(page.content_type, "image/png")

    async def test_analyze_pasted_text(self):
        text = "\n".join(
            [
                "1. RENT. Tenant pays $2,000 on the first day. A late fee of $150 applies on day two.",
                "2. REPAIRS. Tenant shall be responsible for all repairs and maintenance, including plumbing.",
                "3. ENTRY. Landlord may enter the apartment at any time without prior notice.",
            ]
        )
        resp = await self.client.post("/api/analyze", json={"text": text, "jurisdiction": "us-nyc"})
        data = await resp.json()
        self.assertTrue(data["ok"])
        rules = {f["rule_id"] for f in data["analysis"]["findings"]}
        self.assertIn("us-nyc.repair-shift", rules)

    async def test_analyze_rejects_short_text(self):
        resp = await self.client.post("/api/analyze", json={"text": "too short"})
        self.assertEqual(resp.status, 400)

    # ------------------------------------------------------------ sessions

    async def test_session_create(self):
        scan, data = await self.make_session()
        self.assertTrue(data["session"]["id"].startswith("s_"))
        self.assertGreaterEqual(len(data["session"]["plans"]), 10)

    async def test_session_requires_an_analysis(self):
        resp = await self.client.post("/api/sessions", json={"analysis_id": "missing"})
        self.assertEqual(resp.status, 404)

    async def test_turn_returns_reply_and_events(self):
        scan, data = await self.make_session()
        sid = data["session"]["id"]
        resp = await self.client.post(f"/api/sessions/{sid}/turn", json={"utterance": "네, 좋습니다."})
        body = await resp.json()
        self.assertTrue(body["ok"])
        self.assertTrue(body["reply"])
        self.assertTrue(any(e["type"] == "agreed" for e in body["events"]))

    async def test_auto_step_opens_the_call(self):
        scan, data = await self.make_session()
        sid = data["session"]["id"]
        resp = await self.client.post(f"/api/sessions/{sid}/auto", json={})
        body = await resp.json()
        self.assertTrue(body["opening"])
        self.assertTrue(body["landlord"])
        self.assertTrue(body["reply"])

    async def test_full_simulated_call_and_addendum(self):
        scan, data = await self.make_session()
        sid = data["session"]["id"]
        resp = await self.client.post(f"/api/sessions/{sid}/call", json={"max_turns": 8})
        body = await resp.json()
        self.assertGreater(len(body["turns"]), 4)
        self.assertIn("sha256", body["addendum"])

        end = await self.client.post(f"/api/sessions/{sid}/end", json={})
        doc = await end.json()
        self.assertGreaterEqual(doc["addendum"]["agreed"] + doc["addendum"]["open"], 1)

        md = await self.client.get(f"/api/sessions/{sid}/addendum?format=md")
        self.assertIn("# ", await md.text())
        html = await self.client.get(f"/api/sessions/{sid}/addendum?format=html")
        self.assertIn("<html", await html.text())

    async def test_transfer_adds_interpreter(self):
        scan, data = await self.make_session()
        sid = data["session"]["id"]
        await self.client.post(f"/api/sessions/{sid}/turn", json={"utterance": "네"})
        resp = await self.client.post(f"/api/sessions/{sid}/transfer", json={})
        body = await resp.json()
        self.assertTrue(body["ok"])
        self.assertTrue(body["events"])
        self.assertEqual(body["interp_lang"], "en")

    # ------------------------------------------------------------ TwiML + calls

    async def test_twiml_outbound(self):
        scan, data = await self.make_session()
        resp = await self.client.get(f"/twiml/outbound?session={data['session']['id']}")
        self.assertEqual(resp.status, 200)
        text = await resp.text()
        self.assertIn("<ConversationRelay", text)
        self.assertIn("ws://", text)

    async def test_twiml_inbound_builds_a_demo_session(self):
        resp = await self.client.get("/twiml/inbound")
        self.assertEqual(resp.status, 200)
        self.assertIn("ConversationRelay", await resp.text())

    async def test_twiml_unknown_session(self):
        resp = await self.client.get("/twiml/outbound?session=nope")
        self.assertEqual(resp.status, 404)

    async def test_real_call_without_credentials_is_503(self):
        scan, data = await self.make_session()
        resp = await self.client.post(
            "/api/call", json={"session_id": data["session"]["id"], "to": "+821012345678"}
        )
        self.assertEqual(resp.status, 503)
        self.assertEqual((await resp.json())["error"], "twilio_not_configured")

    # ------------------------------------------------------------ tools

    async def test_tool_schema_endpoint(self):
        resp = await self.client.get("/api/tools")
        data = await resp.json()
        self.assertEqual(data["count"], 4)

    async def test_tool_call_agree_term(self):
        scan, data = await self.make_session()
        sid = data["session"]["id"]
        rule_id = data["session"]["plans"][0]["rule_id"]
        resp = await self.client.post(
            "/api/tools",
            json={
                "name": "agree_term",
                "session_id": sid,
                "arguments": {
                    "rule_id": rule_id,
                    "outcome": "compromised",
                    "term": "deposit_return_days",
                    "value": 21,
                    "excerpt": "21일까지 가능합니다.",
                },
            },
        )
        body = await resp.json()
        self.assertTrue(body["ok"])
        self.assertEqual(body["result"]["values"]["deposit_return_days"], 21)

    async def test_tool_call_unknown(self):
        resp = await self.client.post("/api/tools", json={"name": "nope"})
        self.assertEqual(resp.status, 400)

    # ------------------------------------------------------------ WebSocket

    async def test_conversation_ws_speaks_conversation_relay(self):
        scan, data = await self.make_session()
        sid = data["session"]["id"]
        ws = await self.client.ws_connect(f"/ws/conversation?session={sid}&lang=ko")
        await ws.send_json(
            {
                "type": "setup",
                "sessionId": sid,
                "callSid": "CA-test",
                "customParameters": {"session": sid, "lang": "ko"},
            }
        )
        first = await ws.receive_json(timeout=10)
        self.assertEqual(first["type"], "language")
        tokens = []
        while True:
            frame = await ws.receive_json(timeout=10)
            if frame["type"] != "text":
                break
            tokens.append(frame["token"])
            if frame["last"]:
                break
        self.assertTrue("".join(tokens))

        await ws.send_json({"type": "prompt", "voicePrompt": "네, 그렇게 하죠.", "last": True})
        reply = []
        while True:
            frame = await ws.receive_json(timeout=10)
            if frame["type"] == "text":
                reply.append(frame["token"])
                if frame["last"]:
                    break
            elif frame["type"] == "error":
                self.fail(frame)
        self.assertTrue("".join(reply))

        await ws.send_json({"type": "interrupt", "utteranceUntilInterrupt": "잠깐"})
        ack = await ws.receive_json(timeout=10)
        self.assertEqual(ack["type"], "text")
        await ws.close()

    async def test_conversation_ws_rejects_bad_json(self):
        scan, data = await self.make_session()
        ws = await self.client.ws_connect(f"/ws/conversation?session={data['session']['id']}")
        await ws.send_str("{oops")
        frame = await ws.receive_json(timeout=10)
        self.assertEqual(frame["type"], "error")
        await ws.close()

    async def test_live_ws_receives_call_events(self):
        scan, data = await self.make_session()
        sid = data["session"]["id"]
        live = await self.client.ws_connect(f"/ws/live/{sid}")
        hello = await live.receive_json(timeout=10)
        self.assertEqual(hello["type"], "hello")

        await self.client.post(f"/api/sessions/{sid}/auto", json={})
        seen = set()
        for _ in range(12):
            frame = await live.receive_json(timeout=10)
            seen.add(frame["type"])
            if "turn" in seen and ("state" in seen or "ask" in seen):
                break
        self.assertIn("turn", seen)
        await live.close()

    async def test_live_ws_unknown_session(self):
        ws = await self.client.ws_connect("/ws/live/nope")
        frame = await ws.receive_json(timeout=5)
        self.assertEqual(frame["type"], "error")
        await ws.close()


if __name__ == "__main__":
    unittest.main()
