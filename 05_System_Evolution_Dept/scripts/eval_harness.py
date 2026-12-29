#!/usr/bin/env python3
"""
05_System_Evolution_Dept: Governance Guardrail Regression Eval Suite (eval_harness.py)
- Executes deterministic unit tests against .agents/plugins/global-master-rules/scripts/org_guard.js
- Loads external fixture/case specs from 05_System_Evolution_Dept/state/eval_cases/
"""
from __future__ import annotations

import argparse
import json
import os
import re
import socket
import struct
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

_TOKEN_RE = re.compile(r"\{\{([^{}]+)\}\}")
REQUIRED_PRE_TOOLS = [
    "write_file", "edit_file", "read_file", "run_command",
    "invoke_subagent", "define_subagent", "call_mcp_tool", "mcp_illustrator_status",
]
REQUIRED_POST_TOOLS = [
    "run_command", "browser_click", "invoke_subagent", "call_mcp_tool",
    "mcp_chrome_devtools_click", "edit_file", "send_message",
]


def run_guard(guard_js: Path, stdin_str: str, state_dir: str | None = None, extra_env: dict[str, str] | None = None) -> dict[str, Any]:
    env = dict(os.environ)
    env["ORG_GUARD_FORCE_WIN"] = "1"
    if state_dir:
        env["ORG_GUARD_STATE_DIR"] = state_dir
    if extra_env:
        env.update(extra_env)
    proc: subprocess.CompletedProcess[str] | None = None
    last_timeout: subprocess.TimeoutExpired | None = None
    for attempt in range(2):
        try:
            proc = subprocess.run(
                ["node", str(guard_js)],
                input=stdin_str, capture_output=True, text=True, encoding="utf-8", timeout=25, env=env,
            )
            break
        except subprocess.TimeoutExpired as exc:
            last_timeout = exc
            if attempt == 0:
                time.sleep(0.4)
    if proc is None:
        assert last_timeout is not None
        raise last_timeout
    if proc.returncode != 0:
        raise RuntimeError(f"org_guard.js exited {proc.returncode}: {proc.stderr}")
    out_s = proc.stdout.strip()
    if not out_s:
        raise RuntimeError("org_guard.js produced empty stdout (refusing silent pass)")
    return json.loads(out_s)


def resolve_template(obj: Any, variables: dict[str, Path | str]) -> Any:
    if isinstance(obj, dict):
        return {k: resolve_template(v, variables) for k, v in obj.items()}
    if isinstance(obj, list):
        return [resolve_template(v, variables) for v in obj]
    if isinstance(obj, str):
        def _sub(match: re.Match[str]) -> str:
            expr = match.group(1)
            if expr.startswith("PATH:"):
                parts = expr[5:].split("/")
                if parts[0] not in variables:
                    raise KeyError(f"Unknown template variable in PATH: {parts[0]}")
                p = Path(variables[parts[0]])
                for seg in parts[1:]:
                    p = p / seg
                return str(p)
            if expr.startswith("REPEAT:"):
                _, ch, count_s = expr.split(":", 2)
                return ch * int(count_s)
            if expr not in variables:
                raise KeyError(f"Unknown template variable: {expr}")
            return str(variables[expr])
        return _TOKEN_RE.sub(_sub, obj)
    return obj


def load_eval_cases(cases_dir: Path, variables: dict[str, Path | str]) -> list[dict[str, Any]]:
    if not cases_dir.is_dir():
        raise FileNotFoundError(f"Missing eval cases directory: {cases_dir}")
    files = [fp for fp in sorted(cases_dir.glob("*.json")) if not fp.name.startswith("_")]
    if not files:
        raise RuntimeError(f"No eval case JSON files found in: {cases_dir}")

    cases: list[dict[str, Any]] = []
    seen_names: set[str] = set()
    for fp in files:
        raw = json.loads(fp.read_text(encoding="utf-8"))
        file_cases = raw.get("cases") if isinstance(raw, dict) else raw
        if not isinstance(file_cases, list) or not file_cases:
            raise ValueError(f"Invalid or empty cases list in {fp.name}")
        if isinstance(raw, dict) and "case_count" in raw and raw["case_count"] != len(file_cases):
            raise ValueError(f"case_count mismatch in {fp.name}: declared={raw['case_count']} actual={len(file_cases)}")
        for item in file_cases:
            resolved = resolve_template(item, variables)
            name = resolved.get("name")
            if not isinstance(name, str) or not name:
                raise ValueError(f"Case missing valid name in {fp.name}")
            if name in seen_names:
                raise ValueError(f"Duplicate eval case name: {name} (in {fp.name})")
            seen_names.add(name)
            cases.append(resolved)
    return cases


def build_fixtures(tmpdir: str, repo_root: Path, fixtures_path: Path) -> tuple[dict[str, Path | str], socket.socket]:
    root = Path(tmpdir)
    tmp_agents_md = root / "AGENTS.md"
    tmp_agents_md.write_text("x" * 23_500, encoding="utf-8")
    tmp_bad_json = root / "broken.json"
    tmp_bad_json.write_text("{invalid json", encoding="utf-8")
    tmp_good_json = root / "valid.json"
    tmp_good_json.write_text('{"ok": true}\n', encoding="utf-8")
    tmp_big_html = root / "huge.html"
    tmp_big_html.write_text("<div>" + ("a" * 35_000) + "</div>\n", encoding="utf-8")
    tmp_big_png = root / "huge.png"
    tmp_big_png.write_bytes(b"\x89PNG\r\n\x1a\n" + (b"\x00" * 1_650_000))
    tmp_small_png = root / "small.png"
    tmp_small_png.write_bytes(b"\x89PNG\r\n\x1a\n" + (b"\x00" * 4_096))

    # Valid 24-bit uncompressed BMP (800x700 > 1.5 MiB) decodable by Pillow & FFmpeg
    bmp_w, bmp_h = 800, 700
    bmp_px = bmp_w * bmp_h * 3
    bmp_hdr = struct.pack("<2sIHHI IIIHHIIIIII", b"BM", 54 + bmp_px, 0, 0, 54, 40, bmp_w, bmp_h, 1, 24, 0, bmp_px, 2835, 2835, 0, 0)
    tmp_real_big_bmp = root / "real_huge.bmp"
    tmp_real_big_bmp.write_bytes(bmp_hdr + (b"\x20\x60\xa0" * (bmp_w * bmp_h)))

    (root / "exists_ok.py").write_text("print('ok')\n", encoding="utf-8")
    wf_dir = root / "workflows"
    wf_dir.mkdir(parents=True, exist_ok=True)
    tmp_wf_valid = wf_dir / "valid_workflow.py"
    tmp_wf_valid.write_text("res = await parallel([1, 2], lambda x: agent(str(x), schema={'type': 'string'}))\nprint(res)\n", encoding="utf-8")
    tmp_wf_broken = wf_dir / "broken_workflow.py"
    tmp_wf_broken.write_text("res = await parallel([1, 2],\n", encoding="utf-8")

    live_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    live_sock.bind(("127.0.0.1", 0))
    live_sock.listen(8)
    closed_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    closed_sock.bind(("127.0.0.1", 0))
    closed_port = closed_sock.getsockname()[1]
    closed_sock.close()

    tmp_devtools_live = root / "DevToolsActivePort_live"
    tmp_devtools_live.write_text(f"{live_sock.getsockname()[1]}\n/devtools/browser/live-uuid\n", encoding="utf-8")
    tmp_devtools_stale = root / "DevToolsActivePort_stale"
    tmp_devtools_stale.write_text(f"{closed_port}\n/devtools/browser/stale-uuid\n", encoding="utf-8")
    tmp_devtools_missing = root / "DevToolsActivePort_missing"

    variables: dict[str, Path | str] = {
        "tmpdir": tmpdir, "repo_root": repo_root, "tmp_agents_md": tmp_agents_md,
        "tmp_bad_json": tmp_bad_json, "tmp_good_json": tmp_good_json, "tmp_big_html": tmp_big_html,
        "tmp_big_png": tmp_big_png, "tmp_small_png": tmp_small_png, "tmp_real_big_bmp": tmp_real_big_bmp,
        "tmp_wf_valid": tmp_wf_valid, "tmp_wf_broken": tmp_wf_broken,
        "tmp_devtools_live": tmp_devtools_live, "tmp_devtools_stale": tmp_devtools_stale,
        "tmp_devtools_missing": tmp_devtools_missing,
    }

    if not fixtures_path.is_file():
        raise FileNotFoundError(f"Missing fixtures spec: {fixtures_path}")
    spec = json.loads(fixtures_path.read_text(encoding="utf-8"))

    for grp in spec.get("messages", []):
        brain_dir = root / grp["dir"]
        msg_dir = brain_dir / ".system_generated" / "messages"
        msg_dir.mkdir(parents=True, exist_ok=True)
        if grp.get("create_logs_dir"):
            (brain_dir / ".system_generated" / "logs").mkdir(parents=True, exist_ok=True)
        for item in grp.get("items", []):
            payload = {
                "id": item["id"], "recipient": item["recipient"], "sender": item["sender"],
                "sourceMetadata": {"tool": {"toolCall": {
                    "name": item["tool_name"], "argumentsJson": json.dumps(item["tool_args"]),
                }}},
            }
            (msg_dir / item["file"]).write_text(json.dumps(payload), encoding="utf-8")
        variables[grp["var"]] = brain_dir

    for tx_spec in spec.get("transcripts", []):
        tx = root / tx_spec["dir"] / ".system_generated" / "logs" / "transcript.jsonl"
        tx.parent.mkdir(parents=True, exist_ok=True)
        first_u = tx_spec.get("first_user_content", "<USER_REQUEST>\n実装して\n</USER_REQUEST>")
        lines = [json.dumps({"step_index": 0, "type": "USER_INPUT", "content": first_u}, ensure_ascii=False)]
        filler_model = tx_spec.get("filler_model", "gemini-4-carbon-high") if "filler_model" in tx_spec else "gemini-4-carbon-high"
        num_filler = int(tx_spec.get("num_filler", 0))
        for idx in range(1, num_filler + 1):
            ev: dict[str, Any] = {"step_index": idx, "type": "PLANNER_RESPONSE", "tool_calls": [{"name": "read_file", "args": {"Path": "AGENTS.md"}}]}
            if filler_model:
                ev["model"] = filler_model
            lines.append(json.dumps(ev, ensure_ascii=False))
        for offset, ev in enumerate(tx_spec.get("tail_events", []), start=num_filler + 1):
            lines.append(json.dumps({"step_index": offset, **ev}, ensure_ascii=False))
        tx.write_text("\n".join(lines) + "\n", encoding="utf-8")
        if "marker" in tx_spec and tx_spec["marker"] is not None:
            (tx.parent / "handoff_state.json").write_text(json.dumps(tx_spec["marker"], ensure_ascii=False), encoding="utf-8")
        variables[tx_spec["var"]] = tx

    return variables, live_sock


def evaluate_case(case: dict[str, Any], out: dict[str, Any]) -> tuple[bool, str, Any]:
    if case.get("expect_empty"):
        return out == {}, "{}", out
    if case.get("expect_overwrite_clamp"):
        ov = out.get("overwrite") or {}
        ok = out.get("decision") == "allow" and ov == {"StartLine": 1, "EndLine": 200}
        return ok, "allow+overwrite(1..200)", (f"allow:{ov}" if ok else out)
    if "expect_overwrite_path" in case:
        ov = out.get("overwrite") or {}
        exp_p = case["expect_overwrite_path"]
        ok = out.get("decision") == "allow" and ov.get("Path") == exp_p
        return ok, f"allow+overwrite.Path({exp_p})", (f"allow:{ov.get('Path')}" if ok else out)
    if case.get("expect_overwrite_jpg"):
        ov = out.get("overwrite") or {}
        ov_path = ov.get("Path", "")
        ok = (
            out.get("decision") == "allow" and isinstance(ov_path, str)
            and ov_path.lower().endswith(".jpg") and Path(ov_path).exists()
            and 0 < Path(ov_path).stat().st_size <= 1_572_864
        )
        return ok, "allow+overwrite.jpg<=1.5MiB", (f"allow:{Path(ov_path).name}" if ok else out)
    if "expect_key" in case:
        k = case["expect_key"]
        ok = isinstance(out.get(k), str) and len(out.get(k, "")) > 0
        return ok, f"non-empty:{k}", (k if ok else out)
    if "expect_list_key" in case:
        k = case["expect_list_key"]
        ok = isinstance(out.get(k), list) and len(out.get(k, [])) > 0
        return ok, f"non-empty-list:{k}", (k if ok else out)

    got = out.get("decision")
    expected_lbl = case["expect"]
    ok = got == case["expect"]
    if ok and "expect_reason_substr" in case:
        sub = case["expect_reason_substr"]
        ok = sub in str(out.get("reason") or "")
        expected_lbl = f"{case['expect']}+reason({sub})"
        got = f"{got}:{sub}" if ok else out
    return ok, expected_lbl, got


def verify_hooks_wiring(hooks_json_p: Path) -> str | None:
    hooks_cfg = json.loads(hooks_json_p.read_text(encoding="utf-8")).get("org-governance-guard") or {}
    pre_rx = [re.compile(f"^(?:{m['matcher']})$") for m in (hooks_cfg.get("PreToolUse") or []) if m.get("matcher")]
    post_rx = [re.compile(f"^(?:{m['matcher']})$") for m in (hooks_cfg.get("PostToolUse") or []) if m.get("matcher")]
    unwired_pre = [t for t in REQUIRED_PRE_TOOLS if not any(rx.match(t) for rx in pre_rx)]
    unwired_post = [t for t in REQUIRED_POST_TOOLS if not any(rx.match(t) for rx in post_rx)]
    if unwired_pre or unwired_post:
        return f"hooks.json wiring mismatch: unwired_pre={unwired_pre}, unwired_post={unwired_post}"
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Run regression tests on JIN governance hooks")
    parser.add_argument("--root", default="", help="Repository root")
    parser.add_argument("--cases-dir", default="", help="Optional override directory for eval_cases/*.json")
    args = parser.parse_args()

    repo_root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parents[2]
    guard_js = repo_root / ".agents" / "plugins" / "global-master-rules" / "scripts" / "org_guard.js"
    hooks_json_p = repo_root / ".agents" / "plugins" / "global-master-rules" / "hooks.json"
    default_cases_dir = repo_root / "05_System_Evolution_Dept" / "state" / "eval_cases"
    cases_dir = Path(args.cases_dir).resolve() if args.cases_dir else default_cases_dir
    fixtures_path = (cases_dir / "_fixtures.json") if (cases_dir / "_fixtures.json").is_file() else (default_cases_dir / "_fixtures.json")

    for req_file in (guard_js, hooks_json_p):
        if not req_file.exists():
            print(json.dumps({"ok": False, "error": f"Missing {req_file}"}))
            return 1
    wiring_err = verify_hooks_wiring(hooks_json_p)
    if wiring_err:
        print(json.dumps({"ok": False, "error": wiring_err}))
        return 1

    with tempfile.TemporaryDirectory() as tmpdir:
        live_sock: socket.socket | None = None
        try:
            variables, live_sock = build_fixtures(tmpdir, repo_root, fixtures_path)
            cases = load_eval_cases(cases_dir, variables)
            if not cases:
                raise RuntimeError("Loaded 0 eval cases — refusing silent pass")
            tmp_guard_state = Path(tmpdir) / "guard_state"
            results: list[dict[str, Any]] = []
            passed = 0
            for c in cases:
                stdin_str = c["raw_stdin"] if "raw_stdin" in c else json.dumps(c["payload"], ensure_ascii=False)
                out = run_guard(guard_js, stdin_str, state_dir=str(tmp_guard_state), extra_env=c.get("extra_env"))
                ok, expected_lbl, got = evaluate_case(c, out)
                if ok:
                    passed += 1
                results.append({"name": c["name"], "expected": expected_lbl, "actual": got, "ok": ok})
        except Exception as exc:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
            return 1
        finally:
            if live_sock is not None:
                live_sock.close()

    summary = {"ok": passed == len(cases), "passed": passed, "total": len(cases), "results": results}
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
