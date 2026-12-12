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
        self.assertGreaterEqual(data["timeout_sec"], 300)
        self.assertEqual(req["generation_config"]["image_config"]["task"], "svg_layering")
        self.assertEqual(req["response_modalities"], ["text", "image"])
        self.assertEqual(req["input"][-1]["text"], "Infographic poster")

        # svg_layers + transparent must NOT force mime_type="image/png"
        svg_tr = banana_image.generate_with_banana(
            "Layered poster", Path("p.svg"), svg_layers=True, transparent=True, dry_run=True
        )
        self.assertEqual(svg_tr["request"]["response_format"].get("background"), "transparent")
        self.assertNotIn("mime_type", svg_tr["request"]["response_format"])

    def test_v3_plus_forward_compat_and_v2_fallback_stripping(self):
        base_body = {
            "model": "gemini-nano-banana-3",
            "input": [
                {
                    "type": "image",
                    "mime_type": "image/png",
                    "data": "AA==",
                    "annotations": [{"type": "image_metadata", "reference_type": "base_image"}],
                },
                {"type": "text", "text": "test"},
            ],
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
            self.assertIn("annotations", kept["input"][0])

        for legacy_fallback in ("gemini-nano-banana-2.1", "gemini-3-pro-image"):
            stripped = banana_image._prepare_model_request_body(base_body, legacy_fallback)
            self.assertEqual(stripped["model"], legacy_fallback)
            self.assertNotIn("background", stripped["response_format"])
            self.assertEqual(stripped["response_format"].get("image_size"), "4K")
            self.assertNotIn("image_config", stripped.get("generation_config", {}))
            self.assertNotIn("response_modalities", stripped)
            self.assertNotIn("annotations", stripped["input"][0])

        # Mask-only / decompose-only (without image_config.task) must ALSO strip response_modalities on legacy fallback
        mask_only_body = {
            "model": "gemini-nano-banana-3",
            "input": [
                {
                    "type": "image",
                    "mime_type": "image/png",
                    "data": "AA==",
                    "annotations": [{"type": "image_metadata", "reference_type": "base_image"}],
                },
                {
                    "type": "image",
                    "mime_type": "image/png",
                    "data": "AA==",
                    "annotations": [{"type": "image_metadata", "reference_type": "mask"}],
                },
                {"type": "text", "text": "swap"},
            ],
            "response_modalities": ["text", "image"],
            "generation_config": {"thinking_level": "high"},
            "response_format": {"type": "image", "background": "transparent"},
        }
        stripped_mask = banana_image._prepare_model_request_body(mask_only_body, "gemini-nano-banana-2.1")
        self.assertNotIn("response_modalities", stripped_mask)
        self.assertNotIn("annotations", stripped_mask["input"][0])
        self.assertNotIn("annotations", stripped_mask["input"][1])

    def test_nano_banana_3_upscale_mask_decompose_perception_and_guards(self):
        # 1. Direct upscaling (task=upscale, defaults to 2K, 8K supported, >=300s timeout, strips aspect_ratio)
        proc_up = subprocess.run(
            [
                sys.executable,
                str(SCRIPT_DIR / "banana_image.py"),
                "generate",
                "-i",
                "source.png",
                "-o",
                "upscaled_8k.png",
                "--upscale",
                "--image-size",
                "8K",
                "--dry-run",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        up = json.loads(proc_up.stdout)
        self.assertEqual(up["style_profile"], "none")
        self.assertGreaterEqual(up["timeout_sec"], 300)
        self.assertEqual(up["request"]["generation_config"]["image_config"]["task"], "upscale")
        self.assertEqual(up["request"]["response_format"]["image_size"], "8K")
        self.assertNotIn("aspect_ratio", up["request"]["response_format"])

        # 2. Hard mask-based editing (--base-image + --mask + --hex-color + --font)
        proc_mask = subprocess.run(
            [
                sys.executable,
                str(SCRIPT_DIR / "banana_image.py"),
                "generate",
                "Replace mug with brass compass",
                "-o",
                "edited.png",
                "--base-image",
                "base.png",
                "--mask",
                "mask.png",
                "--hex-color",
                "#0F4C81,D4AF37",
                "--font",
                "Noto Sans JP",
                "--background",
                "opaque",
                "--dry-run",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        mk = json.loads(proc_mask.stdout)
        inp = mk["request"]["input"]
        self.assertEqual(inp[0]["annotations"], [{"type": "image_metadata", "reference_type": "base_image"}])
        self.assertEqual(inp[1]["annotations"], [{"type": "image_metadata", "reference_type": "mask"}])
        self.assertEqual(mk["request"]["response_format"]["background"], "opaque")
        self.assertEqual(mk["request"]["response_modalities"], ["text", "image"])
        self.assertIn("#0F4C81, #D4AF37", inp[-1]["text"])
        self.assertIn("Noto Sans JP", inp[-1]["text"])
        self.assertIn("Bounded Hard-Mask Edit Rule", inp[-1]["text"])

        # 3. Raster layer decomposition (3-6 RGBA layers)
        proc_dec = subprocess.run(
            [
                sys.executable,
                str(SCRIPT_DIR / "banana_image.py"),
                "generate",
                "Split product poster into background, hero bottle, and title layers",
                "-i",
                "poster.png",
                "-o",
                "layers.png",
                "--decompose-layers",
                "4",
                "--dry-run",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        dec = json.loads(proc_dec.stdout)
        self.assertGreaterEqual(dec["timeout_sec"], 300)
        self.assertEqual(dec["request"]["response_format"]["background"], "transparent")
        self.assertEqual(dec["request"]["response_format"]["image_size"], "2K")
        self.assertIn("exactly 4 registered", dec["request"]["input"][-1]["text"])

        # 4. Perception map (depth / normal / segmentation) disables dense artistic profile
        proc_pm = subprocess.run(
            [
                sys.executable,
                str(SCRIPT_DIR / "banana_image.py"),
                "generate",
                "-i",
                "room.png",
                "-o",
                "normal.png",
                "--perception-map",
                "normal",
                "--dry-run",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=True,
        )
        pm = json.loads(proc_pm.stdout)
        self.assertEqual(pm["style_profile"], "none")
        self.assertIn("Camera-Space 3D Surface Normal Map", pm["request"]["input"][-1]["text"])
        self.assertNotIn("GPT-Image 2.6+ Detail Density", pm["request"]["input"][-1]["text"])

        # 5. Guardrails & boundaries: mask, exclusions, sizes, HEX, 14-image boundary, perception_map
        ok_14 = banana_image.generate_with_banana(
            "fourteen", Path("o.png"), reference_images=[f"r{i}.png" for i in range(14)], dry_run=True
        )
        self.assertEqual(ok_14["status"], "DRY_RUN")
        with self.assertRaises(ValueError):
            banana_image.generate_with_banana("edit", Path("o.png"), mask_image="m.png", dry_run=True)
        with self.assertRaises(ValueError):
            banana_image.generate_with_banana(
                "svg", Path("o.svg"), svg_layers=True, previous_interaction_id="v1_123", dry_run=True
            )
        with self.assertRaises(ValueError):
            banana_image.generate_with_banana(
                "svg", Path("o.svg"), svg_layers=True, google_search=True, dry_run=True
            )
        with self.assertRaises(ValueError):
            banana_image.generate_with_banana(
                "svg", Path("o.svg"), svg_layers=True, upscale=True, reference_images=["a.png"], dry_run=True
            )
        with self.assertRaises(ValueError):
            banana_image.generate_with_banana(
                "svg", Path("o.svg"), svg_layers=True, decompose_layers=3, dry_run=True
            )
        with self.assertRaises(ValueError):
            banana_image.generate_with_banana(
                "up", Path("o.png"), upscale=True, decompose_layers=3, reference_images=["a.png"], dry_run=True
            )
        with self.assertRaises(ValueError):
            banana_image.generate_with_banana(
                "tr", Path("o.png"), transparent=True, background="opaque", dry_run=True
            )
        with self.assertRaises(ValueError):
            banana_image.generate_with_banana(
                "dec", Path("o.png"), decompose_layers=3, previous_interaction_id="v1_123", dry_run=True
            )
        with self.assertRaises(ValueError):
            banana_image.generate_with_banana("dec", Path("o.png"), decompose_layers=2, dry_run=True)
        with self.assertRaises(ValueError):
            banana_image.generate_with_banana("dec", Path("o.png"), decompose_layers=7, dry_run=True)
        with self.assertRaises(ValueError):
            banana_image.generate_with_banana(
                "up", Path("o.png"), upscale=True, reference_images=["a.png"], image_size="1K", dry_run=True
            )
        with self.assertRaises(ValueError):
            banana_image.generate_with_banana("hex", Path("o.png"), hex_colors=["#GGGGGG"], dry_run=True)
        with self.assertRaises(ValueError):
            banana_image.generate_with_banana(
                "many", Path("o.png"), reference_images=[f"r{i}.png" for i in range(15)], dry_run=True
            )
        with self.assertRaises(ValueError):
            banana_image.generate_with_banana("up", Path("o.png"), upscale=True, dry_run=True)
        with self.assertRaises(ValueError):
            banana_image.generate_with_banana("", Path("o.png"), perception_map="depth", dry_run=True)
        with self.assertRaises(ValueError):
            banana_image.generate_with_banana(
                "", Path("o.png"), perception_map="depth", svg_layers=True, reference_images=["a.png"], dry_run=True
            )


if __name__ == "__main__":
    unittest.main()
