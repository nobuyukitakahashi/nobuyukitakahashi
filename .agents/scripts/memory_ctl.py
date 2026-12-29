#!/usr/bin/env python3
"""
Tri-Layer External Memory Controller (Layer 2 Obsidian <-> Layer 3 NotebookLM <-> Layer 1 Drive)
- Zero external Python dependencies (Python 3.9+ stdlib only, Win/Mac cross-platform)
- Replaces always-on Obsidian MCP (18 tools) with bounded-output JIT CLI lookup/search
- Enforces QA PASS gate & Tier-4 quarantine on all writebacks to Obsidian / NotebookLM
"""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape

DEFAULT_MAX_BYTES = 4000
TIER4_BLOCK_PATTERNS = (
    "70_法的責任調査",
    "中田前区長専用",
    "nb-99",
    "quarantine",
    "未提出",
)


def _is_valid_jin_repo_root(cand: Path) -> bool:
    try:
        return (cand / "AGENTS.md").is_file() and (cand / "00_COO").is_dir()
    except OSError:
        return False


def detect_repo_root(hint_paths: list[str] | None = None) -> Path:
    env_repo = os.environ.get("AGY_REPO_ROOT", "").strip()
    if env_repo:
        ep = Path(env_repo).expanduser().resolve()
        if _is_valid_jin_repo_root(ep):
            return ep

    script_cand = Path(__file__).resolve().parents[2]
    if _is_valid_jin_repo_root(script_cand):
        return script_cand

    try:
        cwd_resolved = Path.cwd().resolve()
        for anc in (cwd_resolved, *cwd_resolved.parents):
            if _is_valid_jin_repo_root(anc):
                return anc
    except OSError:
        pass

    if hint_paths:
        dept_marker_re = re.compile(
            r"^(.*?)[/\\](?:00_COO|01_Research_Dept|02_Creative_Dept|03_Marketing_Dept|04_Delivery_Dept|05_System_Evolution_Dept|06_Legal_Dept|07_QA_Dept|\.agents)(?:[/\\]|$)",
            re.IGNORECASE,
        )
        for raw_p in hint_paths:
            if not raw_p:
                continue
            m = dept_marker_re.match(str(raw_p).strip())
            if m:
                hp = Path(m.group(1))
                if _is_valid_jin_repo_root(hp):
                    return hp.resolve()

    home = Path.home()
    drive_candidates: list[Path] = [
        Path("G:/マイドライブ/git/nobuyukitakahashi"),
        Path("G:/My Drive/git/nobuyukitakahashi"),
        home / "Library/CloudStorage/GoogleDrive-nobuyukitakahashi@gmail.com/マイドライブ/git/nobuyukitakahashi",
        home / "Library/CloudStorage/GoogleDrive-nobuyukitakahashi@gmail.com/My Drive/git/nobuyukitakahashi",
        home / "git/nobuyukitakahashi",
    ]
    cloud_storage = home / "Library/CloudStorage"
    try:
        if cloud_storage.is_dir():
            for gd in sorted(cloud_storage.glob("GoogleDrive-*")):
                drive_candidates.append(gd / "マイドライブ/git/nobuyukitakahashi")
                drive_candidates.append(gd / "My Drive/git/nobuyukitakahashi")
    except OSError:
        pass

    for dc in drive_candidates:
        if _is_valid_jin_repo_root(dc):
            return dc.resolve()

    return script_cand


def detect_vault_path(explicit: str = "") -> Path:
    if explicit:
        return Path(explicit).expanduser().resolve()
    env_vault = os.environ.get("AGY_OBSIDIAN_VAULT", "").strip()
    if env_vault:
        return Path(env_vault).expanduser().resolve()
    repo_root = detect_repo_root()
    # Repo typically lives at <DriveRoot>/git/nobuyukitakahashi -> Vault at <DriveRoot>/obsidian
    drive_root = repo_root.parent.parent
    candidates = [
        drive_root / "obsidian",
        drive_root / "obsidian" / "nobuyukitakahashi",
        Path("G:/マイドライブ/obsidian"),
        Path.home() / "Library/CloudStorage/GoogleDrive-nobuyukitakahashi@gmail.com/マイドライブ/obsidian",
    ]
    for cand in candidates:
        if (cand / ".obsidian").exists():
            return cand.resolve()
    for cand in candidates:
        if cand.exists():
            return cand.resolve()
    return candidates[0]


def parse_simple_yaml(block: str) -> dict[str, Any]:
    """Minimal YAML frontmatter parser supporting scalars, lists, and 1-level nested maps."""
    data: dict[str, Any] = {}
    current_key: str | None = None
    current_mode: str | None = None  # "list" | "dict"

    def unquote(val: str) -> Any:
        v = val.strip()
        if not v:
            return ""
        if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
            return v[1:-1]
        if v == "{}":
            return {}
        if v == "[]":
            return []
        if v.lower() == "true":
            return True
        if v.lower() == "false":
            return False
        return v

    for raw_line in block.splitlines():
        if not raw_line.strip() or raw_line.lstrip().startswith("#"):
            continue
        indent = len(raw_line) - len(raw_line.lstrip(" "))
        stripped = raw_line.strip()

        if indent == 0:
            if ":" not in stripped:
                continue
            key, rest = stripped.split(":", 1)
            key = key.strip()
            rest = rest.strip()
            if rest == "":
                data[key] = {}
                current_key = key
                current_mode = None
            else:
                data[key] = unquote(rest)
                current_key = None
                current_mode = None
        elif current_key is not None:
            if stripped.startswith("- "):
                if current_mode != "list":
                    data[current_key] = []
                    current_mode = "list"
                data[current_key].append(unquote(stripped[2:]))
            elif ":" in stripped:
                if current_mode != "dict" or not isinstance(data[current_key], dict):
                    data[current_key] = {}
                    current_mode = "dict"
                sub_k, sub_v = stripped.split(":", 1)
                data[current_key][sub_k.strip()] = unquote(sub_v)
    return data


def read_note_frontmatter(md_path: Path) -> tuple[dict[str, Any], str]:
    text = md_path.read_text(encoding="utf-8", errors="replace")
    if text.startswith("---\n") or text.startswith("---\r\n"):
        lines = text.splitlines()
        end_idx = None
        for i in range(1, min(len(lines), 80)):
            if lines[i].strip() == "---":
                end_idx = i
                break
        if end_idx is not None:
            fm = parse_simple_yaml("\n".join(lines[1:end_idx]))
            body = "\n".join(lines[end_idx + 1 :]).lstrip("\r\n")
            return fm, body
    return {}, text


def truncate_utf8(text: str, max_bytes: int) -> str:
    raw = text.encode("utf-8")
    if len(raw) <= max_bytes:
        return text
    suffix = "\n... [TRUNCATED to protect context budget]\n"
    keep = max(200, max_bytes - len(suffix.encode("utf-8")))
    cut = raw[:keep].decode("utf-8", errors="ignore")
    return cut + suffix


def write_text_lf(path: Path, content: str) -> None:
    """Write UTF-8 text with LF newlines (Python 3.9+ compatible; Path.write_text added newline= in 3.10)."""
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(content)


def cmd_projects(vault: Path, as_json: bool) -> int:
    proj_dir = vault / "00_System_Hub" / "projects"
    items: list[dict[str, Any]] = []
    if proj_dir.exists():
        for md in sorted(proj_dir.glob("*.md")):
            fm, _ = read_note_frontmatter(md)
            items.append(
                {
                    "project_id": fm.get("project_id", md.stem),
                    "title": fm.get("title", md.stem),
                    "status": fm.get("status", "unknown"),
                    "design_preset": fm.get("design_preset", ""),
                    "drive_root": fm.get("drive_root", ""),
                    "notebooks": fm.get("notebooks", {}),
                    "updated": fm.get("updated", ""),
                    "path": md.relative_to(vault).as_posix(),
                }
            )
    if as_json:
        print(json.dumps({"vault": str(vault), "projects": items}, ensure_ascii=False, indent=2))
    else:
        print(f"# Obsidian System Hub Projects ({len(items)})\n")
        for it in items:
            nb_cnt = len(it["notebooks"]) if isinstance(it["notebooks"], dict) else 0
            print(f"- **{it['project_id']}** ({it['status']}): {it['title']} | notebooks={nb_cnt} | drive=`{it['drive_root']}`")
    return 0


def score_match(text: str, terms: list[str]) -> int:
    if not terms:
        return 1
    low = text.lower()
    score = 0
    for t in terms:
        cnt = low.count(t.lower())
        if cnt > 0:
            score += min(cnt, 5)
    return score


def cmd_search(vault: Path, query: str, folder: str, tag: str, limit: int, max_bytes: int, as_json: bool) -> int:
    base = (vault / folder) if folder else vault
    if not base.exists():
        print(json.dumps({"ok": False, "error": f"Folder not found: {base}"}, ensure_ascii=False))
        return 1
    terms = [t for t in re.split(r"\s+", query.strip()) if t]
    hits: list[dict[str, Any]] = []
    for root_dir, dirs, files in os.walk(base):
        dirs[:] = [d for d in dirs if not d.startswith(".") and d != "node_modules"]
        for fname in files:
            if not fname.endswith(".md"):
                continue
            p = Path(root_dir) / fname
            try:
                fm, body = read_note_frontmatter(p)
            except OSError:
                continue
            if tag:
                tags_val = fm.get("tags", [])
                if isinstance(tags_val, str):
                    tags_list = [tags_val]
                elif isinstance(tags_val, list):
                    tags_list = [str(x) for x in tags_val]
                else:
                    tags_list = []
                if tag.lower() not in [t.lower() for t in tags_list]:
                    continue
            searchable = f"{p.stem}\n{fm.get('title', '')}\n{body}"
            sc = score_match(searchable, terms)
            if terms and sc == 0:
                continue
            snippet = ""
            if terms:
                for line in body.splitlines():
                    if any(t.lower() in line.lower() for t in terms):
                        snippet = line.strip()[:160]
                        break
            if not snippet:
                for line in body.splitlines():
                    if line.strip() and not line.strip().startswith("#"):
                        snippet = line.strip()[:160]
                        break
            hits.append(
                {
                    "score": sc,
                    "path": p.relative_to(vault).as_posix(),
                    "title": fm.get("title", p.stem),
                    "status": fm.get("status", ""),
                    "updated": fm.get("updated", ""),
                    "snippet": snippet,
                }
            )
    hits.sort(key=lambda x: (-x["score"], x["path"]))
    hits = hits[:limit]
    if as_json:
        out = json.dumps({"vault": str(vault), "query": query, "hits": hits}, ensure_ascii=False, indent=2)
    else:
        lines = [f"# Vault Search: `{query}` ({len(hits)} hits)"]
        for h in hits:
            st = f" [{h['status']}]" if h["status"] else ""
            lines.append(f"- `{h['path']}`{st}: {h['title']} — {h['snippet']}")
        out = "\n".join(lines) + "\n"
    sys.stdout.buffer.write(truncate_utf8(out, max_bytes).encode("utf-8"))
    return 0


def cmd_lookup(vault: Path, project: str, query: str, max_bytes: int) -> int:
    hub_proj = vault / "00_System_Hub" / "projects" / f"{project}.md"
    if not hub_proj.exists():
        print(json.dumps({"ok": False, "error": f"Project card not found: {hub_proj}"}, ensure_ascii=False))
        return 1
    fm, body = read_note_frontmatter(hub_proj)
    sections = [
        f"# Project Lookup: {fm.get('title', project)} (`{project}`)",
        f"- **Drive Root**: `{fm.get('drive_root', '')}`",
        f"- **Design Preset**: `{fm.get('design_preset', '')}`",
        f"- **Notebooks**: `{json.dumps(fm.get('notebooks', {}), ensure_ascii=False)}`",
        "",
        "## Hub Summary",
        body.strip()[:1200],
    ]
    vk_dir = vault / "00_System_Hub" / "verified_knowledge" / project
    terms = [t for t in re.split(r"\s+", query.strip()) if t]
    vk_hits: list[tuple[int, Path, dict[str, Any], str]] = []
    if vk_dir.exists():
        for md in sorted(vk_dir.glob("*.md"), reverse=True):
            vfm, vbody = read_note_frontmatter(md)
            if str(vfm.get("status", "")).lower() != "verified":
                continue
            sc = score_match(f"{vfm.get('title', '')}\n{vbody}", terms)
            if terms and sc == 0:
                continue
            vk_hits.append((sc, md, vfm, vbody))
    vk_hits.sort(key=lambda x: (-x[0], x[1].name))
    if vk_hits:
        sections.append("\n## Verified Knowledge Matches (QA PASS)")
        for _, md, vfm, vbody in vk_hits[:5]:
            rel = md.relative_to(vault).as_posix()
            sections.append(f"### {vfm.get('title', md.stem)} (`{rel}`)")
            sections.append(vbody.strip()[:500])
    else:
        sections.append("\n## Verified Knowledge Matches\n- (No verified knowledge notes matched yet)")
    sys.stdout.buffer.write(truncate_utf8("\n".join(sections) + "\n", max_bytes).encode("utf-8"))
    return 0


def slugify(text: str) -> str:
    cleaned = re.sub(r'[\\/:*?"<>|\s]+', "_", text.strip())
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    return cleaned[:64] or "verified_note"


def cmd_writeback(
    vault: Path,
    project: str,
    src_file: Path,
    title: str,
    qa_status: str,
    notebook_key: str,
    sync_nb: bool,
    dry_run: bool,
) -> int:
    # Hard Contamination Guard 1: QA PASS mandatory
    if qa_status.strip().upper() != "PASS":
        print(
            json.dumps(
                {
                    "ok": False,
                    "blocked": True,
                    "reason": "Writeback requires independent QA approval (--qa-status PASS).",
                },
                ensure_ascii=False,
            )
        )
        return 2

    if not src_file.exists():
        print(json.dumps({"ok": False, "error": f"Source file not found: {src_file}"}, ensure_ascii=False))
        return 1

    # Hard Contamination Guard 2: Tier-4 quarantine block
    src_norm = str(src_file).replace("\\", "/").lower()
    for pat in TIER4_BLOCK_PATTERNS:
        if pat.lower() in src_norm:
            print(
                json.dumps(
                    {
                        "ok": False,
                        "blocked": True,
                        "reason": f"Tier-4 quarantine violation: blocked writeback from '{pat}'.",
                    },
                    ensure_ascii=False,
                )
            )
            return 2

    hub_proj = vault / "00_System_Hub" / "projects" / f"{project}.md"
    if not hub_proj.exists():
        print(json.dumps({"ok": False, "error": f"Project card not found: {hub_proj}"}, ensure_ascii=False))
        return 1

    proj_fm, _ = read_note_frontmatter(hub_proj)
    raw_content = src_file.read_text(encoding="utf-8", errors="replace")
    digest = hashlib.sha256(raw_content.encode("utf-8")).hexdigest()

    ledger_path = vault / "00_System_Hub" / "sync_ledger.json"
    ledger: dict[str, Any] = {"entries": {}}
    if ledger_path.exists():
        try:
            ledger = json.loads(ledger_path.read_text(encoding="utf-8"))
        except Exception:
            ledger = {"entries": {}}
    entries = ledger.setdefault("entries", {})
    ledger_key = f"{project}:{digest}"
    already_synced = ledger_key in entries

    today = dt.date.today().isoformat()
    note_title = title.strip() or src_file.stem
    dest_dir = vault / "00_System_Hub" / "verified_knowledge" / project
    dest_file = dest_dir / f"{today}_{slugify(note_title)}.md"

    nb_map = proj_fm.get("notebooks", {})
    nb_id = nb_map.get(notebook_key, "") if isinstance(nb_map, dict) else ""

    plan = {
        "ok": True,
        "dry_run": dry_run,
        "project": project,
        "title": note_title,
        "sha256": digest,
        "duplicate_in_ledger": already_synced,
        "obsidian_target": str(dest_file),
        "notebook_sync_requested": sync_nb,
        "notebook_id": nb_id,
    }
    if dry_run:
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 0

    if already_synced:
        plan["skipped"] = True
        plan["message"] = "Identical SHA-256 already recorded in sync_ledger.json; skipped duplicate writeback."
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 0

    dest_dir.mkdir(parents=True, exist_ok=True)
    fm_header = "\n".join(
        [
            "---",
            f'project_id: "{project}"',
            f'title: "{note_title.replace(chr(34), chr(39))}"',
            'status: "verified"',
            'qa_status: "PASS"',
            f'source_file: "{src_file.as_posix()}"',
            f'sha256: "{digest}"',
            f'created: "{today}"',
            "tags:",
            "  - verified-knowledge",
            f"  - {project}",
            "---",
            "",
        ]
    )
    write_text_lf(dest_file, fm_header + raw_content.lstrip("\ufeff"))

    nb_result: dict[str, Any] = {"synced": False}
    if sync_nb:
        if not nb_id:
            nb_result = {"synced": False, "warning": f"No notebook ID configured for key '{notebook_key}'."}
        else:
            cli_js = detect_repo_root() / ".agents" / "mcp" / "gemini-notebook-mcp" / "cli.js"
            node_bin = shutil.which("node") or "node"
            if not cli_js.exists():
                nb_result = {"synced": False, "error": f"Missing CLI bridge: {cli_js}"}
            else:
                proc = subprocess.run(
                    [
                        node_bin,
                        str(cli_js),
                        "add-text",
                        "--notebook",
                        str(nb_id),
                        "--title",
                        f"[AGY確定知見 {today}] {note_title}",
                        "--file",
                        str(dest_file),
                        "--wait",
                    ],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=90,
                )
                nb_result = {
                    "synced": proc.returncode == 0,
                    "returncode": proc.returncode,
                    "stdout": proc.stdout.strip()[:400],
                    "stderr": proc.stderr.strip()[:400],
                }

    entries[ledger_key] = {
        "project": project,
        "title": note_title,
        "obsidian_file": dest_file.relative_to(vault).as_posix(),
        "notebook_id": nb_id if nb_result.get("synced") else "",
        "synced_at": dt.datetime.now().isoformat(timespec="seconds"),
    }
    ledger_path.parent.mkdir(parents=True, exist_ok=True)
    write_text_lf(ledger_path, json.dumps(ledger, ensure_ascii=False, indent=2) + "\n")

    plan["notebook_result"] = nb_result
    print(json.dumps(plan, ensure_ascii=False, indent=2))
    return 0


def detect_brain_dir() -> Path:
    env_brain = os.environ.get("AGY_BRAIN_DIR", "").strip()
    if env_brain:
        return Path(env_brain).expanduser().resolve()
    return (Path.home() / ".gemini" / "antigravity" / "brain").resolve()


def resolve_transcript_path(conversation_id: str = "", transcript_arg: str = "") -> tuple[str, Path]:
    if transcript_arg:
        tp = Path(transcript_arg).expanduser().resolve()
        cid = conversation_id or tp.parent.parent.parent.name
        return cid, tp
    brain = detect_brain_dir()
    cid = conversation_id.strip() or os.environ.get("ANTIGRAVITY_CONVERSATION_ID", "").strip()
    if cid:
        return cid, brain / cid / ".system_generated" / "logs" / "transcript.jsonl"
    # Fallback: most recently modified transcript.jsonl in brain
    candidates = sorted(
        brain.glob("*/.system_generated/logs/transcript.jsonl"),
        key=lambda p: p.stat().st_mtime,
        reverse=True,
    )
    if candidates:
        latest = candidates[0]
        return latest.parent.parent.parent.name, latest
    return "unknown", brain / "unknown" / ".system_generated" / "logs" / "transcript.jsonl"


def extract_user_request_text(raw: str) -> str:
    m = re.search(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", raw, flags=re.DOTALL)
    text = m.group(1).strip() if m else raw.strip()
    # Strip injected system reminders if no USER_REQUEST tag was present
    if "<SYSTEM_MESSAGE>" in text and not m:
        text = text.split("<SYSTEM_MESSAGE>", 1)[0].strip()
    return text


def parse_transcript_summary(transcript_path: Path) -> dict[str, Any]:
    user_turns: list[dict[str, Any]] = []
    assistant_replies: list[dict[str, Any]] = []
    touched_files: list[str] = []
    read_files: list[str] = []
    latest_model = ""
    total_steps = 0
    cumulative_prompt_tokens = 0
    latest_turn_prompt_tokens = 0
    cumulative_output_tokens = 0

    for raw_line in transcript_path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw_line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
        except Exception:
            continue
        total_steps += 1
        stype = str(obj.get("type", ""))
        created_at = str(obj.get("created_at", ""))

        if stype == "USER_INPUT":
            raw_c = str(obj.get("content", ""))
            req_txt = extract_user_request_text(raw_c)
            m_set = re.search(r"changed setting `Model Selection` from .*? to ([^\.\n]+)", raw_c)
            if m_set:
                latest_model = m_set.group(1).strip()
            if req_txt:
                user_turns.append({"step": obj.get("step_index", total_steps), "at": created_at, "text": req_txt})

        elif stype == "PLANNER_RESPONSE":
            mdl = str(obj.get("model", "")).strip()
            if mdl:
                latest_model = mdl
            in_tok = int(obj.get("input_tokens", 0) or 0)
            ca_tok = int(obj.get("cache_read_tokens", 0) or 0)
            out_tok = int(obj.get("output_tokens", 0) or 0)
            if in_tok or ca_tok:
                latest_turn_prompt_tokens = in_tok + ca_tok
                cumulative_prompt_tokens += latest_turn_prompt_tokens
            cumulative_output_tokens += out_tok

            content = str(obj.get("content", "")).strip()
            if content:
                assistant_replies.append({"step": obj.get("step_index", total_steps), "at": created_at, "text": content})

            for tc in obj.get("tool_calls", []) or []:
                if not isinstance(tc, dict):
                    continue
                tname = str(tc.get("name", ""))
                targs = tc.get("args", {}) or {}
                if not isinstance(targs, dict):
                    continue
                raw_p = str(targs.get("Path", "")).strip().strip('"').replace("\\\\", "\\")
                if not raw_p:
                    continue
                if tname in ("write_file", "edit_file"):
                    if raw_p not in touched_files:
                        touched_files.append(raw_p)
                elif tname == "read_file":
                    if raw_p not in read_files:
                        read_files.append(raw_p)

    return {
        "total_steps": total_steps,
        "latest_model": latest_model or "gemini-4-neon-high",
        "latest_turn_prompt_tokens": latest_turn_prompt_tokens,
        "cumulative_prompt_tokens": cumulative_prompt_tokens,
        "cumulative_output_tokens": cumulative_output_tokens,
        "user_turns": user_turns,
        "assistant_replies": assistant_replies,
        "touched_files": touched_files,
        "read_files": read_files,
    }


def infer_project_session_dir(
    vault: Path,
    project: str,
    project_dir_arg: str,
    touched_files: list[str],
    read_files: list[str],
) -> tuple[str, Path]:
    repo_root = detect_repo_root([*touched_files, *read_files])
    if project_dir_arg:
        p = Path(project_dir_arg).expanduser()
        if not p.is_absolute():
            p = (repo_root / p).resolve()
        else:
            p = p.resolve()
        slug = project.strip() or p.name
        return slug, (p if p.name == "sessions" else p / "sessions")

    if project.strip():
        slug = project.strip()
        hub_proj = vault / "00_System_Hub" / "projects" / f"{slug}.md"
        if hub_proj.exists():
            fm, _ = read_note_frontmatter(hub_proj)
            dr = str(fm.get("drive_root", "")).strip()
            if dr:
                dp = Path(dr).expanduser()
                if not dp.is_absolute():
                    dp = (repo_root / dp).resolve()
                if dp.exists():
                    return slug, dp / "sessions"
        cand_research = repo_root / "01_Research_Dept" / "projects" / slug
        if cand_research.exists():
            return slug, cand_research / "sessions"
        return slug, repo_root / "01_Research_Dept" / "projects" / slug / "sessions"

    # Auto-infer from touched/read project folders inside workspace
    patterns = [
        re.compile(r"01_Research_Dept/projects/([^/\\]+)", re.IGNORECASE),
        re.compile(r"02_Creative_Dept/([^/\\]+)/drafts/([^/\\]+)", re.IGNORECASE),
        re.compile(r"04_Delivery_Dept/outputs/([^/\\]+)/([^/\\]+)", re.IGNORECASE),
    ]
    for path_str in touched_files + read_files:
        norm = path_str.replace("\\", "/")
        m0 = patterns[0].search(norm)
        if m0:
            slug = m0.group(1)
            return slug, repo_root / "01_Research_Dept" / "projects" / slug / "sessions"
        m1 = patterns[1].search(norm)
        if m1:
            genre, slug = m1.group(1), m1.group(2)
            if not slug.endswith((".jsx", ".py", ".md", ".png", ".jpg")):
                return slug, repo_root / "02_Creative_Dept" / genre / "drafts" / slug / "sessions"
        m2 = patterns[2].search(norm)
        if m2:
            genre, slug = m2.group(1), m2.group(2)
            if not slug.endswith(".md"):
                return slug, repo_root / "04_Delivery_Dept" / "outputs" / genre / slug / "sessions"

    return "general", repo_root / "00_COO" / "task_logs" / "sessions"


DELIVERABLE_EXT_PRIORITY = (
    ".mp4",
    ".mov",
    ".pdf",
    ".svg",
    ".ai",
    ".psd",
    ".png",
    ".jpg",
    ".jpeg",
    ".html",
    ".wav",
    ".md",
    ".blend",
    ".aep",
    ".drp",
)
DELIVERABLE_EXT_RANK = {ext: idx for idx, ext in enumerate(DELIVERABLE_EXT_PRIORITY)}
_URI_UNSAFE_ASCII = set("% ()#?[]<>\"'`{}|^\\")


def _escape_md_label(label: str) -> str:
    return label.replace("\\", "\\\\").replace("[", "\\[").replace("]", "\\]")


def _to_file_uri(p: Path) -> str:
    posix = p.resolve().as_posix()
    encoded_chars: list[str] = []
    for ch in posix:
        code = ord(ch)
        if code <= 0x1F or code == 0x7F or ch in _URI_UNSAFE_ASCII:
            encoded_chars.append(f"%{code:02X}")
        else:
            encoded_chars.append(ch)
    encoded = "".join(encoded_chars)
    if not encoded.startswith("/"):
        return f"file:///{encoded}"
    return f"file://{encoded}"


def _utf8_len(text: str) -> int:
    return len(text.encode("utf-8"))


def discover_delivery_artifacts(
    sessions_dir: Path,
    project_slug: str,
    hint_files: list[str],
    max_files_per_dir: int = 4,
    max_dirs: int = 3,
) -> list[tuple[Path, list[Path]]]:
    candidate_roots: list[Path] = []
    try:
        s_resolved = sessions_dir.resolve()
        for anc in (s_resolved, *s_resolved.parents):
            if (anc / "04_Delivery_Dept" / "outputs").is_dir():
                candidate_roots.append(anc)
                break
    except OSError:
        pass
    if not candidate_roots:
        rr = detect_repo_root(hint_files)
        if (rr / "04_Delivery_Dept" / "outputs").is_dir():
            candidate_roots.append(rr)

    delivery_dirs: list[Path] = []
    seen_dirs: set[str] = set()

    def _add_dir(d: Path) -> None:
        if len(delivery_dirs) >= max_dirs:
            return
        try:
            if not d.is_dir():
                return
            resolved = d.resolve()
        except OSError:
            return
        key = str(resolved).lower()
        if key not in seen_dirs:
            seen_dirs.add(key)
            delivery_dirs.append(resolved)

    if project_slug and project_slug != "general":
        for root in candidate_roots:
            outputs_root = root / "04_Delivery_Dept" / "outputs"
            try:
                for genre_dir in sorted(outputs_root.iterdir()):
                    if not genre_dir.is_dir():
                        continue
                    target = genre_dir / project_slug
                    if target.is_dir():
                        _add_dir(target)
            except OSError:
                pass

    deliv_pat = re.compile(
        r"^(?:(.*?)[/\\])?04_Delivery_Dept[/\\]outputs[/\\]([^/\\]+)[/\\]([^/\\]+)(?:[/\\]|$)",
        re.IGNORECASE,
    )
    for raw_fp in hint_files:
        cleaned = str(raw_fp).strip().strip('"')
        if not cleaned:
            continue
        m = deliv_pat.match(cleaned)
        if not m:
            continue
        prefix, genre, slug = m.group(1) or "", m.group(2), m.group(3)
        if slug.lower() == "index.md":
            continue
        if prefix:
            _add_dir(Path(prefix) / "04_Delivery_Dept" / "outputs" / genre / slug)
        else:
            for root in candidate_roots:
                _add_dir(root / "04_Delivery_Dept" / "outputs" / genre / slug)
            _add_dir(Path.cwd() / "04_Delivery_Dept" / "outputs" / genre / slug)

    results: list[tuple[Path, list[Path]]] = []
    for d in delivery_dirs:
        files: list[Path] = []
        try:
            for item in d.iterdir():
                if not item.is_file():
                    continue
                if item.suffix.lower() in DELIVERABLE_EXT_RANK:
                    files.append(item)
        except OSError:
            pass
        files.sort(
            key=lambda f: (
                DELIVERABLE_EXT_RANK.get(f.suffix.lower(), 999),
                -(f.stat().st_mtime if f.exists() else 0.0),
                f.name.lower(),
            )
        )
        results.append((d, files[:max_files_per_dir]))
    return results


def build_external_memory_files(
    conv_id: str,
    project_slug: str,
    sessions_dir: Path,
    summary: dict[str, Any],
    note: str = "",
    next_steps: str = "",
    max_handoff_bytes: int = 3000,
    dry_run: bool = False,
) -> dict[str, Any]:
    now = dt.datetime.now()
    ts_slug = now.strftime("%Y%m%d_%H%M%S")
    conv_short = re.sub(r"[^a-zA-Z0-9_-]", "", conv_id)[:8] or "session"
    archive_path = sessions_dir / f"chat_{ts_slug}_{conv_short}.md"
    handoff_path = sessions_dir / "HANDOFF_latest.md"

    # 1. Lightweight searchable conversation log (excludes bulky raw tool outputs)
    log_lines = [
        "---",
        f'conversation_id: "{conv_id}"',
        f'project: "{project_slug}"',
        f'exported_at: "{now.isoformat(timespec="seconds")}"',
        f'total_steps: {summary["total_steps"]}',
        f'latest_model: "{summary["latest_model"]}"',
        f'latest_turn_prompt_tokens: {summary["latest_turn_prompt_tokens"]}',
        f'cumulative_prompt_tokens: {summary["cumulative_prompt_tokens"]}',
        "---",
        "",
        f"# チャット外部記憶アーカイブ（`{project_slug}` / `{conv_short}`）",
        "",
        "## 1. ユーザー指示履歴",
    ]
    for idx, ut in enumerate(summary["user_turns"], 1):
        clean_u = ut["text"].replace("\r\n", "\n").strip()
        log_lines.append(f"### [{idx}] Step {ut['step']} ({ut['at']})\n{clean_u}\n")

    log_lines.append("## 2. エージェント主要応答（ツール生ログ除外）")
    for idx, ar in enumerate(summary["assistant_replies"][-15:], 1):
        clean_a = ar["text"].replace("\r\n", "\n").strip()
        if len(clean_a) > 1200:
            clean_a = clean_a[:1200] + "\n...(省略)..."
        log_lines.append(f"### [Reply {idx}] Step {ar['step']} ({ar['at']})\n{clean_a}\n")

    if summary["touched_files"]:
        log_lines.append("## 3. 作成・更新ファイル一覧")
        for fp in summary["touched_files"]:
            log_lines.append(f"- `{fp}`")

    archive_content = "\n".join(log_lines).rstrip() + "\n"

    # 2. Ultra-compact HANDOFF_latest.md with section-aware byte budgeting (strictly <= max_handoff_bytes)
    recent_reqs = [u["text"].splitlines()[0][:100] for u in summary["user_turns"][-3:]]
    last_reply = summary["assistant_replies"][-1]["text"][:650].strip() if summary["assistant_replies"] else "（応答履歴なし）"
    recent_files = [fp for fp in summary["touched_files"] if "/brain/" not in fp.replace("\\", "/")][-6:]

    head_lines = [
        f"# セッション引き継ぎ書（HANDOFF: `{project_slug}`）",
        f"- **前会話ID**: `{conv_id}`（総 `{summary['total_steps']}` steps / 直近入力 `{summary['latest_turn_prompt_tokens']:,}` tokens ➔ リセット済）",
        f"- **推奨・直近モデル**: `{summary['latest_model']}`",
        f"- **全文軽量ログ（必要時のみ検索）**: `{archive_path.as_posix()}`",
        "",
    ]
    if note.strip():
        head_lines.extend(["## 確定事項・引き継ぎメモ", note.strip(), ""])
    if next_steps.strip():
        head_lines.extend(["## 次の再開タスク", next_steps.strip(), ""])

    summary_heading = "## 直近の完了状態サマリー（※旧セッション終了時点の記録。新チャットでは旧プロセス・旧承認ダイアログはすべて終了済）"
    summary_reserve = min(480, max(240, int(max_handoff_bytes * 0.22)))
    head_bytes = _utf8_len("\n".join(head_lines) + "\n")

    hint_files = [*summary.get("touched_files", []), *summary.get("read_files", [])]
    delivery_artifacts = discover_delivery_artifacts(sessions_dir, project_slug, hint_files)

    delivery_lines: list[str] = []
    if delivery_artifacts:
        available_for_middle = max(0, max_handoff_bytes - head_bytes - summary_reserve - 24)
        delivery_budget = min(1100, int(available_for_middle * 0.65))
        cand_lines: list[str] = ["## 納品先・主要成果物リンク（クリックで開く）"]
        used = _utf8_len(cand_lines[0] + "\n")
        # Guarantee folder links first, then append priority files while complete lines fit in budget
        dir_entries: list[tuple[str, list[str]]] = []
        for d_dir, d_files in delivery_artifacts:
            rel_label = _escape_md_label(f"{d_dir.parent.name}/{d_dir.name}")
            folder_line = f"- フォルダ: [{rel_label}]({_to_file_uri(d_dir)})"
            file_lines = [f"  - [{_escape_md_label(df.name)}]({_to_file_uri(df)})" for df in d_files]
            dir_entries.append((folder_line, file_lines))

        selected_per_dir: list[tuple[str, list[str]]] = []
        for folder_line, file_lines in dir_entries:
            line_b = _utf8_len(folder_line + "\n")
            if used + line_b <= delivery_budget or not selected_per_dir:
                selected_per_dir.append((folder_line, []))
                used += line_b

        # Round-robin file insertion so every delivery genre gets its top priority deliverables first
        max_depth = max((len(fls) for _, fls in dir_entries), default=0)
        for depth in range(max_depth):
            for idx in range(len(selected_per_dir)):
                file_lines = dir_entries[idx][1]
                if depth >= len(file_lines):
                    continue
                fl = file_lines[depth]
                fl_b = _utf8_len(fl + "\n")
                if used + fl_b <= delivery_budget:
                    selected_per_dir[idx][1].append(fl)
                    used += fl_b

        if selected_per_dir:
            for folder_line, chosen_files in selected_per_dir:
                cand_lines.append(folder_line)
                cand_lines.extend(chosen_files)
            cand_lines.append("")
            delivery_lines = cand_lines

    middle_lines: list[str] = []
    used_so_far = head_bytes + (_utf8_len("\n".join(delivery_lines) + "\n") if delivery_lines else 0)
    middle_budget = max(0, max_handoff_bytes - used_so_far - summary_reserve - 24)
    middle_used = 0

    req_header = "## 直近のユーザー要望"
    req_lines = [f"- {r}" for r in (recent_reqs or ["（記録なし）"])]
    req_block_budget = int(middle_budget * 0.55) if recent_files else middle_budget
    if middle_used + _utf8_len(req_header + "\n") < req_block_budget:
        added_reqs: list[str] = []
        req_used = _utf8_len(req_header + "\n\n")
        for rl in req_lines:
            rl_b = _utf8_len(rl + "\n")
            if middle_used + req_used + rl_b <= req_block_budget:
                added_reqs.append(rl)
                req_used += rl_b
        if added_reqs:
            middle_lines.append(req_header)
            middle_lines.extend(added_reqs)
            middle_lines.append("")
            middle_used += req_used

    if recent_files:
        files_header = "## 直近の作成・更新ファイル（ディスク正本）"
        if middle_used + _utf8_len(files_header + "\n") < middle_budget:
            added_files: list[str] = []
            files_used = _utf8_len(files_header + "\n\n")
            for fp in recent_files:
                fl = f"- `{fp}`"
                fl_b = _utf8_len(fl + "\n")
                if middle_used + files_used + fl_b <= middle_budget:
                    added_files.append(fl)
                    files_used += fl_b
            if added_files:
                middle_lines.append(files_header)
                middle_lines.extend(added_files)
                middle_lines.append("")
                middle_used += files_used

    prefix_lines = [*head_lines, *delivery_lines, *middle_lines, summary_heading]
    prefix_bytes = _utf8_len("\n".join(prefix_lines) + "\n\n")
    reply_budget = max(60, max_handoff_bytes - prefix_bytes - 4)
    bounded_reply = truncate_utf8(last_reply, reply_budget)

    handoff_lines = [*prefix_lines, bounded_reply, ""]
    handoff_content = truncate_utf8("\n".join(handoff_lines), max_handoff_bytes)

    if not dry_run:
        sessions_dir.mkdir(parents=True, exist_ok=True)
        write_text_lf(archive_path, archive_content)
        write_text_lf(handoff_path, handoff_content)

    return {
        "archive_path": str(archive_path),
        "archive_bytes": len(archive_content.encode("utf-8")),
        "handoff_path": str(handoff_path),
        "handoff_bytes": len(handoff_content.encode("utf-8")),
    }


def normalize_model_identifier(raw_model: str) -> str:
    m = raw_model.strip()
    if not m:
        return ""
    if m in ("pro", "flash", "flash_lite") or re.match(r"^gemini-[a-z0-9._-]+$", m):
        return m
    if re.match(r"^[a-z0-9][a-z0-9._-]*$", m):
        return ""
    low = m.lower()
    orch_match = re.match(r"^orchestrator\s*\(([^)]+)\)$", low)
    if orch_match:
        variant = orch_match.group(1).strip()
        if variant == "carbon":
            return "gemini-pro-orchestrator"
        if re.match(r"^[a-z0-9-]+$", variant):
            return f"gemini-pro-orchestrator-{variant}"
    slug = re.sub(r"[()]+", " ", low)
    slug = re.sub(r"[^a-z0-9]+", "-", slug).strip("-")
    slug = re.sub(r"-extra(?:-high)?$", "-xhigh", slug)
    slug = re.sub(r"^gemini-(carbon|neon|hydrogen)-(low|medium|high|xhigh)$", r"gemini-4-\1-\2", slug)
    slug = re.sub(r"^gemini-4-helium-(low|medium|high|xhigh)$", r"gemini-helium-\1", slug)
    if slug.startswith("gemini-"):
        return slug
    return ""


def write_handoff_marker(transcript_path: Path, payload: dict[str, Any]) -> None:
    try:
        marker_path = transcript_path.parent / "handoff_state.json"
        marker_data = {
            "updated_at": dt.datetime.now().isoformat(timespec="seconds"),
            **payload,
        }
        write_text_lf(marker_path, json.dumps(marker_data, ensure_ascii=False, indent=2) + "\n")
    except Exception:
        pass


def call_conversation_service(method: str, payload: dict[str, Any], timeout_sec: int = 15) -> dict[str, Any]:
    ls_addr = os.environ.get("ANTIGRAVITY_LS_ADDRESS", "").strip()
    csrf = os.environ.get("ANTIGRAVITY_CSRF_TOKEN", "").strip()
    if not ls_addr or not csrf:
        return {
            "ok": False,
            "error": "ANTIGRAVITY_LS_ADDRESS or ANTIGRAVITY_CSRF_TOKEN is not set in this shell environment.",
        }
    url = f"http://{ls_addr}/product.v1.ConversationService/{method}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Connect-Protocol-Version": "1",
            "x-antigravity-csrf-token": csrf,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            return {"ok": True, "status": resp.status, "data": json.loads(raw) if raw.strip() else {}}
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", errors="replace")[:400]
        return {"ok": False, "status": e.code, "error": f"HTTP {e.code}: {body}"}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def send_handoff_notification(title: str, body: str, timeout_sec: int = 8) -> dict[str, Any]:
    """Send a best-effort native OS desktop notification (Windows WinRT Toast / macOS osascript / Linux notify-send)."""
    if os.environ.get("AGY_DISABLE_HANDOFF_NOTIFY", "").strip() == "1":
        return {"sent": False, "skipped": True, "reason": "disabled_by_env"}

    clean_title = " ".join(str(title or "Antigravity Handoff").splitlines()).strip()[:120]
    clean_body = " ".join(str(body or "").splitlines()).strip()[:240]

    try:
        if sys.platform == "win32":
            ps_bin = shutil.which("powershell.exe") or shutil.which("powershell")
            if not ps_bin:
                return {"sent": False, "skipped": True, "reason": "powershell_not_found"}
            t_xml = xml_escape(clean_title, {"'": "&apos;", '"': "&quot;"})
            b_xml = xml_escape(clean_body, {"'": "&apos;", '"': "&quot;"})
            toast_xml = (
                "<toast><visual><binding template='ToastGeneric'>"
                f"<text>{t_xml}</text><text>{b_xml}</text>"
                "</binding></visual></toast>"
            )
            ps_script = (
                "$ProgressPreference = 'SilentlyContinue'\n"
                "$ErrorActionPreference = 'Stop'\n"
                "[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null\n"
                "[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null\n"
                "$xml = New-Object Windows.Data.Xml.Dom.XmlDocument\n"
                f"$xml.LoadXml(@'\n{toast_xml}\n'@)\n"
                "$toast = New-Object Windows.UI.Notifications.ToastNotification $xml\n"
                "$appIds = @('electron.app.Antigravity', '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\\WindowsPowerShell\\v1.0\\powershell.exe')\n"
                "$usedApp = ''\n"
                "$setting = ''\n"
                "$lastErr = ''\n"
                "foreach ($aid in $appIds) {\n"
                "  try {\n"
                "    $notifier = [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($aid)\n"
                "    $setting = [string]$notifier.Setting\n"
                "    $notifier.Show($toast)\n"
                "    $usedApp = $aid\n"
                "    break\n"
                "  } catch {\n"
                "    $lastErr = $_.Exception.Message\n"
                "  }\n"
                "}\n"
                "if ($usedApp) {\n"
                "  Write-Output ('OK|' + $usedApp + '|' + $setting)\n"
                "} else {\n"
                "  Write-Output ('ERR|' + $lastErr)\n"
                "  exit 1\n"
                "}\n"
            )
            encoded = base64.b64encode(ps_script.encode("utf-16le")).decode("ascii")
            creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            proc = subprocess.run(
                [ps_bin, "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_sec,
                creationflags=creation_flags,
            )
            out_lines = [ln.strip() for ln in (proc.stdout or "").splitlines() if ln.strip().startswith(("OK|", "ERR|"))]
            if proc.returncode == 0 and out_lines and out_lines[-1].startswith("OK|"):
                parts = out_lines[-1].split("|", 2)
                app_id = parts[1] if len(parts) > 1 else ""
                setting = parts[2] if len(parts) > 2 else ""
                res: dict[str, Any] = {
                    "sent": setting.lower() in ("", "enabled"),
                    "dispatched": True,
                    "platform": "win32",
                    "app_id": app_id,
                    "setting": setting,
                }
                if setting and setting.lower() != "enabled":
                    res["warning"] = f"Windows toast notification setting is '{setting}' (check Settings > System > Notifications)."
                return res
            err_msg = out_lines[-1] if out_lines else ((proc.stderr or proc.stdout or "").strip()[:240] or f"exit {proc.returncode}")
            return {"sent": False, "platform": "win32", "error": err_msg}

        if sys.platform == "darwin":
            osa_bin = shutil.which("osascript")
            if not osa_bin:
                return {"sent": False, "skipped": True, "reason": "osascript_not_found"}
            proc = subprocess.run(
                [
                    osa_bin,
                    "-e",
                    "on run argv",
                    "-e",
                    'display notification (item 2 of argv) with title (item 1 of argv) sound name "Glass"',
                    "-e",
                    "end run",
                    "--",
                    clean_title,
                    clean_body,
                ],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_sec,
            )
            if proc.returncode == 0:
                return {"sent": True, "dispatched": True, "platform": "darwin"}
            return {"sent": False, "platform": "darwin", "error": (proc.stderr or proc.stdout or "").strip()[:240]}

        ns_bin = shutil.which("notify-send")
        if ns_bin:
            proc = subprocess.run(
                [ns_bin, clean_title, clean_body],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout_sec,
            )
            if proc.returncode == 0:
                return {"sent": True, "dispatched": True, "platform": sys.platform}
            return {"sent": False, "platform": sys.platform, "error": (proc.stderr or proc.stdout or "").strip()[:240]}

        return {"sent": False, "skipped": True, "reason": f"unsupported_platform:{sys.platform}"}
    except Exception as e:
        return {"sent": False, "platform": sys.platform, "error": str(e)[:240]}


def cmd_snapshot_or_handoff(
    vault: Path,
    is_handoff: bool,
    project: str,
    project_dir: str,
    conversation_id: str,
    transcript_arg: str,
    title: str,
    note: str,
    next_steps: str,
    model_override: str,
    max_handoff_bytes: int,
    archive_old: bool,
    delete_old: bool,
    no_auto_prompt: bool,
    allow_child: bool,
    pin_new: bool,
    notify_os: bool,
    dry_run: bool,
) -> int:
    cid, tp = resolve_transcript_path(conversation_id, transcript_arg)
    if not tp.exists():
        print(json.dumps({"ok": False, "error": f"Transcript not found: {tp}"}, ensure_ascii=False))
        return 1

    if is_handoff and not allow_child and cid and cid != "unknown":
        if os.environ.get("ANTIGRAVITY_LS_ADDRESS", "").strip() and os.environ.get("ANTIGRAVITY_CSRF_TOKEN", "").strip():
            conv_check = call_conversation_service("GetConversation", {"conversationId": cid}, timeout_sec=5)
            if conv_check.get("ok"):
                cdata = conv_check.get("data") or {}
                cobj = cdata.get("conversation") if isinstance(cdata.get("conversation"), dict) else cdata
                meta = (cobj.get("metadata") or {}) if isinstance(cobj, dict) else {}
                parent_cid = str(meta.get("parentConversationId") or "").strip()
                root_cid = str(meta.get("rootConversationId") or "").strip()
                if parent_cid or (root_cid and root_cid != cid):
                    write_handoff_marker(tp, {"done": True, "skipped": True, "reason": "child_conversation"})
                    print(
                        json.dumps(
                            {
                                "ok": False,
                                "skipped": True,
                                "reason": "Child/subagent conversation is excluded from top-level handoff.",
                                "source_conversation_id": cid,
                                "parent_conversation_id": parent_cid,
                            },
                            ensure_ascii=False,
                        )
                    )
                    return 0

    summary = parse_transcript_summary(tp)
    proj_slug, sessions_dir = infer_project_session_dir(
        vault=vault,
        project=project,
        project_dir_arg=project_dir,
        touched_files=summary["touched_files"],
        read_files=summary["read_files"],
    )

    # Hard Tier-4 quarantine check across explicit args, inferred project/sessions_dir, and all touched/read file paths
    quarantine_targets = [
        project,
        project_dir,
        proj_slug,
        str(sessions_dir),
        *summary["touched_files"],
        *summary["read_files"],
    ]
    combined_norm = "\n".join(str(x).replace("\\", "/").lower() for x in quarantine_targets if x)
    for pat in TIER4_BLOCK_PATTERNS:
        if pat.lower() in combined_norm:
            if is_handoff and not dry_run:
                write_handoff_marker(tp, {"done": False, "blocked": True, "pattern": pat})
            print(
                json.dumps(
                    {
                        "ok": False,
                        "blocked": True,
                        "reason": f"Tier-4 quarantine blocked external memory export ('{pat}' detected in session paths/target).",
                    },
                    ensure_ascii=False,
                )
            )
            return 2

    mem_files = build_external_memory_files(
        conv_id=cid,
        project_slug=proj_slug,
        sessions_dir=sessions_dir,
        summary=summary,
        note=note,
        next_steps=next_steps,
        max_handoff_bytes=max_handoff_bytes,
        dry_run=dry_run,
    )

    result: dict[str, Any] = {
        "ok": True,
        "mode": "handoff" if is_handoff else "snapshot",
        "dry_run": dry_run,
        "source_conversation_id": cid,
        "project": proj_slug,
        "sessions_dir": str(sessions_dir),
        "metrics": {
            "total_steps": summary["total_steps"],
            "latest_model": summary["latest_model"],
            "latest_turn_prompt_tokens": summary["latest_turn_prompt_tokens"],
            "cumulative_prompt_tokens": summary["cumulative_prompt_tokens"],
        },
        **mem_files,
    }

    if not is_handoff:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    handoff_posix = Path(mem_files["handoff_path"]).as_posix()
    archive_posix = Path(mem_files["archive_path"]).as_posix()
    conv_title = title.strip() or f"[Handoff] {proj_slug} ({dt.date.today().isoformat()})"
    resolved_model = normalize_model_identifier(model_override) or normalize_model_identifier(str(summary.get("latest_model") or ""))
    target_model = resolved_model or "pro"
    init_prompt = (
        f"前セッション（`{cid[:8]}`）から自動バトンタッチされました。"
        f"まず `{handoff_posix}` のみを read_file で読み（詳細ログ `{archive_posix}` は必要時のみ検索）、"
        f"以下の固定フォーマット（見出し2〜3つ・日本語のみ・重複出力禁止）で、初めて見る人でも一瞬で成果物の場所と次の行動が分かるように案内してください：\n"
        f"```markdown\n"
        f"### ✅ ここまで完了したこと\n"
        f"- （対象サイト・案件名と作業内容を平易な日本語で1〜2行。内部ツール名・コミットID・トークン数・内部スクリプトパスは書かない）\n\n"
        f"### 📂 成果物・納品先リンク\n"
        f"- （`HANDOFF_latest.md` に納品フォルダ・主要成果物・公開URLがある場合のみ出力。格納フォルダと主要成果物を `[表示名](file:///...)` のクリック可能なリンクで列挙。成果物がまだ無い場合はこの見出しごと省略）\n\n"
        f"### 👉 このチャットで次にすること\n"
        f"- **（ユーザーが次に何をすればよいかを太字の1アクションで明示）**\n"
        f"```\n"
        f"厳守事項：\n"
        f"1. 旧セッションの実行中プロセスや承認ダイアログ等は新チャット移行時点で既にすべて終了しているため、"
        f"「現在〜承認待ちで一時停止中」「許可設定の確認待ち」等の誤解を招く表現は一切書かないこと。\n"
        f"2. 「👉 このチャットで次にすること」の書き分け：\n"
        f"   - 全工程完了後の待機なら：`このまま次の依頼を入力してください。`（直前の作業に続けて頼みそうな具体例をカッコ書きで1〜2個添える）\n"
        f"   - 途中作業の再開が必要なら：`このチャットに「再開」とだけ返信してください。`（続けて『〇〇から自動で続行します』と再開内容を1行で明記する）"
    )

    create_payload: dict[str, Any] = {
        "title": conv_title,
        "model": target_model,
        "tags": ["handoff", proj_slug],
    }
    proj_env_id = os.environ.get("ANTIGRAVITY_PROJECT_ID", "").strip()
    if proj_env_id:
        create_payload["projectId"] = proj_env_id
    if not no_auto_prompt:
        create_payload["prompt"] = [{"text": init_prompt}]

    result["create_conversation_payload"] = create_payload
    if dry_run:
        result["old_conversation_action"] = "delete" if delete_old else ("archive" if archive_old else "keep")
        result["pin_new"] = pin_new
        result["unpin_old"] = bool(pin_new and not delete_old)
        result["notify_os"] = notify_os
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    create_res = call_conversation_service("CreateConversation", create_payload)
    if not create_res.get("ok") and target_model != "pro" and not model_override.strip():
        fallback_payload = dict(create_payload, model="pro")
        retry_res = call_conversation_service("CreateConversation", fallback_payload)
        if retry_res.get("ok"):
            create_res = retry_res
            result["model_fallback_used"] = "pro"
    result["create_conversation_result"] = create_res
    if create_res.get("ok"):
        raw_cdata = create_res.get("data") or {}
        new_conv = raw_cdata.get("conversation") if isinstance(raw_cdata.get("conversation"), dict) else raw_cdata
        new_cid = str((new_conv or {}).get("id") or "")
        result["new_conversation_id"] = new_cid
        if new_cid:
            result["new_conversation_uri"] = f"conversation://{new_cid}"
            if pin_new:
                result["new_conversation_pin_result"] = call_conversation_service(
                    "UpdateConversation",
                    {"conversationId": new_cid, "annotations": {"pinned": True}},
                )
        write_handoff_marker(
            tp,
            {
                "done": True,
                "blocked": False,
                "new_conversation_id": new_cid,
                "handoff_path": handoff_posix,
            },
        )
        if cid and cid != "unknown":
            if delete_old:
                result["old_conversation_result"] = call_conversation_service(
                    "DeleteConversation", {"conversationId": cid}
                )
            else:
                old_annotations: dict[str, Any] = {}
                if archive_old:
                    old_annotations["archived"] = True
                if pin_new:
                    old_annotations["pinned"] = False
                if old_annotations:
                    result["old_conversation_result"] = call_conversation_service(
                        "UpdateConversation", {"conversationId": cid, "annotations": old_annotations}
                    )
        if notify_os:
            shortcut_hint = "Cmd+K → Enter" if sys.platform == "darwin" else "Ctrl+K → Enter"
            notif_title = f"Antigravity バトンタッチ完了 ({proj_slug})"
            if pin_new:
                notif_body = f"新チャット「{conv_title}」を最上部にピン留めしました（{shortcut_hint} で切替）"
            else:
                notif_body = f"新チャット「{conv_title}」を作成しました（{shortcut_hint} で切替）"
            result["notification_result"] = send_handoff_notification(notif_title, notif_body)
    else:
        result["fallback_notice"] = (
            f"外部記憶は `{handoff_posix}` に保存済みです。"
            f" 新規チャットを開くか `/compact` 実行後に `{handoff_posix}` を読み込ませてください。"
        )

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description="AGY Tri-Layer External Memory Controller")
    parser.add_argument("--vault", default="", help="Override Obsidian vault path")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_proj = sub.add_parser("projects", help="List registered projects in 00_System_Hub/projects")
    p_proj.add_argument("--json", action="store_true")

    p_search = sub.add_parser("search", help="Search Obsidian vault notes with bounded output")
    p_search.add_argument("--query", default="")
    p_search.add_argument("--folder", default="")
    p_search.add_argument("--tag", default="")
    p_search.add_argument("--limit", type=int, default=10)
    p_search.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)
    p_search.add_argument("--json", action="store_true")

    p_lookup = sub.add_parser("lookup", help="Lookup project hub + verified knowledge (bounded output)")
    p_lookup.add_argument("--project", required=True)
    p_lookup.add_argument("--query", default="")
    p_lookup.add_argument("--max-bytes", type=int, default=DEFAULT_MAX_BYTES)

    p_wb = sub.add_parser("writeback", help="Write QA-PASS verified report to Obsidian (+ optional NotebookLM)")
    p_wb.add_argument("--project", required=True)
    p_wb.add_argument("--file", required=True)
    p_wb.add_argument("--title", default="")
    p_wb.add_argument("--qa-status", required=True)
    p_wb.add_argument("--notebook-key", default="verified_memory")
    p_wb.add_argument("--sync-nb", action="store_true")
    p_wb.add_argument("--dry-run", action="store_true")

    for sub_name, sub_help in (
        ("snapshot", "Offload current chat transcript to Google Drive project sessions/ (HANDOFF_latest.md + searchable log)"),
        (
            "handoff",
            "Offload chat to Google Drive project sessions/, spawn & auto-pin a zero-history new conversation, unpin/archive old chat, and send OS toast notification",
        ),
    ):
        p_sh = sub.add_parser(sub_name, help=sub_help)
        p_sh.add_argument("--project", default="", help="Project slug (auto-inferred from touched files if omitted)")
        p_sh.add_argument("--project-dir", default="", help="Explicit Google Drive project folder path")
        p_sh.add_argument("--conversation-id", default="", help="Source conversation ID (defaults to ANTIGRAVITY_CONVERSATION_ID)")
        p_sh.add_argument("--transcript", default="", help="Explicit path to transcript.jsonl")
        p_sh.add_argument("--title", default="", help="Title for the new conversation (handoff mode)")
        p_sh.add_argument("--note", default="", help="Key decisions / context note to highlight in HANDOFF_latest.md")
        p_sh.add_argument("--next", dest="next_steps", default="", help="Next task instructions for the new conversation")
        p_sh.add_argument("--model", default="", help="Model ID or tier alias for CreateConversation (default: pro)")
        p_sh.add_argument("--max-handoff-bytes", type=int, default=3000, help="Max byte budget for HANDOFF_latest.md (default: 3000)")
        p_sh.add_argument("--keep-old", action="store_true", help="Do not archive the old conversation after handoff")
        p_sh.add_argument("--delete-old", action="store_true", help="Permanently delete old conversation after successful handoff")
        p_sh.add_argument("--no-auto-prompt", action="store_true", help="Create empty new conversation without auto-submitting prompt")
        p_sh.add_argument("--allow-child", action="store_true", help="Allow handoff even if conversation has parentConversationId")
        p_sh.add_argument("--no-pin", action="store_true", help="Do not auto-pin new conversation or unpin old conversation")
        p_sh.add_argument("--no-notify", action="store_true", help="Do not send OS desktop toast notification after handoff")
        p_sh.add_argument("--dry-run", action="store_true")

    args = parser.parse_args()
    vault = detect_vault_path(args.vault)

    if args.cmd == "projects":
        return cmd_projects(vault, args.json)
    if args.cmd == "search":
        return cmd_search(vault, args.query, args.folder, args.tag, args.limit, args.max_bytes, args.json)
    if args.cmd == "lookup":
        return cmd_lookup(vault, args.project, args.query, args.max_bytes)
    if args.cmd == "writeback":
        return cmd_writeback(
            vault=vault,
            project=args.project,
            src_file=Path(args.file).expanduser().resolve(),
            title=args.title,
            qa_status=args.qa_status,
            notebook_key=args.notebook_key,
            sync_nb=args.sync_nb,
            dry_run=args.dry_run,
        )
    if args.cmd in ("snapshot", "handoff"):
        return cmd_snapshot_or_handoff(
            vault=vault,
            is_handoff=(args.cmd == "handoff"),
            project=args.project,
            project_dir=args.project_dir,
            conversation_id=args.conversation_id,
            transcript_arg=args.transcript,
            title=args.title,
            note=args.note,
            next_steps=args.next_steps,
            model_override=args.model,
            max_handoff_bytes=args.max_handoff_bytes,
            archive_old=(not args.keep_old),
            delete_old=args.delete_old,
            no_auto_prompt=args.no_auto_prompt,
            allow_child=args.allow_child,
            pin_new=(not args.no_pin),
            notify_os=(not args.no_notify),
            dry_run=args.dry_run,
        )
    return 1


if __name__ == "__main__":
    sys.exit(main())
