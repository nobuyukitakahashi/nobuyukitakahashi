#!/usr/bin/env python3
"""
Strict Overwrite & 2-Cycle Verification for 08_timeout_and_watchdog_guards.json
Validates exact overwrite payloads (NotificationTimeoutSeconds 60/300, IsDaemon exclusion,
SSH -n/-o BatchMode/-o ConnectTimeout auto-injection) and 2-cycle Stop watchdog behavior
against both .agents SSOT and ~/.gemini/config synced runtime hooks.
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(Path(__file__).resolve().parent))
import eval_harness  # noqa: E402


def verify_target_guard(guard_js: Path, cycle: int) -> int:
    cases_file = REPO_ROOT / "05_System_Evolution_Dept" / "state" / "eval_cases" / "08_timeout_and_watchdog_guards.json"
    fixtures_file = REPO_ROOT / "05_System_Evolution_Dept" / "state" / "eval_cases" / "_fixtures.json"
    raw = json.loads(cases_file.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory() as tmpdir:
        live_sock = None
        try:
            variables, live_sock = eval_harness.build_fixtures(tmpdir, REPO_ROOT, fixtures_file)
            state_dir = str(Path(tmpdir) / f"guard_state_c{cycle}")
            checked = 0
            for raw_case in raw["cases"]:
                case = eval_harness.resolve_template(raw_case, variables)
                out = eval_harness.run_guard(guard_js, json.dumps(case["payload"], ensure_ascii=False), state_dir=state_dir)
                ok, exp_lbl, actual = eval_harness.evaluate_case(case, out)
                if not ok:
                    raise AssertionError(f"[cycle {cycle}] {case['name']} failed decision: expected={exp_lbl} actual={actual}")
                if "assert_overwrite" in case:
                    if out.get("overwrite") != case["assert_overwrite"]:
                        raise AssertionError(
                            f"[cycle {cycle}] {case['name']} overwrite mismatch: expected={case['assert_overwrite']} got={out.get('overwrite')}"
                        )
                if case.get("assert_no_overwrite"):
                    if "overwrite" in out:
                        raise AssertionError(f"[cycle {cycle}] {case['name']} unexpected overwrite: {out.get('overwrite')}")
                checked += 1
            return checked
        finally:
            if live_sock is not None:
                live_sock.close()


def main() -> int:
    ssot_dir = REPO_ROOT / ".agents" / "plugins" / "global-master-rules" / "scripts"
    sync_dir = Path.home() / ".gemini" / "config" / "plugins" / "global-master-rules" / "scripts"
    for rel in ("org_guard.js", "guards/ps_command.js", "guards/handoff_stop.js"):
        a = (ssot_dir / rel).read_bytes()
        b = (sync_dir / rel).read_bytes()
        if a != b:
            raise AssertionError(f"SSOT vs Synced mismatch on {rel}: {len(a)} != {len(b)}")

    c1_ssot = verify_target_guard(ssot_dir / "org_guard.js", 1)
    c1_sync = verify_target_guard(sync_dir / "org_guard.js", 1)
    c2_sync = verify_target_guard(sync_dir / "org_guard.js", 2)
    print(
        json.dumps(
            {
                "ok": True,
                "byte_parity": True,
                "ssot_cases_verified": c1_ssot,
                "synced_cycle_1_verified": c1_sync,
                "synced_cycle_2_verified": c2_sync,
            },
            ensure_ascii=False,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
