#!/usr/bin/env python3
"""
Regression tests for EVO-57 additions:
1. verify_deliverables.py cross-file entity spelling conflict & table-vs-SVG metric drift
2. verify_layout_geometry.py overlay heading multi-line wrap & cross-page footer mismatch
3. aftereffects-mcp orphan (.m4v / .aac / 0-byte) cleanup
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
VERIFY_DELIV = REPO_ROOT / "07_QA_Dept" / "scripts" / "verify_deliverables.py"
VERIFY_GEOM = REPO_ROOT / "07_QA_Dept" / "scripts" / "verify_layout_geometry.py"
AE_SERVER_JS = REPO_ROOT / ".agents" / "mcp" / "aftereffects-mcp" / "server.js"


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


if __name__ == "__main__":
    unittest.main()
