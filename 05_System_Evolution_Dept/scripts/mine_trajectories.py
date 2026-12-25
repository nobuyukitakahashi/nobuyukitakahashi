#!/usr/bin/env python3
"""
05_System_Evolution_Dept: Local Trajectory Miner (Privacy-Safe / Read-Only)
- Scans recent Antigravity conversation logs (transcript.jsonl) across App / CLI / IDE
- Quantifies:
  1. Skill activation frequency vs dormant skills in .agents/skills/
  2. Tool & command failure hotspots, timeouts/cancels, and PreToolUse hook blocks
  3. Independent QA (qa-verifier) PASS / FAIL rates
  4. Model usage & prompt cache hit ratios
- Redacts tokens, query strings, emails, and long literals so output is safe for audit logs.
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import os
import re
import socket
import subprocess
import sys
import time
from pathlib import Path

SECRET_PATTERNS = [
    (re.compile(r"([?&](?:code|state|token|key|secret|password|access_token|refresh_token)=)[^&\s\"']+", re.I), r"\1REDACTED"),
    (re.compile(r"\b(AIza[0-9A-Za-z\-_]{20,}|ya29\.[0-9A-Za-z\-_]+|1//[0-9A-Za-z\-_]+|sk-[0-9A-Za-z\-_]{16,})\b"), "REDACTED_TOKEN"),
    (re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"), "REDACTED_EMAIL"),
]

SKILL_PATH_RE = re.compile(r"[\\/](?:skills)[\\/]([a-z0-9_-]+)[\\/](?:SKILL\.md|scripts[\\/]|references[\\/])", re.I)
SLASH_CMD_RE = re.compile(r"(?:^|\s)/([a-z][a-z0-9_-]{1,32})\b")
EXIT_CODE_RE = re.compile(r"Command exited with code (\d+)")
HEADER_EXIT_CODE_RE = re.compile(r"^Command exited with code (\d+)\.?\s*$", re.M)
HEADER_STEP_ERR_RE = re.compile(r"^Encountered error in (?:tool|step) execution\b", re.I)
BENIGN_SUCCESS_HEAD_RE = re.compile(
    r"^(?:Showing lines \d+-\d+ of \d+|Created file\.|Made \d+ replacement|Applied \d+ edits|OK\b|Tool is running as a background task\b)",
)
NON_TRUE_ERROR_BUCKETS = frozenset({"hook_guard_denial", "hook_governance_deny", "benign_probe_exit_1", "user_canceled_step"})

# Canonical 12-genre production skills & core governance skills protected from automatic prune/delete suggestions
PROTECTED_CORE_SKILLS = frozenset({
    "blender",
    "illustrator",
    "photoshop",
    "davinci",
    "writing",
    "premiere",
    "aftereffects",
    "moho",
    "ptgui",
    "vr-tour",
    "wordpress-avada-maintenance",
    "coo-orchestrator",
    "system-evolution",
    "pc-env-sync",
    "legal-dept",
    "design-system",
})

BENIGN_PROBE_CMD_RE = re.compile(
    r"^\s*(?:&\s+)?(?:"
    r"(?:Select-String|sls|findstr|grep|egrep|fgrep|where(?:\.exe)?(?!-)|which)\b"
    r"|git\s+(?:-C\s+(?:\"[^\"]+\"|'[^']+'|\S+)\s+)*(?:grep|diff\s+[^\r\n;|&]*--quiet|check-ignore|rev-parse\s+[^\r\n;|&]*--verify)\b"
    r"|(?:pip3?|python3?\s+-m\s+pip)\s+show\b"
    r")",
    re.I,
)
PIPE_FORMATTER_CMD_RE = re.compile(
    r"^\s*(?:Select-Object|select|ForEach-Object|foreach|Out-String|Format-Table|ft|Format-List|fl|Sort-Object|sort|Measure-Object|measure)\b",
    re.I,
)
FATAL_PROBE_OUT_RE = re.compile(
    r"(?:Traceback\s*\(|SyntaxError|ParserError|CommandNotFoundException|is not recognized as|cannot find path|no such file|ENOENT|\bfatal:|unrecognized arguments|unknown option|invalid option|permission denied|access is denied|発生場所\s+行:\d+|At\s+line:\d+\s+char:\d+|FullyQualifiedErrorId|CategoryInfo)",
    re.I | re.M,
)
PS_CMDLET_ERR_RE = re.compile(r"^\s*[A-Z][a-z]+-[A-Z][A-Za-z]+\s*:\s", re.M)
QA_VERDICT_LINE_RE = re.compile(
    r"^\s*(?:#+\s*)?(?:[-*]\s*)?(?:\*\*)?(?:QA検証結果|最終判定|総合判定|検収結果)(?:\*\*)?\s*[：:]\s*(?:\*\*)?(PASS|FAIL)(?:\*\*)?(?!\s*[/／|｜]\s*(?:PASS|FAIL))(?:\s*$|\s*[（(：:—–\-])",
    re.I,
)
QA_VERDICT_HEAD_RE = re.compile(
    r"^\s*(?:#+\s*)?\*\*(PASS|FAIL)\*\*(?!\s*[/／|｜]\s*(?:PASS|FAIL))(?:\s*$|\s*[（(：:—–\-])",
    re.I,
)


def _unquote_cmd_arg(val: object) -> str:
    s = str(val or "").strip()
    if len(s) >= 2 and s.startswith('"') and s.endswith('"'):
        try:
            parsed = json.loads(s)
            if isinstance(parsed, str):
                return parsed
        except Exception:
            return s[1:-1]
    return s


def is_benign_probe_exit_1(cmd: str, content: str) -> bool:
    if not cmd or FATAL_PROBE_OUT_RE.search(content or "") or PS_CMDLET_ERR_RE.search(content or ""):
        return False
    # Inspect the final non-empty statement; allow benign probe at tail (or immediately before pure formatter cmdlets)
    segments = [seg.strip() for seg in re.split(r"[;\r\n]+", cmd) if seg.strip()]
    if not segments:
        return False
    last_stmt = segments[-1]
    pipe_parts = [p.strip() for p in last_stmt.split("|") if p.strip()]
    if not pipe_parts:
        return False
    idx = len(pipe_parts) - 1
    while idx > 0 and PIPE_FORMATTER_CMD_RE.match(pipe_parts[idx]):
        idx -= 1
    return bool(BENIGN_PROBE_CMD_RE.match(pipe_parts[idx]))


def classify_qa_verdict(content: str) -> str | None:
    raw = str(content or "")
    body = raw
    cm = re.search(r"content=([\s\S]*?)(?:</SYSTEM_MESSAGE>|$)", raw)
    if cm:
        body = cm.group(1).strip()
    elif "<SYSTEM_MESSAGE>" in raw:
        # Wrapper without a message content payload is not a qa-verifier verdict
        return None
    if not body:
        return None

    in_fence = False
    first_nonempty_checked = False
    for line in body.splitlines()[:60]:
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or not stripped:
            continue
        if not first_nonempty_checked:
            first_nonempty_checked = True
            hm = QA_VERDICT_HEAD_RE.match(stripped)
            if hm:
                return hm.group(1).upper()
        lm = QA_VERDICT_LINE_RE.match(stripped)
        if lm:
            return lm.group(1).upper()
    return None


def redact(text: str, max_len: int = 180) -> str:
    s = " ".join(str(text or "").split())
    for pat, repl in SECRET_PATTERNS:
        s = pat.sub(repl, s)
    return s[:max_len] + ("..." if len(s) > max_len else "")


def find_transcripts(max_age_days: int) -> list[Path]:
    home = Path.home()
    cutoff = time.time() - (max_age_days * 86400)
    found: list[Path] = []
    for variant in ("antigravity", "antigravity-cli", "antigravity-ide"):
        brain = home / ".gemini" / variant / "brain"
        if not brain.exists():
            continue
        for p in brain.glob("*/.system_generated/logs/transcript.jsonl"):
            try:
                if p.stat().st_mtime >= cutoff:
                    found.append(p)
            except OSError:
                continue
    return sorted(found, key=lambda x: x.stat().st_mtime, reverse=True)


def list_org_skills(repo_root: Path) -> list[str]:
    skills_dir = repo_root / ".agents" / "skills"
    if not skills_dir.exists():
        return []
    return sorted(d.name for d in skills_dir.iterdir() if d.is_dir() and (d / "SKILL.md").exists())


def is_newly_added_skill(repo_root: Path, skill_name: str, grace_days: int = 14) -> bool:
    """Return True if the skill was introduced within `grace_days` so newly built skills are never flagged as 30d-dormant."""
    sk_md = repo_root / ".agents" / "skills" / skill_name / "SKILL.md"
    if not sk_md.is_file():
        return False
    cutoff_ts = time.time() - max(1, grace_days) * 86400
    try:
        proc = subprocess.run(
            ["git", "-C", str(repo_root), "log", "--diff-filter=A", "--follow", "--format=%ct", "--", f".agents/skills/{skill_name}/SKILL.md"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=3,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            lines = [ln.strip() for ln in proc.stdout.splitlines() if ln.strip().isdigit()]
            if lines:
                first_added_ts = int(lines[-1])
                return first_added_ts >= cutoff_ts
    except Exception:
        pass
    try:
        st = sk_md.stat()
        birth_ts = min(st.st_ctime, st.st_mtime)
        return birth_ts >= cutoff_ts
    except OSError:
        return False


def extract_qa_fail_excerpt(content: str, max_len: int = 400) -> str:
    body = str(content or "")
    # Strip <SYSTEM_MESSAGE> wrapper header up to content=
    cm = re.search(r"content=([\s\S]*?)(?:</SYSTEM_MESSAGE>|$)", body)
    if cm:
        body = cm.group(1)
    # Prioritize NG/defect section over the long target file list
    lines = [ln.strip() for ln in body.splitlines() if ln.strip()]
    start_idx = None
    for pat in (r"(NG指摘|指摘事項|不合格理由|修正要件|要修正)", r"(FAIL|不合格)"):
        for idx, ln in enumerate(lines):
            if re.search(pat, ln, re.I):
                start_idx = idx
                break
        if start_idx is not None:
            break
    focused = " | ".join(lines[start_idx or 0:]) if lines else body
    return redact(focused, max_len=max_len)


def strip_step_timestamps(content: str) -> str:
    lines = str(content or "").splitlines()
    idx = 0
    while idx < len(lines):
        s = lines[idx].strip()
        if not s or s.startswith(("Created At:", "Completed At:", "Duration:")):
            idx += 1
            continue
        break
    return "\n".join(lines[idx:])


def detect_generic_step_failure(status: str, content: str) -> tuple[bool, re.Match[str] | None, str]:
    """
    Determine whether a GENERIC tool-result step actually failed, without false-positiving
    on error strings quoted inside normal `read_file` ('Showing lines...') or `exit 0` stdout.
    """
    body = strip_step_timestamps(content)
    # Remove any trailing <SYSTEM_MESSAGE> wakeups appended to the tool output block
    body_main = body.split("\nThe following is a <SYSTEM_MESSAGE>", 1)[0]
    head_before_stdout = body_main.split("Command output:", 1)[0][:600]
    exit_m = HEADER_EXIT_CODE_RE.search(head_before_stdout)

    if status in ("ERROR", "CANCELED"):
        return True, exit_m, body_main
    if HEADER_STEP_ERR_RE.match(body_main.lstrip()):
        return True, exit_m, body_main
    if exit_m is not None:
        if exit_m.group(1) == "0":
            return False, exit_m, body_main
        return True, exit_m, body_main
    if BENIGN_SUCCESS_HEAD_RE.match(body_main.lstrip()):
        return False, None, body_main
    return False, None, body_main


def classify_failure(content: str) -> str:
    low = content.lower()
    if (
        "tool call denied by pre-tool hook" in low
        or "blocked by pre-tool hook" in low
        or "単一ソース原則違反" in content
        or "納品サブフォルダ規約違反" in content
        or "ps1非ascii禁止" in low
        or "ガード:" in content
    ):
        return "hook_guard_denial"
    if "permission check failed" in low or "permission prompt for action" in low:
        return "permission_prompt_block"
    if "safety block" in low:
        return "billing_safety_cap_block"
    if "mcp tool call to server" in low and ("timed out" in low or "deadline exceeded" in low):
        return "mcp_timeout"
    if "still running after" in low or "timed out" in low:
        return "tool_timeout_or_hang"
    if "was canceled" in low:
        return "user_canceled_step"
    if "frontmatter must be a json object" in low:
        return "obsidian_frontmatter_type_error"
    if (
        "target content not found in the file" in low
        or "target must exactly match" in low
    ):
        return "edit_target_mismatch"
    if (
        ("image" in low or "png" in low or "jpg" in low)
        and any(k in low for k in ("exceeds", "too large", "maximum size", "dimension", "limit"))
    ):
        return "image_size_limit"
    if "parsererror" in low or "文字列に終端記号がありません" in content:
        return "powershell_encoding_or_syntax"
    if "service_disabled" in low or "cloud_project_not_approved" in low or "403" in low or "401" in low:
        return "external_api_auth_or_permission"
    if "unrecognized_field" in low or "page_size_not_supported" in low or "invalid argument" in low:
        return "external_api_schema_drift"
    if (
        "file does not exist" in low
        or "no such file" in low
        or "cannot find path" in low
        or "enoent" in low
    ):
        return "file_not_found"
    if "already exists" in low or "not found" in low:
        return "resource_or_path_mismatch"
    m = EXIT_CODE_RE.search(content)
    if m and m.group(1) != "0":
        return f"nonzero_exit_{m.group(1)}"
    return "other_tool_error"


def compute_baseline_comparison(curr: dict, prev: dict) -> dict:
    def _metrics(rep: dict) -> dict:
        steps = max(1, int(rep.get("steps_scanned_recent") or 0))
        convos = max(1, int(rep.get("conversations_scanned_recent") or 0))
        if "true_tool_errors_total" in rep and "hook_guard_denials_total" in rep:
            true_errs = int(rep["true_tool_errors_total"])
            hook_denials = int(rep["hook_guard_denials_total"])
        else:
            hotspots = rep.get("failure_hotspots") or []
            hook_denials = sum(
                int(h.get("count") or 0)
                for h in hotspots
                if h.get("category") in ("hook_guard_denial", "hook_governance_deny")
            )
            true_errs = sum(
                int(h.get("count") or 0)
                for h in hotspots
                if h.get("category") not in NON_TRUE_ERROR_BUCKETS
            )
        qa = rep.get("qa_verifier") or {}
        qa_rate = qa.get("pass_rate")
        return {
            "avg_steps_per_conversation": round(steps / convos, 2),
            "true_error_rate_per_100_steps": round((true_errs / steps) * 100.0, 3),
            "hook_denial_rate_per_100_steps": round((hook_denials / steps) * 100.0, 3),
            "qa_pass_rate": qa_rate,
        }

    cm = _metrics(curr)
    pm = _metrics(prev)
    qa_delta = (
        round(cm["qa_pass_rate"] - pm["qa_pass_rate"], 3)
        if (cm["qa_pass_rate"] is not None and pm["qa_pass_rate"] is not None)
        else None
    )
    err_delta = round(cm["true_error_rate_per_100_steps"] - pm["true_error_rate_per_100_steps"], 3)
    hook_delta = round(cm["hook_denial_rate_per_100_steps"] - pm["hook_denial_rate_per_100_steps"], 3)
    steps_delta = round(cm["avg_steps_per_conversation"] - pm["avg_steps_per_conversation"], 2)

    regressions: list[str] = []
    if qa_delta is not None and qa_delta <= -0.05:
        regressions.append(
            f"QA pass rate regressed by {qa_delta * 100:.1f}pt ({pm['qa_pass_rate']} -> {cm['qa_pass_rate']})"
        )
    if err_delta >= 1.0:
        regressions.append(
            f"True tool error rate worsened by +{err_delta:.2f}/100 steps "
            f"({pm['true_error_rate_per_100_steps']} -> {cm['true_error_rate_per_100_steps']})"
        )
    if pm["avg_steps_per_conversation"] > 0 and (steps_delta / pm["avg_steps_per_conversation"]) >= 0.25 and steps_delta >= 10.0:
        regressions.append(
            f"Avg steps per conversation bloated by +{steps_delta} "
            f"({pm['avg_steps_per_conversation']} -> {cm['avg_steps_per_conversation']})"
        )

    return {
        "previous_generated_at": prev.get("generated_at"),
        "current": cm,
        "previous": pm,
        "deltas": {
            "qa_pass_rate": qa_delta,
            "true_error_rate_per_100_steps": err_delta,
            "hook_denial_rate_per_100_steps": hook_delta,
            "avg_steps_per_conversation": steps_delta,
        },
        "regression_detected": len(regressions) > 0,
        "regressions": regressions,
    }


DREAMING_FAILURE_REMEDIATIONS: dict[str, tuple[str, str]] = {
    "file_not_found": (
        "skill_or_prompt_discipline",
        "Verify exact paths with Get-ChildItem/ls before read_file or edit_file to eliminate speculative path misses.",
    ),
    "edit_target_mismatch": (
        "skill_or_prompt_discipline",
        "Re-read exact target lines from disk before calling edit_file; avoid stale context assumptions.",
    ),
    "powershell_encoding_or_syntax": (
        "org_guard.js / skill_guidance",
        "Enforce Windows PowerShell 5.1 safe syntax (no && chaining; use single-quoted here-string for inline Python).",
    ),
    "tool_timeout_or_hang": (
        "mcp_or_script_reliability",
        "Add explicit timeouts, pagination, or Programmatic Tool Calling batch scripts instead of long single turns.",
    ),
    "mcp_timeout": (
        "mcp_or_script_reliability",
        "Add health preflight / retry timeout bounds or prefer deterministic CLI fallback when MCP server hangs.",
    ),
    "image_size_limit": (
        "org_guard.js",
        "Verify org_guard.js pre-read image auto-resize covers the failing format and path pattern.",
    ),
    "permission_prompt_block": (
        "harness_permissions",
        "Replace repetitive permission-gated tool loops with pre-approved read-only scripts or deterministic guardrails.",
    ),
    "external_api_auth_or_permission": (
        "skill_or_script_unit_test",
        "Add a --strict credential/scope preflight check before executing external API mutations.",
    ),
    "external_api_schema_drift": (
        "skill_or_script_unit_test",
        "Update API payload schema and add a deterministic unit test covering the changed field.",
    ),
    "resource_or_path_mismatch": (
        "skill_or_script_unit_test",
        "Validate active subagent conversationId or resource existence before invoking send_message/mutations.",
    ),
    "obsidian_frontmatter_type_error": (
        "skill_guidance",
        "Ensure Obsidian frontmatter arguments are passed as valid JSON objects.",
    ),
}


def _measure_skill_bytes(repo_root: Path, skill_name: str) -> tuple[int, int]:
    sk = repo_root / ".agents" / "skills" / skill_name / "SKILL.md"
    if not sk.is_file():
        return 0, 0
    try:
        raw = sk.read_bytes()
        lines = raw.decode("utf-8", errors="replace").splitlines()
        fm_bytes = 0
        if lines and lines[0].strip() == "---":
            end_i = next((i for i in range(1, min(len(lines), 40)) if lines[i].strip() == "---"), 0)
            if end_i > 0:
                fm_bytes = len("\n".join(lines[1:end_i]).encode("utf-8"))
        return len(raw), fm_bytes
    except OSError:
        return 0, 0


def resolve_default_fleet_dir(repo_root: Path) -> Path | None:
    for cand in (repo_root, *repo_root.parents):
        priv = cand / "_private_backup"
        try:
            if priv.is_dir():
                return priv / "fleet"
        except OSError:
            continue
    return None


def sync_and_merge_fleet_skill_usage(
    fleet_dir: Path | None,
    hostname: str,
    generated_at: str,
    days: int,
    dormant_days: int,
    convos_dormant: int,
    recent_hits: dict[str, int],
    dormant_hits: dict[str, int],
    write_local: bool = True,
) -> dict:
    if fleet_dir is None:
        return {
            "enabled": False,
            "machines_merged": [],
            "merged_dormant_window_hits": dict(dormant_hits),
        }

    safe_host = re.sub(r"[^A-Za-z0-9_.-]", "_", hostname or "unknown")[:48] or "unknown"
    try:
        fleet_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        return {
            "enabled": False,
            "machines_merged": [],
            "merged_dormant_window_hits": dict(dormant_hits),
        }

    if write_local:
        rec_payload = (
            json.dumps(
                {
                    "schema_version": 1,
                    "hostname": hostname,
                    "updated_at": generated_at,
                    "window_days": days,
                    "dormant_window_days": dormant_days,
                    "conversations_scanned_dormant_window": convos_dormant,
                    "active_in_recent_window": dict(recent_hits),
                    "active_in_dormant_window": dict(dormant_hits),
                },
                ensure_ascii=False,
                indent=2,
            )
            + "\n"
        )
        dst = fleet_dir / f"skill_usage_{safe_host}.json"
        tmp = fleet_dir / f"skill_usage_{safe_host}.json.{os.getpid()}.tmp"
        try:
            tmp.write_text(rec_payload, encoding="utf-8", newline="\n")
            try:
                tmp.replace(dst)
            except OSError:
                dst.write_text(rec_payload, encoding="utf-8", newline="\n")
        except OSError:
            pass
        finally:
            try:
                if tmp.exists():
                    tmp.unlink()
            except OSError:
                pass

    merged_hits: collections.Counter[str] = collections.Counter(dormant_hits)
    machines: set[str] = {hostname} if hostname else set()
    cutoff_ts = time.time() - (max(1, dormant_days) * 86400)
    try:
        for fp in sorted(fleet_dir.glob("skill_usage_*.json")):
            try:
                if fp.stat().st_mtime < cutoff_ts:
                    continue
                obj = json.loads(fp.read_text(encoding="utf-8"))
                if not isinstance(obj, dict):
                    continue
                m_host = str(obj.get("hostname") or fp.stem.replace("skill_usage_", "")).strip()
                if m_host:
                    machines.add(m_host)
                if m_host == hostname and write_local:
                    continue
                m_hits = obj.get("active_in_dormant_window")
                if isinstance(m_hits, dict):
                    for sk, cnt in m_hits.items():
                        if isinstance(cnt, (int, float)) and cnt > 0:
                            merged_hits[str(sk)] += int(cnt)
            except Exception:
                continue
    except OSError:
        pass

    return {
        "enabled": True,
        "fleet_dir": str(fleet_dir),
        "machines_merged": sorted(machines),
        "merged_dormant_window_hits": dict(merged_hits),
    }


def build_dreaming_distillation(
    report: dict,
    repo_root: Path,
    min_recurrence: int = 3,
) -> dict:
    """
    Offline 'Dreaming' distillation (Anthropic Sleep-Time Compute / OpenAI Doc-Gardening):
    Turns raw trajectory counts into concrete prune/merge/hardening candidates for Zero-Net-Bloat.
    """
    dormant_days = int(report.get("dormant_window_days") or 30)
    dormant_skills = list((report.get("skill_usage") or {}).get("dormant_skills") or [])
    prune_candidates: list[dict] = []
    protected_dormant: list[str] = []
    reclaim_body_bytes = 0
    reclaim_fm_bytes = 0
    for sk in dormant_skills:
        if sk in PROTECTED_CORE_SKILLS:
            protected_dormant.append(sk)
            continue
        body_b, fm_b = _measure_skill_bytes(repo_root, sk)
        reclaim_body_bytes += body_b
        reclaim_fm_bytes += fm_b
        prune_candidates.append({
            "skill": sk,
            "dormant_days": dormant_days,
            "skill_md_bytes": body_b,
            "frontmatter_bytes": fm_b,
            "action": f"Review .agents/skills/{sk}/SKILL.md: archive/merge if obsolete, or sharpen trigger keywords if still needed.",
        })

    recurring_failures: list[dict] = []
    for item in report.get("failure_hotspots") or []:
        cat = str(item.get("category") or "")
        cnt = int(item.get("count") or 0)
        if cnt < min_recurrence:
            continue
        layer, action = DREAMING_FAILURE_REMEDIATIONS.get(
            cat,
            (
                "eval_harness.py / skill_unit_test",
                f"Inspect recurring '{cat}' samples and promote root-cause check into a deterministic verifier or script.",
            ),
        )
        recurring_failures.append({
            "category": cat,
            "count": cnt,
            "target_layer": layer,
            "action": action,
            "samples": list(item.get("samples") or [])[:2],
        })

    hook_denials_total = int(report.get("hook_guard_denials_total") or 0)
    hook_samples = list((report.get("hook_guard_denials") or {}).get("samples") or [])[:3]
    hook_friction = {
        "denials_total": hook_denials_total,
        "high_friction": hook_denials_total >= 5,
        "samples": hook_samples,
        "action": (
            "Audit top org_guard.js deny samples and clarify proactive rules or FIX hints so agents stop hitting known blocks."
            if hook_denials_total >= 5
            else "Hook denial volume is within normal bounds."
        ),
    }

    qa = report.get("qa_verifier") or {}
    qa_pass = int(qa.get("pass_count") or 0)
    qa_fail = int(qa.get("fail_count") or 0)
    qa_rate = qa.get("pass_rate")
    qa_needs_hardening = qa_fail > 0 and (qa_rate is not None and float(qa_rate) < 0.85)
    qa_signals = {
        "pass_count": qa_pass,
        "fail_count": qa_fail,
        "pass_rate": qa_rate,
        "needs_precheck_hardening": qa_needs_hardening,
        "action": (
            "QA pass rate is below 85%: convert top recent_fail_samples into deterministic pre-QA checks in verify_*.py."
            if qa_needs_hardening
            else "QA pass rate is healthy or insufficient samples."
        ),
    }

    recommended_actions: list[dict] = []
    if qa_needs_hardening:
        recommended_actions.append({
            "priority": "P1",
            "kind": "qa_precheck_hardening",
            "summary": f"QA pass rate is {round(float(qa_rate) * 100, 1)}% ({qa_pass} PASS / {qa_fail} FAIL): encode recurring QA defect checks into deterministic verify_*.py scripts.",
        })
    for rf in recurring_failures[:3]:
        recommended_actions.append({
            "priority": "P1",
            "kind": "recurring_failure",
            "summary": f"[{rf['category']} x{rf['count']}] ({rf['target_layer']}) {rf['action']}",
        })
    if hook_friction["high_friction"]:
        recommended_actions.append({
            "priority": "P2",
            "kind": "hook_friction",
            "summary": f"Hook denials reached {hook_denials_total}: {hook_friction['action']}",
        })
    if prune_candidates:
        names = ", ".join(c["skill"] for c in prune_candidates[:5])
        recommended_actions.append({
            "priority": "P2",
            "kind": "dormant_skill_cleanup",
            "summary": f"{len(prune_candidates)} dormant skill(s) over {dormant_days}d ({names}; {reclaim_body_bytes}B body / {reclaim_fm_bytes}B frontmatter reclaimable): review for archive/merge.",
        })

    return {
        "min_recurrence_threshold": min_recurrence,
        "estimated_bloat_reclaimable_bytes": reclaim_body_bytes,
        "estimated_frontmatter_reclaimable_bytes": reclaim_fm_bytes,
        "prune_or_merge_skill_candidates": prune_candidates,
        "protected_core_dormant_skills": protected_dormant,
        "recurring_failure_remediations": recurring_failures,
        "hook_friction_analysis": hook_friction,
        "qa_quality_signals": qa_signals,
        "recommended_actions": recommended_actions,
    }


def render_dreaming_markdown(report: dict) -> str:
    d = report.get("dreaming_distillation") or {}
    lines = [
        "# Dreaming Distillation Digest",
        "",
        f"- **Generated At**: `{report.get('generated_at', '')}`",
        f"- **Window**: recent `{report.get('window_days', 14)}d` / dormant `{report.get('dormant_window_days', 30)}d`",
        f"- **Scanned**: `{report.get('conversations_scanned_recent', 0)}` recent conversations / `{report.get('steps_scanned_recent', 0)}` steps",
        f"- **Reclaimable Dormant Skill Footprint**: `{d.get('estimated_bloat_reclaimable_bytes', 0)}B` body (`{d.get('estimated_frontmatter_reclaimable_bytes', 0)}B` frontmatter)",
        "",
        "## Prioritized Actions",
    ]
    actions = d.get("recommended_actions") or []
    if not actions:
        lines.append("- No urgent cleanup or hardening actions detected.")
    else:
        for act in actions:
            lines.append(f"- **[{act.get('priority', 'P2')}]** `{act.get('kind', '')}`: {act.get('summary', '')}")

    lines.extend(["", "## Dormant Skill Candidates"])
    prunes = d.get("prune_or_merge_skill_candidates") or []
    if not prunes:
        lines.append("- None")
    else:
        for p in prunes:
            lines.append(
                f"- `{p['skill']}` ({p['skill_md_bytes']}B body / {p['frontmatter_bytes']}B frontmatter, dormant >= {p['dormant_days']}d): {p['action']}"
            )

    lines.extend(["", "## Recurring Failure Remediations"])
    recs = d.get("recurring_failure_remediations") or []
    if not recs:
        lines.append("- None")
    else:
        for r in recs:
            lines.append(f"- `{r['category']}` (x{r['count']}, layer=`{r['target_layer']}`): {r['action']}")
    lines.append("")
    return "\n".join(lines)


def process_transcript_lines(
    lines: list[str],
    org_skill_set: set[str],
    is_recent: bool,
) -> dict:
    convo_skills: set[str] = set()
    pending_tool_calls: collections.deque[tuple[str, str]] = collections.deque()
    model_stats: dict[str, dict[str, int]] = collections.defaultdict(
        lambda: {"turns": 0, "input_tokens": 0, "cache_read_tokens": 0, "output_tokens": 0}
    )
    failure_buckets: collections.Counter[str] = collections.Counter()
    failure_samples: dict[str, list[str]] = collections.defaultdict(list)
    qa_pass = 0
    qa_fail = 0
    qa_fail_samples: list[str] = []
    steps_count = 0

    for ln in lines:
        if not ln.strip():
            continue
        try:
            obj = json.loads(ln)
        except Exception:
            continue

        if is_recent:
            steps_count += 1

        stype = obj.get("type", "")
        content = str(obj.get("content") or "")

        if stype == "USER_INPUT":
            pending_tool_calls.clear()
            user_req_m = re.search(r"<USER_REQUEST>([\s\S]*?)</USER_REQUEST>", content)
            req_body = user_req_m.group(1) if user_req_m else content[:500]
            for sm in SLASH_CMD_RE.finditer(req_body):
                cand = sm.group(1).lower()
                if cand in org_skill_set:
                    convo_skills.add(cand)
            for pm in SKILL_PATH_RE.finditer(content):
                cand = pm.group(1).lower()
                if cand in org_skill_set:
                    convo_skills.add(cand)

        elif stype == "PLANNER_RESPONSE":
            # Reset per-turn tool_calls queue so denied/backgrounded calls from prior turns never drift
            pending_tool_calls.clear()
            if is_recent:
                model_name = str(obj.get("model") or "unknown")
                ms = model_stats[model_name]
                ms["turns"] += 1
                ms["input_tokens"] += int(obj.get("input_tokens") or 0)
                ms["cache_read_tokens"] += int(obj.get("cache_read_tokens") or 0)
                ms["output_tokens"] += int(obj.get("output_tokens") or 0)

            for tc in obj.get("tool_calls") or []:
                if not isinstance(tc, dict):
                    continue
                tc_name = str(tc.get("name") or "")
                tc_args = tc.get("args") or {}
                cmd_str = ""
                if tc_name == "run_command" and isinstance(tc_args, dict):
                    cmd_str = _unquote_cmd_arg(
                        tc_args.get("CommandLine") or tc_args.get("command") or tc_args.get("commandLine") or ""
                    )
                pending_tool_calls.append((tc_name, cmd_str))
                raw_args = json.dumps(tc_args, ensure_ascii=False)
                norm_args = raw_args.replace("\\\\", "/")
                for pm in SKILL_PATH_RE.finditer(norm_args):
                    cand = pm.group(1).lower()
                    if cand in org_skill_set:
                        convo_skills.add(cand)

        elif stype == "GENERIC" and is_recent:
            tc_name, matched_cmd = pending_tool_calls.popleft() if pending_tool_calls else ("", "")
            status = str(obj.get("status") or "")
            has_err, exit_m, err_body = detect_generic_step_failure(status, content)
            if has_err:
                bucket = classify_failure(err_body)
                if (
                    bucket == "nonzero_exit_1"
                    and tc_name == "run_command"
                    and exit_m is not None
                    and is_benign_probe_exit_1(matched_cmd, err_body)
                ):
                    bucket = "benign_probe_exit_1"
                failure_buckets[bucket] += 1
                if len(failure_samples[bucket]) < 3:
                    first_err_line = ""
                    for cl in err_body.splitlines():
                        cl_s = cl.strip()
                        if cl_s and not cl_s.startswith(("Created At:", "Completed At:", "Showing lines")):
                            first_err_line = cl_s
                            if any(k in cl_s.lower() for k in ("error", "fail", "exception", "denied", "block", "exited with code")):
                                break
                    sample_str = redact(first_err_line or err_body[:160])
                    if sample_str and sample_str not in failure_samples[bucket]:
                        failure_samples[bucket].append(sample_str)

        elif stype == "SYSTEM_MESSAGE" and is_recent:
            pending_tool_calls.clear()
            if "still running after" in content:
                failure_buckets["tool_timeout_or_hang"] += 1
            elif "was canceled with result" in content:
                failure_buckets["user_canceled_step"] += 1
            qa_verdict = classify_qa_verdict(content)
            if qa_verdict == "PASS":
                qa_pass += 1
            elif qa_verdict == "FAIL":
                qa_fail += 1
                if len(qa_fail_samples) < 5:
                    qa_fail_samples.append(extract_qa_fail_excerpt(content, max_len=400))

    return {
        "convo_skills": convo_skills,
        "steps_count": steps_count,
        "model_stats": model_stats,
        "failure_buckets": failure_buckets,
        "failure_samples": failure_samples,
        "qa_pass": qa_pass,
        "qa_fail": qa_fail,
        "qa_fail_samples": qa_fail_samples,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Mine local Antigravity trajectories for self-evolution insights")
    parser.add_argument("--root", default="", help="Repository root")
    parser.add_argument("--days", type=int, default=14, help="Lookback window in days for error/model mining (default 14)")
    parser.add_argument("--dormant-days", type=int, default=30, help="Lookback window in days for dormant skill detection (default 30)")
    parser.add_argument("--out", default="", help="Write UTF-8 JSON report directly to file path")
    parser.add_argument("--emit-eval-candidates", default="", help="Write redacted regression eval candidate JSON derived from failure hotspots and QA fails")
    parser.add_argument("--compare-baseline", default="", help="Compare metrics against a previous trajectories JSON snapshot")
    parser.add_argument("--fail-on-regression", action="store_true", help="Exit with code 1 if --compare-baseline detects a regression")
    parser.add_argument("--dreaming-min-recurrence", type=int, default=3, help="Minimum failure count to surface in dreaming_distillation (default 3)")
    parser.add_argument("--dreaming-out", default="", help="Write UTF-8 Markdown Dreaming distillation digest to file path")
    parser.add_argument("--fleet-dir", default="", help="Optional multi-PC fleet telemetry directory to share/merge skill usage")
    parser.add_argument("--no-fleet", action="store_true", help="Disable multi-PC fleet skill usage read/write")
    args = parser.parse_args()

    repo_root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parents[2]
    org_skills = list_org_skills(repo_root)
    org_skill_set = set(org_skills)

    scan_days = max(args.days, args.dormant_days)
    all_files = find_transcripts(scan_days)
    recent_cutoff = time.time() - (args.days * 86400)

    skill_hits_recent: collections.Counter[str] = collections.Counter()
    skill_hits_dormant_window: collections.Counter[str] = collections.Counter()
    model_stats: dict[str, dict[str, int]] = collections.defaultdict(
        lambda: {"turns": 0, "input_tokens": 0, "cache_read_tokens": 0, "output_tokens": 0}
    )
    failure_buckets: collections.Counter[str] = collections.Counter()
    failure_samples: dict[str, list[str]] = collections.defaultdict(list)
    qa_pass = 0
    qa_fail = 0
    qa_fail_samples: list[str] = []

    recent_convos = 0
    total_steps = 0

    for tf in all_files:
        is_recent = tf.stat().st_mtime >= recent_cutoff
        if is_recent:
            recent_convos += 1

        try:
            lines = tf.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue

        res = process_transcript_lines(lines, org_skill_set, is_recent)
        total_steps += res["steps_count"]
        for m_name, st in res["model_stats"].items():
            ms = model_stats[m_name]
            ms["turns"] += st["turns"]
            ms["input_tokens"] += st["input_tokens"]
            ms["cache_read_tokens"] += st["cache_read_tokens"]
            ms["output_tokens"] += st["output_tokens"]
        failure_buckets.update(res["failure_buckets"])
        for bkt, samps in res["failure_samples"].items():
            for s in samps:
                if len(failure_samples[bkt]) < 3 and s not in failure_samples[bkt]:
                    failure_samples[bkt].append(s)
        qa_pass += res["qa_pass"]
        qa_fail += res["qa_fail"]
        for qfs in res["qa_fail_samples"]:
            if len(qa_fail_samples) < 5:
                qa_fail_samples.append(qfs)

        for sk in res["convo_skills"]:
            skill_hits_dormant_window[sk] += 1
            if is_recent:
                skill_hits_recent[sk] += 1

    model_summary = {}
    for m_name, st in sorted(model_stats.items(), key=lambda kv: kv[1]["turns"], reverse=True):
        inp = st["input_tokens"]
        cache = st["cache_read_tokens"]
        denom = inp + cache
        model_summary[m_name] = {
            "turns": st["turns"],
            "uncached_input_tokens": inp,
            "cache_read_tokens": cache,
            "cache_hit_ratio": round(cache / denom, 3) if denom > 0 else 0.0,
            "output_tokens": st["output_tokens"],
        }

    generated_iso = dt.datetime.now(dt.timezone.utc).isoformat()
    grace_days = min(14, max(1, int(args.dormant_days) // 2))
    newly_added_grace_skills = [sk for sk in org_skills if is_newly_added_skill(repo_root, sk, grace_days=grace_days)]
    grace_set = set(newly_added_grace_skills)
    local_dormant_skills = [sk for sk in org_skills if skill_hits_dormant_window[sk] == 0 and sk not in grace_set]
    fleet_dir: Path | None = None
    if not args.no_fleet:
        fleet_dir = Path(args.fleet_dir).expanduser().resolve() if args.fleet_dir else resolve_default_fleet_dir(repo_root)
    fleet_info = sync_and_merge_fleet_skill_usage(
        fleet_dir=fleet_dir,
        hostname=socket.gethostname(),
        generated_at=generated_iso,
        days=args.days,
        dormant_days=args.dormant_days,
        convos_dormant=len(all_files),
        recent_hits={sk: int(cnt) for sk, cnt in skill_hits_recent.items() if sk in org_skill_set},
        dormant_hits={sk: int(cnt) for sk, cnt in skill_hits_dormant_window.items() if sk in org_skill_set},
        write_local=True,
    )
    merged_dormant_hits = fleet_info["merged_dormant_window_hits"]
    dormant_skills = [sk for sk in org_skills if int(merged_dormant_hits.get(sk, 0)) == 0 and sk not in grace_set]
    hook_denial_count = int(failure_buckets.get("hook_guard_denial", 0))
    benign_probe_count = int(failure_buckets.get("benign_probe_exit_1", 0))
    user_canceled_count = int(failure_buckets.get("user_canceled_step", 0))
    true_failure_buckets = collections.Counter(
        {k: v for k, v in failure_buckets.items() if k not in NON_TRUE_ERROR_BUCKETS}
    )
    true_errors_total = sum(true_failure_buckets.values())

    report: dict = {
        "ok": True,
        "generated_at": generated_iso,
        "window_days": args.days,
        "dormant_window_days": args.dormant_days,
        "conversations_scanned_recent": recent_convos,
        "conversations_scanned_dormant_window": len(all_files),
        "steps_scanned_recent": total_steps,
        "true_tool_errors_total": true_errors_total,
        "hook_guard_denials_total": hook_denial_count,
        "benign_probe_exit_1_total": benign_probe_count,
        "user_canceled_steps_total": user_canceled_count,
        "hook_guard_denials": {
            "count": hook_denial_count,
            "samples": failure_samples.get("hook_guard_denial", []),
        },
        "benign_probe_exit_1": {
            "count": benign_probe_count,
            "samples": failure_samples.get("benign_probe_exit_1", []),
        },
        "user_canceled_steps": {
            "count": user_canceled_count,
            "samples": failure_samples.get("user_canceled_step", []),
        },
        "qa_verifier": {
            "pass_count": qa_pass,
            "fail_count": qa_fail,
            "pass_rate": round(qa_pass / (qa_pass + qa_fail), 3) if (qa_pass + qa_fail) > 0 else None,
            "recent_fail_samples": qa_fail_samples,
        },
        "failure_hotspots": [
            {
                "category": cat,
                "count": cnt,
                "samples": failure_samples[cat],
            }
            for cat, cnt in true_failure_buckets.most_common(10)
        ],
        "skill_usage": {
            "total_org_skills": len(org_skills),
            "active_in_recent_window": dict(skill_hits_recent.most_common()),
            "active_in_dormant_window_count": len(org_skills) - len(dormant_skills),
            "dormant_skills": dormant_skills,
            "local_dormant_skills": local_dormant_skills,
            "newly_added_grace_skills": newly_added_grace_skills,
            "fleet_enabled": fleet_info["enabled"],
            "fleet_machines_merged": fleet_info["machines_merged"],
        },
        "model_usage": model_summary,
    }
    report["dreaming_distillation"] = build_dreaming_distillation(
        report,
        repo_root=repo_root,
        min_recurrence=max(1, int(args.dreaming_min_recurrence)),
    )
    if args.dreaming_out:
        dream_p = Path(args.dreaming_out).resolve()
        dream_p.parent.mkdir(parents=True, exist_ok=True)
        with dream_p.open("w", encoding="utf-8", newline="\n") as df:
            df.write(render_dreaming_markdown(report))
    if args.compare_baseline:
        base_p = Path(args.compare_baseline).expanduser().resolve()
        if not base_p.exists():
            print(json.dumps({"ok": False, "error": f"Baseline file not found: {base_p}"}), file=sys.stderr)
            return 2
        prev_rep = json.loads(base_p.read_text(encoding="utf-8"))
        report["baseline_comparison"] = compute_baseline_comparison(report, prev_rep)

    if args.emit_eval_candidates:
        candidates = []
        for cat, cnt in true_failure_buckets.most_common(6):
            candidates.append({
                "source": "failure_hotspot",
                "category": cat,
                "occurrences": cnt,
                "samples": failure_samples[cat][:2],
                "suggested_layer": "org_guard.js (PreToolUse/PostToolUse/Stop)" if cat in ("other_tool_error", "file_not_found", "resource_or_path_mismatch") else "skill_or_script_unit_test",
            })
        for idx, sample in enumerate(qa_fail_samples[:5], start=1):
            candidates.append({
                "source": "qa_verifier_fail",
                "id": f"qa_fail_{idx:02d}",
                "excerpt": sample,
                "suggested_layer": "eval_harness.py / skill_unit_test",
            })
        eval_out = Path(args.emit_eval_candidates).resolve()
        eval_out.parent.mkdir(parents=True, exist_ok=True)
        with eval_out.open("w", encoding="utf-8", newline="\n") as ef:
            ef.write(
                json.dumps(
                    {
                        "schema_version": 1,
                        "generated_at": report["generated_at"],
                        "window_days": args.days,
                        "candidates": candidates,
                    },
                    ensure_ascii=False,
                    indent=2,
                )
                + "\n"
            )

    payload = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        out_p = Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        with out_p.open("w", encoding="utf-8", newline="\n") as of:
            of.write(payload + "\n")
        print(f"WROTE: {out_p} ({out_p.stat().st_size}B, convos={recent_convos})")
    else:
        print(payload)
    if args.fail_on_regression and report.get("baseline_comparison", {}).get("regression_detected"):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
