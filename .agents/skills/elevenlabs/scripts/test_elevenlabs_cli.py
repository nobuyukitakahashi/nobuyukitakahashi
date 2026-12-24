#!/usr/bin/env python3
"""Unit tests for elevenlabs_cli.py (offline mocked HTTP + formatting + secret redaction)."""
from __future__ import annotations

import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import elevenlabs_cli as cli  # noqa: E402


class TestElevenLabsCli(unittest.TestCase):
    def test_sanitize_text_redacts_keys(self) -> None:
        secret = "sk_test_1234567890abcdef123456"
        msg = f"Failed request with xi-api-key: {secret} and raw {secret}"
        out = cli.sanitize_text(msg, [secret])
        self.assertNotIn(secret, out)
        self.assertIn("[REDACTED]", out)

    def test_resolve_api_key_priority(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            td_path = Path(td)
            dotenv = td_path / ".env"
            dotenv.write_text('ELEVENLABS_API_KEY="sk_from_dotenv_12345678"\n', encoding="utf-8")
            with mock.patch.dict(os.environ, {}, clear=True):
                with mock.patch("pathlib.Path.cwd", return_value=td_path):
                    key, src = cli.resolve_api_key()
                    self.assertEqual(key, "sk_from_dotenv_12345678")
                    self.assertTrue(src.startswith("dotenv:"))

                with mock.patch.dict(os.environ, {"ELEVENLABS_API_KEY": "sk_from_env_12345678"}):
                    key2, src2 = cli.resolve_api_key()
                    self.assertEqual(key2, "sk_from_env_12345678")
                    self.assertEqual(src2, "env:ELEVENLABS_API_KEY")

    def test_encode_multipart_formdata(self) -> None:
        body, ctype = cli.encode_multipart_formdata(
            fields=[("model_id", "scribe_v2"), ("diarize", "true")],
            files=[("file", "sample.wav", b"RIFFDATA", "audio/wav")],
        )
        self.assertIn("multipart/form-data; boundary=", ctype)
        self.assertIn(b'name="model_id"', body)
        self.assertIn(b"scribe_v2", body)
        self.assertIn(b'filename="sample.wav"', body)
        self.assertIn(b"RIFFDATA", body)

    def test_build_srt_and_txt_from_stt_response(self) -> None:
        sample = {
            "language_code": "ja",
            "text": "こんにちは。よろしく。",
            "words": [
                {"text": "こんにちは。", "start": 0.0, "end": 1.2, "type": "word", "speaker_id": "speaker_0"},
                {"text": "よろしく。", "start": 1.5, "end": 2.6, "type": "word", "speaker_id": "speaker_1"},
            ],
        }
        srt = cli.build_srt_from_stt_response(sample)
        self.assertIn("00:00:00,000 --> 00:00:01,200", srt)
        self.assertIn("[speaker_0] こんにちは。", srt)
        self.assertIn("[speaker_1] よろしく。", srt)

        txt = cli.build_txt_from_stt_response(sample)
        self.assertIn("[speaker_0] こんにちは。", txt)
        self.assertIn("[speaker_1] よろしく。", txt)

    def test_tts_dry_run_and_live_mock(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            out_file = Path(td) / "narration.mp3"
            buf = io.StringIO()
            with mock.patch("sys.stdout", buf):
                rc = cli.main([
                    "tts",
                    "--text", "テスト音声です。",
                    "--voice", "21m00Tcm4TlvDq8ikWAM",
                    "--out", str(out_file),
                    "--dry-run",
                ])
            self.assertEqual(rc, 0)
            parsed = json.loads(buf.getvalue())
            self.assertTrue(parsed["dry_run"])
            self.assertEqual(parsed["character_count"], 8)
            self.assertFalse(out_file.exists())

            # Mock live execution
            buf2 = io.StringIO()
            with mock.patch.dict(os.environ, {"ELEVENLABS_API_KEY": "sk_mock_key_1234567890"}):
                with mock.patch.object(cli, "_http_request", return_value=(200, {}, b"FAKE_MP3_BYTES")) as mocked_req:
                    with mock.patch("sys.stdout", buf2):
                        rc2 = cli.main([
                            "tts",
                            "--text", "テスト音声です。",
                            "--voice", "21m00Tcm4TlvDq8ikWAM",
                            "--no-voice-lookup",
                            "--out", str(out_file),
                        ])
            self.assertEqual(rc2, 0)
            self.assertEqual(out_file.read_bytes(), b"FAKE_MP3_BYTES")
            mocked_req.assert_called_once()

    def test_stt_live_mock_exports_srt(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            in_file = Path(td) / "input.wav"
            in_file.write_bytes(b"FAKE_WAV")
            out_srt = Path(td) / "subtitles.srt"
            fake_resp = json.dumps({
                "language_code": "ja",
                "text": "お疲れ様です。",
                "words": [
                    {"text": "お疲れ様です。", "start": 0.1, "end": 1.4, "type": "word", "speaker_id": "speaker_0"}
                ],
            }).encode("utf-8")

            buf = io.StringIO()
            with mock.patch.dict(os.environ, {"ELEVENLABS_API_KEY": "sk_mock_key_1234567890"}):
                with mock.patch.object(cli, "_http_request", return_value=(200, {}, fake_resp)):
                    with mock.patch("sys.stdout", buf):
                        rc = cli.main([
                            "stt",
                            "--file", str(in_file),
                            "--diarize",
                            "--out", str(out_srt),
                        ])
            self.assertEqual(rc, 0)
            self.assertTrue(out_srt.is_file())
            self.assertIn("[speaker_0] お疲れ様です。", out_srt.read_text(encoding="utf-8"))

    def test_doctor_skip_network(self) -> None:
        buf = io.StringIO()
        with mock.patch("sys.stdout", buf):
            rc = cli.main(["doctor", "--skip-network"])
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())
        self.assertIn("python", data)
        self.assertIn("mcp_config", data)
        self.assertEqual(data["remote_mcp_probe"], {"skipped": True})


if __name__ == "__main__":
    unittest.main()
