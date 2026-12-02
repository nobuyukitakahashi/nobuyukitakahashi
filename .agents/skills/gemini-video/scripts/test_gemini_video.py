#!/usr/bin/env python3
"""
Deterministic test suite for the Gemini Video Production Suite.
Verifies:
- Parameter & model constraint validation (duration, frames, ref limits, resolution, aspect ratio)
- API key & token error sanitization
- Preset loading & CLI --dry-run payloads across all subcommands
- Real FFmpeg pipeline execution (prep, compose with xfade + narration ducking + loudnorm, audit board + verify_media.py)
- Project scaffolding & manifest.json persistence
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import gemini_video as gv
from media_ops import compose_videos, create_audit_board, prep_video, probe_media, require_binary
from project_scaffold import append_manifest_record, load_manifest, safe_slug


class TestConstraintsAndSanitize(unittest.TestCase):
    def test_duration_validation(self):
        self.assertEqual(gv.parse_and_validate_duration(3), "3s")
        self.assertEqual(gv.parse_and_validate_duration("15s"), "15s")
        self.assertIsNone(gv.parse_and_validate_duration(None))
        with self.assertRaises(ValueError):
            gv.parse_and_validate_duration(2)
        with self.assertRaises(ValueError):
            gv.parse_and_validate_duration(16)
        with self.assertRaises(ValueError):
            gv.parse_and_validate_duration(7.5)

    def test_resolution_and_aspect_validation(self):
        self.assertEqual(gv.parse_and_validate_resolution("4K"), "4k")
        self.assertEqual(gv.parse_and_validate_aspect_ratio("9:16"), "9:16")
        with self.assertRaises(ValueError):
            gv.parse_and_validate_resolution("8k")
        with self.assertRaises(ValueError):
            gv.parse_and_validate_aspect_ratio("4:3")

    def test_generation_constraints(self):
        # last_frame without first_frame must fail
        with self.assertRaises(ValueError):
            gv.validate_generation_constraints(last_frame="end.png")

        # two-frame transition capped at 10s
        with self.assertRaises(ValueError):
            gv.validate_generation_constraints(duration=12, first_frame="a.png", last_frame="b.png")
        d, _, _ = gv.validate_generation_constraints(duration=10, first_frame="a.png", last_frame="b.png")
        self.assertEqual(d, "10s")

        # extend capped at 10s
        with self.assertRaises(ValueError):
            gv.validate_generation_constraints(duration=11, extend_video="clip.mp4")

        # reference images max 6
        with self.assertRaises(ValueError):
            gv.validate_generation_constraints(images=[f"i{n}.png" for n in range(7)])

        # reference videos: max 3 for <=10s, max 1 for 11-15s, forbidden on edit/extend
        _, _, rvs = gv.validate_generation_constraints(duration=10, video_references=["a.mp4", "b.mp4", "c.mp4"])
        self.assertEqual(len(rvs), 3)
        with self.assertRaises(ValueError):
            gv.validate_generation_constraints(duration=12, video_references=["a.mp4", "b.mp4"])
        with self.assertRaises(ValueError):
            gv.validate_generation_constraints(video_path="src.mp4", video_references=["ref.mp4"])

    def test_sanitize_error_redacts_secrets(self):
        fake = "Error https://generativelanguage.googleapis.com/v1/files?key=AIzaSyDummySecretKey1234567890123456789 Bearer ya29.secret_token_abc body=raw"
        cleaned = gv.sanitize_error(fake)
        self.assertNotIn("AIzaSy", cleaned)
        self.assertNotIn("ya29.", cleaned)
        self.assertIn("[REDACTED]", cleaned)
        self.assertIn("[REDACTED_BODY]", cleaned)

    def test_presets_loaded(self):
        presets = gv.load_presets()
        self.assertIn("youtube_16_9_hd", presets)
        self.assertIn("shorts_9_16_hd", presets)
        self.assertIn("cm_30s_storyboard", presets)

    def test_usage_guide_cli_and_save(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT_DIR / "gemini_video.py"), "guide"],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("使い方ガイド", proc.stdout)
        self.assertIn("youtube_16_9_hd", proc.stdout)
        self.assertIn("storyboard-run", proc.stdout)

        with tempfile.TemporaryDirectory() as tmp:
            out_md = Path(tmp) / "guide.md"
            proc2 = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "gemini_video.py"), "guide", "presets", "--save", str(out_md)],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc2.returncode, 0, proc2.stderr)
            self.assertTrue(out_md.exists())
            saved = out_md.read_text(encoding="utf-8")
            self.assertIn("cm_30s_storyboard", saved)


class TestDryRunCLI(unittest.TestCase):
    def _run_cli(self, *args: str) -> dict:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT_DIR / "gemini_video.py"), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(proc.returncode, 0, f"CLI failed: {proc.stderr}\n{proc.stdout}")
        return json.loads(proc.stdout)

    def test_generate_dry_run_with_preset_and_frames(self):
        out = self._run_cli(
            "generate",
            "Sunrise over mountains",
            "--preset",
            "youtube_16_9_hd",
            "--first-frame",
            "start.png",
            "--last-frame",
            "end.png",
            "--dry-run",
        )
        self.assertEqual(out["status"], "DRY_RUN")
        req = out["request"]
        self.assertEqual(req["model"], "gemini-omni-1.2-flash")
        self.assertEqual(req["response_format"]["resolution"], "1080p")
        self.assertEqual(req["response_format"]["duration"], "10s")
        self.assertEqual(req["response_format"]["aspect_ratio"], "16:9")
        text_part = req["input"][-1]["text"]
        self.assertIn("starting frame", text_part)
        self.assertIn("final frame", text_part)

    def test_extend_edit_tts_bgm_keyframe_plan_dry_runs(self):
        ext = self._run_cli("extend", "Keep camera moving forward", "--source", "a.mp4", "--duration", "8", "--dry-run")
        self.assertEqual(ext["request"]["generation_config"]["video_config"]["task"], "extend")

        ed = self._run_cli("edit", "Make it anime style", "--previous-interaction-id", "v1_abc", "--dry-run")
        self.assertEqual(ed["request"]["previous_interaction_id"], "v1_abc")

        tts = self._run_cli("tts", "テストナレーション", "--voice", "Leda", "--dry-run")
        self.assertEqual(tts["payload"]["model"], "gemini-3.8-flash-tts")
        self.assertEqual(tts["payload"]["generation_config"]["speech_config"][0]["voice"], "Leda")

        bgm = self._run_cli("bgm", "Soft piano corporate background", "--dry-run")
        self.assertEqual(bgm["model"], "lyria-3.5")

        kf = self._run_cli("keyframe", "Clean product shot", "--aspect-ratio", "9:16", "--image-size", "2K", "--dry-run")
        self.assertEqual(kf["model"], "gemini-nano-banana-2.1")
        self.assertEqual(
            kf["response_format"],
            {"type": "image", "aspect_ratio": "9:16", "image_size": "2K"},
        )

        # Regression: extend via --previous-interaction-id (with and without --image)
        ext_prev = self._run_cli(
            "extend",
            "Camera rises above the forest",
            "--previous-interaction-id",
            "v1_prev_123",
            "--image",
            "char.png",
            "--duration",
            "8",
            "--dry-run",
        )
        self.assertEqual(ext_prev["request"]["previous_interaction_id"], "v1_prev_123")
        self.assertTrue(ext_prev["request"]["input"][-1]["text"].startswith("Extend this video."))

        # Regression: extend via --previous-interaction-id + --image must still reject >10s
        proc_bad_ext = subprocess.run(
            [
                sys.executable,
                str(SCRIPT_DIR / "gemini_video.py"),
                "extend",
                "Camera rises above the forest",
                "--previous-interaction-id",
                "v1_prev_123",
                "--image",
                "char.png",
                "--duration",
                "12",
                "--dry-run",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertNotEqual(proc_bad_ext.returncode, 0)

        # Regression: --task accepts official enum values and rejects 'generate'
        ok_task = self._run_cli("generate", "Mountain dawn", "--task", "text_to_video", "--dry-run")
        self.assertEqual(ok_task["request"]["generation_config"]["video_config"]["task"], "text_to_video")
        proc_bad_task = subprocess.run(
            [
                sys.executable,
                str(SCRIPT_DIR / "gemini_video.py"),
                "generate",
                "Mountain dawn",
                "--task",
                "generate",
                "--dry-run",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertNotEqual(proc_bad_task.returncode, 0)

        pl = self._run_cli("plan", "地域PR動画", "--scenes", "2", "--with-narration", "--with-bgm", "--dry-run")
        self.assertEqual(pl["status"], "DRY_RUN")

    def test_storyboard_run_and_batch_dry_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            sb_path = Path(tmp) / "sb.json"
            sb_path.write_text(
                json.dumps(
                    {
                        "title": "dry_run_demo",
                        "aspect_ratio": "16:9",
                        "resolution": "720p",
                        "narration_script_ja": "テストです。",
                        "bgm_prompt": "Warm acoustic guitar",
                        "scenes": [
                            {"scene_id": 1, "title_ja": "冒頭", "duration": 5, "prompt": "Shot 1", "keyframe_prompt": "KF 1"},
                            {"scene_id": 2, "title_ja": "結び", "duration": 5, "prompt": "Shot 2", "keyframe_prompt": "KF 2"},
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )
            res = self._run_cli(
                "storyboard-run",
                str(sb_path),
                "--generate-keyframes",
                "--with-narration",
                "--with-bgm",
                "--output",
                str(Path(tmp) / "master.mp4"),
                "--dry-run",
            )
            self.assertEqual(res["status"], "DRY_RUN")
            self.assertEqual(len(res["keyframes"]), 2)
            self.assertEqual(len(res["clips"]), 2)
            self.assertEqual(res["narration"]["status"], "DRY_RUN")
            self.assertEqual(res["bgm"]["status"], "DRY_RUN")

            jobs_path = Path(tmp) / "jobs.json"
            jobs_path.write_text(
                json.dumps([{"prompt": "Test A", "duration": 5, "output": str(Path(tmp) / "a.mp4")}]),
                encoding="utf-8",
            )
            bres = self._run_cli("batch", str(jobs_path), "--dry-run")
            self.assertEqual(bres["total"], 1)
            self.assertEqual(bres["failed"], 0)


class TestFFmpegMediaOps(unittest.TestCase):
    def test_prep_compose_and_audit_end_to_end(self):
        ffmpeg = require_binary("ffmpeg")
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            clip1 = t / "c1.mp4"
            clip2 = t / "c2.mp4"
            narr = t / "narr.wav"
            bgm = t / "bgm.mp3"

            # Synthesize 2 short test clips + narration + BGM
            subprocess.run(
                [
                    ffmpeg, "-y",
                    "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=24:duration=2.5",
                    "-f", "lavfi", "-i", "sine=frequency=440:duration=2.5",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(clip1),
                ],
                check=True, capture_output=True,
            )
            subprocess.run(
                [
                    ffmpeg, "-y",
                    "-f", "lavfi", "-i", "smptebars=size=640x360:rate=24:duration=2.5",
                    "-f", "lavfi", "-i", "sine=frequency=523:duration=2.5",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(clip2),
                ],
                check=True, capture_output=True,
            )
            subprocess.run(
                [ffmpeg, "-y", "-f", "lavfi", "-i", "sine=frequency=300:duration=3.0", "-ar", "48000", str(narr)],
                check=True, capture_output=True,
            )
            subprocess.run(
                [ffmpeg, "-y", "-f", "lavfi", "-i", "sine=frequency=220:duration=4.0", "-ar", "48000", str(bgm)],
                check=True, capture_output=True,
            )

            # 1. prep_video (strip audio + trim)
            prepped = t / "prepped.mp4"
            pmeta = prep_video(clip1, prepped, start="0", duration=1.5, max_width=640, max_height=360, fps=24, strip_audio=True)
            self.assertTrue(pmeta["exists"])
            self.assertFalse(pmeta["has_audio"])
            self.assertAlmostEqual(pmeta["duration_sec"], 1.5, delta=0.25)

            # 2. compose_videos (xfade + narration ducking + BGM + loudnorm)
            master = t / "master.mp4"
            cmeta = compose_videos(
                clips=[clip1, clip2],
                output_path=master,
                transition="fade",
                transition_duration=0.4,
                fps=24,
                narration_path=narr,
                bgm_path=bgm,
                target_lufs=-14.0,
            )
            self.assertTrue(cmeta["exists"])
            self.assertTrue(cmeta["has_video"])
            self.assertTrue(cmeta["has_audio"])
            self.assertAlmostEqual(cmeta["duration_sec"], 4.6, delta=0.4)
            self.assertIsNotNone(cmeta.get("loudness", {}).get("integrated_lufs"))

            # 3. create_audit_board + CLI audit subcommand
            board = t / "audit_board.png"
            proc = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "gemini_video.py"), "audit", str(master), "--board", str(board)],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertTrue(board.exists())
            self.assertGreater(board.stat().st_size, 5_000)

            # 4. manifest persistence
            mpath = t / "manifest.json"
            append_manifest_record(mpath, {"action": "test", "slug": safe_slug("テスト 案件/01")})
            loaded = load_manifest(mpath)
            self.assertEqual(len(loaded["records"]), 1)


if __name__ == "__main__":
    unittest.main(verbosity=2)
