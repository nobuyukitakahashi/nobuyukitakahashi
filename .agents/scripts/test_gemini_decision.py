#!/usr/bin/env python3
"""Unit tests for gemini_decision.py (offline deterministic tests)."""

from __future__ import annotations

import base64
import io
import json
import os
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest import mock

import gemini_decision as gd


class _DummyResponse:
    def __init__(self, payload: dict) -> None:
        self._raw = json.dumps(payload).encode("utf-8")

    def read(self) -> bytes:
        return self._raw

    def __enter__(self) -> "_DummyResponse":
        return self

    def __exit__(self, *args: object) -> None:
        return None


class GeminiDecisionTests(unittest.TestCase):
    def test_get_api_key_raises_when_missing(self) -> None:
        with mock.patch.dict(os.environ, {"GEMINI_API_KEY": ""}, clear=False):
            with self.assertRaises(RuntimeError):
                gd.get_api_key()

    def test_infer_media_type(self) -> None:
        self.assertEqual(gd.infer_media_type("image/png"), "image")
        self.assertEqual(gd.infer_media_type("audio/mpeg"), "audio")
        self.assertEqual(gd.infer_media_type("video/mp4"), "video")
        self.assertEqual(gd.infer_media_type("application/pdf"), "document")

    def test_build_multimodal_input_text_only(self) -> None:
        self.assertEqual(gd.build_multimodal_input("hello", []), "hello")
        with self.assertRaises(ValueError):
            gd.build_multimodal_input(None, [])

    def test_build_multimodal_input_image_and_pdf(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            png_path = Path(tmp) / "sample.png"
            png_path.write_bytes(base64.b64decode(gd.make_solid_png_base64(4, 4)))
            pdf_path = Path(tmp) / "doc.pdf"
            pdf_path.write_bytes(b"%PDF-1.4\n%%EOF\n")

            blocks = gd.build_multimodal_input(
                "Inspect both files", [str(png_path), str(pdf_path)], resolution="low"
            )
            self.assertEqual(len(blocks), 3)
            self.assertEqual(blocks[0], {"type": "text", "text": "Inspect both files"})
            self.assertEqual(blocks[1]["type"], "image")
            self.assertEqual(blocks[1]["mime_type"], "image/png")
            self.assertEqual(blocks[1]["resolution"], "low")
            self.assertEqual(blocks[2]["type"], "document")
            self.assertEqual(blocks[2]["mime_type"], "application/pdf")
            self.assertNotIn("resolution", blocks[2])

    def test_call_decisions_api_success(self) -> None:
        fake_resp = {
            "answers": {
                "is_damaged": {"type": "noul", "noul": 0.99, "confidence": 0.99},
                "routing_queue": {"type": "choice", "choice": "replacements", "confidence": 0.98},
                "urgency_score": {"type": "score", "score": 1.9, "confidence": 0.85},
            },
            "usage": {"total_input_tokens": 120, "total_output_tokens": 0},
        }
        captured_req = {}

        def fake_urlopen(req, timeout=30.0):
            captured_req["url"] = req.full_url
            captured_req["key"] = req.get_header("X-goog-api-key")
            captured_req["body"] = json.loads(req.data.decode("utf-8"))
            return _DummyResponse(fake_resp)

        with mock.patch("urllib.request.urlopen", side_effect=fake_urlopen):
            res, ms = gd.call_decisions_api(
                api_key="test-key",
                model="gemini-decision-2",
                input_data="cracked screen",
                questions={
                    "is_damaged": {"type": "noul", "instructions": "Damaged?"},
                    "routing_queue": {"type": "choice", "instructions": "Queue?"},
                    "urgency_score": {"type": "score", "instructions": "Urgency?"},
                },
            )

        self.assertGreaterEqual(ms, 0.0)
        self.assertEqual(captured_req["url"], gd.ENDPOINT)
        self.assertEqual(captured_req["key"], "test-key")
        self.assertEqual(captured_req["body"]["model"], "gemini-decision-2")
        gd.verify_text_response(res, {"is_damaged", "routing_queue", "urgency_score"})

    def test_call_decisions_api_http_error_is_loud(self) -> None:
        err = urllib.error.HTTPError(
            gd.ENDPOINT,
            400,
            "Bad Request",
            hdrs={},
            fp=io.BytesIO(b'{"error":{"message":"invalid_request"}}'),
        )
        with mock.patch("urllib.request.urlopen", side_effect=err):
            with self.assertRaises(RuntimeError) as ctx:
                gd.call_decisions_api(
                    api_key="test-key",
                    input_data="x",
                    questions={"q": {"type": "noul", "instructions": "test"}},
                )
        self.assertIn("HTTP 400", str(ctx.exception))
        self.assertIn("invalid_request", str(ctx.exception))


if __name__ == "__main__":
    unittest.main()
