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
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import flow_bridge as fb
import gemini_video as gv
import obsidian_bridge as ob
from media_ops import _probe_via_ffmpeg_stderr, compose_videos, create_audit_board, prep_video, probe_media, require_binary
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
        self.assertEqual(bgm["model"], "lyria-4")
        self.assertEqual(bgm["api_version"], "v1beta")
        self.assertEqual(bgm["timeout_sec"], 300)
        self.assertEqual(bgm["request"]["input"], "Soft piano corporate background")

        kf = self._run_cli("keyframe", "Clean product shot", "--aspect-ratio", "9:16", "--image-size", "2K", "--dry-run")
        self.assertTrue(kf["model"].startswith("gemini-nano-banana-"))
        self.assertEqual(kf["generation_config"]["thinking_level"], "high")
        self.assertIn("Nano Banana 3 Detail Density", kf["prompt"])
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

            # 5. Cross-platform ffmpeg-stderr fallback probe (when standalone ffprobe is absent)
            fb_meta = _probe_via_ffmpeg_stderr(ffmpeg, master)
            self.assertTrue(fb_meta["has_video"])
            self.assertTrue(fb_meta["has_audio"])
            self.assertEqual(fb_meta["width"], 640)
            self.assertEqual(fb_meta["height"], 360)
            self.assertAlmostEqual(fb_meta["duration_sec"], 4.6, delta=0.5)


class TestFlowHybridPipeline(unittest.TestCase):
    def test_diagnose_flow_browser_states(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            missing = t / "DevToolsActivePort_missing"
            r1 = fb.diagnose_flow_browser(port_file=missing, check_socket=False)
            self.assertEqual(r1["status"], "NOT_ENABLED")
            self.assertFalse(r1["ready"])

            # Live ephemeral socket -> READY
            srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            srv.bind(("127.0.0.1", 0))
            srv.listen(1)
            port = srv.getsockname()[1]
            port_file = t / "DevToolsActivePort"
            port_file.write_text(f"{port}\n/devtools/browser/fake-uuid\n", encoding="utf-8")
            try:
                r2 = fb.diagnose_flow_browser(port_file=port_file, check_socket=True)
                self.assertEqual(r2["status"], "READY")
                self.assertTrue(r2["ready"])
                self.assertEqual(r2["port"], port)
                self.assertTrue(r2["ws_endpoint_present"])
            finally:
                srv.close()

            # Closed socket -> STALE_PORT_FILE
            r3 = fb.diagnose_flow_browser(port_file=port_file, check_socket=True)
            self.assertEqual(r3["status"], "STALE_PORT_FILE")
            self.assertFalse(r3["ready"])

            # PermissionError (macOS TCC simulation) -> PERMISSION_BLOCKED
            with mock.patch.object(Path, "read_text", side_effect=PermissionError("Operation not permitted")):
                r4 = fb.diagnose_flow_browser(port_file=port_file, check_socket=False)
                self.assertEqual(r4["status"], "PERMISSION_BLOCKED")
                self.assertFalse(r4["ready"])
                self.assertIsNotNone(r4["remediation"])

    def test_hybrid_prep_ingest_compose_audit_end_to_end(self):
        ffmpeg = require_binary("ffmpeg")
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            work_dir = t / "work"
            dl_dir = t / "Downloads"
            work_dir.mkdir()
            dl_dir.mkdir()

            # Pre-existing unrelated video in Downloads (must NOT be ingested)
            old_dl = dl_dir / "preexisting_unrelated.mp4"
            subprocess.run(
                [
                    ffmpeg, "-y",
                    "-f", "lavfi", "-i", "color=c=red:s=640x360:r=24:d=1.0",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(old_dl),
                ],
                check=True, capture_output=True,
            )

            # Hybrid storyboard: Scene 1 via Google Flow, Scene 2 via Gemini API
            sb_path = work_dir / "storyboard.json"
            sb_path.write_text(
                json.dumps(
                    {
                        "title": "hybrid_e2e_demo",
                        "concept_ja": "3層ハイブリッドE2E検証",
                        "aspect_ratio": "16:9",
                        "resolution": "360p",
                        "transition": "fade",
                        "transition_duration": 0.3,
                        "narration_script_ja": "ハイブリッドテストです。",
                        "bgm_prompt": "Gentle ambient synth",
                        "scenes": [
                            {
                                "scene_id": 1,
                                "title_ja": "ヒーローカット（Flow）",
                                "engine": "flow",
                                "duration": 2,
                                "prompt": "Cinematic drone over misty mountains at sunrise",
                                "keyframe_prompt": "Misty mountains sunrise keyframe",
                            },
                            {
                                "scene_id": 2,
                                "title_ja": "トランジションカット（API）",
                                "engine": "api",
                                "duration": 2,
                                "prompt": "Close-up of clear river water flowing",
                                "keyframe_prompt": "Clear river water close-up",
                            },
                        ],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            # Pre-populate Scene 2 (API clip) + narration + BGM in work_dir
            subprocess.run(
                [
                    ffmpeg, "-y",
                    "-f", "lavfi", "-i", "smptebars=size=640x360:rate=24:duration=2.2",
                    "-f", "lavfi", "-i", "sine=frequency=523:duration=2.2",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    str(work_dir / "scene_02.mp4"),
                ],
                check=True, capture_output=True,
            )
            subprocess.run(
                [ffmpeg, "-y", "-f", "lavfi", "-i", "sine=frequency=330:duration=2.5", "-ar", "48000", str(work_dir / "narration.wav")],
                check=True, capture_output=True,
            )
            subprocess.run(
                [ffmpeg, "-y", "-f", "lavfi", "-i", "sine=frequency=220:duration=3.5", "-ar", "48000", str(work_dir / "bgm.mp3")],
                check=True, capture_output=True,
            )

            # Layer 1 -> Layer 2: flow-prep
            p_prep = subprocess.run(
                [
                    sys.executable, str(SCRIPT_DIR / "gemini_video.py"),
                    "flow-prep", str(sb_path),
                    "--work-dir", str(work_dir),
                    "--downloads-dir", str(dl_dir),
                    "--engine", "hybrid",
                ],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(p_prep.returncode, 0, p_prep.stderr)
            prep_out = json.loads(p_prep.stdout)
            self.assertEqual(prep_out["status"], "FLOW_SESSION_PREPARED")
            self.assertEqual(prep_out["pending_flow_scene_ids"], [1])
            brief_file = Path(prep_out["brief_path"])
            self.assertTrue(brief_file.exists())
            brief_text = brief_file.read_text(encoding="utf-8")
            self.assertIn("Cinematic drone over misty mountains", brief_text)
            self.assertIn(f'--work-dir "{work_dir.resolve()}"', brief_text)

            # Simulate Layer 2: Google Flow browser downloads Scene 1 MP4 (+ an active .crdownload temp file)
            time.sleep(0.05)
            new_flow_dl = dl_dir / "Flow_Veo_20261206_clip.mp4"
            subprocess.run(
                [
                    ffmpeg, "-y",
                    "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30:duration=2.4",
                    "-f", "lavfi", "-i", "sine=frequency=440:duration=2.4",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    str(new_flow_dl),
                ],
                check=True, capture_output=True,
            )
            crdownload_file = dl_dir / "unfinished_other.mp4.crdownload"
            crdownload_file.write_bytes(b"partial")

            # Regression #4a: While .crdownload exists, --compose must safely block with PENDING_DOWNLOADS
            master_out = work_dir / "hybrid_master.mp4"
            p_blocked = subprocess.run(
                [
                    sys.executable, str(SCRIPT_DIR / "gemini_video.py"),
                    "flow-ingest", str(sb_path),
                    "--work-dir", str(work_dir),
                    "--downloads-dir", str(dl_dir),
                    "--from-downloads",
                    "--wait-downloads", "0.1",
                    "--trim-to-duration",
                    "--compose",
                    "-o", str(master_out),
                ],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertNotEqual(p_blocked.returncode, 0)
            blocked_out = json.loads(p_blocked.stdout)
            self.assertEqual(blocked_out["status"], "PENDING_DOWNLOADS")
            self.assertFalse(blocked_out["ready_to_compose"])
            self.assertFalse(master_out.exists())

            # Once .crdownload finishes (removed), compose + audit succeeds cleanly
            crdownload_file.unlink()
            p_ing = subprocess.run(
                [
                    sys.executable, str(SCRIPT_DIR / "gemini_video.py"),
                    "flow-ingest", str(sb_path),
                    "--work-dir", str(work_dir),
                    "--downloads-dir", str(dl_dir),
                    "--from-downloads",
                    "--wait-downloads", "0.1",
                    "--trim-to-duration",
                    "--compose",
                    "--audit",
                    "-o", str(master_out),
                ],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(p_ing.returncode, 0, f"{p_ing.stderr}\n{p_ing.stdout}")
            ing_out = json.loads(p_ing.stdout)
            self.assertEqual(ing_out["status"], "COMPOSED")
            self.assertTrue(master_out.exists())
            self.assertTrue(Path(ing_out["audit_board"]).exists())

            # Regression #4b: --force without new replacement downloads must NOT silently re-use stale scene_01.mp4
            new_flow_dl.unlink()
            p_force_incomplete = subprocess.run(
                [
                    sys.executable, str(SCRIPT_DIR / "gemini_video.py"),
                    "flow-ingest", str(sb_path),
                    "--work-dir", str(work_dir),
                    "--downloads-dir", str(dl_dir),
                    "--from-downloads",
                    "--force",
                    "--compose",
                ],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertNotEqual(p_force_incomplete.returncode, 0)
            force_out = json.loads(p_force_incomplete.stdout)
            self.assertEqual(force_out["status"], "INCOMPLETE_SCENES")
            self.assertFalse(force_out["ready_to_compose"])

    def test_regressions_dedup_hints_presets_and_verify_media_fallback(self):
        # Regression #3: Filename scene-hint false-positive prevention
        self.assertIsNone(fb._extract_scene_number_hint("2_hikers_walking_in_forest.mp4", 4))
        self.assertIsNone(fb._extract_scene_number_hint("Flow_clip_1.mp4", 4))
        self.assertIsNone(fb._extract_scene_number_hint("shot_02.mp4", 4))
        self.assertEqual(fb._extract_scene_number_hint("scene_02.mp4", 4), 2)
        self.assertEqual(fb._extract_scene_number_hint("cut-1_hero.mp4", 4), 1)

        # Regression #6: Preset `scenes` count propagated in `plan --preset flow_hybrid_30s --dry-run`
        p_plan = subprocess.run(
            [
                sys.executable, str(SCRIPT_DIR / "gemini_video.py"),
                "plan", "ハイブリッド4カット検証",
                "--preset", "flow_hybrid_30s",
                "--dry-run",
            ],
            capture_output=True, text=True, encoding="utf-8",
        )
        self.assertEqual(p_plan.returncode, 0, p_plan.stderr)
        plan_json = json.loads(p_plan.stdout)
        self.assertIn("Target scenes: 4", plan_json["instruction"])

        ffmpeg = require_binary("ffmpeg")
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            # Regression #2: Duplicate SHA256 files in same scan batch must not fill two scenes
            work2 = t / "dup_work"
            dl2 = t / "dup_dl"
            work2.mkdir()
            dl2.mkdir()
            kf_rel = work2 / "custom_kf.png"
            kf_rel.write_bytes(b"png")

            sb2 = work2 / "storyboard.json"
            sb2.write_text(
                json.dumps(
                    {
                        "title": "dup_hash_test",
                        "aspect_ratio": "16:9",
                        "resolution": "360p",
                        "scenes": [
                            {"scene_id": 1, "engine": "flow", "duration": 2, "prompt": "S1", "first_frame": "custom_kf.png"},
                            {"scene_id": 2, "engine": "flow", "duration": 2, "prompt": "S2"},
                        ],
                    }
                ),
                encoding="utf-8",
            )
            fb.init_or_update_flow_session(
                board=json.loads(sb2.read_text(encoding="utf-8")),
                storyboard_path=sb2,
                work_dir=work2,
                project_name="dup_hash_test",
                genre="davinci",
                downloads_dir=dl2,
            )
            # Regression #5: Relative `first_frame` resolved against work_dir / storyboard_path.parent
            sess_loaded = fb.load_flow_session(work2 / "flow_session.json")
            self.assertEqual(Path(sess_loaded["scenes"][0]["keyframe_path"]), kf_rel.resolve())

            time.sleep(0.05)
            dup_a = dl2 / "Flow_clip.mp4"
            dup_b = dl2 / "Flow_clip (1).mp4"
            subprocess.run(
                [
                    ffmpeg, "-y",
                    "-f", "lavfi", "-i", "color=c=blue:s=320x180:r=24:d=1.5",
                    "-f", "lavfi", "-i", "sine=frequency=440:duration=1.5",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(dup_a),
                ],
                check=True, capture_output=True,
            )
            dup_b.write_bytes(dup_a.read_bytes())

            dup_res = fb.ingest_flow_clips(
                session_path=work2 / "flow_session.json",
                from_downloads=True,
                downloads_dir=dl2,
            )
            self.assertEqual(dup_res["ingested_count"], 1)
            self.assertFalse(dup_res["ready_to_compose"])
            self.assertEqual(len(dup_res["missing_scenes"]), 1)

            # Regression #1: 07_QA_Dept/scripts/verify_media.py fallback when ffprobe is absent + Japanese path
            repo_root = gv.find_repo_root()
            if repo_root:
                vm_path = repo_root / "07_QA_Dept" / "scripts" / "verify_media.py"
                if vm_path.exists():
                    import importlib.util

                    spec = importlib.util.spec_from_file_location("verify_media_mod", vm_path)
                    assert spec and spec.loader
                    vm_mod = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(vm_mod)

                    jp_vid = t / "日本語テスト動画_01.mp4"
                    jp_vid.write_bytes(dup_a.read_bytes())
                    real_find = vm_mod._find_binary
                    with mock.patch.object(
                        vm_mod,
                        "_find_binary",
                        side_effect=lambda name: None if name == "ffprobe" else real_find(name),
                    ):
                        vinfo = vm_mod.probe_media(jp_vid, measure_loudness=True)
                    self.assertEqual(vinfo.get("probe_backend"), "ffmpeg_stderr_fallback")
                    self.assertGreater(vinfo.get("duration_sec", 0), 1.0)
                    self.assertTrue(any(s.get("type") == "video" and s.get("width") == 320 for s in vinfo.get("streams", [])))
                    self.assertIsNotNone(vinfo.get("loudness", {}).get("integrated_lufs"))


class TestObsidianFlowIntegration(unittest.TestCase):
    def test_obsidian_init_compile_export_and_auto_sync_e2e(self):
        ffmpeg = require_binary("ffmpeg")
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            vault = t / "TestVault"
            vault.mkdir()
            work_dir = t / "work"
            dl_dir = t / "Downloads"
            work_dir.mkdir()
            dl_dir.mkdir()

            # 1. Vault auto-resolution via mcp_config.json
            fake_mcp = t / "mcp_config.json"
            fake_mcp.write_text(
                json.dumps({"mcpServers": {"obsidian": {"command": "node", "args": ["server.js", str(vault)]}}}),
                encoding="utf-8",
            )
            self.assertEqual(ob._extract_vault_from_mcp_config(fake_mcp), vault.resolve())

            # 2. `guide obsidian` output verification
            p_guide = subprocess.run(
                [sys.executable, str(SCRIPT_DIR / "gemini_video.py"), "guide", "obsidian"],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(p_guide.returncode, 0, p_guide.stderr)
            self.assertIn("obsidian-compile", p_guide.stdout)
            self.assertIn("Video_Studio", p_guide.stdout)

            # 3. `obsidian-init` scaffolds Video_Studio + project files
            p_init = subprocess.run(
                [
                    sys.executable, str(SCRIPT_DIR / "gemini_video.py"),
                    "obsidian-init", "2026-12-06_obsidian_e2e",
                    "--title", "Obsidian連携E2E検証ムービー",
                    "--client", "テスト企画部",
                    "--concept", "Obsidian壁打ちからGoogle Flowへの一気通貫検証",
                    "--genre", "davinci",
                    "--engine", "hybrid",
                    "--aspect-ratio", "16:9",
                    "--resolution", "360p",
                    "--scenes", "2",
                    "--vault", str(vault),
                ],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(p_init.returncode, 0, p_init.stderr)
            init_out = json.loads(p_init.stdout)
            self.assertEqual(init_out["status"], "OBSIDIAN_PROJECT_READY")
            self.assertTrue((vault / "Video_Studio" / "00_Video_Studio_Dashboard.md").is_file())
            self.assertTrue((vault / "Video_Studio" / "Video_Projects.base").is_file())
            self.assertTrue((vault / "Video_Studio" / "_templates" / "tpl_03_コンテ原案.md").is_file())

            proj_dir = Path(init_out["project_dir"])
            hub_note = Path(init_out["hub_note"])
            scen_note = Path(init_out["scenario_note"])
            sb_note = Path(init_out["storyboard_note"])
            canvas_file = Path(init_out["canvas_path"])
            self.assertTrue(hub_note.is_file())
            self.assertTrue(canvas_file.is_file())
            canvas_data = json.loads(canvas_file.read_text(encoding="utf-8"))
            self.assertEqual(len(canvas_data["nodes"]), 5)

            # 4. Simulate user + AGY brainstorming edits in Scenario & Storyboard notes
            scen_text = scen_note.read_text(encoding="utf-8").replace(
                "ここにナレーション原稿を記入してください。",
                "Obsidianで練り上げた企画が、そのまま映像になります。",
            )
            scen_note.write_text(scen_text, encoding="utf-8")

            sb_note.write_text(
                """---
title: "Obsidian連携E2E検証ムービー — コンテ原案"
project: "2026-12-06_obsidian_e2e"
doc_role: storyboard
status: drafting
genre: davinci
engine: hybrid
aspect_ratio: "16:9"
resolution: "360p"
transition: fade
transition_duration: 0.3
narration_voice: Leda
narration_style: "bright clear Japanese"
bgm_prompt: "Gentle acoustic guitar corporate background, instrumental"
updated: "2026-12-06"
---

# コンテ原案：Obsidian連携E2E検証ムービー

### Cut 01: 朝霧のヒーローカット
- engine: flow
- duration: 3
- flow_model: Veo
- flow_thinking: 高
- flow_count: 1
- visual_ja: 朝霧の渓谷を滑空するドローンカット
- narration_ja: 静かな朝が始まります。

```prompt
Sweeping drone shot over misty mountain valley at golden dawn, 35mm cinema lens
```

```keyframe
Photorealistic golden dawn over misty mountain valley, 16:9
```

### Cut 02: 光のインサート
- engine: api
- duration: 3
- visual_ja: 清流のきらめきを捉えたAPI補助カット

```prompt
Macro slow-motion shot of clear mountain river sparkling in morning light
```
""",
                encoding="utf-8",
            )

            # 5. `obsidian-compile` compiles notes -> storyboard.json & updates Hub frontmatter
            compiled_sb = work_dir / "storyboard.json"
            p_cmp = subprocess.run(
                [
                    sys.executable, str(SCRIPT_DIR / "gemini_video.py"),
                    "obsidian-compile", "2026-12-06_obsidian_e2e",
                    "--vault", str(vault),
                    "-o", str(compiled_sb),
                ],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(p_cmp.returncode, 0, p_cmp.stderr)
            cmp_out = json.loads(p_cmp.stdout)
            self.assertEqual(cmp_out["status"], "COMPILED")
            self.assertTrue(compiled_sb.is_file())

            board_json = json.loads(compiled_sb.read_text(encoding="utf-8"))
            self.assertEqual(board_json["narration_script_ja"], "Obsidianで練り上げた企画が、そのまま映像になります。")
            self.assertEqual(board_json["narration_voice"], "Leda")
            self.assertEqual(len(board_json["scenes"]), 2)
            self.assertEqual(board_json["scenes"][0]["engine"], "flow")
            self.assertEqual(board_json["scenes"][0]["flow_settings"]["thinking"], "高")
            self.assertEqual(board_json["scenes"][1]["engine"], "api")
            self.assertIn("obsidian_source", board_json)

            hub_fm_after_compile, _ = ob.split_frontmatter(hub_note.read_text(encoding="utf-8"))
            self.assertEqual(hub_fm_after_compile["status"], "storyboard_ready")
            self.assertEqual(hub_fm_after_compile["scene_count"], 2)

            # 6. Pre-populate API scene 2 + narration + BGM, run `flow-prep` -> auto-syncs `in_production`
            subprocess.run(
                [
                    ffmpeg, "-y",
                    "-f", "lavfi", "-i", "smptebars=size=640x360:rate=24:duration=3.0",
                    "-f", "lavfi", "-i", "sine=frequency=523:duration=3.0",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    str(work_dir / "scene_02.mp4"),
                ],
                check=True, capture_output=True,
            )
            subprocess.run(
                [ffmpeg, "-y", "-f", "lavfi", "-i", "sine=frequency=330:duration=2.5", "-ar", "48000", str(work_dir / "narration.wav")],
                check=True, capture_output=True,
            )
            subprocess.run(
                [ffmpeg, "-y", "-f", "lavfi", "-i", "sine=frequency=220:duration=4.0", "-ar", "48000", str(work_dir / "bgm.mp3")],
                check=True, capture_output=True,
            )

            p_prep = subprocess.run(
                [
                    sys.executable, str(SCRIPT_DIR / "gemini_video.py"),
                    "flow-prep", str(compiled_sb),
                    "--work-dir", str(work_dir),
                    "--downloads-dir", str(dl_dir),
                    "--engine", "hybrid",
                ],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(p_prep.returncode, 0, p_prep.stderr)
            prep_out = json.loads(p_prep.stdout)
            self.assertEqual(prep_out["obsidian_sync"]["status"], "SYNCED")
            self.assertEqual(prep_out["obsidian_sync"]["obsidian_status"], "in_production")
            hub_fm_prod, _ = ob.split_frontmatter(hub_note.read_text(encoding="utf-8"))
            self.assertEqual(hub_fm_prod["status"], "in_production")

            # 7. Simulate Google Flow download for Scene 1, run `flow-ingest --compose --audit` -> auto-syncs `qa_review` + audit_board embed
            time.sleep(0.05)
            flow_dl = dl_dir / "Flow_Veo_Scene1.mp4"
            subprocess.run(
                [
                    ffmpeg, "-y",
                    "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=24:duration=3.0",
                    "-f", "lavfi", "-i", "sine=frequency=440:duration=3.0",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    str(flow_dl),
                ],
                check=True, capture_output=True,
            )
            master_out = work_dir / "master_e2e.mp4"
            p_ing = subprocess.run(
                [
                    sys.executable, str(SCRIPT_DIR / "gemini_video.py"),
                    "flow-ingest", str(compiled_sb),
                    "--work-dir", str(work_dir),
                    "--downloads-dir", str(dl_dir),
                    "--from-downloads",
                    "--compose",
                    "--audit",
                    "-o", str(master_out),
                ],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(p_ing.returncode, 0, f"{p_ing.stderr}\n{p_ing.stdout}")
            ing_out = json.loads(p_ing.stdout)
            self.assertEqual(ing_out["obsidian_sync"]["status"], "SYNCED")
            self.assertEqual(ing_out["obsidian_sync"]["obsidian_status"], "qa_review")
            copied_audit = Path(ing_out["obsidian_sync"]["audit_board_copied"])
            self.assertTrue(copied_audit.is_file())

            hub_text_qa = hub_note.read_text(encoding="utf-8")
            self.assertIn("![[Video_Studio/_assets/", hub_text_qa)
            self.assertIn("`qa_review`", hub_text_qa)
            # Idempotency: marker pair must appear exactly once
            self.assertEqual(hub_text_qa.count(ob.SYNC_MARKER_START), 1)
            self.assertEqual(hub_text_qa.count(ob.SYNC_MARKER_END), 1)

            # 8. Final delivery sync (`obsidian-sync --status delivered`)
            p_del = subprocess.run(
                [
                    sys.executable, str(SCRIPT_DIR / "gemini_video.py"),
                    "obsidian-sync", str(compiled_sb),
                    "--status", "delivered",
                    "--delivery-path", "04_Delivery_Dept/outputs/davinci/2026-12-06_obsidian_e2e/",
                    "--notes", "qa-verifier PASS 完了",
                ],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(p_del.returncode, 0, p_del.stderr)
            hub_fm_del, hub_body_del = ob.split_frontmatter(hub_note.read_text(encoding="utf-8"))
            self.assertEqual(hub_fm_del["status"], "delivered")
            self.assertEqual(hub_fm_del["delivery_path"], "04_Delivery_Dept/outputs/davinci/2026-12-06_obsidian_e2e/")
            self.assertIn("qa-verifier PASS 完了", hub_body_del)

            # 9. Reverse export round-trip (`obsidian-export` -> `obsidian-compile --validate-only`)
            p_exp = subprocess.run(
                [
                    sys.executable, str(SCRIPT_DIR / "gemini_video.py"),
                    "obsidian-export", str(compiled_sb),
                    "--project", "2026-12-06_roundtrip_export",
                    "--vault", str(vault),
                ],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(p_exp.returncode, 0, p_exp.stderr)
            p_val = subprocess.run(
                [
                    sys.executable, str(SCRIPT_DIR / "gemini_video.py"),
                    "obsidian-compile", "2026-12-06_roundtrip_export",
                    "--vault", str(vault),
                    "--validate-only",
                ],
                capture_output=True, text=True, encoding="utf-8",
            )
            self.assertEqual(p_val.returncode, 0, p_val.stderr)
            val_out = json.loads(p_val.stdout)
            self.assertEqual(val_out["status"], "VALID")
            self.assertEqual(val_out["scene_count"], 2)

            # 10. Validation error on invalid duration (>15s) or missing prompt block
            bad_dir = vault / "Video_Studio" / "Projects" / "bad_project"
            bad_dir.mkdir(parents=True)
            (bad_dir / "03_コンテ原案.md").write_text(
                "---\naspect_ratio: \"16:9\"\nresolution: \"1080p\"\n---\n\n### Cut 01: Invalid\n- engine: flow\n- duration: 20\n\n```prompt\nTest\n```\n",
                encoding="utf-8",
            )
            with self.assertRaises(ValueError):
                ob.parse_obsidian_storyboard_project(bad_dir, vault_path=vault)

            # 11. Regression: Windows paths with \t and \n prefixes round-trip intact through YAML frontmatter
            win_draft = r"C:\Users\takahashi\Google Drive\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\demo"
            win_note = t / "win_frontmatter_test.md"
            user_handwritten_memo = "## ユーザー手書きメモ\n絶対に消えてはいけない壁打ち記録\n"
            win_note.write_text(f"---\ntitle: \"WinPathTest\"\n---\n\n{user_handwritten_memo}", encoding="utf-8")
            ob.update_note_frontmatter(
                win_note,
                {
                    "draft_dir": win_draft,
                    "tab_and_cr": "col1\tcol2\r\nline2",
                },
            )
            # Re-parse twice to verify repeated write-back stability
            fm1, body1 = ob.split_frontmatter(win_note.read_text(encoding="utf-8"))
            self.assertEqual(fm1["draft_dir"], win_draft)
            self.assertEqual(fm1["tab_and_cr"], "col1\tcol2\r\nline2")
            ob.update_note_frontmatter(win_note, {"status": "in_production"})
            fm2, body2 = ob.split_frontmatter(win_note.read_text(encoding="utf-8"))
            self.assertEqual(fm2["draft_dir"], win_draft)
            self.assertEqual(fm2["status"], "in_production")
            # Marker-outside handwritten content preservation check
            ob.replace_marked_section(win_note, "## 同期セクション\n- 初回同期")
            ob.replace_marked_section(win_note, "## 同期セクション\n- 再同期")
            final_text = win_note.read_text(encoding="utf-8")
            self.assertIn("絶対に消えてはいけない壁打ち記録", final_text)
            self.assertEqual(final_text.count(ob.SYNC_MARKER_START), 1)
            self.assertNotIn("初回同期", final_text)
            self.assertIn("再同期", final_text)

            # 12. Regression: Explicit --vault overrides obs_src['vault_path'] in sync_production_to_obsidian
            alt_vault = t / "AltVault"
            alt_vault.mkdir()
            ob.init_obsidian_project(
                project_name="2026-12-06_obsidian_e2e",
                title="AltVault複製プロジェクト",
                vault_path=alt_vault,
            )
            alt_sync = ob.sync_production_to_obsidian(
                board=board_json,
                status="qa_review",
                draft_dir=work_dir,
                storyboard_path=compiled_sb,
                vault_path=alt_vault,
            )
            self.assertEqual(alt_sync["status"], "SYNCED")
            self.assertTrue(Path(alt_sync["hub_note"]).resolve().is_relative_to(alt_vault.resolve()))

            # 13. Regression: `storyboard-run --engine hybrid` WAITING_FOR_FLOW_CLIPS branch auto-syncs `in_production`
            sbr_vault = t / "SbrVault"
            sbr_vault.mkdir()
            ob.init_obsidian_project(
                project_name="2026-12-06_sbr_hybrid",
                title="SBR待機同期テスト",
                engine="flow",
                scenes=1,
                vault_path=sbr_vault,
            )
            sbr_work = t / "sbr_work"
            sbr_work.mkdir()
            sbr_sb = sbr_work / "storyboard.json"
            ob.compile_obsidian_to_storyboard(
                "2026-12-06_sbr_hybrid",
                vault_path=sbr_vault,
                output_path=sbr_sb,
            )
            fake_dirs = {
                "repo_root": t,
                "draft_dir": sbr_work,
                "delivery_dir": t / "sbr_delivery",
                "manifest_path": sbr_work / "manifest.json",
            }
            sbr_args = gv.build_parser().parse_args(
                ["storyboard-run", str(sbr_sb), "--engine", "hybrid", "--project", "2026-12-06_sbr_hybrid"]
            )
            with mock.patch.object(gv, "resolve_project_dirs", return_value=fake_dirs):
                rc = gv.cmd_storyboard_run(sbr_args)
            self.assertEqual(rc, 0)
            sbr_hub = sbr_vault / "Video_Studio" / "Projects" / "2026-12-06_sbr_hybrid" / "00_プロジェクトハブ.md"
            sbr_fm, sbr_body = ob.split_frontmatter(sbr_hub.read_text(encoding="utf-8"))
            self.assertEqual(sbr_fm["status"], "in_production")
            self.assertIn("flow_agent_brief.md", sbr_body)


class TestNanoBanana3AndFlowUpdates(unittest.TestCase):
    def _run_cli(self, *args: str) -> dict:
        proc = subprocess.run(
            [sys.executable, str(SCRIPT_DIR / "gemini_video.py"), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(proc.returncode, 0, f"CLI failed: {proc.stderr}\n{proc.stdout}")
        return json.loads(proc.stdout)

    def test_genai_version_check_helper_and_reexec_delegation(self):
        self.assertFalse(gv._is_genai_version_current("3.3.0"))
        self.assertFalse(gv._is_genai_version_current("3.10.0"))
        self.assertFalse(gv._is_genai_version_current("3.11.0"))
        self.assertTrue(gv._is_genai_version_current("3.12"))
        self.assertTrue(gv._is_genai_version_current("3.12.0"))
        self.assertTrue(gv._is_genai_version_current("3.13.0"))
        self.assertTrue(gv._is_genai_version_current("4.0.1"))

        # Verify <3.12.0 triggers managed venv delegation when venv python exists
        fake_venv = Path(tempfile.gettempdir()) / "fake_gv_venv_python.exe"
        fake_proc = mock.Mock(returncode=0)
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("GEMINI_VIDEO_NO_REEXEC", None)
            with mock.patch.object(gv, "_is_genai_version_current", return_value=False), \
                 mock.patch.object(gv, "find_managed_venv_python", return_value=fake_venv), \
                 mock.patch("subprocess.run", return_value=fake_proc) as m_run:
                rc = gv._maybe_reexec_in_managed_venv(None)
                if sys.platform == "win32":
                    self.assertEqual(rc, 0)
                    self.assertTrue(m_run.called)
                    self.assertEqual(m_run.call_args[0][0][0], str(fake_venv))

    def test_keyframe_nano_banana_3_capabilities_dry_run(self):
        # 1. 8K + transparent + HEX + font
        kf_tr = self._run_cli(
            "keyframe",
            "Hero bottle shot",
            "--image-size",
            "8K",
            "--transparent",
            "--hex-color",
            "#0F4C81",
            "--font",
            "Noto Sans JP",
            "--dry-run",
        )
        self.assertEqual(kf_tr["response_format"]["image_size"], "8K")
        self.assertEqual(kf_tr["response_format"]["background"], "transparent")
        self.assertEqual(kf_tr["response_format"]["mime_type"], "image/png")
        self.assertIn("#0F4C81", kf_tr["prompt"])
        self.assertIn("Noto Sans JP", kf_tr["prompt"])

        # 2. SVG layering + timeout >= 300
        kf_svg = self._run_cli("keyframe", "Editable title card", "--svg-layers", "--dry-run")
        self.assertEqual(kf_svg["generation_config"]["image_config"]["task"], "svg_layering")
        self.assertGreaterEqual(kf_svg["timeout_sec"], 300)
        self.assertEqual(kf_svg["request"]["response_modalities"], ["text", "image"])

        # 3. Direct upscale (task=upscale, 4K, strips aspect_ratio)
        kf_up = self._run_cli(
            "keyframe",
            "-i",
            "frame.png",
            "--upscale",
            "--image-size",
            "4K",
            "--dry-run",
        )
        self.assertEqual(kf_up["generation_config"]["image_config"]["task"], "upscale")
        self.assertEqual(kf_up["response_format"]["image_size"], "4K")
        self.assertNotIn("aspect_ratio", kf_up["response_format"])

        # 4. Hard mask editing (--base-image + --mask)
        kf_mask = self._run_cli(
            "keyframe",
            "Swap lantern",
            "--base-image",
            "base.png",
            "--mask",
            "mask.png",
            "--dry-run",
        )
        inp = kf_mask["request"]["input"]
        self.assertEqual(inp[0]["annotations"], [{"type": "image_metadata", "reference_type": "base_image"}])
        self.assertEqual(inp[1]["annotations"], [{"type": "image_metadata", "reference_type": "mask"}])

        # 5. Raster layer decomposition (3-6 layers)
        kf_dec = self._run_cli(
            "keyframe",
            "Split hero scene",
            "-i",
            "scene.png",
            "--decompose-layers",
            "4",
            "--dry-run",
        )
        self.assertEqual(kf_dec["response_format"]["background"], "transparent")
        self.assertIn("exactly 4 registered", kf_dec["prompt"])

        # 6. Guardrails: empty prompt, exclusions, svg_layers+transparent mime_type, >14 refs, mask, decompose range
        kf_svg_tr = gv.generate_keyframe_image("Card", "c.svg", svg_layers=True, transparent=True, dry_run=True)
        self.assertNotIn("mime_type", kf_svg_tr["response_format"])
        self.assertEqual(kf_svg_tr["response_format"]["background"], "transparent")

        with self.assertRaises(ValueError):
            gv.generate_keyframe_image("", "out.png", dry_run=True)
        with self.assertRaises(ValueError):
            gv.generate_keyframe_image("", "out.png", upscale=True, dry_run=True)
        with self.assertRaises(ValueError):
            gv.generate_keyframe_image("t", "out.svg", svg_layers=True, upscale=True, reference_images=["a.png"], dry_run=True)
        with self.assertRaises(ValueError):
            gv.generate_keyframe_image("t", "out.svg", svg_layers=True, decompose_layers=3, dry_run=True)
        with self.assertRaises(ValueError):
            gv.generate_keyframe_image("t", "out.png", decompose_layers=2, dry_run=True)
        with self.assertRaises(ValueError):
            gv.generate_keyframe_image("t", "out.png", decompose_layers=7, dry_run=True)
        with self.assertRaises(ValueError):
            gv.generate_keyframe_image("t", "out.png", decompose_layers=3, previous_interaction_id="v1_x", dry_run=True)
        with self.assertRaises(ValueError):
            gv.generate_keyframe_image("test", "out.png", reference_images=[f"r{i}.png" for i in range(15)], dry_run=True)
        with self.assertRaises(ValueError):
            gv.generate_keyframe_image("test", "out.png", mask_image="m.png", dry_run=True)

    def test_flow_veo31_ingredients_frames_canvas_and_obsidian_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            vault = t / "FlowVault"
            vault.mkdir()
            work_dir = t / "work"
            work_dir.mkdir()
            for name in ("char.png", "bg.png", "prop.png", "end.png"):
                (work_dir / name).write_bytes(b"png")

            sb_path = work_dir / "storyboard.json"
            board = {
                "title": "flow_v31_test",
                "aspect_ratio": "9:16",
                "resolution": "4k",
                "scenes": [
                    {
                        "scene_id": 1,
                        "title_ja": "素材統合カット",
                        "engine": "flow",
                        "duration": 8,
                        "prompt": "Character walks through sunlit courtyard holding prop",
                        "ingredients": ["char.png", "bg.png", "prop.png"],
                        "flow_settings": {"model_family": "Veo 3.1", "upscale_4k": True},
                    },
                    {
                        "scene_id": 2,
                        "title_ja": "開始終了遷移＋キャンバス修正",
                        "engine": "flow",
                        "duration": 6,
                        "prompt": "Smooth push-in transition to twilight finale",
                        "first_frame": "bg.png",
                        "last_frame": "end.png",
                        "flow_settings": {
                            "model_family": "Veo 3.1 Fast",
                            "flow_mode": "nano_banana_3_canvas",
                        },
                    },
                    {
                        "scene_id": 3,
                        "title_ja": "開始終了自動推論カット",
                        "engine": "flow",
                        "duration": 6,
                        "prompt": "Seamless day-to-night dissolve",
                        "first_frame": "bg.png",
                        "last_frame": "end.png",
                    },
                ],
            }
            sb_path.write_text(json.dumps(board, ensure_ascii=False), encoding="utf-8")

            prep = fb.init_or_update_flow_session(
                board=board,
                storyboard_path=sb_path,
                work_dir=work_dir,
                project_name="flow_v31_test",
                genre="davinci",
                downloads_dir=t / "dl",
            )
            sess = prep["session"]
            brief = prep["brief_markdown"]

            self.assertEqual(sess["scenes"][0]["flow_mode"], "ingredients_to_video")
            self.assertEqual(len(sess["scenes"][0]["ingredient_paths"]), 3)
            self.assertEqual(sess["scenes"][1]["flow_mode"], "nano_banana_3_canvas")
            self.assertEqual(sess["scenes"][2]["flow_mode"], "frames_to_video")
            self.assertIsNotNone(sess["scenes"][1]["last_frame_path"])
            self.assertIn("Ingredients-to-Video", brief)
            self.assertIn("Frames-to-Video", brief)
            self.assertIn("Veo 3.1", brief)
            self.assertIn("4Kアップスケール有効", brief)
            self.assertIn("終了フレーム", brief)
            self.assertIn("Nano Banana 3 キャンバス事前修正", brief)

            # Obsidian roundtrip preserves ingredients, flow_mode, flow_upscale_4k
            ob.init_obsidian_project(
                project_name="flow_v31_obs",
                board=board,
                vault_path=vault,
                overwrite=True,
            )
            compiled_out = t / "compiled_sb.json"
            ob.compile_obsidian_to_storyboard("flow_v31_obs", vault_path=vault, output_path=compiled_out)
            compiled = json.loads(compiled_out.read_text(encoding="utf-8"))
            self.assertEqual(compiled["scenes"][0]["ingredients"], ["char.png", "bg.png", "prop.png"])
            self.assertTrue(compiled["scenes"][0]["flow_settings"]["upscale_4k"])
            self.assertEqual(compiled["scenes"][1]["flow_settings"]["flow_mode"], "nano_banana_3_canvas")
            self.assertEqual(compiled["scenes"][1]["last_frame"], "end.png")

    def test_lyria4_bgm_reference_audio_multiturn_and_mock_e2e(self):
        # 1. Dry-run with reference audio + previous_interaction_id
        bgm_edit = self._run_cli(
            "bgm",
            "Add bright brass layer before final chorus",
            "-a",
            "riff.wav",
            "-p",
            "v1_lyria_001",
            "--dry-run",
        )
        self.assertEqual(bgm_edit["status"], "DRY_RUN")
        self.assertEqual(bgm_edit["model"], "lyria-4")
        self.assertEqual(bgm_edit["api_version"], "v1beta")
        self.assertEqual(bgm_edit["timeout_sec"], 300)
        req = bgm_edit["request"]
        self.assertEqual(req["previous_interaction_id"], "v1_lyria_001")
        self.assertEqual(
            req["input"],
            [
                {"type": "audio", "uri": "[DRY_RUN_UPLOAD:riff.wav]", "mime_type": "audio/wav"},
                {"type": "text", "text": "Add bright brass layer before final chorus"},
            ],
        )

        # 2. Empty prompt raises ValueError
        with self.assertRaises(ValueError):
            gv.build_bgm_request_payload("   ", dry_run=True)

        # 3. Mock E2E execution verifies v1beta client, audio ref resolution, output_audio + output_text decoding
        import base64

        with tempfile.TemporaryDirectory() as tmp:
            t = Path(tmp)
            out_mp3 = t / "track.mp3"
            fake_payload = b"ID3-mock-lyria4-audio"
            fake_interaction = mock.Mock()
            fake_interaction.id = "v1_lyria_002"
            fake_interaction.output_audio = mock.Mock(
                data=base64.b64encode(fake_payload).decode("ascii"),
                mime_type="audio/mpeg",
            )
            fake_interaction.output_text = "[Intro] Piano (0:00-0:15)\n[Chorus] Brass"
            fake_interaction.steps = []

            fake_client = mock.Mock()
            fake_client.interactions.create.return_value = fake_interaction

            fake_errors = mock.Mock()
            fake_errors.APIError = Exception
            with mock.patch.object(gv, "_import_genai", return_value=(mock.Mock(), mock.Mock(), fake_errors)), \
                 mock.patch.object(gv, "build_client", return_value=fake_client) as m_client, \
                 mock.patch.object(gv, "resolve_asset", return_value=("https://generativelanguage.googleapis.com/files/abc123", "audio/wav")) as m_res, \
                 mock.patch.object(gv, "probe_media", return_value={"duration": 60.0, "sample_rate": 48000, "channels": 2}):
                res = gv.generate_bgm_audio(
                    prompt="Extend outro gently",
                    output_path=out_mp3,
                    reference_audio="riff.wav",
                    previous_interaction_id="v1_lyria_001",
                )

            m_client.assert_called_once_with(timeout_sec=300, api_version="v1beta")
            m_res.assert_called_once()
            fake_client.interactions.create.assert_called_once_with(
                model="lyria-4",
                input=[
                    {"type": "audio", "uri": "https://generativelanguage.googleapis.com/files/abc123", "mime_type": "audio/wav"},
                    {"type": "text", "text": "Extend outro gently"},
                ],
                previous_interaction_id="v1_lyria_001",
            )
            self.assertEqual(res["status"], "SUCCESS")
            self.assertEqual(res["interaction_id"], "v1_lyria_002")
            self.assertEqual(res["model"], "lyria-4")
            self.assertEqual(res["mime_type"], "audio/mpeg")
            self.assertIn("[Chorus] Brass", res["lyrics"])
            self.assertEqual(out_mp3.read_bytes(), fake_payload)


if __name__ == "__main__":
    unittest.main(verbosity=2)
