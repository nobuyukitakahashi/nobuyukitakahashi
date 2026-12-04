#!/usr/bin/env python3
"""
05_System_Evolution_Dept: Official Antigravity Upstream Differential Radar
- Fetches https://antigravity.google/llms.txt and https://antigravity.google/docs/changelog.md
- Diffs official doc URLs, product release versions, local agy CLI version,
  built-in skills inventory, and optional model list against upstream_state.json
- Flags Native Supersession candidates (overlap between builtin skills and custom .agents/skills)
- Read-only by default; pass --update-state to persist the new baseline snapshot.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

LLMS_TXT_URL = "https://antigravity.google/llms.txt"
CHANGELOG_MD_URL = "https://antigravity.google/docs/changelog.md"
USER_AGENT = "JIN-System-Evolution-Radar/2.0"

PRODUCT_HEADINGS = [
    "Antigravity App",
    "Antigravity CLI",
    "IDE Extensions",
    "Antigravity SDK",
    "Antigravity IDE",
]

LINK_LINE_RE = re.compile(r"^\s*-\s*\[([^\]]+)\]\((https://antigravity\.google[^)\s]*)\)")
RELEASE_VER_RE = re.compile(r"^###\s+\[([^\]]+)\](?:\([^\)]*\))?", re.MULTILINE)


def fetch_text(url: str, timeout: int = 15) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", errors="replace")


def parse_llms_txt(text: str) -> dict[str, str]:
    urls: dict[str, str] = {}
    for line in text.splitlines():
        m = LINK_LINE_RE.match(line)
        if m:
            title, url = m.group(1).strip(), m.group(2).strip()
            urls[url] = title
    return urls


def parse_changelog_latest(text: str) -> dict[str, dict[str, str]]:
    latest: dict[str, dict[str, str]] = {}
    for prod in PRODUCT_HEADINGS:
        marker = f"## {prod}"
        idx = text.find(marker)
        if idx == -1:
            continue
        next_h2 = text.find("\n## ", idx + len(marker))
        section = text[idx:next_h2] if next_h2 != -1 else text[idx : idx + 6000]
        m = RELEASE_VER_RE.search(section)
        if not m:
            continue
        version = m.group(1).strip()
        after = section[m.end() : m.end() + 800]
        lines = [ln.strip() for ln in after.splitlines() if ln.strip() and ln.strip() != "Latest"]
        date_str = lines[0] if lines else ""
        headline = ""
        for ln in lines[1:5]:
            if ln.startswith("### "):
                headline = ln[4:].strip()
                break
        latest[prod] = {
            "version": version,
            "date": date_str,
            "headline": headline,
        }
    return latest


def detect_local_agy_version() -> str | None:
    candidates: list[str] = []
    which_agy = shutil.which("agy")
    if which_agy:
        candidates.append(which_agy)
    home = Path.home()
    if os.name == "nt":
        local_app = Path(os.environ.get("LOCALAPPDATA", home / "AppData" / "Local"))
        candidates.append(str(local_app / "agy" / "bin" / "agy.exe"))
    else:
        candidates.append(str(home / ".local" / "bin" / "agy"))
        candidates.append("/usr/local/bin/agy")

    for cmd in candidates:
        if not Path(cmd).exists():
            continue
        try:
            proc = subprocess.run([cmd, "--version"], capture_output=True, text=True, timeout=5)
            out = (proc.stdout or proc.stderr or "").strip()
            if out:
                return out.splitlines()[0].strip()
        except Exception:
            continue
    return None


def detect_builtin_skills() -> list[str]:
    home = Path.home()
    roots = [
        home / ".gemini" / "antigravity" / "builtin" / "skills",
        home / ".gemini" / "antigravity-ide" / "builtin" / "skills",
        home / ".gemini" / "antigravity-cli" / "builtin" / "skills",
    ]
    found: set[str] = set()
    for r in roots:
        if not r.exists():
            continue
        for sk in r.glob("*/SKILL.md"):
            txt = sk.read_text(encoding="utf-8", errors="replace")
            m = re.search(r"^name:\s*(\S+)", txt, re.MULTILINE)
            found.add(m.group(1).strip() if m else sk.parent.name)
    return sorted(found)


def detect_custom_skills(repo_root: Path) -> list[str]:
    skills_dir = repo_root / ".agents" / "skills"
    if not skills_dir.exists():
        return []
    return sorted(d.name for d in skills_dir.iterdir() if d.is_dir() and (d / "SKILL.md").exists())


def find_supersession_candidates(builtin_skills: list[str], custom_skills: list[str]) -> list[dict[str, str]]:
    candidates: list[dict[str, str]] = []
    builtin_set = set(builtin_skills)
    for cs in custom_skills:
        if cs in builtin_set:
            candidates.append({
                "custom_skill": cs,
                "builtin_skill": cs,
                "reason": "Exact skill name collision; verify if builtin supersedes custom or if custom specialization is still needed.",
            })
            continue
        cs_tokens = {t for t in re.split(r"[-_]", cs) if len(t) >= 4 and t not in {"sync", "dept", "auto"}}
        for bs in builtin_skills:
            bs_tokens = {t for t in re.split(r"[-_]", bs) if len(t) >= 4}
            shared = cs_tokens & bs_tokens
            if shared:
                candidates.append({
                    "custom_skill": cs,
                    "builtin_skill": bs,
                    "reason": f"Shared domain keyword(s): {', '.join(sorted(shared))}",
                })
    return candidates


def load_models_arg(raw: str) -> list[str] | None:
    if not raw:
        return None
    p = Path(raw)
    content = p.read_text(encoding="utf-8") if p.exists() else raw
    data = json.loads(content)
    if isinstance(data, dict) and "models" in data:
        return sorted(str(x) for x in data["models"])
    if isinstance(data, list):
        return sorted(str(x) for x in data)
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Antigravity Upstream Differential Radar")
    parser.add_argument("--root", default="", help="Repository root")
    parser.add_argument("--offline", action="store_true", help="Skip live HTTP fetches")
    parser.add_argument("--models-json", default="", help="JSON array/object of current model IDs from swarm(action='models')")
    parser.add_argument("--update-state", action="store_true", help="Save current snapshot to upstream_state.json")
    parser.add_argument("--out", default="", help="Write UTF-8 JSON report directly to file path")
    args = parser.parse_args()

    repo_root = Path(args.root).resolve() if args.root else Path(__file__).resolve().parents[2]
    state_file = repo_root / "05_System_Evolution_Dept" / "state" / "upstream_state.json"

    prev_state: dict = {}
    if state_file.exists():
        try:
            prev_state = json.loads(state_file.read_text(encoding="utf-8"))
        except Exception:
            prev_state = {}

    local_agy = detect_local_agy_version()
    builtin_skills = detect_builtin_skills()
    custom_skills = detect_custom_skills(repo_root)
    models_now = load_models_arg(args.models_json)

    network_errors: list[str] = []
    llms_urls: dict[str, str] = prev_state.get("llms_txt_urls", {})
    changelog_latest: dict[str, dict[str, str]] = prev_state.get("changelog_latest", {})

    if not args.offline:
        try:
            llms_urls = parse_llms_txt(fetch_text(LLMS_TXT_URL))
        except Exception as exc:
            network_errors.append(f"llms.txt fetch failed: {exc}")
        try:
            changelog_latest = parse_changelog_latest(fetch_text(CHANGELOG_MD_URL))
        except Exception as exc:
            network_errors.append(f"changelog.md fetch failed: {exc}")

    prev_urls: dict[str, str] = prev_state.get("llms_txt_urls", {})
    added_urls = [{"url": u, "title": llms_urls[u]} for u in sorted(set(llms_urls) - set(prev_urls))]
    removed_urls = [{"url": u, "title": prev_urls[u]} for u in sorted(set(prev_urls) - set(llms_urls))]

    prev_cl: dict[str, dict[str, str]] = prev_state.get("changelog_latest", {})
    version_changes: list[dict[str, str]] = []
    for prod, info in changelog_latest.items():
        old_ver = (prev_cl.get(prod) or {}).get("version")
        if old_ver != info.get("version"):
            version_changes.append({
                "product": prod,
                "previous_version": old_ver or "(initial)",
                "current_version": info.get("version", ""),
                "date": info.get("date", ""),
                "headline": info.get("headline", ""),
            })

    prev_builtins = set(prev_state.get("builtin_skills", []))
    added_builtins = sorted(set(builtin_skills) - prev_builtins)
    removed_builtins = sorted(prev_builtins - set(builtin_skills))

    prev_models = prev_state.get("models", [])
    model_diff = None
    if models_now is not None:
        model_diff = {
            "total": len(models_now),
            "added": sorted(set(models_now) - set(prev_models)),
            "removed": sorted(set(prev_models) - set(models_now)),
        }

    next_state = {
        "schema_version": 1,
        "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "local_agy_version": local_agy,
        "changelog_latest": changelog_latest,
        "builtin_skills": builtin_skills,
        "models": models_now if models_now is not None else prev_models,
        "llms_txt_count": len(llms_urls),
        "llms_txt_urls": llms_urls,
    }

    if args.update_state:
        state_file.parent.mkdir(parents=True, exist_ok=True)
        state_file.write_text(json.dumps(next_state, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    report = {
        "ok": len(network_errors) == 0 or args.offline,
        "baseline_existed": bool(prev_state),
        "state_updated": bool(args.update_state),
        "state_file": state_file.relative_to(repo_root).as_posix(),
        "local_agy_version": local_agy,
        "previous_local_agy_version": prev_state.get("local_agy_version"),
        "changelog_latest": changelog_latest,
        "changelog_updates": version_changes,
        "llms_txt_total_urls": len(llms_urls),
        "llms_txt_added_urls": added_urls,
        "llms_txt_removed_urls": removed_urls,
        "builtin_skills_count": len(builtin_skills),
        "builtin_skills_added": added_builtins,
        "builtin_skills_removed": removed_builtins,
        "supersession_candidates": find_supersession_candidates(builtin_skills, custom_skills),
        "model_diff": model_diff,
        "network_errors": network_errors,
    }
    payload = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        out_p = Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(payload + "\n", encoding="utf-8", newline="\n")
        print(f"WROTE: {out_p} ({out_p.stat().st_size}B, ok={report['ok']})")
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
