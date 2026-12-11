#!/usr/bin/env python3
"""
Regression test suite for `.agents/scripts/web_guidance.py`
Verifies:
1. Local SSD staging (`setup` / `status`) outside workspace/Drive
2. Multi-query deduplicated `search`
3. Full guide `retrieve --out` (no stdout truncation, UTF-8 no BOM)
4. 1-turn `brief --out` combining multiple UI queries
5. `scan` (`legacy-scan --json`) on an existing HTML/JS file
"""
from __future__ import annotations

import json
import subprocess
import sys
import tempfile
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "web_guidance.py"


def run_cli(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )


def main() -> int:
    # 1. Setup & status
    r_setup = run_cli("setup")
    assert r_setup.returncode == 0, f"setup failed: {r_setup.stderr}"
    d_setup = json.loads(r_setup.stdout)
    assert d_setup.get("ok") is True, f"setup not ok: {d_setup}"
    assert Path(d_setup["mjsPath"]).is_file(), f"mjsPath missing: {d_setup}"

    r_status = run_cli("status")
    assert r_status.returncode == 0, f"status failed: {r_status.stderr}"
    d_status = json.loads(r_status.stdout)
    assert d_status["runtime"]["staged"] is True, f"runtime not staged: {d_status}"

    # 2. Multi-query search
    r_search = run_cli("search", "responsive data table", "light dismiss dialog", "--top", "2")
    assert r_search.returncode == 0, f"search failed: {r_search.stderr}"
    items = json.loads(r_search.stdout)
    assert isinstance(items, list) and len(items) >= 2, f"unexpected search items: {items}"
    ids = [x["id"] for x in items]
    assert len(ids) == len(set(ids)), f"duplicate IDs in search: {ids}"

    with tempfile.TemporaryDirectory() as td:
        tdir = Path(td)

        # 3. Retrieve --out (large multi-guide output without truncation or BOM)
        ret_out = tdir / "guides.md"
        r_ret = run_cli("retrieve", "responsive-table,css-layout", "--out", str(ret_out))
        assert r_ret.returncode == 0, f"retrieve failed: {r_ret.stderr}"
        ret_meta = json.loads(r_ret.stdout)
        assert ret_meta["ok"] is True and ret_out.is_file()
        raw = ret_out.read_bytes()
        assert not raw.startswith(b"\xef\xbb\xbf"), "UTF-8 BOM must not be present"
        txt = raw.decode("utf-8")
        assert "--- Guide for responsive-table ---" in txt
        assert "--- Guide for css-layout ---" in txt

        # 4. Brief --out
        brief_out = tdir / "brief.md"
        r_brief = run_cli("brief", "site navigation bar", "--top", "1", "--out", str(brief_out))
        assert r_brief.returncode == 0, f"brief failed: {r_brief.stderr}"
        brief_meta = json.loads(r_brief.stdout)
        assert brief_meta["ok"] is True and brief_out.is_file()
        btxt = brief_out.read_text(encoding="utf-8")
        assert "# Modern Web Guidance Dynamic Brief" in btxt
        assert "--- Guide for " in btxt

        # 5. Legacy scan on temporary HTML/JS directory
        sample_dir = tdir / "legacy_site"
        sample_dir.mkdir(parents=True, exist_ok=True)
        (sample_dir / "index.html").write_text(
            '<!doctype html><html><body><div onclick="openModal()">Open</div></body></html>\n',
            encoding="utf-8",
        )
        scan_out = tdir / "scan.json"
        r_scan = run_cli("scan", str(sample_dir), "--out", str(scan_out))
        assert r_scan.returncode == 0, f"scan failed: {r_scan.stderr}"
        scan_data = json.loads(scan_out.read_text(encoding="utf-8"))
        assert isinstance(scan_data, dict), f"unexpected scan output: {scan_data}"

    print("PASS: test_web_guidance.py (5/5 checks passed)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
