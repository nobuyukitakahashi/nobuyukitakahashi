#!/usr/bin/env python3
"""
Consolidated Regression Tests for 05_System_Evolution_Dept & 07_QA_Dept Verifiers (test_verifiers.py)
- TestEvo57Verifiers: verify_deliverables entity/metric drift, verify_layout_geometry overlay/footer, AE orphan cleanup
- TestEvo58Verifiers: verify_render_frame still/alpha .mov, mine_trajectories hook separation & baseline gate,
  verify_layout_geometry header bleed / table th runt / slot runt
- TestEvo59Verifiers: check_upstream_radar residual superseded plugin filter,
  mine_trajectories benign_probe_exit_1 separation & strict QA verdict classification
"""
from __future__ import annotations

import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
VERIFY_DELIV = REPO_ROOT / "07_QA_Dept" / "scripts" / "verify_deliverables.py"
VERIFY_GEOM = REPO_ROOT / "07_QA_Dept" / "scripts" / "verify_layout_geometry.py"
VERIFY_RENDER = REPO_ROOT / ".agents" / "skills" / "blender" / "scripts" / "verify_render_frame.py"
MINE_TRAJ = REPO_ROOT / "05_System_Evolution_Dept" / "scripts" / "mine_trajectories.py"
UPSTREAM_RADAR = REPO_ROOT / "05_System_Evolution_Dept" / "scripts" / "check_upstream_radar.py"
AE_SERVER_JS = REPO_ROOT / ".agents" / "mcp" / "aftereffects-mcp" / "server.js"


def _load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestEvo57Verifiers(unittest.TestCase):
    def test_01_verify_deliverables_cross_file_entity_and_metric_drift(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            (d / "spec.md").write_text(
                "# 企画仕様\n学校法人名古屋電気学園の案内。肩高 104.0cm とする。\n",
                encoding="utf-8",
            )
            (d / "deck.html").write_text(
                "<!doctype html><html><body>"
                "<table><tr><td>肩高</td><td>104.0cm</td></tr></table>"
                "<svg viewBox='0 0 200 100'><text x='10' y='30'>肩高 98.0cm</text></svg>"
                "<footer>学校法人名古屋電機学園</footer>"
                "</body></html>\n",
                encoding="utf-8",
            )
            proc = subprocess.run(
                [sys.executable, str(VERIFY_DELIV), str(d), "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            rep = json.loads(proc.stdout)
            self.assertEqual(rep["status"], "FAIL")
            self.assertTrue(any("Cross-file entity spelling conflict" in e for e in rep["errors"]), rep["errors"])
            self.assertTrue(any("metric check for '肩高'" in w for w in rep["warnings"]), rep["warnings"])

    def test_02_verify_layout_geometry_overlay_wrap_and_footer_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            html_p = Path(td) / "print_bad.html"
            html_p.write_text(
                "<!doctype html><html><head><meta charset='utf-8'>"
                "<style>"
                ".page{width:700px;height:500px;position:relative;overflow:hidden;}"
                ".cover-overlay{width:180px;}"
                "h2{font-size:24px;margin:0;}"
                "</style></head><body>"
                "<section class='page'>"
                "<div class='cover-overlay'><h2>地域未来を拓く採用特別企画案内</h2></div>"
                "<footer class='page-footer'>学校法人名古屋電気学園 2027企業案内 Page 1</footer>"
                "</section>"
                "<section class='page'>"
                "<h2>概要</h2>"
                "<footer class='page-footer'>学校法人名古屋電機学園 旧タイトル Page 2</footer>"
                "</section>"
                "</body></html>\n",
                encoding="utf-8",
            )
            proc = subprocess.run(
                [sys.executable, str(VERIFY_GEOM), "--input", str(html_p), "--mode", "print"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            rep = json.loads(proc.stdout)
            if any("Headless Edge/Chrome not found" in w for w in rep.get("warnings", [])):
                self.skipTest("Headless browser unavailable")
            self.assertEqual(rep["status"], "FAIL")
            self.assertTrue(any("h2[overlay]" in e for e in rep["errors"]), rep["errors"])
            self.assertTrue(any("cross-page footer mismatch" in e for e in rep["errors"]), rep["errors"])

    def test_03_aftereffects_orphan_cleanup(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            out_mp4 = d / "cm_master.mp4"
            orphan_m4v = d / "cm_master_uuid123.m4v"
            orphan_aac = d / "cm_master_uuid123.aac"
            keep_other = d / "other_video.mp4"
            out_mp4.write_bytes(b"")  # 0-byte failed output
            orphan_m4v.write_bytes(b"partial")
            orphan_aac.write_bytes(b"partial")
            keep_other.write_bytes(b"valid")

            js_code = (
                f"const s = require({json.dumps(AE_SERVER_JS.as_posix())});"
                f"const cleaned = s.cleanupOrphanRenderArtifacts({json.dumps(out_mp4.as_posix())});"
                "console.log(JSON.stringify({cleanedCount: cleaned.length}));"
            )
            proc = subprocess.run(["node", "-e", js_code], capture_output=True, text=True, encoding="utf-8")
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertFalse(out_mp4.exists())
            self.assertFalse(orphan_m4v.exists())
            self.assertFalse(orphan_aac.exists())
            self.assertTrue(keep_other.exists())


class TestEvo58Verifiers(unittest.TestCase):
    def test_01_verify_render_frame_still_and_alpha_video(self) -> None:
        from PIL import Image, ImageDraw

        with tempfile.TemporaryDirectory() as td:
            d = Path(td)

            # 1) Clean centered emblem with symmetric dark outline -> PASS & 1-line silent success
            im_ok = Image.new("RGBA", (320, 320), (0, 0, 0, 0))
            dr_ok = ImageDraw.Draw(im_ok)
            dr_ok.rectangle([60, 60, 260, 260], fill=(40, 130, 210, 255), outline=(20, 20, 25, 255), width=6)
            p_ok = d / "clean_ok.png"
            im_ok.save(p_ok)

            proc_ok = subprocess.run(
                [sys.executable, str(VERIFY_RENDER), str(p_ok)],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc_ok.returncode, 0, proc_ok.stdout + proc_ok.stderr)
            self.assertEqual(len(proc_ok.stdout.strip().splitlines()), 1)
            self.assertTrue(proc_ok.stdout.startswith("PASS:"))

            # 2) Top y=0 clipped ring -> FAIL
            im_clip = Image.new("RGBA", (320, 320), (0, 0, 0, 0))
            dr_clip = ImageDraw.Draw(im_clip)
            dr_clip.ellipse([40, -25, 280, 240], outline=(60, 200, 240, 255), width=14)
            p_clip = d / "top_clipped.png"
            im_clip.save(p_clip)

            proc_clip = subprocess.run(
                [sys.executable, str(VERIFY_RENDER), str(p_clip), "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc_clip.returncode, 1)
            rep_clip = json.loads(proc_clip.stdout)
            self.assertEqual(rep_clip["status"], "FAIL")
            self.assertTrue(
                any("Edge clipping on 'top' border" in e for e in rep_clip["reports"][0]["errors"]),
                rep_clip,
            )

            # 3) Overexposed / blown highlights -> FAIL
            im_blown = Image.new("RGBA", (320, 320), (0, 0, 0, 0))
            dr_blown = ImageDraw.Draw(im_blown)
            dr_blown.rectangle([70, 70, 250, 250], fill=(180, 190, 200, 255))
            dr_blown.rectangle([90, 90, 210, 210], fill=(255, 255, 255, 255))
            p_blown = d / "blown.png"
            im_blown.save(p_blown)

            proc_blown = subprocess.run(
                [sys.executable, str(VERIFY_RENDER), str(p_blown), "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc_blown.returncode, 1)
            rep_blown = json.loads(proc_blown.stdout)
            self.assertTrue(
                any("Overexposed / blown highlights" in e for e in rep_blown["reports"][0]["errors"]),
                rep_blown,
            )

            # 4) Solidify bottom outline buried -> FAIL with --check-outline
            im_buried = Image.new("RGBA", (320, 320), (0, 0, 0, 0))
            dr_buried = ImageDraw.Draw(im_buried)
            dr_buried.rectangle([60, 60, 260, 260], fill=(120, 180, 110, 255))
            dr_buried.rectangle([60, 60, 260, 68], fill=(20, 20, 20, 255))
            p_buried = d / "buried.png"
            im_buried.save(p_buried)

            proc_buried = subprocess.run(
                [sys.executable, str(VERIFY_RENDER), str(p_buried), "--check-outline", "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc_buried.returncode, 1)
            rep_buried = json.loads(proc_buried.stdout)
            self.assertTrue(
                any("Bottom dark outline nearly absent" in e for e in rep_buried["reports"][0]["errors"]),
                rep_buried,
            )

            # 5) White alpha-edge halo on transparent cutout -> FAIL with --check-halo
            im_halo = Image.new("RGBA", (320, 320), (0, 0, 0, 0))
            dr_halo = ImageDraw.Draw(im_halo)
            dr_halo.rectangle([58, 58, 262, 262], fill=(250, 250, 250, 255))
            dr_halo.rectangle([62, 62, 258, 258], fill=(40, 120, 190, 255))
            p_halo = d / "white_halo.png"
            im_halo.save(p_halo)

            proc_halo = subprocess.run(
                [sys.executable, str(VERIFY_RENDER), str(p_halo), "--check-halo", "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc_halo.returncode, 1, proc_halo.stdout + proc_halo.stderr)
            rep_halo = json.loads(proc_halo.stdout)
            self.assertTrue(
                any("White alpha-edge halo detected" in e for e in rep_halo["reports"][0]["errors"]),
                rep_halo,
            )

            # 5) Transparent .mov multi-frame scan (frame 0 & 2 clean, frame 1 clipped at y=0)
            ffmpeg_bin = shutil.which("ffmpeg")
            if ffmpeg_bin:
                seq_dir = d / "seq"
                seq_dir.mkdir()
                im_ok.save(seq_dir / "f_000.png")
                im_clip.save(seq_dir / "f_001.png")
                im_ok.save(seq_dir / "f_002.png")
                mov_p = d / "pulse_alpha.mov"
                ff_res = subprocess.run(
                    [
                        ffmpeg_bin,
                        "-y",
                        "-v",
                        "error",
                        "-framerate",
                        "10",
                        "-i",
                        str(seq_dir / "f_%03d.png"),
                        "-c:v",
                        "png",
                        "-pix_fmt",
                        "rgba",
                        str(mov_p),
                    ],
                    capture_output=True,
                    timeout=20,
                )
                self.assertEqual(ff_res.returncode, 0, ff_res.stderr.decode("utf-8", "replace"))
                proc_mov = subprocess.run(
                    [sys.executable, str(VERIFY_RENDER), str(mov_p), "--json"],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                )
                self.assertEqual(proc_mov.returncode, 1)
                rep_mov = json.loads(proc_mov.stdout)
                self.assertEqual(rep_mov["total_frames_checked"], 3)
                self.assertTrue(
                    any("1/3 frame(s)" in e and "f0001" in e for e in rep_mov["reports"][0]["errors"]),
                    rep_mov,
                )

    def test_02_mine_trajectories_hook_separation_and_baseline_gate(self) -> None:
        mod = _load_module("mine_trajectories", MINE_TRAJ)

        cat = mod.classify_failure(
            "Encountered error in step execution: tool call denied by pre-tool hook: 巨大テキスト丸読み防止ガード: foo.jsx"
        )
        self.assertEqual(cat, "hook_guard_denial")

        prev = {
            "generated_at": "2026-12-01T00:00:00+00:00",
            "conversations_scanned_recent": 100,
            "steps_scanned_recent": 5000,
            "true_tool_errors_total": 100,
            "hook_guard_denials_total": 50,
            "qa_verifier": {"pass_rate": 0.80},
        }
        curr_good = {
            "conversations_scanned_recent": 100,
            "steps_scanned_recent": 4800,
            "true_tool_errors_total": 90,
            "hook_guard_denials_total": 20,
            "qa_verifier": {"pass_rate": 0.85},
        }
        cmp_good = mod.compute_baseline_comparison(curr_good, prev)
        self.assertFalse(cmp_good["regression_detected"], cmp_good)

        curr_bad = {
            "conversations_scanned_recent": 100,
            "steps_scanned_recent": 7000,
            "true_tool_errors_total": 260,
            "hook_guard_denials_total": 20,
            "qa_verifier": {"pass_rate": 0.70},
        }
        cmp_bad = mod.compute_baseline_comparison(curr_bad, prev)
        self.assertTrue(cmp_bad["regression_detected"], cmp_bad)
        self.assertEqual(len(cmp_bad["regressions"]), 3, cmp_bad)

    def test_03_verify_layout_geometry_header_bleed_table_and_slot_runts(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            bad_html = d / "storyboard_bad.html"
            bad_html.write_text(
                "<!doctype html><html><head><meta charset='utf-8'><style>"
                "body{margin:0;font-family:'Yu Gothic','Meiryo',sans-serif;}"
                ".page{box-sizing:border-box;width:820px;height:620px;padding:36px 64px;position:relative;overflow:hidden;}"
                ".doc-header{display:flex;justify-content:space-between;border-bottom:2px solid #222;width:100%;}"
                ".header-right{white-space:nowrap;font-size:14px;}"
                ".data-table{border-collapse:collapse;margin-top:16px;}"
                ".data-table th{width:44px;font-size:15px;border:1px solid #999;padding:4px;}"
                ".data-table td{width:300px;font-size:14px;border:1px solid #999;padding:4px;}"
                ".telop-legal{width:196px;font-size:14px;margin-top:16px;border:1px solid #ccc;padding:4px;}"
                "</style></head><body>"
                "<section class='page'>"
                "<header class='doc-header'>"
                "<div style='white-space:nowrap;font-size:18px;font-weight:bold;margin-right:24px;'>絵コンテ企画案（30秒TVCM構成表・改訂第2版）</div>"
                "<div class='header-right'>作成日：2026年12月9日 ／ 制作：株式会社シー・ヴイ・エヌ映像制作部</div>"
                "</header>"
                "<table class='data-table'><tr><th>放送期間</th><td>2027年2月1日〜2月28日</td></tr></table>"
                "<div class='telop-legal'>※通信速度はベストエフォートで</div>"
                "</section></body></html>\n",
                encoding="utf-8",
            )
            proc_bad = subprocess.run(
                [sys.executable, str(VERIFY_GEOM), "--input", str(bad_html), "--mode", "print"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            rep_bad = json.loads(proc_bad.stdout)
            if any("Headless Edge/Chrome not found" in w for w in rep_bad.get("warnings", [])):
                self.skipTest("Headless browser unavailable")
            self.assertEqual(rep_bad["status"], "FAIL")
            errs = rep_bad["errors"]
            self.assertTrue(any("content-right margin bleed" in e for e in errs), errs)
            self.assertTrue(any("table label runt wrap" in e for e in errs), errs)
            self.assertTrue(any("widow line" in e or "slot/legal 1-2 char runt wrap" in e for e in errs), errs)

            good_html = d / "storyboard_good.html"
            good_html.write_text(
                "<!doctype html><html><head><meta charset='utf-8'><style>"
                "body{margin:0;font-family:'Yu Gothic','Meiryo',sans-serif;}"
                ".page{box-sizing:border-box;width:820px;height:620px;padding:36px 64px;position:relative;overflow:hidden;}"
                ".top-bleed{position:absolute;left:0;right:0;top:0;height:8px;background:#1d4ed8;}"
                ".doc-header{display:flex;justify-content:space-between;align-items:baseline;border-bottom:2px solid #222;width:100%;}"
                ".header-right{font-size:12px;}"
                ".data-table{border-collapse:collapse;margin-top:16px;}"
                ".data-table th{white-space:nowrap;font-size:14px;border:1px solid #999;padding:4px 10px;}"
                ".data-table td{width:320px;font-size:14px;border:1px solid #999;padding:4px 10px;}"
                ".telop-legal{width:340px;font-size:13px;margin-top:16px;border:1px solid #ccc;padding:4px 8px;}"
                "</style></head><body>"
                "<section class='page'>"
                "<div class='top-bleed'></div>"
                "<header class='doc-header'>"
                "<div>絵コンテ企画案（30秒TVCM）</div>"
                "<div class='header-right'>作成日：2026年12月9日 ／ 制作：株式会社cvn</div>"
                "</header>"
                "<table class='data-table'><tr><th>放送期間</th><td>2027年2月1日〜2月28日</td></tr></table>"
                "<div class='telop-legal'>※通信速度はベストエフォートです</div>"
                "</section></body></html>\n",
                encoding="utf-8",
            )
            proc_good = subprocess.run(
                [sys.executable, str(VERIFY_GEOM), "--input", str(good_html), "--mode", "print"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            rep_good = json.loads(proc_good.stdout)
            self.assertEqual(rep_good["status"], "PASS", rep_good)


class TestEvo59Verifiers(unittest.TestCase):
    def test_01_check_upstream_radar_residual_superseded_filter(self) -> None:
        mod = _load_module("check_upstream_radar", UPSTREAM_RADAR)
        self.assertEqual(mod.detect_residual_superseded_plugins(["global-master-rules", "gdocs"]), [])
        self.assertEqual(
            mod.detect_residual_superseded_plugins(["global-master-rules", "gmail", "gcalendar"]),
            ["gcalendar", "gmail"],
        )

    def test_02_mine_trajectories_benign_probe_and_strict_qa_verdict(self) -> None:
        mod = _load_module("mine_trajectories", MINE_TRAJ)

        # Benign probe exit 1 separation
        self.assertTrue(
            mod.is_benign_probe_exit_1(
                'git grep -n "nonexistent" -- .agents/',
                "Command exited with code 1.\n",
            )
        )
        self.assertTrue(
            mod.is_benign_probe_exit_1(
                "pip show nonexistent-pkg",
                "Command exited with code 1.\nWARNING: Package(s) not found: nonexistent-pkg\n",
            )
        )
        self.assertTrue(
            mod.is_benign_probe_exit_1(
                "git diff --quiet HEAD",
                "Command exited with code 1.\n",
            )
        )
        self.assertTrue(
            mod.is_benign_probe_exit_1(
                'Select-String -Pattern "foo" bar.txt | Select-Object -First 5',
                "Command exited with code 1.\n",
            )
        )
        self.assertFalse(
            mod.is_benign_probe_exit_1(
                "python broken.py",
                "Command exited with code 1.\nTraceback (most recent call last):\nValueError: bad\n",
            )
        )
        self.assertFalse(
            mod.is_benign_probe_exit_1(
                'Select-String -Pattern "foo" missing.txt',
                "Command exited with code 1.\nSelect-String : Cannot find path 'missing.txt'\n",
            )
        )
        # Regression: Where-Object must NOT match `where`, Test-Path exit 1 is not benign,
        # piped arbitrary command after grep is NOT benign, and PowerShell cmdlet errors are NOT benign
        self.assertFalse(
            mod.is_benign_probe_exit_1(
                '(Invoke-WebRequest "https://example.com").Links | Where-Object { $_.href }',
                "Command exited with code 1.\nInvoke-WebRequest : The remote name could not be resolved\n",
            )
        )
        self.assertFalse(
            mod.is_benign_probe_exit_1(
                'Test-Path "foo.txt"',
                "Command exited with code 1.\n",
            )
        )
        self.assertFalse(
            mod.is_benign_probe_exit_1(
                'git grep foo | python broken.py',
                "Command exited with code 1.\n",
            )
        )
        self.assertFalse(
            mod.is_benign_probe_exit_1(
                'Select-String "foo" a.txt',
                "Command exited with code 1.\nAdd-Type : error CS1056\n発生場所 行:1 文字:1\n",
            )
        )

        # Regression: per-turn queue reset prevents denied/backgrounded prior run_command from leaking into next turn
        mock_lines = [
            json.dumps({
                "type": "PLANNER_RESPONSE",
                "model": "gemini-4-neon-high",
                "tool_calls": [
                    {"name": "run_command", "args": {"CommandLine": 'git grep "nope" -- .agents/'}},
                ],
            }),
            json.dumps({
                "type": "GENERIC",
                "status": "DONE",
                "content": "Tool is running as a background task with task id: t1",
            }),
            json.dumps({
                "type": "PLANNER_RESPONSE",
                "model": "gemini-4-neon-high",
                "tool_calls": [
                    {"name": "read_file", "args": {"Path": "README.md"}},
                    {"name": "run_command", "args": {"CommandLine": "python verify_media.py out.mp4"}},
                ],
            }),
            json.dumps({
                "type": "GENERIC",
                "status": "DONE",
                "content": "Showing lines 1-5 of 5",
            }),
            json.dumps({
                "type": "GENERIC",
                "status": "DONE",
                "content": "Command exited with code 1.\nFAIL: audio peak clipped",
            }),
        ]
        scan = mod.process_transcript_lines(mock_lines, set(), True)
        self.assertEqual(scan["failure_buckets"].get("benign_probe_exit_1", 0), 0, scan["failure_buckets"])
        self.assertEqual(scan["failure_buckets"].get("nonzero_exit_1", 0), 1, scan["failure_buckets"])

        # Strict QA verdict classification
        self.assertEqual(
            mod.classify_qa_verdict("<SYSTEM_MESSAGE>sender=qa content=## QA検証結果：PASS\n全件合格</SYSTEM_MESSAGE>"),
            "PASS",
        )
        self.assertEqual(
            mod.classify_qa_verdict("<SYSTEM_MESSAGE>sender=qa content=**FAIL**\n指摘事項1件</SYSTEM_MESSAGE>"),
            "FAIL",
        )
        # Instruction / quoted rubric mentioning both PASS / FAIL must not be counted
        self.assertIsNone(
            mod.classify_qa_verdict(
                "<SYSTEM_MESSAGE>sender=parent content=QA検証結果：PASS / FAIL のみ返答してください。</SYSTEM_MESSAGE>"
            )
        )
        self.assertIsNone(
            mod.classify_qa_verdict(
                "<SYSTEM_MESSAGE>sender=parent content=コード例:\n```\nQA検証結果：PASS\n```\n確認依頼</SYSTEM_MESSAGE>"
            )
        )


class TestEvo60Verifiers(unittest.TestCase):
    def test_01_mine_trajectories_ignores_quoted_errors_in_read_file_and_exit_0(self) -> None:
        mod = _load_module("mine_trajectories", MINE_TRAJ)
        mock_lines = [
            json.dumps({
                "type": "PLANNER_RESPONSE",
                "model": "gemini-4-carbon-high",
                "tool_calls": [
                    {"name": "read_file", "args": {"Path": "scratch/trajectories.json"}},
                    {"name": "run_command", "args": {"CommandLine": "python test_verifiers.py"}},
                    {"name": "read_file", "args": {"Path": "missing_file.md"}},
                ],
            }),
            # 1) Normal read_file quoting error strings and hook guard messages -> must NOT be counted
            json.dumps({
                "type": "GENERIC",
                "status": "DONE",
                "content": (
                    "Created At: 2026-12-13T12:00:00+09:00\n"
                    "Completed At: 2026-12-13T12:00:01+09:00\n"
                    "Showing lines 1-25 of 25\n"
                    '9: "true_tool_errors_total": 753,\n'
                    '15: "Encountered error in step execution: tool call denied by pre-tool hook: 仮想FSハング防止ガード:"\n'
                    '43: "Command exited with code 1."\n'
                ),
            }),
            # 2) Normal exit 0 run_command whose stdout mentions exit 1 and missing files -> must NOT be counted
            json.dumps({
                "type": "GENERIC",
                "status": "DONE",
                "content": (
                    "Created At: 2026-12-13T12:00:02+09:00\n"
                    "Completed At: 2026-12-13T12:00:05+09:00\n"
                    "Command exited with code 0.\n\n"
                    "Command output:\n"
                    "Simulated log: Command exited with code 1. Encountered error in step execution: file does not exist\n"
                    "OK (all tests passed)\n"
                ),
            }),
            # 3) Real read_file failure -> MUST be counted once as file_not_found
            json.dumps({
                "type": "GENERIC",
                "status": "ERROR",
                "content": "Encountered error in step execution: file does not exist",
            }),
        ]
        scan = mod.process_transcript_lines(mock_lines, set(), True)
        self.assertEqual(scan["failure_buckets"].get("hook_guard_denial", 0), 0, scan["failure_buckets"])
        self.assertEqual(scan["failure_buckets"].get("nonzero_exit_1", 0), 0, scan["failure_buckets"])
        self.assertEqual(scan["failure_buckets"].get("file_not_found", 0), 1, scan["failure_buckets"])

    def test_02_illustrator_raster_cmyk_tac_and_rgb_preflight_two_cycles(self) -> None:
        from PIL import Image

        ai_server_js = REPO_ROOT / ".agents" / "mcp" / "illustrator-mcp" / "server.js"
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            # CMYK 0..255 maps to 0..100%: (178, 153, 153, 204) -> 70+60+60+80 = 270% (<= 300% PASS)
            tif_ok = d / "photo_ucr_270.tif"
            Image.new("CMYK", (32, 32), (178, 153, 153, 204)).save(tif_ok, "TIFF")

            # (242, 227, 204, 230) -> 94.9+89.0+80.0+90.2 = 354.1% (> 300% FAIL)
            tif_bad = d / "photo_raw_354.tif"
            im_bad_cmyk = Image.new("CMYK", (32, 32), (242, 227, 204, 230))
            im_bad_cmyk.save(tif_bad, "TIFF")

            # Embedded CMYK PDF with TAC 354.1%
            pdf_bad = d / "embedded_354.pdf"
            im_bad_cmyk.save(pdf_bad, "PDF")

            # RGB PNG placed in CMYK print doc -> RGB violation
            png_rgb = d / "rgb_photo.png"
            Image.new("RGB", (24, 24), (30, 120, 220)).save(png_rgb, "PNG")

            # Synthetic .ai (PDF-compatible) with IndirectObject(/ICCBased N=4 & N=3) and APP14-stripped CMYK JPEG (/Decode [1 0 ...])
            import io
            import pypdf
            from pypdf.generic import ArrayObject, DecodedStreamObject, DictionaryObject, EncodedStreamObject, NameObject, NumberObject

            ai_icc_bad = d / "indirect_icc_and_noapp14.ai"
            writer = pypdf.PdfWriter()
            page = writer.add_blank_page(width=100, height=100)

            icc_cmyk = DecodedStreamObject()
            icc_cmyk.set_data(b"\x00" * 64)
            icc_cmyk[NameObject("/N")] = NumberObject(4)
            icc_cmyk_ref = writer._add_object(icc_cmyk)
            cs_cmyk_arr_ref = writer._add_object(ArrayObject([NameObject("/ICCBased"), icc_cmyk_ref]))

            icc_rgb = DecodedStreamObject()
            icc_rgb.set_data(b"\x00" * 64)
            icc_rgb[NameObject("/N")] = NumberObject(3)
            icc_rgb_ref = writer._add_object(icc_rgb)
            cs_rgb_arr_ref = writer._add_object(ArrayObject([NameObject("/ICCBased"), icc_rgb_ref]))

            # Strip APP14 (0xFFEE) marker from Pillow CMYK JPEG while keeping /Decode [1 0 1 0 1 0 1 0]
            jpeg_buf = io.BytesIO()
            im_bad_cmyk.save(jpeg_buf, "JPEG", quality=100)
            jb = jpeg_buf.getvalue()
            if jb[2:4] == b"\xff\xee":
                seg_len = int.from_bytes(jb[4:6], "big")
                jb_no_app14 = jb[:2] + jb[4 + seg_len :]
            else:
                jb_no_app14 = jb

            im_x1 = EncodedStreamObject()
            im_x1._data = jb_no_app14
            im_x1[NameObject("/Type")] = NameObject("/XObject")
            im_x1[NameObject("/Subtype")] = NameObject("/Image")
            im_x1[NameObject("/Width")] = NumberObject(32)
            im_x1[NameObject("/Height")] = NumberObject(32)
            im_x1[NameObject("/BitsPerComponent")] = NumberObject(8)
            im_x1[NameObject("/Filter")] = NameObject("/DCTDecode")
            im_x1[NameObject("/ColorSpace")] = cs_cmyk_arr_ref
            im_x1[NameObject("/Decode")] = writer._add_object(
                ArrayObject([NumberObject(v) for v in (1, 0, 1, 0, 1, 0, 1, 0)])
            )
            im_x1_ref = writer._add_object(im_x1)

            im_x2 = DecodedStreamObject()
            im_x2.set_data(bytes([20, 100, 200] * 16))
            im_x2[NameObject("/Type")] = NameObject("/XObject")
            im_x2[NameObject("/Subtype")] = NameObject("/Image")
            im_x2[NameObject("/Width")] = NumberObject(4)
            im_x2[NameObject("/Height")] = NumberObject(4)
            im_x2[NameObject("/BitsPerComponent")] = NumberObject(8)
            im_x2[NameObject("/ColorSpace")] = cs_rgb_arr_ref
            im_x2_ref = writer._add_object(im_x2)

            xobj_dict = DictionaryObject({NameObject("/ImCmykIcc"): im_x1_ref, NameObject("/ImRgbIcc"): im_x2_ref})
            page[NameObject("/Resources")] = DictionaryObject({NameObject("/XObject"): writer._add_object(xobj_dict)})
            with ai_icc_bad.open("wb") as wf:
                writer.write(wf)

            runner_js = d / "run_tac_check.js"
            runner_js.write_text(
                f"const s = require({json.dumps(ai_server_js.as_posix())});\n"
                f"const okRes = s.inspectRasterTargetsTac([{{item:'ok', file:{json.dumps(tif_ok.as_posix())}}}], 300, true);\n"
                f"const badRes = s.inspectRasterTargetsTac([\n"
                f"  {{item:'tif354', file:{json.dumps(tif_bad.as_posix())}}},\n"
                f"  {{item:'pdf354', file:{json.dumps(pdf_bad.as_posix())}}},\n"
                f"  {{item:'aiIcc', file:{json.dumps(ai_icc_bad.as_posix())}}},\n"
                f"  {{item:'rgbPng', file:{json.dumps(png_rgb.as_posix())}}}\n"
                f"], 300, true);\n"
                "console.log(JSON.stringify({okRes, badRes}));\n",
                encoding="utf-8",
            )
            # 2-cycle deterministic verification
            for _ in range(2):
                proc = subprocess.run(["node", str(runner_js)], capture_output=True, text=True, encoding="utf-8")
                self.assertEqual(proc.returncode, 0, proc.stderr)
                out = json.loads(proc.stdout)
                self.assertTrue(out["okRes"]["ok"])
                self.assertEqual(out["okRes"]["highTacItems"], [])
                self.assertEqual(out["okRes"]["rgbItems"], [])
                self.assertEqual(out["badRes"]["warnings"], [], out["badRes"])
                self.assertEqual(len(out["badRes"]["highTacItems"]), 3, out["badRes"])
                for h_item in out["badRes"]["highTacItems"]:
                    self.assertGreater(h_item["tac"], 345.0, h_item)
                self.assertEqual(len(out["badRes"]["rgbItems"]), 2, out["badRes"])

    def test_03_verify_org_deep_reference_link_check(self) -> None:
        verify_org_mod = _load_module("verify_org", REPO_ROOT / "07_QA_Dept" / "scripts" / "verify_org.py")
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            ref_dir = root / ".agents" / "skills" / "demo" / "references"
            mcp_dir = root / ".agents" / "mcp" / "demo-mcp"
            ref_dir.mkdir(parents=True)
            mcp_dir.mkdir(parents=True)
            (mcp_dir / "server.js").write_text("// ok\n", encoding="utf-8")
            guide = ref_dir / "guide.md"
            guide.write_text(
                "Valid: [srv](../../../mcp/demo-mcp/server.js)\n"
                "Custom scheme: [theme](customization://my-theme) and [chat](conversation://abc-123)\n"
                "Broken depth-2: [bad](../../mcp/demo-mcp/server.js)\n",
                encoding="utf-8",
            )
            broken = verify_org_mod.check_relative_links(guide, root)
            self.assertEqual(len(broken), 1, broken)
            self.assertIn("../../mcp/demo-mcp/server.js", broken[0])


class TestEvo61Verifiers(unittest.TestCase):
    def test_01_verify_layout_geometry_table_rowspan_mismatch_and_line_bleed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bad_html = Path(td) / "timetable_bad.html"
            bad_html.write_text(
                "<!doctype html><html><head><meta charset='utf-8'>"
                "<style>"
                ".page{width:760px;height:600px;padding:20px;box-sizing:border-box;overflow:hidden;}"
                "table{width:100%;border-collapse:collapse;} td,th{border:1px solid #999;padding:6px;}"
                ".grid-wrap{position:relative;height:160px;margin-top:16px;}"
                ".span-prog{position:absolute;left:40px;top:10px;width:240px;height:120px;background:transparent;z-index:1;}"
                ".hour-line{position:absolute;left:0;top:70px;width:100%;height:2px;background:#111;z-index:2;}"
                "</style></head><body><section class='page'>"
                "<table>"
                "<tr><th>時刻</th><th>土曜</th><th>日曜</th></tr>"
                "<tr><td>13:00</td><td rowspan='2'>長野県縦断駅伝競走</td><td>ニュース</td></tr>"
                "<tr><td>18:00</td><td>消し忘れセル</td><td>天気予報</td></tr>"
                "</table>"
                "<div class='grid-wrap'>"
                "<div class='span-prog' data-rowspan='4'>特別番組 13:00-20:30</div>"
                "<div class='hour-line'></div>"
                "</div>"
                "</section></body></html>\n",
                encoding="utf-8",
            )
            ok_html = Path(td) / "timetable_ok.html"
            ok_html.write_text(
                "<!doctype html><html><head><meta charset='utf-8'>"
                "<style>.page{width:760px;height:500px;padding:20px;box-sizing:border-box;overflow:hidden;}"
                "table{width:100%;border-collapse:collapse;} td,th{border:1px solid #999;padding:6px;}</style></head>"
                "<body><section class='page'><table>"
                "<tr><th>時刻</th><th>土曜</th><th>日曜</th></tr>"
                "<tr><td>13:00</td><td rowspan='2'>長野県縦断駅伝競走</td><td>ニュース</td></tr>"
                "<tr><td>18:00</td><td>天気予報</td></tr>"
                "</table></section></body></html>\n",
                encoding="utf-8",
            )
            p_bad = subprocess.run(
                [sys.executable, str(VERIFY_GEOM), "--input", str(bad_html), "--mode", "print"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            rep_bad = json.loads(p_bad.stdout)
            if any("Headless Edge/Chrome not found" in w for w in rep_bad.get("warnings", [])):
                self.skipTest("Headless browser unavailable")
            self.assertEqual(rep_bad["status"], "FAIL", rep_bad)
            self.assertTrue(any("logical column count mismatch" in e for e in rep_bad["errors"]), rep_bad["errors"])
            self.assertTrue(any("horizontal line bleed" in e for e in rep_bad["errors"]), rep_bad["errors"])

            p_ok = subprocess.run(
                [sys.executable, str(VERIFY_GEOM), "--input", str(ok_html), "--mode", "print"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            rep_ok = json.loads(p_ok.stdout)
            self.assertEqual(rep_ok["status"], "PASS", rep_ok)

    def test_02_verify_layout_geometry_editorial_anti_slop_quant_gates(self) -> None:
        import base64
        import io
        from PIL import Image

        buf = io.BytesIO()
        Image.new("RGB", (600, 400), (40, 90, 160)).save(buf, format="PNG")
        b64_landscape = base64.b64encode(buf.getvalue()).decode("ascii")

        with tempfile.TemporaryDirectory() as td:
            slop_html = Path(td) / "editorial_slop.html"
            slop_html.write_text(
                "<!doctype html><html><head><meta charset='utf-8'>"
                "<style>"
                "body{margin:0;font-family:sans-serif;} h1{font-size:24px;} p{font-size:16px;}"
                ".cards{display:grid;grid-template-columns:repeat(3, 1fr);gap:16px;padding:24px;}"
                ".card{border:1px solid #ccc;border-radius:12px;padding:20px;min-height:110px;}"
                "</style></head><body>"
                "<h1>無難な小見出しサイズのLPタイトル</h1>"
                "<p>本文テキストが十分な長さで続いておりジャンプ率が2.5倍未満に収まっています。</p>"
                "<section class='cards'>"
                "<div class='card'>特徴1の説明テキストです。</div>"
                "<div class='card'>特徴2の説明テキストです。</div>"
                "<div class='card'>特徴3の説明テキストです。</div>"
                "</section>"
                f"<img src='data:image/png;base64,{b64_landscape}' style='width:300px;height:420px;object-fit:cover;'>"
                f"<img src='data:image/png;base64,{b64_landscape}' style='width:500px;height:150px;'>"
                "</body></html>\n",
                encoding="utf-8",
            )
            clean_html = Path(td) / "editorial_clean.html"
            clean_html.write_text(
                "<!doctype html><html><head><meta charset='utf-8'>"
                "<style>"
                "body{margin:0;background:#F6F4EF;color:#141413;font-family:sans-serif;}"
                "h1{font-size:clamp(48px,10vw,84px);line-height:0.95;margin:24px 5vw;} p{font-size:15px;line-height:1.8;margin:24px 5vw;max-width:48ch;}"
                "</style></head><body>"
                "<h1>CRAFT &amp; TENSION</h1>"
                "<p>十分な余白と高いジャンプ率を備え、均等な角丸カード枠に閉じ込めないエディトリアル構成のサンプル段落です。</p>"
                f"<img src='data:image/png;base64,{b64_landscape}' style='width:100%;aspect-ratio:3/2;display:block;object-fit:cover;'>"
                "</body></html>\n",
                encoding="utf-8",
            )
            p_slop = subprocess.run(
                [sys.executable, str(VERIFY_GEOM), "--input", str(slop_html), "--mode", "editorial"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            rep_slop = json.loads(p_slop.stdout)
            if any("Headless Edge/Chrome not found" in w for w in rep_slop.get("warnings", [])):
                self.skipTest("Headless browser unavailable")
            self.assertEqual(rep_slop["status"], "FAIL", rep_slop)
            self.assertTrue(any("low jump ratio" in e for e in rep_slop["errors"]), rep_slop["errors"])
            self.assertTrue(any("uniform 3+ column bordered rounded card" in e for e in rep_slop["errors"]), rep_slop["errors"])
            self.assertTrue(any("narrow slit photo crop" in e for e in rep_slop["errors"]), rep_slop["errors"])
            self.assertTrue(any("aspect-ratio distortion" in e for e in rep_slop["errors"]), rep_slop["errors"])

            p_clean = subprocess.run(
                [sys.executable, str(VERIFY_GEOM), "--input", str(clean_html), "--mode", "editorial"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            rep_clean = json.loads(p_clean.stdout)
            self.assertEqual(rep_clean["status"], "PASS", rep_clean)

    def test_03_verify_all_projects_hardcoded_binary_path_drift(self) -> None:
        vap_mod = _load_module("verify_all_projects", REPO_ROOT / "07_QA_Dept" / "scripts" / "verify_all_projects.py")
        with tempfile.TemporaryDirectory() as td:
            git_base = Path(td) / "git"
            proj = git_base / "antigravity" / "sample-wp.com"
            proj.mkdir(parents=True)
            (proj / "wp-remote.bat").write_text(
                '@echo off\n"C:\\Users\\nonexistent_user_xyz\\AppData\\Local\\Programs\\php\\php.exe" wp-cli.phar %*\n',
                encoding="utf-8",
            )
            res_bad = vap_mod.audit_all(git_base, Path(td) / "missing_obs")
            self.assertEqual(res_bad["warning_count"], 1, res_bad)
            self.assertIn("hardcoded", res_bad["warnings"][0])

            (proj / "wp-remote.bat").write_text(
                '@echo off\nfor /f "delims=" %%I in (\'where.exe php\') do set "_PHP=%%I"\n"%_PHP%" "%USERPROFILE%\\.local\\bin\\wp-cli.phar" %*\n',
                encoding="utf-8",
            )
            res_ok = vap_mod.audit_all(git_base, Path(td) / "missing_obs")
            self.assertEqual(res_ok["warning_count"], 0, res_ok)

    def test_04_verify_org_drive_conflict_copy_detection(self) -> None:
        verify_org_mod = _load_module("verify_org", REPO_ROOT / "07_QA_Dept" / "scripts" / "verify_org.py")
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            for rel in ("AGENTS.md", ".agents/rules/global-policy.md", ".agents/plugins/global-master-rules/rules/AGENTS.md"):
                p = root / rel
                p.parent.mkdir(parents=True, exist_ok=True)
                if rel.startswith(".agents/rules/"):
                    p.write_text("---\ntrigger: always_on\n---\n# Policy\n", encoding="utf-8")
                else:
                    p.write_text("# Rule\n", encoding="utf-8")
            conflict_skill = root / ".agents" / "skills" / "obsidian (1)"
            conflict_skill.mkdir(parents=True)
            (conflict_skill / "SKILL.md").write_text("---\nname: obsidian\ndescription: dup\n---\n", encoding="utf-8")
            rep = verify_org_mod.run_audit(root)
            self.assertTrue(
                any("Google Drive conflict copy detected in repo" in e for e in rep["errors"]),
                rep["errors"],
            )


class TestEvo62Verifiers(unittest.TestCase):
    def test_01_blog_google_dual_gate_noise_filter_and_skill_mapping(self) -> None:
        mod = _load_module("check_upstream_radar", UPSTREAM_RADAR)

        # Invariant: every skill key in BLOG_GOOGLE_SKILL_SIGNALS MUST exist in .agents/skills/<name>/SKILL.md
        skills_root = REPO_ROOT / ".agents" / "skills"
        for skill_key in mod.BLOG_GOOGLE_SKILL_SIGNALS:
            self.assertTrue(
                (skills_root / skill_key / "SKILL.md").is_file(),
                f"Non-canonical skill key in BLOG_GOOGLE_SKILL_SIGNALS: {skill_key}",
            )

        raw_items = [
            # High-signal 1: Gemini Transcribe 1 (duplicated across 2 feeds with query string)
            {
                "title": "Accurate, robust transcription for real-world audio",
                "link": "https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-transcribe-1?utm_source=rss",
                "pubDate": "Thu, 10 Dec 2026",
                "summary": "Gemini Transcribe 1 and Live 1 bring 8-hour batch transcription, word-level timestamps, and multi-speaker separation.",
                "categories": ["Gemini models", "Developer tools"],
                "feeds": ["developers_tools"],
            },
            {
                "title": "Accurate, robust transcription for real-world audio",
                "link": "https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-transcribe-1/",
                "pubDate": "Thu, 10 Dec 2026",
                "summary": "",
                "categories": ["AI"],
                "feeds": ["gemini"],
            },
            # High-signal 2: Gemini API mid-conversation instructions
            {
                "title": "Introducing mid-conversation instructions in the Gemini API",
                "link": "https://blog.google/innovation-and-ai/technology/developers-tools/gemini-api-mid-conversation-updates/",
                "pubDate": "Thu, 03 Dec 2026",
                "summary": "Update system_input instructions and added_tools mid-conversation via Interactions API while preserving prompt cache.",
                "categories": ["Developer tools"],
                "feeds": ["developers_tools"],
            },
            # High-signal 3: Nano Banana 3 in Google Flow
            {
                "title": "Bringing Nano Banana 3 to Google Flow",
                "link": "https://blog.google/innovation-and-ai/models-and-research/google-labs/google-flow-nano-banana-3/",
                "pubDate": "Tue, 08 Dec 2026",
                "summary": "New Flow Tools unlock layer decomposition and clean vector SVG extraction.",
                "categories": ["Google Labs"],
                "feeds": ["google_labs"],
            },
            # High-signal 4: Google AI Ultra in coding agents
            {
                "title": "Try your Google AI Ultra plan in eligible coding agents",
                "link": "https://blog.google/innovation-and-ai/technology/developers-tools/google-ai-ultra-eligible-coding-agents/",
                "pubDate": "Wed, 09 Dec 2026",
                "summary": "Use your Google AI Ultra plan with Gemini 4 in eligible coding agents.",
                "categories": ["Developer tools"],
                "feeds": ["developers_tools"],
            },
            # Noise 1: Consumer lifestyle fluff mentioning Gemini
            {
                "title": "7 ways to take the stress out of wedding planning with Gemini",
                "link": "https://blog.google/products-and-platforms/products/gemini/wedding-planning-gemini/",
                "pubDate": "Wed, 09 Dec 2026",
                "summary": "Let Gemini help with wedding planning and seating charts.",
                "categories": ["Gemini"],
                "feeds": ["gemini"],
            },
            # Noise 2: Year-end search PR
            {
                "title": "How the UK searched for love IRL in 2026",
                "link": "https://blog.google/company-news/year-in-search-2026-uk-irl-dating-trends/",
                "pubDate": "Mon, 14 Dec 2026",
                "summary": "Year in Search 2026 dating trends.",
                "categories": ["Search"],
                "feeds": ["gemini"],
            },
            # Noise 3: Lookback trends article containing "Nano Banana 3" keyword -> must be blocked
            {
                "title": "14 of the top Nano Banana trends of 2026",
                "link": "https://blog.google/products-and-platforms/products/gemini/nano-banana-trends-2026/",
                "pubDate": "Fri, 11 Dec 2026",
                "summary": "Look back at 14 of the top miniature worlds with Nano Banana 3.",
                "categories": ["Gemini"],
                "feeds": ["gemini"],
            },
            # Noise 4: Unrelated Android feature
            {
                "title": "4 new updates in the Android 17 December release",
                "link": "https://blog.google/products-and-platforms/platforms/android/android-17-december-2026-release/",
                "pubDate": "Tue, 01 Dec 2026",
                "summary": "Custom color hues and Auracast voice broadcast.",
                "categories": ["Android"],
                "feeds": ["developers_tools"],
            },
            # Noise 5 (Red-Team): RSS <category>Google Ads</category> on a market expansion PR post -> must NOT self-match
            {
                "title": "Ads in AI Mode expand to new markets",
                "link": "https://blog.google/products/ads-commerce/ads-ai-mode-expansion/",
                "pubDate": "Tue, 08 Dec 2026",
                "summary": "We are expanding Ads in AI Mode to more countries and languages.",
                "categories": ["Google Ads", "Ads and Commerce"],
                "feeds": ["ads_commerce"],
            },
            # Noise 6 (Red-Team): Podcast promo in Google Ads feed -> must NOT self-match
            {
                "title": "Build strategic A/B tests for holiday campaigns",
                "link": "https://blog.google/products/ads-commerce/ab-tests-podcast/",
                "pubDate": "Mon, 07 Dec 2026",
                "summary": "Tune in to our marketing podcast. Listen now for tips.",
                "categories": ["Google Ads"],
                "feeds": ["ads_commerce"],
            },
            # Noise 7 (Red-Team): Genie 4 world model mentioning Google AI Ultra -> must NOT leak in
            {
                "title": "Genie 4 is now available",
                "link": "https://blog.google/innovation-and-ai/models-and-research/google-deepmind/genie-4/",
                "pubDate": "Wed, 18 Nov 2026",
                "summary": "Rolling out Project Genie world model to eligible Google AI Ultra subscribers.",
                "categories": ["Google DeepMind"],
                "feeds": ["google_deepmind"],
            },
            # Noise 8 (Red-Team): Consumer Gemini connected apps / free Vids avatar -> must NOT map to gwscli
            {
                "title": "Hand off more to-dos with new connected apps in Gemini.",
                "link": "https://blog.google/innovation-and-ai/products/gemini-app/connected-apps/",
                "pubDate": "Thu, 10 Dec 2026",
                "summary": "We launched 70 connected apps in Gemini to hand off everyday busywork.",
                "categories": ["Gemini App"],
                "feeds": ["gemini"],
            },
        ]
        res = mod.filter_and_map_blog_google_posts(raw_items)
        self.assertEqual(res["fetched_unique_count"], 12)
        self.assertEqual(res["accepted_count"], 4, [p["title"] for p in res["posts"]])
        self.assertEqual(res["filtered_noise_count"], 8)

        by_link = {p["link"]: p for p in res["posts"]}
        tr_url = "https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-transcribe-1/"
        self.assertIn(tr_url, by_link)
        self.assertEqual(by_link[tr_url]["feeds"], ["developers_tools", "gemini"])
        self.assertIn("audio-meeting-minutes", by_link[tr_url]["matched_skills"])

        mid_url = "https://blog.google/innovation-and-ai/technology/developers-tools/gemini-api-mid-conversation-updates/"
        self.assertIn("coo-orchestrator", by_link[mid_url]["matched_skills"])

        flow_url = "https://blog.google/innovation-and-ai/models-and-research/google-labs/google-flow-nano-banana-3/"
        self.assertIn("design-system", by_link[flow_url]["matched_skills"])
        self.assertIn("illustrator", by_link[flow_url]["matched_skills"])
        self.assertIn("gemini-video", by_link[flow_url]["matched_skills"])

        ultra_url = "https://blog.google/innovation-and-ai/technology/developers-tools/google-ai-ultra-eligible-coding-agents/"
        self.assertIn("coo-orchestrator", by_link[ultra_url]["matched_skills"])
        self.assertIn("remote-agents", by_link[ultra_url]["matched_skills"])

    def test_02_deepmind_google_gzip_dedup_and_signals(self) -> None:
        import gzip
        import zlib

        mod = _load_module("check_upstream_radar", UPSTREAM_RADAR)
        self.assertEqual(
            mod.BLOG_GOOGLE_FEEDS.get("deepmind_google"),
            "https://deepmind.google/blog/rss.xml",
        )

        sample_xml = '<?xml version="1.0" encoding="utf-8"?><rss><channel><title>Google DeepMind News</title></channel></rss>'
        raw_utf8 = sample_xml.encode("utf-8")
        gz_bytes = gzip.compress(raw_utf8)
        zlib_bytes = zlib.compress(raw_utf8)
        raw_deflate_comp = zlib.compressobj(wbits=-zlib.MAX_WBITS)
        raw_deflate_bytes = raw_deflate_comp.compress(raw_utf8) + raw_deflate_comp.flush()
        self.assertEqual(mod._decode_http_bytes(gz_bytes, "gzip"), sample_xml)
        self.assertEqual(mod._decode_http_bytes(gz_bytes, ""), sample_xml)
        self.assertEqual(mod._decode_http_bytes(zlib_bytes, "deflate"), sample_xml)
        self.assertEqual(mod._decode_http_bytes(raw_deflate_bytes, "deflate"), sample_xml)
        self.assertEqual(mod._decode_http_bytes(raw_utf8, ""), sample_xml)

        raw_items = [
            # Cross-domain duplicate (blog.google + deepmind.google) with identical title
            {
                "title": "Lyria 4: Evolving music generation into co-production",
                "link": "https://blog.google/innovation-and-ai/models-and-research/google-deepmind/lyria-4/",
                "pubDate": "Tue, 15 Dec 2026",
                "summary": "Introducing Lyria 4 music generation.",
                "categories": ["Google DeepMind"],
                "feeds": ["google_deepmind"],
            },
            {
                "title": "Lyria 4: Evolving music generation into co-production",
                "link": "https://deepmind.google/blog/lyria-4-evolving-music-generation-into-co-production/",
                "pubDate": "Tue, 15 Dec 2026",
                "summary": "",
                "categories": [],
                "feeds": ["deepmind_google"],
            },
            # Cross-domain duplicate with "and" vs "&" / "&amp;" punctuation variant
            {
                "title": "Introducing Gemini 4 Live and Gemini 4 Live Translate",
                "link": "https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-4-live-gemini-4-live-translate/",
                "pubDate": "Thu, 19 Nov 2026",
                "summary": "Gemini 4 Live expands real-time audio translation.",
                "categories": ["Developer tools"],
                "feeds": ["developers_tools"],
            },
            {
                "title": "Introducing Gemini 4 Live &amp; Gemini 4 Live Translate",
                "link": "https://deepmind.google/blog/introducing-gemini-4-live-and-gemini-4-live-translate/",
                "pubDate": "Thu, 19 Nov 2026",
                "summary": "",
                "categories": [],
                "feeds": ["deepmind_google"],
            },
            # DeepMind-exclusive model & audio releases (empty RSS description)
            {
                "title": "Introducing Gemini Helium",
                "link": "https://deepmind.google/blog/introducing-gemini-helium/",
                "pubDate": "Tue, 08 Dec 2026",
                "summary": "",
                "categories": [],
                "feeds": ["deepmind_google"],
            },
            {
                "title": "Pushing the frontier of natural conversations with Gemini Live 1 and Gemini Live Duplex 1",
                "link": "https://deepmind.google/blog/introducing-gemini-live-duplex-1-and-gemini-live-1/",
                "pubDate": "Wed, 16 Dec 2026",
                "summary": "",
                "categories": [],
                "feeds": ["deepmind_google"],
            },
            {
                "title": "Accurate, robust transcription for real-world audio",
                "link": "https://deepmind.google/blog/accurate-robust-transcription-for-real-world-audio/",
                "pubDate": "Thu, 10 Dec 2026",
                "summary": "",
                "categories": [],
                "feeds": ["deepmind_google"],
            },
            # Non-skill scientific / world-model noise on deepmind.google -> must be blocked
            {
                "title": "AlphaFold Kinome: Mapping the internal wiring of the cell",
                "link": "https://deepmind.google/blog/alphafold-kinome-mapping-the-internal-wiring-of-the-cell/",
                "pubDate": "Thu, 10 Dec 2026",
                "summary": "AlphaFold Kinome uses 3D protein structure to map how cells send signals.",
                "categories": [],
                "feeds": ["deepmind_google"],
            },
            {
                "title": "Easing power grid congestion",
                "link": "https://deepmind.google/blog/canos-pst-and-canos-switch-easing-power-grid-congestion/",
                "pubDate": "Fri, 11 Dec 2026",
                "summary": "CANOS-PST helps grid operators relieve power grid congestion.",
                "categories": [],
                "feeds": ["deepmind_google"],
            },
        ]
        res = mod.filter_and_map_blog_google_posts(raw_items)
        self.assertEqual(res["fetched_unique_count"], 7)
        self.assertEqual(res["accepted_count"], 5, [p["title"] for p in res["posts"]])
        self.assertEqual(res["filtered_noise_count"], 2)
        self.assertEqual(res["feed_accepted_counts"].get("deepmind_google"), 5)

        by_link = {p["link"]: p for p in res["posts"]}
        lyria = by_link["https://blog.google/innovation-and-ai/models-and-research/google-deepmind/lyria-4/"]
        self.assertEqual(lyria["feeds"], ["deepmind_google", "google_deepmind"])
        self.assertEqual(
            lyria.get("alternate_links"),
            ["https://deepmind.google/blog/lyria-4-evolving-music-generation-into-co-production/"],
        )
        g4_live = by_link["https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-4-live-gemini-4-live-translate/"]
        self.assertEqual(g4_live["feeds"], ["deepmind_google", "developers_tools"])
        self.assertEqual(
            g4_live.get("alternate_links"),
            ["https://deepmind.google/blog/introducing-gemini-4-live-and-gemini-4-live-translate/"],
        )
        self.assertIn("system-evolution", by_link["https://deepmind.google/blog/introducing-gemini-helium/"]["matched_skills"])
        self.assertIn(
            "audio-meeting-minutes",
            by_link["https://deepmind.google/blog/introducing-gemini-live-duplex-1-and-gemini-live-1/"]["matched_skills"],
        )
        self.assertIn(
            "audio-meeting-minutes",
            by_link["https://deepmind.google/blog/accurate-robust-transcription-for-real-world-audio/"]["matched_skills"],
        )


class TestHarnessUpgradeVerifiers(unittest.TestCase):
    def test_01_verify_org_fix_remediation_attachment(self) -> None:
        mod = _load_module("verify_org", REPO_ROOT / "07_QA_Dept" / "scripts" / "verify_org.py")
        cases = [
            ("UTF-8 BOM detected: AGENTS.md", "UTF-8 without BOM"),
            ("Broken rule link: AGENTS.md -> missing.md", "relative Markdown link"),
            ("Direct file outside project subfolder: 04_Delivery_Dept/outputs/web/foo.html", "INDEX.md"),
            ("Ratchet regression: warnings_count=1 exceeds baseline ceiling 0", "--update-baseline"),
            ("Skill directory missing SKILL.md: demo-skill", "Create or restore the missing required organization file/directory"),
        ]
        for msg, expected_substr in cases:
            attached = mod.attach_remediation(msg)
            self.assertIn("| FIX:", attached)
            self.assertIn(expected_substr, attached)
            # Idempotent: never attach twice
            self.assertEqual(mod.attach_remediation(attached), attached)

    def test_02_verify_org_ratchet_regression_tighten_and_corrupt_fail(self) -> None:
        mod = _load_module("verify_org", REPO_ROOT / "07_QA_Dept" / "scripts" / "verify_org.py")
        with tempfile.TemporaryDirectory() as td:
            r_path = Path(td) / "org_quality_ratchet.json"

            # 1. Missing baseline under strict_ratchet must fail explicitly (no silent skip)
            errs, info = mod.evaluate_ratchet({"warnings_count": 0}, r_path, strict_ratchet=True)
            self.assertFalse(info["enabled"])
            self.assertTrue(any("Ratchet baseline file not found" in e for e in errs), errs)

            # 2. Initial baseline creation
            base_metrics = {
                "warnings_count": 0,
                "direct_delivery_violations": 0,
                "rule_files_total_bytes": 20_000,
                "rule_estimated_tokens": 5_500,
                "skills_frontmatter_bytes": 4_400,
                "active_total_skills_frontmatter_bytes": 4_400,
            }
            ok, payload, _ = mod.update_ratchet_baseline(base_metrics, r_path, allow_raise=False)
            self.assertTrue(ok)
            self.assertEqual(payload["ceilings"]["warnings_count"], 0)
            self.assertEqual(payload["ceilings"]["rule_files_total_bytes"], 21_500)

            # 3. Clean metrics pass
            errs_ok, info_ok = mod.evaluate_ratchet(base_metrics, r_path, strict_ratchet=True)
            self.assertTrue(info_ok["enabled"])
            self.assertEqual(errs_ok, [])

            # 4. Regression fails explicitly
            worse = dict(base_metrics, warnings_count=1, rule_files_total_bytes=22_000)
            errs_bad, _ = mod.evaluate_ratchet(worse, r_path, strict_ratchet=True)
            self.assertEqual(len(errs_bad), 2, errs_bad)
            self.assertTrue(any("warnings_count=1 exceeds baseline ceiling 0" in e for e in errs_bad))
            self.assertTrue(any("rule_files_total_bytes=22000 exceeds baseline ceiling 21500" in e for e in errs_bad))

            # 5. Refuses to raise ceiling without allow_raise=True
            ok_refuse, _, refuse_msg = mod.update_ratchet_baseline(worse, r_path, allow_raise=False)
            self.assertFalse(ok_refuse)
            self.assertIn("--allow-raise", refuse_msg)

            # 5b. Explicit allow_raise=True succeeds and updates ceilings
            ok_raise, raised_payload, _ = mod.update_ratchet_baseline(worse, r_path, allow_raise=True)
            self.assertTrue(ok_raise)
            self.assertEqual(raised_payload["ceilings"]["warnings_count"], 1)
            self.assertEqual(raised_payload["ceilings"]["rule_files_total_bytes"], 23_500)

            # 6. Improvement is detected as tightenable and tightens downward
            better = dict(base_metrics, rule_files_total_bytes=18_000, rule_estimated_tokens=4_500)
            errs_imp, info_imp = mod.evaluate_ratchet(better, r_path, strict_ratchet=True)
            self.assertEqual(errs_imp, [])
            self.assertIn("rule_files_total_bytes", info_imp["tightenable"])
            ok_tight, tightened, _ = mod.update_ratchet_baseline(better, r_path, allow_raise=False)
            self.assertTrue(ok_tight)
            self.assertEqual(tightened["ceilings"]["warnings_count"], 0)
            self.assertEqual(tightened["ceilings"]["rule_files_total_bytes"], 19_500)
            self.assertEqual(tightened["ceilings"]["rule_estimated_tokens"], 4_900)

            # 7. Corrupt JSON syntax fails explicitly
            r_path.write_text("{corrupt json", encoding="utf-8")
            errs_corrupt, _ = mod.evaluate_ratchet(better, r_path, strict_ratchet=True)
            self.assertTrue(any("Ratchet baseline invalid" in e for e in errs_corrupt), errs_corrupt)

            # 8. Schema-corrupt valid JSON (null ceilings / missing required keys / unknown key / bool value) must FAIL
            for bad_obj, expected_err in [
                ({"ceilings": None}, "missing non-empty 'ceilings'"),
                ({"ceilings": {"warnings_count": 0}}, "missing required ceiling"),
                (
                    {
                        "ceilings": {
                            "warnings_count": True,
                            "direct_delivery_violations": 0,
                            "rule_files_total_bytes": 20_000,
                            "rule_estimated_tokens": 5_500,
                            "skills_frontmatter_bytes": 4_400,
                            "active_total_skills_frontmatter_bytes": 4_400,
                        }
                    },
                    "must be a non-negative number",
                ),
                (
                    {
                        "ceilings": {
                            "warnings_count": 0,
                            "direct_delivery_violations": 0,
                            "rule_files_total_bytes": 20_000,
                            "rule_estimated_tokens": 5_500,
                            "skills_frontmatter_bytes": 4_400,
                            "active_total_skills_frontmatter_bytes": 4_400,
                            "warnigs_typo": 0,
                        }
                    },
                    "unknown ceiling key",
                ),
            ]:
                r_path.write_text(json.dumps(bad_obj), encoding="utf-8")
                errs_schema, _ = mod.evaluate_ratchet(better, r_path, strict_ratchet=True)
                self.assertTrue(any(expected_err in e for e in errs_schema), (bad_obj, errs_schema))
                ok_upd, _, upd_msg = mod.update_ratchet_baseline(better, r_path, allow_raise=False)
                self.assertFalse(ok_upd, (bad_obj, upd_msg))
                self.assertIn("--allow-raise", upd_msg)

    def test_03_mine_trajectories_dreaming_distillation_and_markdown(self) -> None:
        mod = _load_module("mine_trajectories", MINE_TRAJ)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            sk_dir = root / ".agents" / "skills" / "unused-demo"
            sk_dir.mkdir(parents=True)
            (sk_dir / "SKILL.md").write_text(
                "---\nname: unused-demo\ndescription: Dormant demo skill.\n---\n# Unused\nBody text.\n",
                encoding="utf-8",
            )
            fake_report = {
                "generated_at": "2026-12-18T00:00:00+00:00",
                "window_days": 14,
                "dormant_window_days": 30,
                "conversations_scanned_recent": 10,
                "steps_scanned_recent": 200,
                "hook_guard_denials_total": 7,
                "hook_guard_denials": {"count": 7, "samples": ["blocked rg command"]},
                "qa_verifier": {"pass_count": 3, "fail_count": 2, "pass_rate": 0.6, "recent_fail_samples": ["FAIL: missing footer"]},
                "failure_hotspots": [
                    {"category": "file_not_found", "count": 5, "samples": ["ENOENT foo.txt"]},
                    {"category": "edit_target_mismatch", "count": 2, "samples": ["target not found"]},
                ],
                "skill_usage": {"dormant_skills": ["unused-demo"]},
            }
            dream = mod.build_dreaming_distillation(fake_report, repo_root=root, min_recurrence=3)
            self.assertGreater(dream["estimated_bloat_reclaimable_bytes"], 0)
            self.assertGreater(dream["estimated_frontmatter_reclaimable_bytes"], 0)
            self.assertEqual(len(dream["prune_or_merge_skill_candidates"]), 1)
            self.assertEqual(len(dream["recurring_failure_remediations"]), 1)
            self.assertEqual(dream["recurring_failure_remediations"][0]["category"], "file_not_found")
            self.assertTrue(dream["hook_friction_analysis"]["high_friction"])
            self.assertTrue(dream["qa_quality_signals"]["needs_precheck_hardening"])
            self.assertGreaterEqual(len(dream["recommended_actions"]), 3)

            fake_report["dreaming_distillation"] = dream
            md = mod.render_dreaming_markdown(fake_report)
            self.assertIn("# Dreaming Distillation Digest", md)
            self.assertIn("`unused-demo`", md)
            self.assertIn("`file_not_found`", md)

            # Empty/zero boundary case must not crash
            empty_dream = mod.build_dreaming_distillation({}, repo_root=root, min_recurrence=3)
            self.assertEqual(empty_dream["recommended_actions"], [])
            self.assertEqual(empty_dream["estimated_bloat_reclaimable_bytes"], 0)


class TestEvo595RadarApplyVerifiers(unittest.TestCase):
    def test_01_verify_org_sidecar_grants_and_inspect_files(self) -> None:
        mod = _load_module("verify_org_595", REPO_ROOT / "07_QA_Dept" / "scripts" / "verify_org.py")
        with tempfile.TemporaryDirectory() as td:
            root = Path(td) / "nobuyukitakahashi"
            (root / ".agents" / "scripts").mkdir(parents=True)
            (root / "05_System_Evolution_Dept" / "evolution_logs").mkdir(parents=True)
            real_sc = root / ".agents" / "scripts" / "radar_demo.py"
            real_sc.write_text("print('ok')\n", encoding="utf-8")

            sc_dir = root / ".agents" / "sidecars" / "demo-radar"
            sc_dir.mkdir(parents=True)
            sc_file = sc_dir / "sidecar.json"

            # 1) Valid sidecar -> 0 errors
            valid_obj = {
                "builtin": "schedule",
                "args": [
                    "CRON_TZ=Asia/Tokyo 0 9 * * 1",
                    "agentapi",
                    "new-conversation",
                    "--",
                    "Run python G:/マイドライブ/git/nobuyukitakahashi/.agents/scripts/radar_demo.py --out G:/マイドライブ/git/nobuyukitakahashi/05_System_Evolution_Dept/evolution_logs/out.md",
                ],
                "agent_permissions": {
                    "workspace_uris": ["file:///G:/マイドライブ/git/nobuyukitakahashi"],
                    "access_grants": [
                        "command(python G:/マイドライブ/git/nobuyukitakahashi/.agents/scripts/radar_demo.py)",
                        "write_file(G:/マイドライブ/git/nobuyukitakahashi/05_System_Evolution_Dept/evolution_logs)",
                    ],
                },
            }
            sc_file.write_text(json.dumps(valid_obj, ensure_ascii=False, indent=2), encoding="utf-8")
            errs_ok, checked_ok = mod.audit_sidecars(root)
            self.assertEqual(checked_ok, 1)
            self.assertEqual(errs_ok, [])

            # 2) Missing command & write_file grants + stale missing script + bracket template [YYYYMMDD] + directory '内の...追記' + unquoted relative script/output + backslash path -> deterministic errors
            rel_sc = root / "05_System_Evolution_Dept" / "scripts" / "rel_check.py"
            rel_sc.parent.mkdir(parents=True, exist_ok=True)
            rel_sc.write_text("print('rel')\n", encoding="utf-8")

            bad_obj = {
                "builtin": "schedule",
                "args": [
                    "Run python G:\\マイドライブ\\git\\nobuyukitakahashi\\.agents\\scripts\\radar_demo.py and "
                    "python 05_System_Evolution_Dept/scripts/rel_check.py and "
                    "node .agents/mcp/demo-mcp/cli.js, confirm 05_System_Evolution_Dept/state/rejected_proposals.json を確認した上で, "
                    "save to G:/マイドライブ/git/nobuyukitakahashi/05_System_Evolution_Dept/evolution_logs/radar_[YYYYMMDD].md に保存してください。"
                    "また G:/マイドライブ/obsidian/JIN_PA/Research/ 内の当日レポートおよび G:/マイドライブ/git/antigravity/pa/outputs/research/ 内の同ファイルへ追記し、"
                    "04_Delivery_Dept/outputs/report_YYYY-MM-DD.md へ検収済みマージ提案レポートを出力する。",
                ],
                "agent_permissions": {
                    "workspace_uris": ["file:///G:/マイドライブ/git/nobuyukitakahashi"],
                    "access_grants": [
                        "command(python G:/マイドライブ/git/nobuyukitakahashi/.agents/scripts/deleted_old.py)",
                    ],
                },
            }
            sc_file.write_text(json.dumps(bad_obj, ensure_ascii=False, indent=2), encoding="utf-8")
            errs_bad, _ = mod.audit_sidecars(root)
            self.assertTrue(any("missing command access_grant" in e and "radar_demo.py" in e for e in errs_bad), errs_bad)
            self.assertTrue(any("missing command access_grant" in e and "rel_check.py" in e for e in errs_bad), errs_bad)
            self.assertTrue(any("missing command access_grant" in e and "cli.js" in e for e in errs_bad), errs_bad)
            self.assertTrue(any("missing repo script" in e and "deleted_old.py" in e for e in errs_bad), errs_bad)
            self.assertTrue(any("missing write_file access_grant" in e and "radar_[YYYYMMDD].md" in e for e in errs_bad), errs_bad)
            self.assertTrue(any("missing write_file access_grant" in e and "JIN_PA/Research" in e for e in errs_bad), errs_bad)
            self.assertTrue(any("missing write_file access_grant" in e and "pa/outputs/research" in e for e in errs_bad), errs_bad)
            self.assertTrue(any("missing write_file access_grant" in e and "report_YYYY-MM-DD.md" in e for e in errs_bad), errs_bad)
            self.assertFalse(any("rejected_proposals.json" in e for e in errs_bad), errs_bad)

            # 3) --inspect-files helper checks BOM & syntax without python -c
            bad_ps1 = root / "bad.ps1"
            bad_ps1.write_bytes("Write-Host '日本語'".encode("utf-8"))
            rows, all_ok = mod.inspect_files_report([str(real_sc), str(bad_ps1)])
            self.assertFalse(all_ok)
            self.assertTrue(rows[0]["syntax_ok"])
            self.assertFalse(rows[1]["syntax_ok"])

    def test_02_verify_layout_geometry_sp_cta_button_1char_runt_wrap(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            html_p = Path(td) / "sp_cta_runt.html"
            html_p.write_text(
                "<!doctype html><html><head><meta charset='utf-8'>"
                "<style>"
                "body{margin:0;padding:16px;font-family:sans-serif;}"
                ".cta-btn{display:inline-block;font-size:16px;line-height:1.4;padding:8px;box-sizing:content-box;}"
                "@media (max-width:480px){.cta-btn{width:6.2em;}}"
                "</style></head><body>"
                "<h1>見出しタイトル</h1><p>十分な長さの本文テキストを配置してレイアウト検証を実行します。</p>"
                "<a class='cta-btn' href='#'>企業一覧を見る</a>"
                "</body></html>\n",
                encoding="utf-8",
            )
            proc = subprocess.run(
                [sys.executable, str(VERIFY_GEOM), "--input", str(html_p), "--mode", "web"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            rep = json.loads(proc.stdout)
            if any("Headless Edge/Chrome not found" in w for w in rep.get("warnings", [])):
                self.skipTest("Headless browser unavailable")
            self.assertEqual(rep["status"], "FAIL")
            self.assertTrue(any("Responsive CTA button 1-2 char runt wrap" in e for e in rep["errors"]), rep["errors"])

    def test_03_mine_trajectories_fleet_merge_and_protected_core_skills(self) -> None:
        mod = _load_module("mine_traj_595", MINE_TRAJ)
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            fleet = root / "_private_backup" / "fleet"
            fleet.mkdir(parents=True)
            for sk_name in ("illustrator", "custom-legacy-helper"):
                sk_d = root / ".agents" / "skills" / sk_name
                sk_d.mkdir(parents=True)
                (sk_d / "SKILL.md").write_text(
                    f"---\nname: {sk_name}\ndescription: Test {sk_name}.\n---\n# {sk_name}\n",
                    encoding="utf-8",
                )

            # Machine A recorded activity on custom-legacy-helper
            res_a = mod.sync_and_merge_fleet_skill_usage(
                fleet_dir=fleet,
                hostname="MACHINE-A",
                generated_at="2026-12-20T00:00:00+00:00",
                days=14,
                dormant_days=30,
                convos_dormant=20,
                recent_hits={"custom-legacy-helper": 2},
                dormant_hits={"custom-legacy-helper": 4},
                write_local=True,
            )
            self.assertTrue(res_a["enabled"])

            # Machine B has 0 local hits on custom-legacy-helper, but fleet merge sees Machine A's 4 hits
            res_b = mod.sync_and_merge_fleet_skill_usage(
                fleet_dir=fleet,
                hostname="MACHINE-B",
                generated_at="2026-12-20T01:00:00+00:00",
                days=14,
                dormant_days=30,
                convos_dormant=10,
                recent_hits={},
                dormant_hits={},
                write_local=True,
            )
            self.assertEqual(res_b["machines_merged"], ["MACHINE-A", "MACHINE-B"])
            self.assertEqual(res_b["merged_dormant_window_hits"].get("custom-legacy-helper"), 4)

            # Core 12-genre skill ('illustrator') must be protected from prune_or_merge_skill_candidates
            dream = mod.build_dreaming_distillation(
                {"dormant_window_days": 30, "skill_usage": {"dormant_skills": ["illustrator", "custom-legacy-helper"]}},
                repo_root=root,
                min_recurrence=3,
            )
            cand_names = [c["skill"] for c in dream["prune_or_merge_skill_candidates"]]
            self.assertEqual(cand_names, ["custom-legacy-helper"])
            self.assertEqual(dream["protected_core_dormant_skills"], ["illustrator"])

    def test_04_verify_all_projects_parallel_deterministic_order(self) -> None:
        mod = _load_module("verify_all_595", REPO_ROOT / "07_QA_Dept" / "scripts" / "verify_all_projects.py")
        with tempfile.TemporaryDirectory() as td:
            git_base = Path(td) / "git"
            obs = Path(td) / "obsidian"
            obs.mkdir(parents=True)
            for grp_name, sub_name in [("antigravity", "proj-b"), ("antigravity", "proj-a"), ("cvn", "proj-c")]:
                p = git_base / grp_name / sub_name
                p.mkdir(parents=True)
                (p / "AGENTS.md").write_text("# Clean Project Rule\n", encoding="utf-8")
            r_seq = mod.audit_all(git_base, obs, max_workers=1)
            r_par = mod.audit_all(git_base, obs, max_workers=4)
            self.assertEqual(r_seq, r_par)
            self.assertEqual(r_par["status"], "PASS")
            self.assertEqual(r_par["audited_count"], 4)


class TestEvo597AllProposalsVerifiers(unittest.TestCase):
    def test_01_p1_obsidian_plugin_disabled_and_active_fm_ratchet(self) -> None:
        env_doc_txt = (REPO_ROOT / ".agents" / "skills" / "pc-env-sync" / "scripts" / "env_doctor.js").read_text(
            encoding="utf-8"
        )
        self.assertGreaterEqual(env_doc_txt.count('"obsidian"'), 2)

        mod = _load_module("verify_org_597", REPO_ROOT / "07_QA_Dept" / "scripts" / "verify_org.py")
        self.assertIn("active_total_skills_frontmatter_bytes", mod.RATCHET_SPECS)
        fix_msg = mod.attach_remediation("Google Drive conflict copy detected in repo: .agents/scripts/demo (1).py")
        self.assertIn("heal-git", fix_msg)

        with tempfile.TemporaryDirectory() as td:
            r_path = Path(td) / "ratchet.json"
            clean = {
                "warnings_count": 0,
                "direct_delivery_violations": 0,
                "rule_files_total_bytes": 20_665,
                "rule_estimated_tokens": 5_592,
                "skills_frontmatter_bytes": 4_274,
                "active_total_skills_frontmatter_bytes": 4_274,
            }
            ok, payload, _ = mod.update_ratchet_baseline(clean, r_path, allow_raise=False)
            self.assertTrue(ok)
            self.assertEqual(payload["ceilings"]["active_total_skills_frontmatter_bytes"], 5_074)
            bloated = dict(clean, active_total_skills_frontmatter_bytes=6_269)
            errs, _ = mod.evaluate_ratchet(bloated, r_path, strict_ratchet=True)
            self.assertTrue(any("active_total_skills_frontmatter_bytes=6269" in e for e in errs), errs)

    def test_02_p2_heal_git_worktree_drive_conflict_and_hydration_refresh(self) -> None:
        env_doc = REPO_ROOT / ".agents" / "skills" / "pc-env-sync" / "scripts" / "env_doctor.js"
        with tempfile.TemporaryDirectory() as td:
            repo = Path(td) / "repo"
            (repo / ".agents" / "skills" / "pc-env-sync").mkdir(parents=True)
            (repo / ".agents" / "skills" / "pc-env-sync" / "SKILL.md").write_text("# sync\n", encoding="utf-8")
            (repo / ".agents" / "scripts" / "__pycache__").mkdir(parents=True)
            same_f = repo / ".agents" / "scripts" / "same_script.py"
            diff_f = repo / ".agents" / "scripts" / "modified_script.py"
            same_f.write_text("print('exact head')\n", encoding="utf-8")
            diff_f.write_text("print('v1 head')\n", encoding="utf-8")

            subprocess.run(["git", "-C", str(repo), "init"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.email", "test@example.com"], check=True)
            subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test"], check=True)
            subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
            subprocess.run(["git", "-C", str(repo), "commit", "-m", "init"], check=True, capture_output=True)

            # Simulate Google Drive rename conflicts:
            # 1) same_script.py -> same_script (1).py (identical to HEAD -> must auto-restore & delete (1))
            same_conflict = repo / ".agents" / "scripts" / "same_script (1).py"
            same_f.rename(same_conflict)
            # 2) modified_script.py -> modified_script (1).py with local edits -> must NOT delete (1)!
            diff_conflict = repo / ".agents" / "scripts" / "modified_script (1).py"
            diff_f.unlink()
            diff_conflict.write_text("print('uncommitted local edit')\n", encoding="utf-8")
            # 3) __pycache__ conflict .pyc -> must delete
            bad_pyc = repo / ".agents" / "scripts" / "__pycache__" / "same_script (1).cpython-312.pyc"
            bad_pyc.write_bytes(b"\x00\x01")

            proc = subprocess.run(
                ["node", str(env_doc), "heal-git", "--workspace", str(repo), "--json"],
                check=True,
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            res = json.loads(proc.stdout)
            self.assertTrue(res["ok"])
            self.assertEqual(res["restoredWorktreeFiles"], 1)
            self.assertTrue(same_f.is_file())
            self.assertFalse(same_conflict.exists())
            self.assertFalse(bad_pyc.exists())
            # Hash-mismatch conflict MUST be preserved safely with a warning
            self.assertTrue(diff_conflict.is_file())
            self.assertTrue(any("Worktree conflict hash differs" in w for w in res["warnings"]), res["warnings"])

            # Verify verify_all_projects.py hydration timeout recovery path
            vap = _load_module("verify_all_597", REPO_ROOT / "07_QA_Dept" / "scripts" / "verify_all_projects.py")
            calls: list[tuple[list[str], int]] = []

            def fake_run_git(cwd: Path, args: list[str], retries: int = 1, timeout_sec: int = 15):
                calls.append((args, timeout_sec))
                if args == ["status", "--porcelain"] and len(calls) == 1:
                    return -1, "", "git timed out after 15s"
                return 0, "", ""

            orig_run_git = vap.run_git
            orig_refresh = vap.refresh_git_index_on_hydration_timeout
            try:
                vap.run_git = fake_run_git
                vap.refresh_git_index_on_hydration_timeout = lambda cwd, timeout_sec=60: True
                rec, crit, warn = vap._audit_single_project(("antigravity", "demo", repo))
                self.assertEqual(crit, [])
                self.assertEqual(warn, [])
                self.assertEqual(rec["issues"], [])
                self.assertGreaterEqual(len(calls), 3)
            finally:
                vap.run_git = orig_run_git
                vap.refresh_git_index_on_hydration_timeout = orig_refresh

    def test_03_p4_prepare_audio_glossary_clamp_and_transcribe_retry(self) -> None:
        pa = _load_module(
            "prepare_audio_597",
            REPO_ROOT / ".agents" / "skills" / "audio-meeting-minutes" / "scripts" / "prepare_audio.py",
        )
        with tempfile.TemporaryDirectory() as td:
            t = Path(td)
            gl = t / "glossary.txt"
            lines = ["# comment", "飯田市, 南信州", "飯田市"] + [f"専門用語_{i}" for i in range(1005)]
            gl.write_text("\n".join(lines) + "\n", encoding="utf-8")
            terms, truncated = pa.load_glossary_terms(gl)
            self.assertTrue(truncated)
            self.assertEqual(len(terms), 1000)
            self.assertEqual(terms[0], "飯田市")
            self.assertEqual(terms[1], "南信州")

            payload = pa.build_transcribe_request_payload(b"mp3bytes", glossary_terms=terms[:3], diarization=True)
            acfg = payload["generationConfig"]["audioTranscriptionConfig"]
            self.assertEqual(acfg["mode"], "VERBATIM")
            self.assertTrue(acfg["wordTimestamp"])
            self.assertTrue(acfg["diarization"])
            self.assertEqual(acfg["customVocabulary"], ["飯田市", "南信州", "専門用語_0"])

            # Simulate attempt 1 returning empty candidates (GenerateContent empty summary) and attempt 2 succeeding
            chunk_mp3 = t / "chunk_001.mp3"
            chunk_mp3.write_bytes(b"FAKE_MP3")
            responses = [
                json.dumps({"candidates": []}),
                json.dumps(
                    {
                        "candidates": [
                            {
                                "content": {
                                    "parts": [
                                        {
                                            "audioTranscription": {
                                                "text": "飯田市の会議を開始します。",
                                                "speakerLabel": "speaker_1",
                                                "languageCode": "ja-JP",
                                                "startOffset": "2.5s",
                                                "endOffset": "5.0s",
                                                "words": [
                                                    {"word": "飯田市", "startOffset": "2.5s", "endOffset": "3.1s"}
                                                ],
                                            }
                                        }
                                    ]
                                }
                            }
                        ]
                    }
                ),
            ]
            call_idx = {"n": 0}

            class _FakeResp:
                def __init__(self, body_s: str) -> None:
                    self._b = body_s.encode("utf-8")

                def read(self) -> bytes:
                    return self._b

                def __enter__(self):
                    return self

                def __exit__(self, *exc):
                    return False

            def fake_opener(req, timeout=30):
                idx = call_idx["n"]
                call_idx["n"] += 1
                return _FakeResp(responses[idx])

            tr_out = pa.transcribe_chunk_with_retry(
                chunk_mp3,
                api_key="fake-key",
                glossary_terms=["飯田市"],
                chunk_actual_start_sec=60.0,
                chunk_duration_sec=300.0,
                base_backoff_sec=0.01,
                opener=fake_opener,
            )
            self.assertEqual(tr_out["attempts"], 2)
            self.assertIn("飯田市", tr_out["transcript_text"])
            self.assertEqual(tr_out["words"][0]["meeting_timestamp"], "01:02")

    def test_04_p5_verify_deliverables_decision2_zero_output_token_preflight(self) -> None:
        vd = _load_module("verify_deliv_597", REPO_ROOT / "07_QA_Dept" / "scripts" / "verify_deliverables.py")
        gd = _load_module("gemini_decision_597", REPO_ROOT / ".agents" / "scripts" / "gemini_decision.py")
        import base64

        with tempfile.TemporaryDirectory() as td:
            img = Path(td) / "mock_slide.png"
            img.write_bytes(base64.b64decode(gd.make_solid_png_base64(16, 16, (200, 40, 40))))

            def fake_bad_caller(*, api_key, model, input_data, questions, timeout_sec=30.0, endpoint=""):
                for qk, qspec in questions.items():
                    self.assertEqual(qspec.get("type"), "noul", qk)
                    self.assertIn("instructions", qspec, qk)
                    self.assertNotIn("question", qspec, qk)
                return (
                    {
                        "answers": {
                            "cheap_handdrawn_svg_look": {"noul": 0.91},
                            "cramped_edge_push_layout": {"noul": 0.12},
                            "excessive_visual_clutter": {"noul": 0.08},
                        },
                        "usage": {"total_output_tokens": 0},
                    },
                    185.0,
                )

            rep_w, errs_w, warns_w = vd.run_decision_preflight(
                [str(img)],
                threshold=0.70,
                strict_errors=False,
                decision_caller=fake_bad_caller,
                api_key_override="fake",
            )
            self.assertEqual(rep_w["evaluated_count"], 1)
            self.assertEqual(errs_w, [])
            self.assertEqual(len(warns_w), 1)
            self.assertIn("cheap_handdrawn_svg_look=0.91", warns_w[0])

            _, errs_s, warns_s = vd.run_decision_preflight(
                [str(img)],
                threshold=0.70,
                strict_errors=True,
                decision_caller=fake_bad_caller,
                api_key_override="fake",
            )
            self.assertEqual(len(errs_s), 1)
            self.assertEqual(warns_s, [])


class TestDesignSystemUpgrade598(unittest.TestCase):
    def test_01_verify_layout_geometry_web_widows_inline_svg_lockup_and_contrast(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            bad_web = d / "bad_web.html"
            bad_web.write_text(
                "<!doctype html><html><head><meta charset='utf-8'><style>"
                "body{margin:0;background:#ffffff;color:#0f172a;font-family:'Yu Gothic','Meiryo',sans-serif;}"
                ".wrap{padding:40px 48px;max-width:960px;}"
                ".hero-lockup{display:flex;flex-direction:column;align-items:flex-start;}"
                ".crush-h1{font-size:44px;font-weight:900;font-feature-settings:'palt' 1;letter-spacing:-0.05em;margin:8px 0 0 14px;}"
                ".protrude{margin-left:-16px;font-size:16px;}"
                ".widow-p{width:225px;font-size:15px;line-height:1.7;}"
                ".low-c{color:#cbd5e1;font-size:15px;}"
                "</style></head><body><div class='wrap'>"
                "<div class='hero-lockup' data-lockup='left'>"
                "<div class='brand-mark' style='width:140px;height:32px;background:#0f172a;'></div>"
                "<h1 class='crush-h1'>地域未来を拓く革新デザイン基盤</h1>"
                "</div>"
                "<p class='protrude'>左端から不自然に突き出した見出しコピー</p>"
                "<p class='widow-p'>プロ品質の組版と余白設計を全画面で保証しま<br>せん。</p>"
                "<div class='telop-box' style='width:210px;font-size:15px;'>品質検査を全自動で実行します。</div>"
                "<p class='low-c'>薄すぎて読めない低コントラスト本文テキストです。</p>"
                "<svg width='240' height='160' viewBox='0 0 240 160'>"
                "<rect x='10' y='20' width='200' height='120' fill='#fde68a'/>"
                "<circle cx='70' cy='70' r='28' fill='#fca5a5'/>"
                "<ellipse cx='150' cy='80' rx='30' ry='20' fill='#93c5fd'/>"
                "<polygon points='40,130 90,60 140,130' fill='#86efac'/>"
                "<path d='M20,140 Q120,90 220,140' stroke='#1e293b' fill='none'/>"
                "</svg>"
                "</div></body></html>\n",
                encoding="utf-8",
            )
            # Construct exact 1-char widow dynamically using measured character width independent of <br>
            bad_web_txt = bad_web.read_text(encoding="utf-8").replace(
                "<p class='widow-p'>プロ品質の組版と余白設計を全画面で保証しま<br>せん。</p>",
                "<p style='width:242px;font-size:16px;line-height:1.7;letter-spacing:0;'>地域密着のデザイン品質を全画面で徹底す。</p>",
            )
            bad_web.write_text(bad_web_txt, encoding="utf-8")

            proc_bad = subprocess.run(
                [sys.executable, str(VERIFY_GEOM), "--input", str(bad_web), "--mode", "web"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            rep_bad = json.loads(proc_bad.stdout)
            if any("Headless Edge/Chrome not found" in w for w in rep_bad.get("warnings", [])):
                self.skipTest("Headless browser unavailable")
            self.assertEqual(rep_bad["status"], "FAIL")
            errs = rep_bad["errors"]
            self.assertTrue(any("hand-drawn inline SVG illustration" in e for e in errs), errs)
            self.assertTrue(any("Japanese typography crush" in e for e in errs), errs)
            self.assertTrue(any("left-axis mismatch" in e for e in errs), errs)
            self.assertTrue(any("negative margin-left protrusion" in e for e in errs), errs)
            self.assertTrue(any("WCAG AA contrast violation" in e for e in errs), errs)
            self.assertTrue(any("Web 1-char widow line" in e for e in errs), errs)

            good_web = d / "good_web.html"
            good_web.write_text(
                "<!doctype html><html><head><meta charset='utf-8'><style>"
                "body{margin:0;background:#ffffff;color:#0f172a;font-family:'Yu Gothic','Meiryo',sans-serif;}"
                "header{padding:20px 32px;display:flex;align-items:center;justify-content:space-between;}"
                "main{padding:48px 32px;max-width:880px;}"
                ".hero-lockup{display:flex;flex-direction:column;align-items:flex-start;}"
                "h1{font-size:36px;font-weight:800;letter-spacing:0.02em;margin:12px 0 16px 0;line-height:1.3;}"
                "p{font-size:16px;line-height:1.8;max-width:560px;margin:0 0 20px 0;color:#1e293b;}"
                "</style></head><body>"
                "<header>"
                "<svg class='site-logo' width='140' height='36' viewBox='0 0 140 36'>"
                "<rect x='0' y='4' width='28' height='28' fill='#0f172a'/>"
                "<circle cx='14' cy='18' r='8' fill='#ffffff'/>"
                "<rect x='36' y='10' width='90' height='16' fill='#0f172a'/>"
                "<polygon points='130,10 140,18 130,26' fill='#1d4ed8'/>"
                "<line x1='36' y1='30' x2='126' y2='30' stroke='#1d4ed8'/>"
                "</svg>"
                "<svg width='20' height='20' viewBox='0 0 20 20'>"
                "<circle cx='8' cy='8' r='6' stroke='#0f172a' fill='none'/>"
                "<line x1='13' y1='13' x2='18' y2='18' stroke='#0f172a'/>"
                "</svg>"
                "</header>"
                "<main>"
                "<div class='hero-lockup' data-lockup='sync-width'>"
                "<div style='width:280px;height:28px;background:#0f172a;'></div>"
                "<div style='width:280px;font-size:18px;font-weight:700;margin-top:8px;'>精密な基準軸同期コピー</div>"
                "</div>"
                "<h1>明快な階層構造と十分な余白設計</h1>"
                "<p>公式ロゴ原本と極小アイコンのみを許可し、高コントラストで読みやすい本文組版を実現しています。</p>"
                "</main></body></html>\n",
                encoding="utf-8",
            )
            proc_good = subprocess.run(
                [sys.executable, str(VERIFY_GEOM), "--input", str(good_web), "--mode", "web"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            rep_good = json.loads(proc_good.stdout)
            self.assertEqual(rep_good["status"], "PASS", rep_good["errors"])
            dm = rep_good["measurements"][0].get("designMetrics", {})
            self.assertGreater(dm.get("whitespaceRatio", 0), 0.3)

            standalone_svg = d / "diagram_ok.svg"
            standalone_svg.write_text(
                "<svg xmlns='http://www.w3.org/2000/svg' width='640' height='360' viewBox='0 0 640 360'>"
                "<rect x='30' y='30' width='220' height='120' fill='#e5e7eb' stroke='#1b365d'/>"
                "<rect x='340' y='30' width='220' height='120' fill='#e5e7eb' stroke='#1b365d'/>"
                "<circle cx='140' cy='250' r='45' fill='#03af7a'/>"
                "<polygon points='420,210 490,290 350,290' fill='#d97706'/>"
                "<line x1='250' y1='90' x2='340' y2='90' stroke='#111827' stroke-width='2'/>"
                "<text x='60' y='95' font-size='16' fill='#111827'>現行構成</text>"
                "<text x='370' y='95' font-size='16' fill='#111827'>改善構成</text>"
                "</svg>\n",
                encoding="utf-8",
            )
            proc_diag = subprocess.run(
                [sys.executable, str(VERIFY_GEOM), "--input", str(standalone_svg), "--mode", "diagram"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            rep_diag = json.loads(proc_diag.stdout)
            self.assertEqual(rep_diag["status"], "PASS", rep_diag["errors"])

    def test_02_design_radar_compare_and_export_design_md(self) -> None:
        radar_py = REPO_ROOT / ".agents" / "scripts" / "design_radar.py"
        mod = _load_module("design_radar_598", radar_py)
        if not mod.find_headless_browser():
            self.skipTest("Headless browser unavailable")

        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            ref_html = d / "ref.html"
            ref_html.write_text(
                "<!doctype html><html><head><meta charset='utf-8'><style>"
                "body{margin:0;background:#F6F4EF;color:#141413;font-family:'Shippori Mincho','Yu Mincho',serif;}"
                "header{padding:28px 64px;}.logo{width:168px;height:32px;background:#141413;}"
                "section{padding:96px 64px;display:grid;grid-template-columns:7fr 5fr;gap:48px;}"
                "h1{font-size:80px;line-height:1.05;letter-spacing:-0.02em;margin:0;}"
                "p{font-size:16px;line-height:1.8;font-family:'Noto Sans JP',sans-serif;}"
                ".panel{border-top:1px solid #141413;border-radius:0;padding:24px 0;}"
                "</style></head><body>"
                "<header><div class='logo'></div></header>"
                "<section><div><h1>静寂と緊張の空間美</h1></div>"
                "<div class='panel'><p>余白率とジャンプ率を実測して本家の品格を再現するための基準ページです。</p></div>"
                "</section></body></html>\n",
                encoding="utf-8",
            )
            tgt_good = d / "tgt_good.html"
            tgt_good.write_text(ref_html.read_text(encoding="utf-8"), encoding="utf-8")

            tgt_bad = d / "tgt_bad.html"
            tgt_bad.write_text(
                "<!doctype html><html><head><meta charset='utf-8'><style>"
                "body{margin:0;background:#ffffff;color:#222222;font-family:sans-serif;}"
                "h1{font-size:22px;margin:16px;}"
                "p{font-size:16px;}"
                ".grid{display:flex;gap:12px;padding:16px;}"
                ".card{width:260px;height:140px;border:2px solid #cbd5e1;border-radius:16px;background:#f8fafc;padding:16px;}"
                "</style></head><body>"
                "<h1>小さく平坦な見出し</h1>"
                "<div class='grid'>"
                "<div class='card'><p>丸角カード1の本文テキストです。</p></div>"
                "<div class='card'><p>丸角カード2の本文テキストです。</p></div>"
                "<div class='card'><p>丸角カード3の本文テキストです。</p></div>"
                "</div></body></html>\n",
                encoding="utf-8",
            )

            out_cmp_dir = d / "cmp_good"
            proc_cmp_ok = subprocess.run(
                [
                    sys.executable,
                    str(radar_py),
                    "compare",
                    "--ref",
                    str(ref_html),
                    "--target",
                    str(tgt_good),
                    "--out-dir",
                    str(out_cmp_dir),
                    "--json",
                    "--strict",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc_cmp_ok.returncode, 0, proc_cmp_ok.stderr)
            cmp_ok = json.loads(proc_cmp_ok.stdout)
            self.assertEqual(cmp_ok["verdict"], "PASS", cmp_ok)
            self.assertTrue((out_cmp_dir / "ref_1440x900.png").is_file())
            self.assertTrue((out_cmp_dir / "target_1440x900.png").is_file())

            proc_cmp_bad = subprocess.run(
                [
                    sys.executable,
                    str(radar_py),
                    "compare",
                    "--ref",
                    str(ref_html),
                    "--target",
                    str(tgt_bad),
                    "--json",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            cmp_bad = json.loads(proc_cmp_bad.stdout)
            self.assertEqual(cmp_bad["verdict"], "FAIL", cmp_bad)
            self.assertTrue(any("Jump ratio collapsed" in f for f in cmp_bad["failures"]), cmp_bad["failures"])
            self.assertTrue(any("Anti-Box parity regression" in f for f in cmp_bad["failures"]), cmp_bad["failures"])

            out_md = d / "DESIGN.md"
            out_spec = d / "design_spec.json"
            proc_ex = subprocess.run(
                [
                    sys.executable,
                    str(radar_py),
                    "export-design-md",
                    "--source",
                    str(ref_html),
                    "--lane",
                    "editorial",
                    "--title",
                    "Test Brand Showcase",
                    "--out",
                    str(out_md),
                    "--spec-out",
                    str(out_spec),
                    "--strict",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc_ex.returncode, 0, proc_ex.stderr)
            self.assertTrue(out_md.is_file())
            self.assertTrue(out_spec.is_file())
            md_txt = out_md.read_text(encoding="utf-8")
            spec_json = json.loads(out_spec.read_text(encoding="utf-8"))
            self.assertIn("# DESIGN.md — Test Brand Showcase", md_txt)
            self.assertIn("Japanese Lockup Rules", md_txt)
            self.assertEqual(spec_json["tokens"]["typography"]["hero_size_px"], 80)
            self.assertTrue(spec_json["guardrails"]["forbid_handdrawn_inline_svg"])

    def test_03_plugin_profile_ttl_governance_and_fail_closed_expiry(self) -> None:
        vo = _load_module("verify_org_598", REPO_ROOT / "07_QA_Dept" / "scripts" / "verify_org.py")
        with tempfile.TemporaryDirectory() as td:
            st_file = Path(td) / "fleet_local_state.json"
            # 1) Missing file -> core
            self.assertEqual(vo.resolve_active_plugin_profile(st_file)["profile"], "core")

            # 2) Valid future TTL -> design
            st_file.write_text(
                json.dumps({"pluginProfile": "design", "pluginProfileExpiresAt": "2099-01-01T00:00:00Z"}),
                encoding="utf-8",
            )
            self.assertEqual(vo.resolve_active_plugin_profile(st_file)["profile"], "design")

            # 3) Expired TTL -> fail-closed back to core
            st_file.write_text(
                json.dumps({"pluginProfile": "design", "pluginProfileExpiresAt": "2020-01-01T00:00:00Z"}),
                encoding="utf-8",
            )
            self.assertEqual(vo.resolve_active_plugin_profile(st_file)["profile"], "core")

            # 4) Corrupt JSON -> fail-closed back to core
            st_file.write_text("{broken json", encoding="utf-8")
            self.assertEqual(vo.resolve_active_plugin_profile(st_file)["profile"], "core")


class TestEvo599HarnessLearningAndNodes(unittest.TestCase):
    def test_01_upstream_radar_external_4pillars_and_compact_digest(self) -> None:
        radar = _load_module("upstream_radar_599", UPSTREAM_RADAR)
        atom_xml = (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<feed xmlns="http://www.w3.org/2005/Atom">'
            '<entry><id>tag:github.com,2008:grok1</id><title>feat(acp): plan-search-build permission hook</title>'
            '<link rel="alternate" href="https://github.com/xai-org/grok-build/commit/abc123"/>'
            '<updated>2026-12-23T00:00:00Z</updated><content>Rust agent harness update</content></entry>'
            '<entry><id>tag:github.com,2008:grok2</id><title>chore: bump lockfile</title>'
            '<link rel="alternate" href="https://github.com/xai-org/grok-build/commit/def456"/></entry>'
            '</feed>'
        )
        grok_items = radar.parse_external_learning_feed(
            atom_xml,
            "xai_grok_build",
            radar.EXTERNAL_LEARNING_FEEDS["xai_grok_build"],
        )
        self.assertEqual(len(grok_items), 1)
        self.assertEqual(grok_items[0]["pillar"], "harness")
        self.assertIn("coo-orchestrator", grok_items[0]["matched_skills"])

        # Signal-filtered general blog: pelicans filtered out, agent harness article kept
        blog_rss = (
            '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
            '<item><title>Birdwatching notes in December</title><link>https://example.com/birds</link><description>Pelicans by the bay</description></item>'
            '<item><title>Agent Harness Engineering and Error Analysis</title><link>https://example.com/harness</link><description>Deterministic eval loops for coding agents</description></item>'
            '</channel></rss>'
        )
        hamel_items = radar.parse_external_learning_feed(
            blog_rss,
            "hamel_husain",
            radar.EXTERNAL_LEARNING_FEEDS["hamel_husain"],
        )
        self.assertEqual(len(hamel_items), 1)
        self.assertEqual(hamel_items[0]["pillar"], "accuracy_eval")
        self.assertEqual(hamel_items[0]["link"], "https://example.com/harness")

        # Pillar 5 (creative_craft): keeps shader/VFX/3DCG/animation craft items, drops job/freebie noise,
        # and does NOT pollute non-creative_craft signal filters (e.g., hamel_husain).
        craft_rss = (
            '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
            '<item><title>Blender Jobs for December 26, 2026</title><link>https://example.com/jobs</link><description>Shader artist hiring</description></item>'
            '<item><title>Free Model Download: Airport Tractor</title><link>https://example.com/free</link><description>Free 3D asset</description></item>'
            '<item><title>Real Curvature in Blender Eevee (Geometry Nodes)</title><link>https://example.com/curv</link><description>Procedural shader mask in Eevee</description></item>'
            '</channel></rss>'
        )
        bn_items = radar.parse_external_learning_feed(
            craft_rss,
            "blendernation",
            radar.EXTERNAL_LEARNING_FEEDS["blendernation"],
        )
        self.assertEqual(len(bn_items), 1)
        self.assertEqual(bn_items[0]["pillar"], "creative_craft")
        self.assertEqual(bn_items[0]["link"], "https://example.com/curv")

        # Verify creative_craft regex stays isolated from accuracy_eval blogs
        shader_on_eval_rss = (
            '<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel>'
            '<item><title>Anime Sakuga Study: Camera Work</title><link>https://example.com/sakuga</link><description>2D hand-drawn VFX breakdown</description></item>'
            '</channel></rss>'
        )
        self.assertEqual(
            len(radar.parse_external_learning_feed(shader_on_eval_rss, "hamel_husain", radar.EXTERNAL_LEARNING_FEEDS["hamel_husain"])),
            0,
        )
        self.assertEqual(
            len(radar.parse_external_learning_feed(shader_on_eval_rss, "sakugablog", radar.EXTERNAL_LEARNING_FEEDS["sakugablog"])),
            1,
        )

    def test_02_design_radar_audit_craft_deterministic_gate(self) -> None:
        radar_py = REPO_ROOT / ".agents" / "scripts" / "design_radar.py"
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            bad_html = d / "slop.html"
            bad_html.write_text(
                "<!doctype html><html><head><style>"
                ".btn { transition: all 0.9s ease-in-out; outline: none; "
                "background: linear-gradient(135deg, #8b5cf6, #06b6d4); }"
                "</style></head><body>"
                "<h1>Unleash the power of AI</h1><p>Elevate your workflow with seamless integration.</p>"
                "</body></html>\n",
                encoding="utf-8",
            )
            proc_bad = subprocess.run(
                [sys.executable, str(radar_py), "audit-craft", str(bad_html), "--json", "--strict"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertNotEqual(proc_bad.returncode, 0)
            rep_bad = json.loads(proc_bad.stdout)
            self.assertEqual(rep_bad["verdict"], "FAIL")
            bad_rules = {e["rule"] for e in rep_bad["errors"]}
            self.assertIn("no_transition_all", bad_rules)
            self.assertIn("focus_visible_accessibility", bad_rules)
            self.assertIn("anti_slop_palette", bad_rules)
            self.assertIn("anti_slop_copy", bad_rules)

            good_html = d / "clean.html"
            good_html.write_text(
                "<!doctype html><html><head><style>"
                ".hero { min-height: 100svh; background: #101214; color: #F5F3EE; }"
                ".btn { transition: transform 180ms cubic-bezier(0.16, 1, 0.3, 1), opacity 180ms ease-out; }"
                ".btn:focus-visible { outline: 2px solid #00A273; outline-offset: 2px; }"
                ".kpi { font-variant-numeric: tabular-nums; }"
                "@media (prefers-reduced-motion: reduce) { .btn { transition: none; } }"
                "</style></head><body>"
                "<section class='hero'><h1>南信州の光回線10G</h1><div class='kpi'>99.98%</div>"
                "<button class='btn'>料金を試算する</button></section>"
                "</body></html>\n",
                encoding="utf-8",
            )
            proc_good = subprocess.run(
                [sys.executable, str(radar_py), "audit-craft", str(good_html), "--json", "--strict"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc_good.returncode, 0, proc_good.stderr)
            rep_good = json.loads(proc_good.stdout)
            self.assertEqual(rep_good["verdict"], "PASS")
            self.assertEqual(rep_good["errors_count"], 0)
            self.assertEqual(rep_good["warnings_count"], 0)

    def test_03_blender_inspect_node_trees_catalog_and_verify(self) -> None:
        node_script = REPO_ROOT / ".agents" / "skills" / "blender" / "scripts" / "inspect_node_trees.py"
        mod = _load_module("inspect_node_trees_599", node_script)
        if not mod.find_blender_binary():
            self.skipTest("Blender 5.x binary not installed")

        # 1) Catalog introspection on Geometry Nodes
        proc_cat = subprocess.run(
            [sys.executable, str(node_script), "catalog", "--domain", "geometry", "--search", "StoreNamedAttribute", "--json"],
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        self.assertEqual(proc_cat.returncode, 0, proc_cat.stderr)
        cat_data = json.loads(proc_cat.stdout)
        self.assertEqual(cat_data["status"], "PASS")
        self.assertTrue(any(n["bl_idname"] == "GeometryNodeStoreNamedAttribute" for n in cat_data["nodes"]))

        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            good_py = d / "good_nodes.py"
            good_py.write_text(
                "import bpy\n"
                "ng = bpy.data.node_groups.new('CleanProcGeo', 'GeometryNodeTree')\n"
                "ng.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')\n"
                "ng.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')\n"
                "n_in = ng.nodes.new('NodeGroupInput')\n"
                "n_store = ng.nodes.new('GeometryNodeStoreNamedAttribute')\n"
                "n_store.inputs['Name'].default_value = 'jin_mask'\n"
                "n_read = ng.nodes.new('GeometryNodeInputNamedAttribute')\n"
                "n_read.inputs['Name'].default_value = 'jin_mask'\n"
                "n_set = ng.nodes.new('GeometryNodeSetPosition')\n"
                "n_out = ng.nodes.new('NodeGroupOutput')\n"
                "ng.links.new(n_in.outputs['Geometry'], n_store.inputs['Geometry'])\n"
                "ng.links.new(n_store.outputs['Geometry'], n_set.inputs['Geometry'])\n"
                "ng.links.new(n_read.outputs[0], n_set.inputs['Selection'])\n"
                "ng.links.new(n_set.outputs['Geometry'], n_out.inputs['Geometry'])\n",
                encoding="utf-8",
            )
            proc_ok = subprocess.run(
                [sys.executable, str(node_script), "verify", str(good_py), "--strict", "--strict-attrs"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc_ok.returncode, 0, proc_ok.stdout + proc_ok.stderr)
            self.assertTrue(proc_ok.stdout.strip().startswith("PASS:"))

            bad_py = d / "bad_nodes.py"
            bad_py.write_text(
                "import bpy\n"
                "ng = bpy.data.node_groups.new('BrokenProcGeo', 'GeometryNodeTree')\n"
                "ng.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')\n"
                "n_read = ng.nodes.new('GeometryNodeInputNamedAttribute')\n"
                "n_read.inputs['Name'].default_value = 'typo_missing_attr'\n"
                "n_out = ng.nodes.new('NodeGroupOutput')\n",
                encoding="utf-8",
            )
            proc_fail = subprocess.run(
                [sys.executable, str(node_script), "verify", str(bad_py), "--strict", "--strict-attrs", "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertNotEqual(proc_fail.returncode, 0)
            fail_data = json.loads(proc_fail.stdout)
            self.assertEqual(fail_data["status"], "FAIL")
            self.assertTrue(any("0 incoming links" in e for e in fail_data["errors"]), fail_data["errors"])
            self.assertTrue(any("typo_missing_attr" in e for e in fail_data["errors"]), fail_data["errors"])


class TestEvo600SelfEvolutionHardening(unittest.TestCase):
    def test_01_mine_trajectories_new_skill_grace_and_script_hit(self) -> None:
        mod = _load_module("mine_trajectories_600", MINE_TRAJ)
        lines = [
            json.dumps({
                "type": "PLANNER_RESPONSE",
                "model": "gemini-4-carbon-high",
                "tool_calls": [
                    {
                        "name": "run_command",
                        "args": {"CommandLine": "python .agents/skills/elevenlabs/scripts/elevenlabs_cli.py doctor"},
                    }
                ],
            }),
            json.dumps({"type": "GENERIC", "status": "DONE", "content": "Command exited with code 0.\n"}),
        ]
        res = mod.process_transcript_lines(lines, {"elevenlabs", "blender"}, is_recent=True)
        self.assertIn("elevenlabs", res["convo_skills"])

        with tempfile.TemporaryDirectory() as td:
            fake_repo = Path(td)
            sk_dir = fake_repo / ".agents" / "skills" / "brand-new-skill"
            sk_dir.mkdir(parents=True)
            (sk_dir / "SKILL.md").write_text("---\nname: brand-new-skill\ndescription: test\n---\n", encoding="utf-8")
            self.assertTrue(mod.is_newly_added_skill(fake_repo, "brand-new-skill", grace_days=14))

    def test_02_verify_deliverables_residue_pdf_annot_and_loop(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            (d / "clean.md").write_text("# Clean Doc\n", encoding="utf-8")
            (d / "unfinished.mp4").write_bytes(b"")
            (d / "~$draft.docx").write_bytes(b"temp")
            pdf_no_ap = d / "missing_ap.pdf"
            pdf_no_ap.write_bytes(
                b"%PDF-1.4\n1 0 obj\n<< /Type /Annot /Subtype /Line /Rect [10 20 200 22] >>\nendobj\n"
                b"2 0 obj\n<< /Type /Annot /Subtype /Line /Rect [0 0 0 0] >>\nendobj\n%%EOF\n"
            )
            proc = subprocess.run(
                [sys.executable, str(VERIFY_DELIV), str(d), "--strict-pdf-annots", "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertNotEqual(proc.returncode, 0)
            rep = json.loads(proc.stdout)
            self.assertEqual(rep["status"], "FAIL")
            self.assertTrue(any("0-byte empty/incomplete" in e for e in rep["errors"]), rep["errors"])
            self.assertTrue(any("temporary artifact residue" in e for e in rep["errors"]), rep["errors"])
            self.assertTrue(any("missing /AP appearance stream (/Line x1)" in e for e in rep["errors"]), rep["errors"])

            ffmpeg_bin = shutil.which("ffmpeg")
            if ffmpeg_bin:
                from PIL import Image

                loop_dir = d / "loops"
                loop_dir.mkdir()
                seq = d / "lseq"
                seq.mkdir()
                Image.new("RGB", (64, 64), (20, 40, 60)).save(seq / "f_00.png")
                Image.new("RGB", (64, 64), (100, 140, 180)).save(seq / "f_01.png")
                Image.new("RGB", (64, 64), (20, 40, 60)).save(seq / "f_02.png")
                good_mp4 = loop_dir / "seamless.mov"
                subprocess.run(
                    [ffmpeg_bin, "-y", "-v", "error", "-framerate", "10", "-i", str(seq / "f_%02d.png"), "-c:v", "png", str(good_mp4)],
                    check=True,
                    timeout=20,
                )
                proc_loop_ok = subprocess.run(
                    [sys.executable, str(VERIFY_DELIV), str(good_mp4), "--check-loop", "--json"],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                )
                self.assertEqual(proc_loop_ok.returncode, 0, proc_loop_ok.stdout)

                Image.new("RGB", (64, 64), (220, 30, 30)).save(seq / "f_02.png")
                bad_mp4 = loop_dir / "broken_loop.mov"
                subprocess.run(
                    [ffmpeg_bin, "-y", "-v", "error", "-framerate", "10", "-i", str(seq / "f_%02d.png"), "-c:v", "png", str(bad_mp4)],
                    check=True,
                    timeout=20,
                )
                proc_loop_ng = subprocess.run(
                    [sys.executable, str(VERIFY_DELIV), str(bad_mp4), "--check-loop", "--json"],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                )
                self.assertNotEqual(proc_loop_ng.returncode, 0)
                rep_ng = json.loads(proc_loop_ng.stdout)
                self.assertTrue(any("loop boundary mismatch" in e for e in rep_ng["errors"]), rep_ng["errors"])

    def test_03_verify_layout_geometry_overlay_slider_arrow_collision(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            bad_slider = d / "slider_overlap.html"
            bad_slider.write_text(
                "<!doctype html><html><head><meta charset='utf-8'><style>"
                "body{margin:0;font-family:sans-serif;}"
                ".hero{position:relative;width:100%;height:200px;background:#fff;color:#111;}"
                ".slick-prev{position:absolute;left:10px;top:60px;width:40px;height:40px;background:#000;color:#fff;border:0;}"
                ".copy{padding-top:62px;padding-left:24px;font-size:24px;font-weight:700;}"
                "</style></head><body>"
                "<section class='hero'><button class='slick-prev' aria-label='前へ'>‹</button>"
                "<div class='copy'>料金表示Webサービスのご案内</div></section></body></html>\n",
                encoding="utf-8",
            )
            proc_bad = subprocess.run(
                [sys.executable, str(VERIFY_GEOM), "--input", str(bad_slider), "--mode", "web"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            rep_bad = json.loads(proc_bad.stdout)
            if any("Headless Edge/Chrome not found" in w for w in rep_bad.get("warnings", [])):
                self.skipTest("Headless browser unavailable")
            self.assertEqual(rep_bad["status"], "FAIL")
            self.assertTrue(any("Overlay UI control <button.slick-prev> overlaps text" in e for e in rep_bad["errors"]), rep_bad["errors"])

    def test_04_design_radar_audit_craft_v2_4rules(self) -> None:
        radar_py = REPO_ROOT / ".agents" / "scripts" / "design_radar.py"
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "slop_v2.html"
            p.write_text(
                "<!doctype html><html><head><style>"
                ".card { transition: opacity 370ms ease-out; border-left: 4px solid #00a273; }"
                ".c2 { border-left: 4px solid #00a273; } .c3 { border-left: 4px solid #00a273; }"
                ".enter { animation: fadeIn 300ms ease-in; }"
                "h1 { -webkit-background-clip: text; background-clip: text; }"
                "@media (prefers-reduced-motion: reduce) { .card, .enter { animation: none; transition: none; } }"
                "</style></head><body><h1>Title</h1><img src='hero.jpg' alt='hero'></body></html>\n",
                encoding="utf-8",
            )
            proc = subprocess.run(
                [sys.executable, str(radar_py), "audit-craft", str(p), "--json", "--strict"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertNotEqual(proc.returncode, 0)
            rep = json.loads(proc.stdout)
            err_rules = {e["rule"] for e in rep["errors"]}
            warn_rules = {w["rule"] for w in rep["warnings"]}
            self.assertIn("anti_slop_gradient_text", err_rules)
            self.assertIn("ui_motion_duration_budget", warn_rules)
            self.assertIn("avoid_entry_ease_in", warn_rules)
            self.assertIn("anti_slop_left_accent_stripe", warn_rules)
            self.assertIn("image_cls_dimensions", warn_rules)

    def test_05_blender_inspect_node_trees_disabled_socket_zone_and_named_grid(self) -> None:
        node_script = REPO_ROOT / ".agents" / "skills" / "blender" / "scripts" / "inspect_node_trees.py"
        mod = _load_module("inspect_node_trees_600", node_script)
        if not mod.find_blender_binary():
            self.skipTest("Blender 5.x binary not installed")
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            # 1) Disabled hidden socket + unpaired Repeat Zone + unresolved Named Grid + spoofed 3DGS read without mesh/store -> FAIL
            bad_py = d / "bad_poly_zone_grid.py"
            bad_py.write_text(
                "import bpy\n"
                "ng = bpy.data.node_groups.new('PolyZoneGridFail', 'GeometryNodeTree')\n"
                "ng.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')\n"
                "ng.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')\n"
                "n_in = ng.nodes.new('NodeGroupInput')\n"
                "n_out = ng.nodes.new('NodeGroupOutput')\n"
                "math_n = ng.nodes.new('ShaderNodeMath')\n"
                "math_n.operation = 'SQRT'\n"
                "pos_n = ng.nodes.new('GeometryNodeInputPosition')\n"
                "ng.links.new(pos_n.outputs[0], math_n.inputs[1])\n"
                "rep_in = ng.nodes.new('GeometryNodeRepeatInput')\n"
                "get_grid = ng.nodes.new('GeometryNodeGetNamedGrid')\n"
                "get_grid.inputs['Name'].default_value = 'typo_missing_sdf_grid'\n"
                "fake_3dgs = ng.nodes.new('GeometryNodeInputNamedAttribute')\n"
                "fake_3dgs.inputs['Name'].default_value = 'f_dc_0'\n"
                "set_p = ng.nodes.new('GeometryNodeSetPosition')\n"
                "ng.links.new(n_in.outputs['Geometry'], get_grid.inputs['Volume'])\n"
                "ng.links.new(get_grid.outputs['Volume'], set_p.inputs['Geometry'])\n"
                "ng.links.new(math_n.outputs[0], set_p.inputs['Selection'])\n"
                "ng.links.new(set_p.outputs['Geometry'], n_out.inputs['Geometry'])\n",
                encoding="utf-8",
            )
            proc = subprocess.run(
                [sys.executable, str(node_script), "verify", str(bad_py), "--strict", "--strict-attrs", "--check-3dgs", "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertNotEqual(proc.returncode, 0)
            rep = json.loads(proc.stdout)
            self.assertEqual(rep["status"], "FAIL")
            self.assertTrue(any("Disabled/hidden socket link" in e for e in rep["errors"]), rep["errors"])
            self.assertTrue(any("has no paired output" in e for e in rep["errors"]), rep["errors"])
            self.assertTrue(any("typo_missing_sdf_grid" in e for e in rep["errors"]), rep["errors"])
            self.assertTrue(any("Named Attribute 'f_dc_0'" in e for e in rep["errors"]), rep["errors"])
            self.assertTrue(
                any("3D Gaussian Splatting (--check-3dgs) missing required attributes" in e and "rot_3" in e for e in rep["errors"]),
                rep["errors"],
            )

            # 2) Valid paired Repeat Zone (upstream node feeds rep_in only -> 0 dead_nodes warning) + valid 11-attr 3DGS mesh + helper Sub-NodeGroup -> PASS
            good_py = d / "good_zone_and_3dgs.py"
            good_py.write_text(
                "import bpy\n"
                "mesh = bpy.data.meshes.new('SplatCloud')\n"
                "mesh.from_pydata([(0.0, 0.0, 0.0)], [], [])\n"
                "for a in ('f_dc_0','f_dc_1','f_dc_2','opacity','scale_0','scale_1','scale_2','rot_0','rot_1','rot_2','rot_3'):\n"
                "    mesh.attributes.new(name=a, type='FLOAT', domain='POINT')\n"
                "obj = bpy.data.objects.new('SplatObj', mesh)\n"
                "bpy.context.collection.objects.link(obj)\n"
                "helper = bpy.data.node_groups.new('HelperSubGroup', 'GeometryNodeTree')\n"
                "helper.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')\n"
                "helper.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')\n"
                "h_in = helper.nodes.new('NodeGroupInput')\n"
                "h_out = helper.nodes.new('NodeGroupOutput')\n"
                "helper.links.new(h_in.outputs['Geometry'], h_out.inputs['Geometry'])\n"
                "ng = bpy.data.node_groups.new('ValidZone3DGS', 'GeometryNodeTree')\n"
                "ng.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')\n"
                "ng.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')\n"
                "n_in = ng.nodes.new('NodeGroupInput')\n"
                "n_out = ng.nodes.new('NodeGroupOutput')\n"
                "rep_in = ng.nodes.new('GeometryNodeRepeatInput')\n"
                "rep_out = ng.nodes.new('GeometryNodeRepeatOutput')\n"
                "rep_in.pair_with_output(rep_out)\n"
                "store_g = ng.nodes.new('GeometryNodeStoreNamedGrid')\n"
                "store_g.inputs['Name'].default_value = 'jin_sdf'\n"
                "get_g = ng.nodes.new('GeometryNodeGetNamedGrid')\n"
                "get_g.inputs['Name'].default_value = 'jin_sdf'\n"
                "read_dc = ng.nodes.new('GeometryNodeInputNamedAttribute')\n"
                "read_dc.inputs['Name'].default_value = 'f_dc_0'\n"
                "set_p = ng.nodes.new('GeometryNodeSetPosition')\n"
                "ng.links.new(n_in.outputs['Geometry'], rep_in.inputs['Geometry'])\n"
                "ng.links.new(rep_in.outputs['Geometry'], store_g.inputs['Volume'])\n"
                "ng.links.new(store_g.outputs['Volume'], get_g.inputs['Volume'])\n"
                "ng.links.new(get_g.outputs['Volume'], set_p.inputs['Geometry'])\n"
                "ng.links.new(read_dc.outputs[0], set_p.inputs['Selection'])\n"
                "ng.links.new(set_p.outputs['Geometry'], rep_out.inputs['Geometry'])\n"
                "ng.links.new(rep_out.outputs['Geometry'], n_out.inputs['Geometry'])\n",
                encoding="utf-8",
            )
            proc_good = subprocess.run(
                [sys.executable, str(node_script), "verify", str(good_py), "--strict", "--strict-attrs", "--check-3dgs", "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc_good.returncode, 0, proc_good.stdout + proc_good.stderr)
            rep_good = json.loads(proc_good.stdout)
            self.assertEqual(rep_good["status"], "PASS", rep_good)
            self.assertEqual(rep_good["warnings"], [], rep_good)


class TestEvo604Radar20261229Hardening(unittest.TestCase):
    def test_01_empty_report_and_zero_item_fail_closed_guards(self) -> None:
        verify_all_proj = REPO_ROOT / "07_QA_Dept" / "scripts" / "verify_all_projects.py"
        verify_media = REPO_ROOT / "07_QA_Dept" / "scripts" / "verify_media.py"
        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            empty_deliv = d / "empty_deliverables"
            empty_deliv.mkdir()

            # 1) verify_deliverables on empty folder must FAIL (not silent PASS)
            proc_deliv = subprocess.run(
                [sys.executable, str(VERIFY_DELIV), str(empty_deliv), "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertNotEqual(proc_deliv.returncode, 0)
            rep_deliv = json.loads(proc_deliv.stdout)
            self.assertEqual(rep_deliv["status"], "FAIL")
            self.assertTrue(any("Empty deliverable set" in e for e in rep_deliv["errors"]), rep_deliv)

            # 2) verify_all_projects with 0 projects must FAIL
            empty_git = d / "empty_git_base"
            empty_git.mkdir()
            missing_obs = d / "missing_obsidian"
            proc_proj = subprocess.run(
                [
                    sys.executable, str(verify_all_proj),
                    "--git-base", str(empty_git), "--obsidian", str(missing_obs), "--json",
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertNotEqual(proc_proj.returncode, 0)
            rep_proj = json.loads(proc_proj.stdout)
            self.assertEqual(rep_proj["status"], "FAIL")
            self.assertTrue(any("Empty project audit" in c for c in rep_proj["critical"]), rep_proj)

            # 3) verify_media on 0-byte .mp4 must exit 1 with error
            zero_mp4 = d / "zero.mp4"
            zero_mp4.write_bytes(b"")
            proc_media = subprocess.run(
                [sys.executable, str(verify_media), str(zero_mp4)],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertNotEqual(proc_media.returncode, 0)
            rep_media = json.loads(proc_media.stdout)
            self.assertIn("Empty media file", rep_media[0].get("error", ""))

            # 4) verify_layout_geometry on empty file & blank HTML must FAIL
            empty_html = d / "empty.html"
            empty_html.write_text("   \n", encoding="utf-8")
            proc_empty_g = subprocess.run(
                [sys.executable, str(VERIFY_GEOM), "--input", str(empty_html), "--mode", "web"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertNotEqual(proc_empty_g.returncode, 0)
            self.assertEqual(json.loads(proc_empty_g.stdout)["status"], "FAIL")

            blank_dom = d / "blank_dom.html"
            blank_dom.write_text("<!doctype html><html><body><div></div></body></html>\n", encoding="utf-8")
            proc_blank_g = subprocess.run(
                [sys.executable, str(VERIFY_GEOM), "--input", str(blank_dom), "--mode", "web"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            rep_blank_g = json.loads(proc_blank_g.stdout)
            if not any("Headless Edge/Chrome not found" in w for w in rep_blank_g.get("warnings", [])):
                self.assertEqual(rep_blank_g["status"], "FAIL", rep_blank_g)
                self.assertTrue(any("Empty rendered document" in e for e in rep_blank_g["errors"]), rep_blank_g)

    def test_02_verify_layout_geometry_375px_inset_banner_arrow_overlap(self) -> None:
        from PIL import Image

        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            Image.new("RGB", (600, 220), (30, 80, 140)).save(d / "banner.png")
            Image.new("RGB", (1200, 480), (20, 30, 40)).save(d / "hero_bg.png")

            # Bad at 375px only: at >=385px margin-left is 56px (clear of 42px arrow), at <=380px margin-left shrinks to 25px -> 17px overlap!
            bad_375 = d / "banner_overlap_375.html"
            bad_375.write_text(
                "<!doctype html><html><head><meta charset='utf-8'><style>"
                "body{margin:0;background:#fff;color:#111;font-family:sans-serif;}"
                ".slider{position:relative;width:100%;padding:20px 0;}"
                ".slick-prev{position:absolute;left:6px;top:60px;width:36px;height:36px;background:#111;color:#fff;border:0;z-index:5;}"
                ".promo-banner{display:block;margin:0 56px;height:140px;}"
                ".promo-banner img{width:100%;height:100%;object-fit:cover;display:block;}"
                "@media (max-width: 380px){ .promo-banner{margin:0 25px;} }"
                "</style></head><body>"
                "<section class='slider'>"
                "<button class='slick-prev' aria-label='前へ'>‹</button>"
                "<a class='promo-banner' href='#apply'><img src='banner.png' alt='冬キャンペーンバナー' width='600' height='220'></a>"
                "</section></body></html>\n",
                encoding="utf-8",
            )
            proc_bad = subprocess.run(
                [sys.executable, str(VERIFY_GEOM), "--input", str(bad_375), "--mode", "web"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            rep_bad = json.loads(proc_bad.stdout)
            if any("Headless Edge/Chrome not found" in w for w in rep_bad.get("warnings", [])):
                self.skipTest("Headless browser unavailable")
            self.assertEqual(rep_bad["status"], "FAIL", rep_bad)
            self.assertTrue(
                any("overlaps banner/card" in e and "375x812" in e for e in rep_bad["errors"]),
                rep_bad["errors"],
            )

            # Good: full-bleed 100%-width hero slide background image with overlay arrow must NOT false-positive
            good_fullbleed = d / "hero_fullbleed_ok.html"
            good_fullbleed.write_text(
                "<!doctype html><html><head><meta charset='utf-8'><style>"
                "body{margin:0;background:#111;color:#fff;font-family:sans-serif;}"
                ".hero-slider{position:relative;width:100%;height:320px;overflow:hidden;}"
                ".hero-slider img{width:100%;height:100%;object-fit:cover;display:block;}"
                ".slick-prev{position:absolute;left:12px;top:140px;width:36px;height:36px;background:rgba(0,0,0,0.6);color:#fff;border:0;}"
                "</style></head><body>"
                "<section class='hero-slider'>"
                "<img src='hero_bg.png' alt='背景写真' width='1200' height='480'>"
                "<button class='slick-prev' aria-label='前へ'>‹</button>"
                "</section></body></html>\n",
                encoding="utf-8",
            )
            proc_ok = subprocess.run(
                [sys.executable, str(VERIFY_GEOM), "--input", str(good_fullbleed), "--mode", "web"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            rep_ok = json.loads(proc_ok.stdout)
            self.assertEqual(rep_ok["status"], "PASS", rep_ok["errors"])

    def test_03_verify_deliverables_f0_motion_blur_static_hold_mismatch(self) -> None:
        ffmpeg_bin = shutil.which("ffmpeg")
        if not ffmpeg_bin:
            self.skipTest("ffmpeg unavailable")
        from PIL import Image, ImageDraw, ImageFilter

        with tempfile.TemporaryDirectory() as td:
            d = Path(td)
            sharp_im = Image.new("RGB", (160, 120), (24, 28, 36))
            dr = ImageDraw.Draw(sharp_im)
            for x in range(16, 144, 16):
                dr.rectangle([x, 20, x + 6, 100], fill=(235, 240, 245))
            blurred_f0 = sharp_im.filter(ImageFilter.GaussianBlur(radius=4.0))

            bad_seq = d / "bad_f0_seq"
            bad_seq.mkdir()
            blurred_f0.save(bad_seq / "f_00.png")
            sharp_im.save(bad_seq / "f_01.png")
            sharp_im.save(bad_seq / "f_02.png")
            sharp_im.save(bad_seq / "f_03.png")
            bad_mov = d / "f0_blur_mismatch.mov"
            subprocess.run(
                [ffmpeg_bin, "-y", "-v", "error", "-framerate", "12", "-i", str(bad_seq / "f_%02d.png"), "-c:v", "png", str(bad_mov)],
                check=True,
                timeout=20,
            )
            proc_bad = subprocess.run(
                [sys.executable, str(VERIFY_DELIV), str(bad_mov), "--check-f0-blur", "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertNotEqual(proc_bad.returncode, 0)
            rep_bad = json.loads(proc_bad.stdout)
            self.assertTrue(any("f0 motion-blur / static-hold mismatch" in e for e in rep_bad["errors"]), rep_bad["errors"])

            ok_seq = d / "ok_f0_seq"
            ok_seq.mkdir()
            for idx in range(4):
                sharp_im.save(ok_seq / f"f_{idx:02d}.png")
            ok_mov = d / "f0_consistent.mov"
            subprocess.run(
                [ffmpeg_bin, "-y", "-v", "error", "-framerate", "12", "-i", str(ok_seq / "f_%02d.png"), "-c:v", "png", str(ok_mov)],
                check=True,
                timeout=20,
            )
            proc_ok = subprocess.run(
                [sys.executable, str(VERIFY_DELIV), str(ok_mov), "--check-f0-blur", "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc_ok.returncode, 0, proc_ok.stdout)

    def test_04_env_doctor_heal_git_orphan_untracked_conflict_copy(self) -> None:
        env_doc_js = REPO_ROOT / ".agents" / "skills" / "pc-env-sync" / "scripts" / "env_doctor.js"
        with tempfile.TemporaryDirectory() as td:
            ws = Path(td) / "mock_ws"
            sk = ws / ".agents" / "skills" / "pc-env-sync"
            sk.mkdir(parents=True)
            (sk / "SKILL.md").write_text("---\nname: pc-env-sync\ndescription: t\n---\n", encoding="utf-8")
            subprocess.run(["git", "init", str(ws)], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(ws), "config", "user.email", "t@example.com"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(ws), "config", "user.name", "Tester"], check=True, capture_output=True)
            orig = sk / "recipe.md"
            orig.write_text("# Exact Canonical Recipe\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(ws), "add", "."], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(ws), "commit", "-m", "init"], check=True, capture_output=True)

            dup_same = sk / "recipe (1).md"
            dup_same.write_text("# Exact Canonical Recipe\n", encoding="utf-8")
            dup_diff = sk / "recipe (2).md"
            dup_diff.write_text("# Modified Unsynced Content\n", encoding="utf-8")

            proc = subprocess.run(
                ["node", str(env_doc_js), "heal-git", "--workspace", str(ws), "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
            res = json.loads(proc.stdout)
            self.assertTrue(res["ok"])
            self.assertEqual(res["removedConflictFiles"], 1, res)
            self.assertFalse(dup_same.exists())
            self.assertTrue(dup_diff.exists())
            self.assertTrue(any("differs from original" in w for w in res["warnings"]), res["warnings"])


if __name__ == "__main__":
    unittest.main()
