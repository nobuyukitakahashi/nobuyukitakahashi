#!/usr/bin/env python3
"""
Deterministic E2E & Security Unit Tests for `dreamina_studio.py`
Covers:
  1. `doctor` diagnostics & Chrome DevToolsActivePort probe
  2. `plan` -> `validate` -> `prep` -> `api-run --dry-run` (First/Last Frame adaptive ratio, 180+ deg camera warning, brief safety gates)
  3. Zip Slip path traversal defense (`safe_extract_zip`)
  4. Real FFmpeg E2E: `ingest --from-downloads --master --fps 24 --audit` + `export-nle --target all --update-storyboard` (FCPXML v1.10 XML parse + CMX3600 EDL + <=1.5MiB audit board PNG)
"""
from __future__ import annotations

import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
import xml.etree.ElementTree as ET
import zipfile

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

import dreamina_studio as ds  # noqa: E402


def run_cli(args: list[str]) -> tuple[int, dict]:
    buf = io.StringIO()
    old_out = sys.stdout
    try:
        sys.stdout = buf
        code = ds.main(args)
    finally:
        sys.stdout = old_out
    raw = buf.getvalue().strip()
    return code, (json.loads(raw) if raw else {})


class TestDreaminaStudio(unittest.TestCase):
    def test_01_doctor_and_open_browser_dry_run(self) -> None:
        code, doc = run_cli(["doctor", "--skip-live-cli"])
        self.assertEqual(code, 0, f"doctor failed: {doc}")
        self.assertTrue(doc["ok"])
        self.assertIn("chrome_devtools", doc)
        self.assertIn("devtools_ready", doc["chrome_devtools"])
        self.assertIn("official_mcp", doc)
        self.assertTrue(doc["official_mcp"]["mcp_config_valid"])
        self.assertEqual(doc["official_mcp"]["endpoint_url"], "https://www.dreamina.com/mcp")
        self.assertEqual(doc["official_mcp"]["url_hash"], "a5ba835851857da83c08c180d3d5a8ab")
        self.assertIn("official_canvas_cli", doc)

        code2, ob = run_cli(["open-browser", "--dry-run"])
        self.assertEqual(code2, 0)
        self.assertTrue(ob["dry_run"])

        code3, ci = run_cli(["cli-install", "--dry-run"])
        self.assertEqual(code3, 0)
        self.assertTrue(ci["dry_run"])
        self.assertTrue(ci["skip_path_mutation"])
        self.assertIn("dreamina.capcut.com/canvas-cli/install.", ci["installer_url"])
        self.assertNotIn(".agents\\skills", ci["isolated_skill_dir"])
        self.assertNotIn(".agents/skills", ci["isolated_skill_dir"])

    def test_01b_token_inspector_never_leaks_secrets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "tokens.json"
            p.write_text(json.dumps({"access_token": "SUPER_SECRET_TOKEN_XYZ", "refresh_token": "REF_SECRET"}), encoding="utf-8")
            state = ds._inspect_token_file_safe(p, ("access_token", "refresh_token"))
            self.assertTrue(state["valid"])
            self.assertNotIn("SUPER_SECRET_TOKEN_XYZ", json.dumps(state))
            self.assertNotIn("REF_SECRET", json.dumps(state))

            bad = Path(tmp) / "bad.json"
            bad.write_text("{invalid json", encoding="utf-8")
            self.assertFalse(ds._inspect_token_file_safe(bad, ("access_token",))["valid"])

    def test_02_plan_validate_prep_and_modelark_dry_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            dl_dir = tmp_p / "Downloads"
            dl_dir.mkdir()
            first_png = tmp_p / "start.png"
            last_png = tmp_p / "end.png"
            first_png.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 128)
            last_png.write_bytes(b"\x89PNG\r\n\x1a\n" + b"\x00" * 128)

            spec_file = tmp_p / "dreamina_spec.json"
            code, plan_res = run_cli(
                [
                    "plan",
                    "--preset",
                    "product_first_last_morph",
                    "--title",
                    "EV Reveal",
                    "--theme",
                    "Futuristic silver EV morphing in studio light",
                    "--scenes",
                    "1",
                    "--first-frame",
                    str(first_png),
                    "--last-frame",
                    str(last_png),
                    "--out-dir",
                    str(tmp_p / "proj"),
                    "--out",
                    str(spec_file),
                ]
            )
            self.assertEqual(code, 0)
            self.assertEqual(plan_res["aspect_ratio"], "adaptive")

            # Inject a 360-deg camera warning & verify validate catches it without hard-failing
            spec_data = json.loads(spec_file.read_text(encoding="utf-8"))
            spec_data["scenes"][0]["camera_movement"] = "Fast 360 deg orbit with dynamic camera"
            spec_file.write_text(json.dumps(spec_data, ensure_ascii=False, indent=2), encoding="utf-8")

            v_code, v_res = run_cli(["validate", str(spec_file)])
            self.assertEqual(v_code, 0)
            self.assertTrue(any("180" in w for w in v_res["warnings"]))
            self.assertTrue(any("dynamic camera" in w for w in v_res["warnings"]))

            p_code, p_res = run_cli(
                [
                    "prep",
                    str(spec_file),
                    "--out-dir",
                    str(tmp_p / "proj"),
                    "--downloads-dir",
                    str(dl_dir),
                ]
            )
            self.assertEqual(p_code, 0)
            brief_txt = Path(p_res["brief_path"]).read_text(encoding="utf-8")
            self.assertIn("HUMAN-IN-THE-LOOP GATE", brief_txt)
            self.assertIn("2-STAGE CREDIT PROTECTION", brief_txt)
            self.assertIn("<Image 1> is the first frame, and <Image 2> is the last frame", brief_txt)

            a_code, a_res = run_cli(["api-run", str(spec_file), "--out-dir", str(tmp_p / "proj"), "--dry-run"])
            self.assertEqual(a_code, 0)
            self.assertEqual(len(a_res["requests"]), 1)
            req0 = a_res["requests"][0]
            self.assertTrue(req0["endpoint"].endswith("/contents/generations/tasks"))
            self.assertEqual(req0["payload"]["ratio"], "adaptive")
            roles = [c.get("role") for c in req0["payload"]["content"] if c.get("type") == "image_url"]
            self.assertIn("first_frame", roles)
            self.assertIn("last_frame", roles)

    def test_03_zip_slip_blocked(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            bad_zip = tmp_p / "malicious.zip"
            with zipfile.ZipFile(bad_zip, "w") as zf:
                zf.writestr("../../outside_evil.mp4", b"evil")
            with self.assertRaises(ValueError):
                ds.safe_extract_zip(bad_zip, tmp_p / "extract_target")

    def test_04_e2e_ingest_master_audit_and_nle_export(self) -> None:
        ffmpeg = ds.find_media_binary("ffmpeg")
        self.assertIsNotNone(ffmpeg, "FFmpeg is required for E2E media test")
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            dl_dir = tmp_p / "Downloads"
            proj_dir = tmp_p / "proj"
            dl_dir.mkdir()
            proj_dir.mkdir()

            spec_file = proj_dir / "dreamina_spec.json"
            run_cli(
                [
                    "plan",
                    "--preset",
                    "cm_16_9_seedance",
                    "--title",
                    "Dawn Run",
                    "--scenes",
                    "1",
                    "--out-dir",
                    str(proj_dir),
                    "--out",
                    str(spec_file),
                ]
            )
            run_cli(["prep", str(spec_file), "--out-dir", str(proj_dir), "--downloads-dir", str(dl_dir)])

            # Simulate a newly downloaded video without audio stream (30fps -> should master to 24fps CFR + 48kHz stereo silence)
            time.sleep(0.05)
            raw_clip = dl_dir / "dreamina_clip_01.mp4"
            subprocess.run(
                [
                    str(ffmpeg),
                    "-y",
                    "-hide_banner",
                    "-f",
                    "lavfi",
                    "-i",
                    "testsrc2=size=640x360:rate=30",
                    "-t",
                    "1.2",
                    "-c:v",
                    "libx264",
                    "-pix_fmt",
                    "yuv420p",
                    str(raw_clip),
                ],
                check=True,
                capture_output=True,
            )

            ing_code, ing_res = run_cli(
                [
                    "ingest",
                    str(spec_file),
                    "--out-dir",
                    str(proj_dir),
                    "--downloads-dir",
                    str(dl_dir),
                    "--from-downloads",
                    "--master",
                    "--codec",
                    "h264",
                    "--fps",
                    "24",
                    "--audit",
                ]
            )
            self.assertEqual(ing_code, 0, f"ingest failed: {ing_res}")
            self.assertEqual(len(ing_res["masters"]), 1)
            m0 = ing_res["masters"][0]
            self.assertTrue(m0["injected_silent_48khz_track"])
            self.assertEqual(m0["probe"]["fps"], 24.0)
            self.assertTrue(m0["probe"]["has_audio"])
            self.assertEqual(m0["probe"]["sample_rate"], 48000)

            a0 = ing_res["audits"][0]
            self.assertTrue(Path(a0["audit_board_png"]).is_file())
            self.assertTrue(a0["within_1_5_mib_guard"])

            # Verify NLE export (DaVinci FCPXML v1.10 + CMX3600 EDL + gemini-video storyboard binding)
            sb_file = tmp_p / "storyboard.json"
            sb_file.write_text(json.dumps({"scenes": [{"id": 1, "prompt": "s1"}]}), encoding="utf-8")

            nle_code, nle_res = run_cli(
                [
                    "export-nle",
                    str(spec_file),
                    "--out-dir",
                    str(proj_dir),
                    "--target",
                    "all",
                    "--update-storyboard",
                    str(sb_file),
                ]
            )
            self.assertEqual(nle_code, 0)
            fcpxml = Path(nle_res["fcpxml_path"])
            edl = Path(nle_res["edl_path"])
            self.assertTrue(fcpxml.is_file())
            self.assertTrue(edl.is_file())

            root = ET.parse(fcpxml).getroot()
            self.assertEqual(root.tag, "fcpxml")
            self.assertEqual(root.attrib.get("version"), "1.10")
            self.assertIn("001  AX       AA/V  C", edl.read_text(encoding="utf-8"))

            sb_updated = json.loads(sb_file.read_text(encoding="utf-8"))
            self.assertEqual(sb_updated["scenes"][0]["video_source"], "dreamina_seedance_hybrid")


if __name__ == "__main__":
    unittest.main(verbosity=2)
