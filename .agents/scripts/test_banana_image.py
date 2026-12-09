#!/usr/bin/env python3
"""Unit tests for banana_image.py (dynamic version ranking, prompt profiles, and dry-run payloads)."""
from __future__ import annotations

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import banana_image  # noqa: E402


class TestBananaImage(unittest.TestCase):
    def test_version_ranking_always_picks_latest_ga_and_drops_deprecated(self):
        candidates = [
            "models/gemini-2.5-flash-image",
            "models/gemini-nano-banana-2.1",
            "models/gemini-nano-banana-3-preview",
            "models/gemini-nano-banana-3",
            "models/gemini-nano-banana-3.2",
        ]
        ranked = []
        for c in candidates:
            short = c.replace("models/", "")
            r = banana_image._parse_banana_version_rank(short)
            if r is not None:
                ranked.append((r, short))
        ranked.sort(key=lambda x: x[0], reverse=True)
        ordered = [x[1] for x in ranked]
        self.assertEqual(
            ordered,
            [
                "gemini-nano-banana-3.2",
                "gemini-nano-banana-3",
                "gemini-nano-banana-3-preview",
                "gemini-nano-banana-2.1",
            ],
        )

    def test_cache_resolution_and_default_dense_dry_run(self):
        with tempfile.TemporaryDirectory() as td:
            cpath = Path(td) / "cache.json"
            cpath.write_text(
                json.dumps(
                    {
                        "timestamp": 4_000_000_000,
                        "primary_model": "gemini-nano-banana-3",
                        "models": ["gemini-nano-banana-3", "gemini-nano-banana-2.1"],
                    }
                ),
                encoding="utf-8",
            )
            res = banana_image.resolve_latest_banana_model(api_key="", cache_path=cpath, offline_only=True)
            self.assertEqual(res["primary_model"], "gemini-nano-banana-3")

        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPT_DIR / "banana_image.py"),
                "generate",
                "精密な建築断面イラスト",
                "-o",
                "out.png",
                "--transparent",
                "--no-embedded-text",
                "--dry-run",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        data = json.loads(proc.stdout)
        self.assertEqual(data["status"], "DRY_RUN")
        self.assertEqual(data["style_profile"], "gpt26-dense")
        req = data["request"]
        self.assertTrue(req["model"].startswith("gemini-nano-banana-"))
        self.assertEqual(req["generation_config"]["thinking_level"], "high")
        self.assertEqual(req["response_format"]["background"], "transparent")
        self.assertEqual(req["response_format"]["image_size"], "1K")
        prompt_text = req["input"][-1]["text"]
        self.assertIn("GPT-Image 2.6+ Detail Density", prompt_text)
        self.assertIn("Typography Separation Rule", prompt_text)

    def test_svg_layers_and_raw_mode_dry_run(self):
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPT_DIR / "banana_image.py"),
                "generate",
                "Infographic poster",
                "-o",
                "poster.svg",
                "--svg-layers",
                "--raw",
                "--aspect-ratio",
                "3:4",
                "--dry-run",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        data = json.loads(proc.stdout)
        req = data["request"]
        self.assertEqual(data["style_profile"], "none")
        self.assertEqual(req["generation_config"]["image_config"]["task"], "svg_layering")
        self.assertEqual(req["response_modalities"], ["text", "image"])
        self.assertEqual(req["input"][-1]["text"], "Infographic poster")

    def test_v3_plus_forward_compat_and_v2_fallback_stripping(self):
        base_body = {
            "model": "gemini-nano-banana-3",
            "input": [{"type": "text", "text": "test"}],
            "response_modalities": ["text", "image"],
            "generation_config": {
                "thinking_level": "high",
                "image_config": {"task": "svg_layering"},
            },
            "response_format": {
                "type": "image",
                "background": "transparent",
                "image_size": "8K",
            },
        }
        for future_model in ("gemini-nano-banana-3", "gemini-nano-banana-3.2", "gemini-nano-banana-4"):
            kept = banana_image._prepare_model_request_body(base_body, future_model)
            self.assertEqual(kept["model"], future_model)
            self.assertEqual(kept["response_format"].get("background"), "transparent")
            self.assertEqual(kept["response_format"].get("image_size"), "8K")
            self.assertEqual(kept["generation_config"]["image_config"]["task"], "svg_layering")
            self.assertEqual(kept.get("response_modalities"), ["text", "image"])

        for legacy_fallback in ("gemini-nano-banana-2.1", "gemini-3-pro-image"):
            stripped = banana_image._prepare_model_request_body(base_body, legacy_fallback)
            self.assertEqual(stripped["model"], legacy_fallback)
            self.assertNotIn("background", stripped["response_format"])
            self.assertEqual(stripped["response_format"].get("image_size"), "4K")
            self.assertNotIn("image_config", stripped.get("generation_config", {}))
            self.assertNotIn("response_modalities", stripped)


if __name__ == "__main__":
    unittest.main()
