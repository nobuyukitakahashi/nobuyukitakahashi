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


if __name__ == "__main__":
    unittest.main(verbosity=2)
