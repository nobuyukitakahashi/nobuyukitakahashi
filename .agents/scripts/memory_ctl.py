#!/usr/bin/env python3
"""
Tri-Layer External Memory Controller (Layer 2 Obsidian <-> Layer 3 NotebookLM <-> Layer 1 Drive)
- Zero external Python dependencies (Python 3.9+ stdlib only, Win/Mac cross-platform)
- Replaces always-on Obsidian MCP (18 tools) with bounded-output JIT CLI lookup/search
- Enforces QA PASS gate & Tier-4 quarantine on all writebacks to Obsidian / NotebookLM
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

DEFAULT_MAX_BYTES = 4000
TIER4_BLOCK_PATTERNS = (
    "70_法的責任調査",
    "中田前区長専用",
    "nb-99",
    "quarantine",
    "未提出",
)


def detect_repo_root() -> Path:
    return Path(__file__).resolve().parents[2]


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
    dest_file.write_text(fm_header + raw_content.lstrip("\ufeff"), encoding="utf-8", newline="\n")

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
    ledger_path.write_text(json.dumps(ledger, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")

    plan["notebook_result"] = nb_result
    print(json.dumps(plan, ensure_ascii=False, indent=2))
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
    return 1


if __name__ == "__main__":
    sys.exit(main())
