#!/usr/bin/env python3
"""
Regression tests for v58.4 Meta-Harness additions (EVO-03, EVO-04, EVO-05):
1. verify_render_frame.py: clean PASS (Silent Success), y=0 top clipping FAIL, blown highlights FAIL,
   buried Solidify bottom outline FAIL (--check-outline), and transparent .mov frame-scan clipping FAIL.
2. mine_trajectories.py: hook_guard_denial separation & --compare-baseline regression gate.
3. verify_layout_geometry.py: header content-right margin bleed, table th 1-char runt wrap,
   and .telop-legal / .se-box 1-2 char runt wrap detection + clean full-bleed false-positive check.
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
VERIFY_RENDER = REPO_ROOT / ".agents" / "skills" / "blender" / "scripts" / "verify_render_frame.py"
MINE_TRAJ = REPO_ROOT / "05_System_Evolution_Dept" / "scripts" / "mine_trajectories.py"
VERIFY_GEOM = REPO_ROOT / "07_QA_Dept" / "scripts" / "verify_layout_geometry.py"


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
            dr_buried.rectangle([60, 60, 260, 68], fill=(20, 20, 20, 255))  # top outline present, bottom missing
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
        spec = importlib.util.spec_from_file_location("mine_trajectories", MINE_TRAJ)
        assert spec and spec.loader
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)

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

            # Fixed clean version (including an intentional edge-to-edge full-bleed top accent bar) -> PASS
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


if __name__ == "__main__":
    unittest.main()
