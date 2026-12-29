#!/usr/bin/env python3
"""
nobuyukitakahashi 組織整合性・品質機械監査スクリプト (07_QA_Dept)
- ルールファイル 24,000 バイト上限 ＆ UTF-8 (BOMなし) 検証
- 全スキル SKILL.md YAML Frontmatter ＆ 相対リンク検証
- INDEX.md 全12ジャンル見出し整合 ＆ 相対リンク実在性検証
- 04_Delivery_Dept/outputs/<genre>/ 直置きファイル違反検出
- プラグイン hooks.json / JS 構文検証
- .agents/ 配下 .ps1 (純粋ASCII/BOMなし)・.sh (LF/BOMなし)・ローカルMCP JS構文検証
"""
from __future__ import annotations

from datetime import datetime, timezone
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from urllib.parse import unquote

GENRES = [
    "blender",
    "illustrator",
    "photoshop",
    "davinci",
    "writing",
    "premiere",
    "aftereffects",
    "moho",
    "pano2vr",
    "krpano",
    "ptgui",
    "web",
]

RULE_LIMIT_BYTES = 24_000
RULE_TOTAL_WARN_BYTES = 38_500
RULE_BUDGET_WARN_TOKENS = 12_000  # Leaves ~8,000 tokens headroom under AGY defaultRulesBudget (20,000)
SKILL_FM_SINGLE_WARN_BYTES = 400
SKILL_BODY_SINGLE_WARN_BYTES = 4_500
SKILL_FM_TOTAL_WARN_BYTES = 16_000
ACTIVE_TOTAL_SKILLS_WARN_COUNT = 60
ACTIVE_TOTAL_SKILL_FM_WARN_BYTES = 20_000
MAX_ALWAYS_ON_MCP_SERVERS_WARN = 2
DESIGN_JIT_PLUGIN_NAMES = frozenset({"mobbin", "stitch", "figma"})
JIT_PROFILE_PLUGIN_MAP: dict[str, frozenset[str]] = {
    "design": DESIGN_JIT_PLUGIN_NAMES,
    "suno": frozenset({"suno-mcp-plugin"}),
    "media": frozenset({"suno-mcp-plugin", "dreamina-plugin", "kling-ai"}),
}
DESIGN_PROFILE_MAX_SKILLS_WARN = 62
DESIGN_PROFILE_MAX_SKILL_FM_WARN_BYTES = 22_000
DESIGN_PROFILE_MAX_MCP_SERVERS_WARN = 5
INDEX_SINGLE_LINE_WARN_BYTES = 850
LINK_RE = re.compile(r"\]\(([^)]+)\)")
DRIVE_CONFLICT_NAME_RE = re.compile(r"\s\(\d+\)(?:$|\.)")
DEFAULT_RATCHET_REL = Path("05_System_Evolution_Dept") / "state" / "org_quality_ratchet.json"
RATCHET_SPECS: dict[str, dict[str, int]] = {
    "warnings_count": {"headroom": 0, "hard_cap": 0},
    "direct_delivery_violations": {"headroom": 0, "hard_cap": 0},
    "rule_files_total_bytes": {"headroom": 1_500, "hard_cap": RULE_TOTAL_WARN_BYTES},
    "rule_estimated_tokens": {"headroom": 400, "hard_cap": RULE_BUDGET_WARN_TOKENS},
    "skills_frontmatter_bytes": {"headroom": 800, "hard_cap": SKILL_FM_TOTAL_WARN_BYTES},
    "active_total_skills_frontmatter_bytes": {"headroom": 800, "hard_cap": ACTIVE_TOTAL_SKILL_FM_WARN_BYTES},
}

_REMEDIATION_RULES: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"UTF-8 BOM detected", re.I), "Rewrite the file as UTF-8 without BOM and re-run verify_org.py."),
    (re.compile(r"Broken .* link:", re.I), "Fix or remove the broken relative Markdown link target, then re-run verify_org.py."),
    (re.compile(r"Rule exceeds 24,000B limit", re.I), "Extract details from the rule into references/*.md so the file stays <= 24,000B."),
    (re.compile(r"Missing (?:valid 'trigger:'|YAML frontmatter)|Invalid (?:agent )?frontmatter", re.I), "Add valid YAML frontmatter (trigger: for .agents/rules/*.md; name: and description: for skills/agents)."),
    (re.compile(r"Google Drive conflict", re.I), "Run 'node .agents/skills/pc-env-sync/scripts/env_doctor.js heal-git' (or verify 'git status' and restore any deleted 'D' original via 'git checkout -- <orig>' BEFORE removing the '(1)' conflict copy), then run sync_pc_env."),
    (re.compile(r"Stale non-canonical skill folder", re.I), "Remove the stale skill folder and run .agents/skills/pc-env-sync/scripts/sync_pc_env.ps1 (or sync_mac_env.sh)."),
    (re.compile(r"Direct file outside project subfolder", re.I), "Move the file into 04_Delivery_Dept/outputs/<genre>/<project>/ and update 04_Delivery_Dept/outputs/INDEX.md."),
    (re.compile(r"Non-ASCII byte in PS1 script", re.I), "Replace non-ASCII characters in the .ps1 file with pure ASCII so Windows PowerShell 5.1 parses it safely."),
    (re.compile(r"CRLF line ending detected in shell script", re.I), "Convert the .sh file line endings to LF (without BOM)."),
    (re.compile(r"syntax error", re.I), "Run 'node --check <file>' to locate and fix the JavaScript syntax error."),
    (re.compile(r"Invalid hooks\.json", re.I), "Validate and fix JSON syntax in .agents/plugins/global-master-rules/hooks.json."),
    (re.compile(r"agy plugin validate failed", re.I), "Run 'agy plugin validate <plugin_dir>' and fix the reported plugin schema error."),
    (re.compile(r"eval_harness\.py failed", re.I), "Run 'python 05_System_Evolution_Dept/scripts/eval_harness.py' to inspect and fix failing guard cases."),
    (re.compile(r"Ratchet regression:", re.I), "Reduce bloat/warnings back within org_quality_ratchet.json ceilings, or if intentionally approved run 'python 07_QA_Dept/scripts/verify_org.py --update-baseline --allow-raise'."),
    (re.compile(r"Ratchet baseline (?:file not found|invalid)", re.I), "Regenerate the baseline via 'python 07_QA_Dept/scripts/verify_org.py --update-baseline --allow-raise'."),
    (re.compile(r"Always-on MCP bloat warning", re.I), "Run .agents/scripts/sync_pc_env.ps1 (core profile) to keep always-on MCP servers <= 2."),
    (re.compile(r"(?:Skill|Plugin skill) body is large|Skill frontmatter is verbose|frontmatter budget|Total skill frontmatter", re.I), "Condense SKILL.md frontmatter/body and move detailed specs into references/*.md."),
    (re.compile(r"<skills> catalog overflow risk", re.I), "Disable unused heavy plugins via 'agy plugin disable <name>'."),
    (re.compile(r"Zero-Net-Bloat warning|Context budget warning", re.I), "Trim or deduplicate always-on rules so total bytes <= 38,500B and estimated tokens <= 12,000."),
    (re.compile(r"INDEX\.md", re.I), "Repair 04_Delivery_Dept/outputs/INDEX.md (deduplicate projects, match genre link paths, or shorten lines <= 850B)."),
    (re.compile(r"Sidecar ", re.I), "Align .agents/sidecars/*/sidecar.json prompt commands/output paths with agent_permissions.access_grants and re-run verify_org.py."),
    (re.compile(r"(?:Missing (?:core rule|department AGENTS\.md|delivery genre directory)|Skill directory missing)", re.I), "Create or restore the missing required organization file/directory and re-run verify_org.py."),
]


def get_local_agy_state_file() -> Path:
    override = os.environ.get("AGY_LOCAL_STATE_DIR", "").strip()
    if override:
        return Path(override).expanduser().resolve() / "fleet_local_state.json"
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
        return base / "agy" / "fleet_local_state.json"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "agy" / "fleet_local_state.json"
    return Path.home() / ".local" / "state" / "agy" / "fleet_local_state.json"


def resolve_active_plugin_profile(state_file: Path | None = None) -> dict[str, object]:
    sf = state_file or get_local_agy_state_file()
    if not sf.is_file():
        return {"profile": "core", "sticky": False, "expires_at": None}
    try:
        st = json.loads(sf.read_text(encoding="utf-8"))
    except Exception:
        return {"profile": "core", "sticky": False, "expires_at": None}
    raw_prof = str(st.get("pluginProfile") or "core").lower() if isinstance(st, dict) else "core"
    if raw_prof not in JIT_PROFILE_PLUGIN_MAP:
        return {"profile": "core", "sticky": False, "expires_at": None}
    if st.get("pluginProfileSticky") is True:
        return {"profile": raw_prof, "sticky": True, "expires_at": None}
    exp_s = str(st.get("pluginProfileExpiresAt") or "").strip()
    if not exp_s:
        return {"profile": "core", "sticky": False, "expires_at": None}
    try:
        exp_dt = datetime.fromisoformat(exp_s.replace("Z", "+00:00"))
        if exp_dt.tzinfo is None:
            exp_dt = exp_dt.replace(tzinfo=timezone.utc)
        if exp_dt > datetime.now(timezone.utc):
            return {"profile": raw_prof, "sticky": False, "expires_at": exp_s}
    except Exception:
        pass
    return {"profile": "core", "sticky": False, "expires_at": exp_s}


def remediation_for(message: str) -> str:
    for pat, fix in _REMEDIATION_RULES:
        if pat.search(message):
            return fix
    return "Inspect the reported issue, apply the minimal fix in nobuyukitakahashi/, and re-run verify_org.py."


def attach_remediation(message: str) -> str:
    if "| FIX:" in message:
        return message
    return f"{message} | FIX: {remediation_for(message)}"


def _proposed_ceiling(metric_name: str, actual: int) -> int:
    spec = RATCHET_SPECS[metric_name]
    raw = actual + spec["headroom"]
    if spec["hard_cap"] > 0:
        return min(spec["hard_cap"], raw)
    return raw


def _validate_ratchet_ceilings(data: object, ratchet_path: Path) -> tuple[dict[str, int | float] | None, list[str]]:
    if not isinstance(data, dict):
        return None, [f"Ratchet baseline invalid ({ratchet_path}): root JSON must be an object"]
    ceilings = data.get("ceilings")
    if not isinstance(ceilings, dict) or not ceilings:
        return None, [f"Ratchet baseline invalid ({ratchet_path}): missing non-empty 'ceilings' dict"]

    errs: list[str] = []
    valid: dict[str, int | float] = {}
    for req_key in RATCHET_SPECS:
        if req_key not in ceilings:
            errs.append(f"Ratchet baseline invalid ({ratchet_path}): missing required ceiling '{req_key}'")
    for key, ceiling in ceilings.items():
        if key not in RATCHET_SPECS:
            errs.append(f"Ratchet baseline invalid ({ratchet_path}): unknown ceiling key '{key}'")
            continue
        if isinstance(ceiling, bool) or not isinstance(ceiling, (int, float)) or ceiling < 0:
            errs.append(f"Ratchet baseline invalid ({ratchet_path}): ceiling '{key}' must be a non-negative number")
            continue
        valid[key] = ceiling
    if errs:
        return None, errs
    return valid, []


def evaluate_ratchet(
    metrics: dict,
    ratchet_path: Path,
    strict_ratchet: bool = False,
) -> tuple[list[str], dict]:
    ratchet_errors: list[str] = []
    info: dict = {
        "enabled": False,
        "path": str(ratchet_path),
        "tightenable": {},
    }
    if not ratchet_path.exists():
        if strict_ratchet:
            ratchet_errors.append(f"Ratchet baseline file not found: {ratchet_path}")
        return ratchet_errors, info

    try:
        data = json.loads(ratchet_path.read_text(encoding="utf-8"))
    except Exception as exc:
        ratchet_errors.append(f"Ratchet baseline invalid ({ratchet_path}): {exc}")
        return ratchet_errors, info

    ceilings, schema_errs = _validate_ratchet_ceilings(data, ratchet_path)
    if schema_errs or ceilings is None:
        ratchet_errors.extend(schema_errs)
        return ratchet_errors, info

    info["enabled"] = True
    info["ceilings"] = ceilings
    for key, ceiling in ceilings.items():
        actual = metrics.get(key)
        if isinstance(actual, bool) or not isinstance(actual, (int, float)):
            ratchet_errors.append(f"Ratchet baseline invalid ({ratchet_path}): metric '{key}' missing or non-numeric in audit")
            continue
        if actual > ceiling:
            ratchet_errors.append(
                f"Ratchet regression: {key}={actual} exceeds baseline ceiling {ceiling}"
            )
        else:
            proposed = _proposed_ceiling(key, int(actual))
            if proposed < ceiling:
                info["tightenable"][key] = {"current_ceiling": ceiling, "proposed_ceiling": proposed, "actual": actual}
    return ratchet_errors, info


def update_ratchet_baseline(
    metrics: dict,
    ratchet_path: Path,
    allow_raise: bool = False,
) -> tuple[bool, dict, str]:
    existing_ceilings: dict[str, int] = {}
    if ratchet_path.exists():
        try:
            prev = json.loads(ratchet_path.read_text(encoding="utf-8"))
        except Exception as exc:
            if not allow_raise:
                return False, {}, f"Existing ratchet baseline is corrupt ({exc}); pass --allow-raise to regenerate."
            prev = None
        if prev is not None:
            valid_ceilings, schema_errs = _validate_ratchet_ceilings(prev, ratchet_path)
            if schema_errs or valid_ceilings is None:
                if not allow_raise:
                    return (
                        False,
                        {},
                        "Existing ratchet baseline schema is invalid ("
                        + "; ".join(schema_errs)
                        + "); pass --allow-raise to regenerate.",
                    )
            else:
                existing_ceilings = {k: int(v) for k, v in valid_ceilings.items()}

    new_ceilings: dict[str, int] = {}
    blocked_raises: list[str] = []
    for key in RATCHET_SPECS:
        actual = int(metrics.get(key, 0))
        proposed = _proposed_ceiling(key, actual)
        if key in existing_ceilings:
            prev_c = existing_ceilings[key]
            if actual > prev_c and not allow_raise:
                blocked_raises.append(f"{key}={actual} > existing ceiling {prev_c}")
                new_ceilings[key] = prev_c
            elif allow_raise:
                new_ceilings[key] = proposed
            else:
                new_ceilings[key] = min(prev_c, proposed)
        else:
            new_ceilings[key] = proposed

    if blocked_raises:
        return (
            False,
            {},
            "Ratchet update refused to raise ceilings without --allow-raise: " + "; ".join(blocked_raises),
        )

    payload = {
        "schema_version": 1,
        "description": "Zero-Net-Bloat ratcheting quality ceilings enforced by verify_org.py (tightens downward automatically on --update-baseline; raising requires --allow-raise).",
        "ceilings": new_ceilings,
        "snapshot_metrics": {k: int(metrics.get(k, 0)) for k in RATCHET_SPECS},
    }
    ratchet_path.parent.mkdir(parents=True, exist_ok=True)
    with ratchet_path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    return True, payload, f"Updated ratchet baseline: {ratchet_path}"


def find_agy_binary() -> str | None:
    home = Path.home()
    preferred = [
        home / ".gemini" / "bin" / ("agy.exe" if os.name == "nt" else "agy"),
    ]
    if os.name == "nt":
        preferred.append(Path(os.environ.get("LOCALAPPDATA", home / "AppData" / "Local")) / "agy" / "bin" / "agy.exe")
    for cand in preferred:
        if cand.exists():
            return str(cand)
    return shutil.which("agy")


def _run_subprocess_with_retry(
    cmd: list[str],
    *,
    timeout_sec: int = 20,
    retries: int = 1,
) -> subprocess.CompletedProcess[str]:
    last_exc: subprocess.TimeoutExpired | None = None
    for attempt in range(retries + 1):
        try:
            return subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_sec,
            )
        except subprocess.TimeoutExpired as exc:
            last_exc = exc
            if attempt < retries:
                time.sleep(0.5 * (attempt + 1))
    assert last_exc is not None
    raise last_exc


def estimate_tokens(text: str) -> int:
    ascii_chars = sum(1 for ch in text if ord(ch) < 128)
    non_ascii_chars = len(text) - ascii_chars
    return int(round(ascii_chars / 4.0 + non_ascii_chars * 0.85))


def has_utf8_bom(path: Path) -> bool:
    try:
        with path.open("rb") as f:
            return f.read(3) == b"\xef\xbb\xbf"
    except OSError:
        return False


FENCE_RE = re.compile(r"```[\s\S]*?```")
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")


def check_relative_links(md_path: Path, root: Path) -> list[str]:
    broken: list[str] = []
    text = md_path.read_text(encoding="utf-8")
    cleaned = INLINE_CODE_RE.sub("", FENCE_RE.sub("", text))
    for m in LINK_RE.finditer(cleaned):
        raw_target = m.group(1).strip()
        if not raw_target or raw_target.startswith(
            ("http://", "https://", "mailto:", "#", "file:///", "customization://", "conversation://")
        ):
            continue
        target = raw_target.split("#", 1)[0].strip()
        if not target:
            continue
        decoded = unquote(target)
        resolved = (md_path.parent / decoded).resolve()
        if not resolved.exists():
            broken.append(f"{md_path.relative_to(root).as_posix()} -> {raw_target}")
    return broken


def parse_frontmatter(md_path: Path) -> tuple[bool, str]:
    text = md_path.read_text(encoding="utf-8")
    if not text.startswith("---\n") and not text.startswith("---\r\n"):
        return False, "Missing YAML frontmatter start"
    lines = text.splitlines()
    end_idx = None
    for i in range(1, min(len(lines), 40)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return False, "Missing YAML frontmatter closing ---"
    fm_block = "\n".join(lines[1:end_idx])
    if not re.search(r"^name:\s*\S+", fm_block, re.MULTILINE):
        return False, "Missing 'name:' in frontmatter"
    if not re.search(r"^description:\s*", fm_block, re.MULTILINE):
        return False, "Missing 'description:' in frontmatter"
    return True, "OK"


_SIDECAR_CMD_IN_PROMPT_RE = re.compile(
    r"\b(python3?|node)\s+(?:\"([^\"\r\n]+?\.(?:py|js))\"|'([^'\r\n]+?\.(?:py|js))'|(?!-)([^\s、。）」\"'`()]+?\.(?:py|js)))"
)
_SIDECAR_OUT_FLAG_RE = re.compile(
    r"(?:--out|-o)\s+(?:\"([^\"\r\n]+)\"|'([^'\r\n]+)'|([^\s、。）」\"'`()]+))"
)
_SIDECAR_OUT_DEST_FILE_RE = re.compile(
    r"((?:[A-Za-z]:[\\/]|(?:\.agents|\d{2}_[A-Za-z0-9_]+|outputs|state|evolution_logs)[\\/])[^\s、。）」\"'`()]+?\.(?:md|jsonl?|txt|html|csv))"
    r"(?=\s*(?:に|へ)[^\n。]{0,60}?(?:保存|出力|追記|書込|書き出|格納|作成|生成))"
)
_SIDECAR_OUT_DEST_DIR_RE = re.compile(
    r"((?:[A-Za-z]:[\\/]|(?:\.agents|\d{2}_[A-Za-z0-9_]+|outputs|state|evolution_logs)[\\/])[^\s、。）」\"'`()]*?)[\\/]"
    r"(?=\s*内の[^\n。]{0,240}?(?:保存|出力|追記|書込|書き出|格納|作成|生成))"
)
_SIDECAR_GRANT_RE = re.compile(r"^([a-z_]+)\((.+)\)$")


def _norm_grant_path(p: str) -> str:
    s = p.strip().strip("\"'").replace("\\", "/").rstrip("/")
    return s.lower() if os.name == "nt" else s


def _extract_sidecar_ws_base(perms: dict | None, root: Path) -> str:
    if isinstance(perms, dict):
        uris = perms.get("workspace_uris")
        if isinstance(uris, list) and uris:
            u0 = unquote(str(uris[0]).strip())
            if u0.startswith("file:///"):
                body = u0[len("file:///") :]
                if not re.match(r"^[A-Za-z]:/", body):
                    body = "/" + body
                return body.replace("\\", "/").rstrip("/")
    return root.as_posix().rstrip("/")


def _resolve_against_ws(raw_p: str, ws_base: str) -> str:
    clean = raw_p.strip().strip("\"'").replace("\\", "/")
    if re.match(r"^(?:[A-Za-z]:/|/)", clean):
        return clean.rstrip("/")
    return f"{ws_base}/{clean.lstrip('/')}".rstrip("/")


def _extract_sidecar_output_paths(prompt_text: str, ws_base: str) -> list[str]:
    found: list[str] = []
    seen: set[str] = set()
    for pat in (_SIDECAR_OUT_FLAG_RE, _SIDECAR_OUT_DEST_FILE_RE, _SIDECAR_OUT_DEST_DIR_RE):
        for m in pat.finditer(prompt_text):
            raw_p = next((g.strip() for g in m.groups() if g and g.strip()), "")
            if not raw_p:
                continue
            resolved = _resolve_against_ws(raw_p, ws_base)
            key = _norm_grant_path(resolved)
            if key not in seen:
                seen.add(key)
                found.append(resolved)
    return found


def _resolve_repo_local_path(raw_path: str, root: Path, ws_base: str = "") -> Path | None:
    eff = _resolve_against_ws(raw_path, ws_base) if ws_base else raw_path
    norm_raw = _norm_grant_path(eff)
    norm_root = _norm_grant_path(root.as_posix())
    if norm_raw == norm_root:
        return root
    if norm_raw.startswith(norm_root + "/"):
        rel_part = eff.strip().strip("\"'").replace("\\", "/")[len(root.as_posix().rstrip("/")) + 1 :]
        return root / rel_part
    marker = "/nobuyukitakahashi/"
    idx = norm_raw.find(marker)
    if root.name.lower() == "nobuyukitakahashi" and idx != -1:
        clean = eff.strip().strip("\"'").replace("\\", "/")
        rel_part = clean[idx + len(marker) :]
        return root / rel_part
    return None


def audit_sidecars(root: Path) -> tuple[list[str], int]:
    sidecar_errors: list[str] = []
    sidecars_dir = root / ".agents" / "sidecars"
    if not sidecars_dir.is_dir():
        return sidecar_errors, 0

    checked = 0
    for sc_path in sorted(sidecars_dir.glob("*/sidecar.json")):
        checked += 1
        rel = sc_path.relative_to(root).as_posix()
        if has_utf8_bom(sc_path):
            sidecar_errors.append(f"Sidecar UTF-8 BOM detected: {rel}")
        try:
            data = json.loads(sc_path.read_text(encoding="utf-8"))
        except Exception as exc:
            sidecar_errors.append(f"Sidecar invalid JSON ({rel}): {exc}")
            continue
        if not isinstance(data, dict):
            sidecar_errors.append(f"Sidecar root must be a JSON object: {rel}")
            continue

        args_list = data.get("args")
        perms = data.get("agent_permissions")
        grants_raw = perms.get("access_grants") if isinstance(perms, dict) else None
        if not isinstance(args_list, list) or not args_list:
            sidecar_errors.append(f"Sidecar missing non-empty 'args' list: {rel}")
            continue
        if not isinstance(grants_raw, list) or not grants_raw:
            sidecar_errors.append(f"Sidecar missing non-empty 'agent_permissions.access_grants': {rel}")
            continue

        ws_base = _extract_sidecar_ws_base(perms if isinstance(perms, dict) else None, root)
        cmd_grants: list[str] = []
        write_grants: list[str] = []
        for g in grants_raw:
            if not isinstance(g, str):
                continue
            gm = _SIDECAR_GRANT_RE.match(g.strip())
            if not gm:
                sidecar_errors.append(f"Sidecar malformed access_grant '{g}' in {rel}")
                continue
            g_kind, g_val = gm.group(1), gm.group(2).strip()
            if g_kind == "command":
                cm = re.match(r"^(python3?|node)\s+(.+?\.(?:py|js))(.*)$", g_val.strip())
                if cm:
                    g_runner, g_script, g_rest = cm.group(1), cm.group(2).strip(), cm.group(3)
                    g_resolved = _resolve_against_ws(g_script, ws_base)
                    norm_cmd = re.sub(r"\s+", " ", f"{g_runner} {g_resolved}{g_rest}".replace("\\", "/")).strip()
                    local_script = _resolve_repo_local_path(g_resolved, root, ws_base)
                    if local_script is not None and not local_script.is_file():
                        sidecar_errors.append(
                            f"Sidecar command grant references missing repo script in {rel}: {g_script}"
                        )
                else:
                    norm_cmd = re.sub(r"\s+", " ", g_val.replace("\\", "/")).strip()
                cmd_grants.append(norm_cmd.lower() if os.name == "nt" else norm_cmd)
            elif g_kind == "write_file":
                write_grants.append(_norm_grant_path(_resolve_against_ws(g_val, ws_base)))

        prompt_text = "\n".join(str(x) for x in args_list if isinstance(x, str))
        seen_cmds: set[tuple[str, str]] = set()
        for m in _SIDECAR_CMD_IN_PROMPT_RE.finditer(prompt_text):
            runner = m.group(1)
            script_p = (m.group(2) or m.group(3) or m.group(4) or "").strip()
            if not script_p:
                continue
            resolved_script = _resolve_against_ws(script_p, ws_base)
            key = (runner.lower(), _norm_grant_path(resolved_script))
            if key in seen_cmds:
                continue
            seen_cmds.add(key)

            expected_cmd = f"{runner} {resolved_script}"
            expected_cmp = expected_cmd.lower() if os.name == "nt" else expected_cmd
            if not any(
                expected_cmp == cg or expected_cmp.startswith(cg + " ") or expected_cmp.startswith(cg + "/")
                for cg in cmd_grants
            ):
                sidecar_errors.append(
                    f"Sidecar missing command access_grant in {rel} for prompt command: '{runner} {script_p}'"
                )
            local_script = _resolve_repo_local_path(resolved_script, root, ws_base)
            if local_script is not None and not local_script.is_file():
                sidecar_errors.append(
                    f"Sidecar prompt references missing repo script in {rel}: '{script_p}'"
                )

        for out_resolved in _extract_sidecar_output_paths(prompt_text, ws_base):
            norm_out = _norm_grant_path(out_resolved)
            if not any(norm_out == wg or norm_out.startswith(wg + "/") for wg in write_grants):
                sidecar_errors.append(
                    f"Sidecar missing write_file access_grant in {rel} covering output path: '{out_resolved}'"
                )

    return sidecar_errors, checked


def inspect_files_report(paths: list[str]) -> tuple[list[dict], bool]:
    rows: list[dict] = []
    if not paths:
        return rows, False
    all_ok = True
    inspected_files = 0
    for raw in paths:
        if not str(raw).strip():
            rows.append({"path": str(raw), "exists": False})
            all_ok = False
            continue
        p = Path(raw).expanduser().resolve()
        if not p.exists():
            rows.append({"path": str(p), "exists": False})
            all_ok = False
            continue
        if p.is_dir():
            rows.append({"path": str(p), "exists": True, "is_dir": True})
            continue
        inspected_files += 1
        data = p.read_bytes()
        bom = data.startswith(b"\xef\xbb\xbf")
        lines = data.count(b"\n") + (1 if data and not data.endswith(b"\n") else 0)
        ext = p.suffix.lower()
        syntax_ok: bool | None = None
        syntax_err: str | None = None
        if ext == ".json":
            try:
                json.loads(data.decode("utf-8-sig"))
                syntax_ok = True
            except Exception as exc:
                syntax_ok = False
                syntax_err = str(exc)[:160]
        elif ext == ".py":
            try:
                compile(data.decode("utf-8-sig"), str(p), "exec")
                syntax_ok = True
            except Exception as exc:
                syntax_ok = False
                syntax_err = str(exc)[:160]
        elif ext == ".js":
            proc = _run_subprocess_with_retry(["node", "--check", str(p)], timeout_sec=20, retries=1)
            syntax_ok = proc.returncode == 0
            if not syntax_ok:
                syntax_err = (proc.stderr or proc.stdout).strip()[:160]
        elif ext == ".ps1":
            non_ascii = any(b >= 128 for b in data)
            syntax_ok = not non_ascii
            if non_ascii:
                syntax_err = "Non-ASCII byte detected in PS1 script"
        elif ext == ".sh":
            has_crlf = b"\r\n" in data
            syntax_ok = not has_crlf
            if has_crlf:
                syntax_err = "CRLF line ending detected in shell script"
        if bom or syntax_ok is False:
            all_ok = False
        rows.append(
            {
                "path": str(p),
                "exists": True,
                "bytes": len(data),
                "lines": lines,
                "has_bom": bom,
                "syntax_ok": syntax_ok,
                "syntax_error": syntax_err,
            }
        )
    if inspected_files == 0:
        all_ok = False
    return rows, all_ok


def run_audit(
    root: Path,
    ratchet_file: Path | None = None,
    strict_ratchet: bool = False,
) -> dict:
    errors: list[str] = []
    warnings: list[str] = []
    metrics: dict = {}

    # 1. Rules size, BOM, and links
    rule_files: list[Path] = []
    seen_rules: set[Path] = set()
    for rel in [
        "AGENTS.md",
        ".agents/rules/global-policy.md",
        ".agents/plugins/global-master-rules/rules/AGENTS.md",
    ]:
        p = root / rel
        if p.exists():
            rule_files.append(p)
            seen_rules.add(p.resolve())
        else:
            errors.append(f"Missing core rule file: {rel}")

    # Dynamically discover all workspace rules under .agents/rules/*.md
    ws_rules_dir = root / ".agents" / "rules"
    if ws_rules_dir.exists():
        for wr in sorted(ws_rules_dir.glob("*.md")):
            if wr.resolve() not in seen_rules:
                rule_files.append(wr)
                seen_rules.add(wr.resolve())

    for d in sorted(root.iterdir()):
        if d.is_dir() and re.match(r"^\d{2}_", d.name):
            am = d / "AGENTS.md"
            if am.exists():
                rule_files.append(am)
            else:
                errors.append(f"Missing department AGENTS.md: {d.name}/AGENTS.md")

    total_rule_bytes = 0
    total_rule_tokens = 0
    for rf in rule_files:
        sz = rf.stat().st_size
        total_rule_bytes += sz
        total_rule_tokens += estimate_tokens(rf.read_text(encoding="utf-8"))
        rel = rf.relative_to(root).as_posix()
        if sz > RULE_LIMIT_BYTES:
            errors.append(f"Rule exceeds 24,000B limit ({sz}B): {rel}")
        if has_utf8_bom(rf):
            errors.append(f"UTF-8 BOM detected: {rel}")
        for brk in check_relative_links(rf, root):
            errors.append(f"Broken rule link: {brk}")
        # .agents/rules/*.md (other than standalone AGENTS.md / GEMINI.md) must declare trigger: frontmatter
        if rel.startswith(".agents/rules/") and rf.name not in ("AGENTS.md", "GEMINI.md"):
            rtxt = rf.read_text(encoding="utf-8")
            if not (rtxt.startswith("---\n") or rtxt.startswith("---\r\n")):
                errors.append(f"Missing YAML frontmatter with 'trigger:' in workspace rule: {rel}")
            else:
                rlines = rtxt.splitlines()
                rend = next((i for i in range(1, min(len(rlines), 25)) if rlines[i].strip() == "---"), None)
                rfm = "\n".join(rlines[1:rend]) if rend else ""
                if not re.search(r"^trigger:\s*(always_on|model_decision|glob|manual)\b", rfm, re.MULTILINE):
                    errors.append(f"Missing valid 'trigger:' in workspace rule frontmatter: {rel}")
    if total_rule_bytes > RULE_TOTAL_WARN_BYTES:
        warnings.append(
            f"Zero-Net-Bloat warning: total rule bytes ({total_rule_bytes}B) exceeds {RULE_TOTAL_WARN_BYTES}B target."
        )
    if total_rule_tokens > RULE_BUDGET_WARN_TOKENS:
        warnings.append(
            f"Context budget warning: estimated always-on rule tokens ({total_rule_tokens}) exceeds {RULE_BUDGET_WARN_TOKENS} (AGY cap=20,000)."
        )
    metrics["rule_files_count"] = len(rule_files)
    metrics["rule_files_total_bytes"] = total_rule_bytes
    metrics["rule_estimated_tokens"] = total_rule_tokens

    # 2. Skills frontmatter, BOM, frontmatter token economy, and links
    skills_dir = root / ".agents" / "skills"
    skill_count = 0
    fm_total_bytes = 0
    if skills_dir.exists():
        for sd in sorted(skills_dir.iterdir()):
            if not sd.is_dir():
                continue
            sk = sd / "SKILL.md"
            if not sk.exists():
                errors.append(f"Skill directory missing SKILL.md: {sd.name}")
                continue
            skill_count += 1
            if has_utf8_bom(sk):
                errors.append(f"UTF-8 BOM detected: .agents/skills/{sd.name}/SKILL.md")
            ok, msg = parse_frontmatter(sk)
            if not ok:
                errors.append(f"Invalid frontmatter in {sd.name}/SKILL.md: {msg}")
            else:
                sk_lines = sk.read_text(encoding="utf-8").splitlines()
                end_i = next((i for i in range(1, min(len(sk_lines), 40)) if sk_lines[i].strip() == "---"), 0)
                fm_bytes = len("\n".join(sk_lines[1:end_i]).encode("utf-8"))
                fm_total_bytes += fm_bytes
                if fm_bytes > SKILL_FM_SINGLE_WARN_BYTES:
                    warnings.append(f"Skill frontmatter is verbose ({fm_bytes}B > {SKILL_FM_SINGLE_WARN_BYTES}B): {sd.name}/SKILL.md")
            sk_sz = sk.stat().st_size
            if sk_sz > SKILL_BODY_SINGLE_WARN_BYTES:
                warnings.append(
                    f"Skill body is large ({sk_sz}B > {SKILL_BODY_SINGLE_WARN_BYTES}B): {sd.name}/SKILL.md; extract details to references/."
                )
            for brk in check_relative_links(sk, root):
                errors.append(f"Broken skill link: {brk}")
            # Deep audit all markdown docs under the skill directory (e.g. references/*.md)
            for sub_md in sorted(sd.rglob("*.md")):
                if sub_md == sk:
                    continue
                sub_rel = sub_md.relative_to(root).as_posix()
                if has_utf8_bom(sub_md):
                    errors.append(f"UTF-8 BOM detected: {sub_rel}")
                for brk in check_relative_links(sub_md, root):
                    errors.append(f"Broken skill reference link: {brk}")
    if skill_count == 0:
        errors.append("Skill directory missing or empty: 0 skills found under .agents/skills")
    if fm_total_bytes > SKILL_FM_TOTAL_WARN_BYTES:
        warnings.append(f"Total skill frontmatter bytes ({fm_total_bytes}B) exceeds {SKILL_FM_TOTAL_WARN_BYTES}B.")
    metrics["skills_count"] = skill_count
    metrics["skills_frontmatter_bytes"] = fm_total_bytes

    # 2.1 Google Drive conflict copy (" (1)") & stale ~/.gemini/config/skills hygiene check
    agents_tree = root / ".agents"
    if agents_tree.exists():
        for item_p in sorted(agents_tree.rglob("*")):
            if DRIVE_CONFLICT_NAME_RE.search(item_p.name):
                errors.append(
                    f"Google Drive conflict copy detected in repo: {item_p.relative_to(root).as_posix()}"
                )
    if root.name == "nobuyukitakahashi":
        global_skills_dir = Path.home() / ".gemini" / "config" / "skills"
        canonical_skills = (
            {sd.name for sd in skills_dir.iterdir() if sd.is_dir() and (sd / "SKILL.md").exists()}
            if skills_dir.exists()
            else set()
        )
        if global_skills_dir.exists() and canonical_skills:
            for gsd in sorted(global_skills_dir.iterdir()):
                if not gsd.is_dir():
                    continue
                if DRIVE_CONFLICT_NAME_RE.search(gsd.name):
                    errors.append(
                        f"Google Drive conflict skill folder in ~/.gemini/config/skills: '{gsd.name}' (run sync_pc_env)"
                    )
                elif gsd.name not in canonical_skills:
                    warnings.append(
                        f"Stale non-canonical skill folder in ~/.gemini/config/skills: '{gsd.name}' (run sync_pc_env)"
                    )

    # 2.2 Installed & enabled plugin skills budget check (~/.gemini/config/plugins via `agy plugin list --json`)
    agy_bin = find_agy_binary()
    enabled_plugins_count = 0
    disabled_plugins_count = 0
    enabled_plugin_skills_count = 0
    enabled_plugin_fm_bytes = 0
    enabled_plugin_mcp_servers_count = 0
    design_jit_skills_count = 0
    design_jit_fm_bytes = 0
    design_jit_mcp_servers_count = 0
    profile_state = resolve_active_plugin_profile()
    active_plugin_profile = str(profile_state["profile"])
    active_jit_set = JIT_PROFILE_PLUGIN_MAP.get(active_plugin_profile, frozenset())
    if agy_bin:
        try:
            pproc = _run_subprocess_with_retry(
                [agy_bin, "plugin", "list", "--json"],
                timeout_sec=20,
                retries=1,
            )
            if pproc.returncode == 0 and pproc.stdout.strip():
                pdata = json.loads(pproc.stdout)
                if isinstance(pdata, list):
                    if not pdata:
                        warnings.append("Plugin skill budget scan returned empty plugin list ([]) from agy CLI")
                    for pitem in pdata:
                        if not isinstance(pitem, dict):
                            continue
                        if pitem.get("enabled"):
                            enabled_plugins_count += 1
                            p_name = str(pitem.get("name") or pitem.get("id") or "").strip().lower()
                            is_active_jit = p_name in active_jit_set
                            p_skills = pitem.get("skills") or []
                            enabled_plugin_skills_count += len(p_skills)
                            if is_active_jit:
                                design_jit_skills_count += len(p_skills)
                            p_mcps = pitem.get("mcpServers") or []
                            enabled_plugin_mcp_servers_count += len(p_mcps)
                            if is_active_jit:
                                design_jit_mcp_servers_count += len(p_mcps)
                            p_dir = Path(str(pitem.get("path") or ""))
                            if p_dir.exists():
                                for psk in p_dir.glob("skills/*/SKILL.md"):
                                    try:
                                        plines = psk.read_text(encoding="utf-8", errors="replace").splitlines()
                                        pend = next((i for i in range(1, min(len(plines), 40)) if plines[i].strip() == "---"), 0)
                                        if pend > 0:
                                            b_len = len("\n".join(plines[1:pend]).encode("utf-8"))
                                            enabled_plugin_fm_bytes += b_len
                                            if is_active_jit:
                                                design_jit_fm_bytes += b_len
                                    except OSError:
                                        pass
                        else:
                            disabled_plugins_count += 1
        except Exception as exc:
            warnings.append(f"Plugin skill budget scan skipped: {exc}")

    is_jit_profile = active_plugin_profile in JIT_PROFILE_PLUGIN_MAP
    raw_active_total_skills = skill_count + enabled_plugin_skills_count
    raw_active_total_fm_bytes = fm_total_bytes + enabled_plugin_fm_bytes
    core_baseline_fm_bytes = raw_active_total_fm_bytes - (design_jit_fm_bytes if is_jit_profile else 0)

    metrics["active_plugin_profile"] = active_plugin_profile
    metrics["enabled_plugins_count"] = enabled_plugins_count
    metrics["disabled_plugins_count"] = disabled_plugins_count
    metrics["enabled_plugin_skills_count"] = enabled_plugin_skills_count
    metrics["enabled_plugin_skills_frontmatter_bytes"] = enabled_plugin_fm_bytes
    metrics["design_jit_skills_frontmatter_bytes"] = design_jit_fm_bytes
    metrics["raw_active_total_skills_count"] = raw_active_total_skills
    metrics["raw_active_total_skills_frontmatter_bytes"] = raw_active_total_fm_bytes
    metrics["active_total_skills_count"] = raw_active_total_skills - (design_jit_skills_count if is_jit_profile else 0)
    metrics["active_total_skills_frontmatter_bytes"] = core_baseline_fm_bytes

    eff_skills_cap = DESIGN_PROFILE_MAX_SKILLS_WARN if is_jit_profile else ACTIVE_TOTAL_SKILLS_WARN_COUNT
    eff_fm_cap = DESIGN_PROFILE_MAX_SKILL_FM_WARN_BYTES if is_jit_profile else ACTIVE_TOTAL_SKILL_FM_WARN_BYTES

    if raw_active_total_skills > eff_skills_cap:
        warnings.append(
            f"<skills> catalog overflow risk: active skills ({raw_active_total_skills} = {skill_count} local + {enabled_plugin_skills_count} plugin) exceeds {eff_skills_cap}; disable unused heavy plugins via `agy plugin disable <name>`."
        )
    if raw_active_total_fm_bytes > eff_fm_cap:
        warnings.append(
            f"<skills> frontmatter budget warning: active frontmatter bytes ({raw_active_total_fm_bytes}B) exceeds {eff_fm_cap}B."
        )

    # 2.5 Declarative custom subagents (.agents/agents/**/*.md) validation
    custom_agents_dir = root / ".agents" / "agents"
    custom_agents_count = 0
    if custom_agents_dir.exists():
        for af in sorted(custom_agents_dir.rglob("*.md")):
            rel = af.relative_to(root).as_posix()
            if has_utf8_bom(af):
                errors.append(f"UTF-8 BOM detected: {rel}")
            if af.parent == custom_agents_dir:
                custom_agents_count += 1
                ok, msg = parse_frontmatter(af)
                if not ok:
                    errors.append(f"Invalid agent frontmatter in {rel}: {msg}")
            for brk in check_relative_links(af, root):
                errors.append(f"Broken agent link: {brk}")
    metrics["custom_agents_count"] = custom_agents_count

    # 3. Delivery INDEX.md & 12-genre integrity
    idx_path = root / "04_Delivery_Dept" / "outputs" / "INDEX.md"
    if not idx_path.exists():
        errors.append("Missing 04_Delivery_Dept/outputs/INDEX.md")
    else:
        idx_sz = idx_path.stat().st_size
        metrics["index_bytes"] = idx_sz
        if has_utf8_bom(idx_path):
            errors.append("UTF-8 BOM detected in 04_Delivery_Dept/outputs/INDEX.md")
        if idx_sz > 20_000:
            warnings.append(f"INDEX.md is large ({idx_sz}B > 20KB); summarize remarks.")
        idx_text = idx_path.read_text(encoding="utf-8")
        for g in GENRES:
            if f"`outputs/{g}/`" not in idx_text:
                errors.append(f"INDEX.md missing section header for genre: outputs/{g}/")
        for brk in check_relative_links(idx_path, root):
            errors.append(f"Broken INDEX.md link: {brk}")
        current_genre: str | None = None
        seen_projects: dict[tuple[str, str], int] = {}
        genre_set = set(GENRES)
        for ln_no, ln_txt in enumerate(idx_text.splitlines(), 1):
            ln_b = len(ln_txt.encode("utf-8"))
            if ln_b > INDEX_SINGLE_LINE_WARN_BYTES:
                warnings.append(
                    f"INDEX.md L{ln_no} is verbose ({ln_b}B > {INDEX_SINGLE_LINE_WARN_BYTES}B); summarize remarks and point to full.md."
                )
            sec_m = re.search(r"`outputs/([a-z0-9_]+)/`", ln_txt)
            if sec_m and sec_m.group(1) in genre_set:
                current_genre = sec_m.group(1)
                continue
            if ln_txt.startswith("|") and not ln_txt.startswith("| :---") and not ln_txt.startswith("| 納品日"):
                cols = [c.strip() for c in ln_txt.split("|")]
                if len(cols) >= 4:
                    proj_m = re.search(r"`([^`/]+/?)`", cols[2])
                    if proj_m:
                        proj_name = proj_m.group(1).rstrip("/")
                        g_key = current_genre or "unknown"
                        dup_key = (g_key, proj_name)
                        if dup_key in seen_projects:
                            prev_ln = seen_projects[dup_key]
                            errors.append(
                                f"INDEX.md L{ln_no} duplicate project entry '{proj_name}' in '{g_key}' (first seen at L{prev_ln})"
                            )
                        else:
                            seen_projects[dup_key] = ln_no
                    if current_genre:
                        mismatched = sorted({
                            tgt.split("/", 1)[0]
                            for tgt in LINK_RE.findall(ln_txt)
                            if "/" in tgt and tgt.split("/", 1)[0] in genre_set and tgt.split("/", 1)[0] != current_genre
                        })
                        if mismatched:
                            errors.append(
                                f"INDEX.md L{ln_no} genre mismatch: section is '{current_genre}' but links point to {mismatched}"
                            )

    # 4. Direct files in 04_Delivery_Dept/outputs/<genre>/
    direct_violations: list[str] = []
    for g in GENRES:
        gp = root / "04_Delivery_Dept" / "outputs" / g
        if not gp.exists():
            errors.append(f"Missing delivery genre directory: 04_Delivery_Dept/outputs/{g}")
            continue
        for item in gp.iterdir():
            if item.is_file() and item.name != ".gitkeep":
                direct_violations.append(item.relative_to(root).as_posix())
    if direct_violations:
        for v in direct_violations:
            errors.append(f"Direct file outside project subfolder: {v}")
    metrics["direct_delivery_violations"] = len(direct_violations)

    # 5. Hooks & plugin JSON/JS validation (including modularized scripts/guards/*.js)
    hooks_json = root / ".agents" / "plugins" / "global-master-rules" / "hooks.json"
    guard_scripts_dir = root / ".agents" / "plugins" / "global-master-rules" / "scripts"
    guard_js = guard_scripts_dir / "org_guard.js"
    if hooks_json.exists():
        try:
            json.loads(hooks_json.read_text(encoding="utf-8"))
        except Exception as exc:
            errors.append(f"Invalid hooks.json: {exc}")
        if has_utf8_bom(hooks_json):
            errors.append("UTF-8 BOM detected in hooks.json")
    else:
        warnings.append("Plugin hooks.json not found.")

    guard_js_checked = 0
    if guard_js.exists():
        for gjs in sorted(guard_scripts_dir.rglob("*.js")):
            guard_js_checked += 1
            g_rel = gjs.relative_to(root).as_posix()
            label = "org_guard.js" if gjs == guard_js else g_rel
            if has_utf8_bom(gjs):
                errors.append(f"UTF-8 BOM detected in {label}")
            proc = _run_subprocess_with_retry(["node", "--check", str(gjs)], timeout_sec=20, retries=1)
            if proc.returncode != 0:
                errors.append(f"{label} syntax error: {proc.stderr.strip()}")
    metrics["guard_js_checked"] = guard_js_checked

    # 5.2 Scheduled automation sidecars (.agents/sidecars/*/sidecar.json) prompt vs access_grants check
    sc_errs, sc_count = audit_sidecars(root)
    errors.extend(sc_errs)
    metrics["sidecars_checked"] = sc_count

    # 5.5 Repo plugins markdown/size deep audit (always run) & official `agy plugin validate` (when agy CLI is installed)
    plugins_root = root / ".agents" / "plugins"
    if plugins_root.exists():
        for p_dir in sorted(plugins_root.iterdir()):
            if not p_dir.is_dir() or not (p_dir / "plugin.json").exists():
                continue
            for p_md in sorted(p_dir.rglob("*.md")):
                p_rel = p_md.relative_to(root).as_posix()
                if has_utf8_bom(p_md):
                    errors.append(f"UTF-8 BOM detected in plugin doc: {p_rel}")
                for brk in check_relative_links(p_md, root):
                    errors.append(f"Broken plugin doc link: {brk}")
                if p_md.name == "SKILL.md" and p_md.stat().st_size > SKILL_BODY_SINGLE_WARN_BYTES:
                    warnings.append(
                        f"Plugin skill body is large ({p_md.stat().st_size}B > {SKILL_BODY_SINGLE_WARN_BYTES}B): {p_rel}; extract details to references/."
                    )

    if agy_bin and plugins_root.exists():
        all_plugins_valid = True
        validated_plugins = 0
        for p_dir in sorted(plugins_root.iterdir()):
            if not p_dir.is_dir() or not (p_dir / "plugin.json").exists():
                continue
            validated_plugins += 1
            try:
                vproc = _run_subprocess_with_retry(
                    [agy_bin, "plugin", "validate", str(p_dir)],
                    timeout_sec=20,
                    retries=1,
                )
                if vproc.returncode != 0:
                    errors.append(f"agy plugin validate failed ({p_dir.name}): {(vproc.stdout or vproc.stderr).strip()[:240]}")
                    all_plugins_valid = False
            except Exception as exc:
                warnings.append(f"agy plugin validate skipped ({p_dir.name}): {exc}")
        metrics["agy_plugin_valid"] = all_plugins_valid
        metrics["repo_plugins_validated"] = validated_plugins

    # 5.55 Root AICHANGELOG.md & evolution_logs/*.md BOM and relative link check
    changelog_p = root / "AICHANGELOG.md"
    if changelog_p.exists():
        if has_utf8_bom(changelog_p):
            errors.append("UTF-8 BOM detected in AICHANGELOG.md")
        for brk in check_relative_links(changelog_p, root):
            errors.append(f"Broken AICHANGELOG.md link: {brk}")

    # 5.6 Global always-on MCP server budget guard (~/.gemini/config/mcp_config.json + enabled plugins)
    global_mcp_cfg = Path.home() / ".gemini" / "config" / "mcp_config.json"
    if global_mcp_cfg.exists():
        try:
            mcp_data = json.loads(global_mcp_cfg.read_text(encoding="utf-8"))
            srv_map = mcp_data.get("mcpServers") if isinstance(mcp_data, dict) else {}
            global_srv_count = len(srv_map) if isinstance(srv_map, dict) else 0
            total_always_on_mcp = global_srv_count + enabled_plugin_mcp_servers_count
            core_baseline_mcp = total_always_on_mcp - (design_jit_mcp_servers_count if is_jit_profile else 0)
            eff_mcp_cap = DESIGN_PROFILE_MAX_MCP_SERVERS_WARN if is_jit_profile else MAX_ALWAYS_ON_MCP_SERVERS_WARN
            metrics["global_mcp_servers"] = global_srv_count
            metrics["enabled_plugin_mcp_servers"] = enabled_plugin_mcp_servers_count
            metrics["always_on_mcp_servers"] = total_always_on_mcp
            if core_baseline_mcp > MAX_ALWAYS_ON_MCP_SERVERS_WARN or total_always_on_mcp > eff_mcp_cap:
                warnings.append(
                    f"Always-on MCP bloat warning: {total_always_on_mcp} servers ({global_srv_count} global + {enabled_plugin_mcp_servers_count} plugin) exceeds JIT target ({MAX_ALWAYS_ON_MCP_SERVERS_WARN}); run /pc-env-sync (core profile)."
                )
        except Exception as exc:
            warnings.append(f"Global mcp_config.json audit skipped: {exc}")

    # 6. .agents/ shell scripts (PS1 ASCII/no-BOM, SH LF/no-BOM) & local MCP JS syntax
    agents_dir = root / ".agents"
    ps1_count = 0
    sh_count = 0
    mcp_js_count = 0
    if agents_dir.exists():
        for ps1 in sorted(agents_dir.rglob("*.ps1")):
            ps1_count += 1
            rel = ps1.relative_to(root).as_posix()
            raw = ps1.read_bytes()
            if raw.startswith(b"\xef\xbb\xbf"):
                errors.append(f"UTF-8 BOM detected in PS1 script: {rel}")
            if any(b >= 128 for b in raw):
                errors.append(f"Non-ASCII byte in PS1 script (breaks PowerShell 5.1 without BOM): {rel}")

        for sh in sorted(agents_dir.rglob("*.sh")):
            sh_count += 1
            rel = sh.relative_to(root).as_posix()
            raw = sh.read_bytes()
            if raw.startswith(b"\xef\xbb\xbf"):
                errors.append(f"UTF-8 BOM detected in shell script: {rel}")
            if b"\r\n" in raw:
                errors.append(f"CRLF line ending detected in shell script: {rel}")

        mcp_root = agents_dir / "mcp"
        if mcp_root.exists():
            for js_file in sorted(mcp_root.glob("*/*.js")):
                if js_file.name not in ("server.js", "cli.js"):
                    continue
                mcp_js_count += 1
                rel = js_file.relative_to(root).as_posix()
                if has_utf8_bom(js_file):
                    errors.append(f"UTF-8 BOM detected in MCP script: {rel}")
                proc = _run_subprocess_with_retry(["node", "--check", str(js_file)], timeout_sec=20, retries=1)
                if proc.returncode != 0:
                    errors.append(f"MCP JS syntax error ({rel}): {proc.stderr.strip()}")

    metrics["ps1_scripts_checked"] = ps1_count
    metrics["sh_scripts_checked"] = sh_count
    metrics["mcp_js_checked"] = mcp_js_count

    # 7. Governance Guardrail Regression Suite (eval_harness.py)
    eval_script = root / "05_System_Evolution_Dept" / "scripts" / "eval_harness.py"
    if eval_script.exists():
        proc = subprocess.run(
            [sys.executable, str(eval_script), "--root", str(root)],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            errors.append(f"eval_harness.py failed: {(proc.stdout or proc.stderr).strip()[:300]}")
            metrics["eval_harness_passed"] = False
        else:
            metrics["eval_harness_passed"] = True

    metrics["warnings_count"] = len(warnings)

    # 8. Ratcheting Guardrails (Zero-Net-Bloat monotonic ceiling check)
    effective_ratchet = ratchet_file if ratchet_file is not None else (root / DEFAULT_RATCHET_REL)
    ratchet_errors, ratchet_info = evaluate_ratchet(
        metrics,
        effective_ratchet,
        strict_ratchet=strict_ratchet or (ratchet_file is not None),
    )
    errors.extend(ratchet_errors)
    metrics["ratchet_enabled"] = ratchet_info["enabled"]
    if ratchet_info.get("tightenable"):
        metrics["ratchet_can_tighten"] = ratchet_info["tightenable"]

    formatted_errors = [attach_remediation(e) for e in errors]
    formatted_warnings = [attach_remediation(w) for w in warnings]

    return {
        "status": "PASS" if not formatted_errors else "FAIL",
        "metrics": metrics,
        "errors": formatted_errors,
        "warnings": formatted_warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify nobuyukitakahashi organization integrity")
    parser.add_argument("--root", default="", help="Repository root path")
    parser.add_argument("--json", action="store_true", help="Output JSON")
    parser.add_argument("--out", default="", help="Write UTF-8 JSON report directly to file path")
    parser.add_argument("--ratchet-file", default="", help="Optional path to org_quality_ratchet.json")
    parser.add_argument("--strict-ratchet", action="store_true", help="Fail if ratchet baseline file is missing")
    parser.add_argument("--update-baseline", action="store_true", help="Write/tighten ratchet baseline JSON after clean audit")
    parser.add_argument("--allow-raise", action="store_true", help="Allow --update-baseline to raise ceilings (explicit approval only)")
    parser.add_argument("--inspect-files", nargs="+", default=None, help="Lightweight UTF-8 JSON file size/BOM/syntax inspector (replaces ad-hoc python -c)")
    args = parser.parse_args()

    if args.inspect_files:
        rows, all_ok = inspect_files_report(args.inspect_files)
        payload_s = json.dumps({"ok": all_ok, "files": rows}, ensure_ascii=False, indent=2)
        if args.out:
            out_p = Path(args.out).resolve()
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(payload_s + "\n", encoding="utf-8", newline="\n")
            print(f"WROTE: {out_p} ({out_p.stat().st_size}B, ok={all_ok})")
        else:
            print(payload_s)
        return 0 if all_ok else 1

    if args.root:
        root = Path(args.root).resolve()
    else:
        root = Path(__file__).resolve().parents[2]

    ratchet_path = Path(args.ratchet_file).resolve() if args.ratchet_file else (root / DEFAULT_RATCHET_REL)

    if args.update_baseline:
        # Run audit without failing on existing ratchet if --allow-raise is set, but still require 0 non-ratchet errors
        pre_res = run_audit(root, ratchet_file=None, strict_ratchet=False)
        non_ratchet_errs = [e for e in pre_res["errors"] if not e.startswith("Ratchet ")]
        if non_ratchet_errs:
            print("STATUS: FAIL (cannot update ratchet baseline while non-ratchet errors exist)")
            for e in non_ratchet_errs:
                print(f"  - {e}")
            return 1
        ok, payload, msg = update_ratchet_baseline(pre_res["metrics"], ratchet_path, allow_raise=args.allow_raise)
        if not ok:
            print(f"STATUS: FAIL ({msg})")
            return 1
        print(f"STATUS: UPDATED ({msg})")
        print(f"CEILINGS: {json.dumps(payload['ceilings'], ensure_ascii=False)}")
        return 0

    result = run_audit(
        root,
        ratchet_file=Path(args.ratchet_file).resolve() if args.ratchet_file else None,
        strict_ratchet=args.strict_ratchet,
    )
    if args.out:
        out_p = Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        with out_p.open("w", encoding="utf-8", newline="\n") as of:
            of.write(json.dumps(result, ensure_ascii=False, indent=2) + "\n")
        print(f"WROTE: {out_p} ({out_p.stat().st_size}B, status={result['status']})")
    elif args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"STATUS: {result['status']}")
        print(f"METRICS: {json.dumps(result['metrics'], ensure_ascii=False)}")
        if result["warnings"]:
            print("WARNINGS:")
            for w in result["warnings"]:
                print(f"  - {w}")
        if result["errors"]:
            print("ERRORS:")
            for e in result["errors"]:
                print(f"  - {e}")
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
