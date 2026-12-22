#!/usr/bin/env python3
"""Unit tests for ai_capability_radar.py (model grouping, Tier 1/2 diff classification, Tier 1 dry-run)."""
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

import ai_capability_radar as acr  # noqa: E402


class TestAICapabilityRadar(unittest.TestCase):
    def test_classify_models_and_tier_diff(self):
        prev = {
            "pypi_google_genai_latest": "3.9.0",
            "models": {
                "nano_banana": ["gemini-nano-banana-2.1", "gemini-nano-banana-3"],
                "omni_video": ["gemini-omni-1.2-flash"],
                "veo_video": [],
                "tts": ["gemini-3.8-flash-tts"],
                "transcribe_audio": ["gemini-3.5-transcribe"],
                "live_audio": [],
                "lyria_music": ["lyria-3.5"],
                "decision": ["gemini-decision-2"],
                "gemini_4": ["gemini-4-neon"],
            },
        }
        live_raw = [
            "models/gemini-nano-banana-2.1",
            "models/gemini-nano-banana-3",
            "models/gemini-nano-banana-3.1",
            "models/gemini-omni-1.2-flash",
            "models/gemini-omni-1.3-flash",
            "models/veo-3.1-generate-001",
            "models/gemini-3.8-flash-tts",
            "models/gemini-4-tts",
            "models/gemini-3.5-transcribe",
            "models/gemini-transcribe-1",
            "models/gemini-transcribe-live-1",
            "models/gemini-4-live",
            "models/lyria-3.5",
            "models/gemini-decision-2",
            "models/gemini-decision-3",
            "models/gemini-4-neon",
            "models/gemini-4-helium",
            "models/gemini-helium",
        ]
        grouped = acr.classify_models(live_raw)
        self.assertIn("gemini-nano-banana-3.1", grouped["nano_banana"])
        self.assertIn("veo-3.1-generate-001", grouped["veo_video"])
        self.assertIn("gemini-transcribe-1", grouped["transcribe_audio"])
        self.assertIn("gemini-transcribe-live-1", grouped["transcribe_audio"])
        self.assertIn("gemini-4-live", grouped["live_audio"])
        self.assertIn("gemini-decision-2", grouped["decision"])
        self.assertIn("gemini-decision-3", grouped["decision"])
        self.assertIn("gemini-4-helium", grouped["gemini_4"])
        self.assertIn("gemini-helium", grouped["gemini_4"])

        repo_state = {
            "banana_fallback_primary": "gemini-nano-banana-3",
            "video_default_model": "gemini-omni-1.2-flash",
            "tts_default_model": "gemini-3.8-flash-tts",
            "bgm_default_model": "lyria-3.5",
            "min_genai_version": "3.8.0",
        }
        diff = acr.compute_capability_diff(prev, grouped, "3.10.0", repo_state)
        self.assertTrue(diff["has_changes"])
        t1_ids = {x["id"] for x in diff["tier1_actions"]}
        t2_ids = {x["id"] for x in diff["tier2_actions"]}
        self.assertIn("sdk_upgrade_google_genai", t1_ids)
        self.assertIn("banana_primary_update", t1_ids)
        self.assertIn("banana_new_features_audit", t2_ids)
        self.assertIn("omni_video_delta", t2_ids)
        self.assertIn("veo_api_delta", t2_ids)
        self.assertIn("tts_delta", t2_ids)
        self.assertIn("transcribe_audio_delta", t2_ids)
        self.assertIn("live_audio_delta", t2_ids)
        self.assertIn("decision_delta", t2_ids)

        # Regression: Non-GA high-version preview/exp models must NEVER trigger Tier 1 auto-apply
        preview_only_grouped = acr.classify_models(
            [
                "models/gemini-nano-banana-2.1",
                "models/gemini-nano-banana-3",
                "models/gemini-nano-banana-4-preview",
                "models/gemini-nano-banana-5-exp",
            ]
        )
        self.assertEqual(
            acr._pick_latest_ga(preview_only_grouped["nano_banana"], "gemini-nano-banana-"),
            "gemini-nano-banana-3",
        )
        diff_prev = acr.compute_capability_diff(prev, preview_only_grouped, "3.9.0", repo_state)
        self.assertNotIn("banana_primary_update", {x["id"] for x in diff_prev["tier1_actions"]})

    def test_gemini_notebook_api_delta_and_capability_gap_detection(self):
        prev = {
            "pypi_google_genai_latest": "3.9.0",
            "models": {k: [] for k in acr.MEDIA_FAMILIES},
            "notebook_api_methods": ["notebook.notebooks.create", "notebook.notebooks.list"],
        }
        repo_state = {
            "min_genai_version": "3.8.0",
            "notebook_capabilities": {
                "crud_basic": True,
                "delete": False,
                "batch_create": False,
                "query_api": False,
                "audio_overview_api": False,
            },
        }
        live_nb = [
            "notebook.notebooks.create",
            "notebook.notebooks.list",
            "notebook.notebooks.delete",
            "notebook.notebooks.query",
            "notebook.sources.batchCreate",
        ]
        diff = acr.compute_capability_diff(
            prev, {k: [] for k in acr.MEDIA_FAMILIES}, "3.9.0", repo_state, notebook_methods=live_nb
        )
        self.assertTrue(diff["has_changes"])
        self.assertIn("notebook.notebooks.query", diff["added_notebook_methods"])
        t2_ids = {x["id"] for x in diff["tier2_actions"]}
        self.assertIn("gemini_notebook_api_delta", t2_ids)
        self.assertIn("gemini_notebook_capability_gap", t2_ids)
        gap_entry = next(x for x in diff["tier2_actions"] if x["id"] == "gemini_notebook_capability_gap")
        self.assertIn("query_api", gap_entry["missing_capabilities"])
        self.assertIn("delete", gap_entry["missing_capabilities"])
        self.assertIn("batch_create", gap_entry["missing_capabilities"])

    def test_apply_tier1_dry_run_and_offline_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            snap = t / "snap.json"
            out_md = t / "report.md"
            proc = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPT_DIR / "ai_capability_radar.py"),
                    "scan",
                    "--offline",
                    "--snapshot",
                    str(snap),
                    "--save-snapshot",
                    "--out",
                    str(out_md),
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                check=True,
            )
            data = json.loads(proc.stdout)
            self.assertEqual(data["status"], "OK")
            self.assertTrue(snap.is_file())
            self.assertTrue(out_md.is_file())
            self.assertIn("Google AI Media Capability Radar Report", out_md.read_text(encoding="utf-8"))

            # Test apply_tier1 dry-run against a synthetic repo root
            fake_repo = t / "repo"
            banana_f = fake_repo / ".agents" / "scripts" / "banana_image.py"
            banana_f.parent.mkdir(parents=True)
            orig = 'FALLBACK_BANANA_CHAIN = [\n    "gemini-nano-banana-3",\n]\n'
            banana_f.write_text(orig, encoding="utf-8")
            diff = {
                "tier1_actions": [
                    {"id": "banana_primary_update", "tier": 1, "latest": "gemini-nano-banana-3.2"}
                ]
            }
            applied_dry = acr.apply_tier1_updates(fake_repo, diff, dry_run=True)
            self.assertEqual(len(applied_dry), 1)
            self.assertEqual(banana_f.read_text(encoding="utf-8"), orig)

            applied_real = acr.apply_tier1_updates(fake_repo, diff, dry_run=False)
            self.assertEqual(len(applied_real), 1)
            self.assertIn('"gemini-nano-banana-3.2"', banana_f.read_text(encoding="utf-8"))

            real_root = acr.find_repo_root()
            self.assertIsNotNone(real_root)
            real_state = acr.inspect_repo_state(real_root)
            self.assertEqual(real_state["transcribe_default_model"], "gemini-transcribe-1")
            self.assertEqual(real_state["min_genai_version"], "3.12.0")


if __name__ == "__main__":
    unittest.main()
