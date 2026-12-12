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
import ssl
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

LLMS_TXT_URL = "https://antigravity.google/llms.txt"
CHANGELOG_MD_URL = "https://antigravity.google/docs/changelog.md"
GOOGLE_DEV_BLOG_RSS_URL = "https://developers.googleblog.com/rss/"
GWSCLI_WIN_URL = "https://dl.google.com/workspace-cli/windows/gwscli.exe"
GWSCLI_README_URL = "https://dl.google.com/workspace-cli/README.md"
USER_AGENT = "JIN-System-Evolution-Radar/2.1"

OFFICIAL_WORKSPACE_PLUGINS = [
    "gdocs",
    "gsheets",
    "gdrive",
    "gslides",
    "gemini-api",
]
SUPERSEDED_BY_GWSCLI_PLUGINS = [
    "gcalendar",
    "gmail",
]

PRODUCT_HEADINGS = [
    "Antigravity App",
    "Antigravity CLI",
    "IDE Extensions",
    "Antigravity SDK",
    "Antigravity IDE",
]

LINK_LINE_RE = re.compile(r"^\s*-\s*\[([^\]]+)\]\((https://antigravity\.google[^)\s]*)\)")
RELEASE_VER_RE = re.compile(r"^###\s+\[([^\]]+)\](?:\([^\)]*\))?", re.MULTILINE)


def _build_ssl_context() -> ssl.SSLContext:
    ctx = ssl.create_default_context()
    cafile = os.environ.get("SSL_CERT_FILE")
    if not cafile:
        try:
            import certifi  # type: ignore[import-not-found]
            cafile = certifi.where()
        except Exception:
            cafile = None
    if cafile and Path(cafile).is_file():
        ctx.load_verify_locations(cafile=cafile)
    return ctx


def fetch_text(url: str, timeout: int = 15) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_build_ssl_context()) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except Exception as urllib_exc:
        curl_bin = shutil.which("curl")
        if curl_bin:
            proc = subprocess.run(
                [curl_bin, "-fsSL", "--max-time", str(timeout), "-A", USER_AGENT, url],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=timeout + 5,
            )
            if proc.returncode == 0 and proc.stdout:
                return proc.stdout
        raise urllib_exc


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


def parse_google_dev_blog_rss(text: str, limit: int = 15) -> list[dict[str, str]]:
    """Parse latest posts from the official Google Developers Blog RSS feed."""
    posts: list[dict[str, str]] = []
    root = ET.fromstring(text)
    for item in root.findall("./channel/item")[:limit]:
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub_date = (item.findtext("pubDate") or "").strip()
        if title and link:
            posts.append({"title": title, "link": link, "pubDate": pub_date})
    return posts


def detect_local_agy_version() -> str | None:
    candidates: list[str] = []
    home = Path.home()
    if os.name == "nt":
        local_app = Path(os.environ.get("LOCALAPPDATA", home / "AppData" / "Local"))
        candidates.append(str(home / ".gemini" / "bin" / "agy.exe"))
        candidates.append(str(local_app / "agy" / "bin" / "agy.exe"))
    else:
        candidates.append(str(home / ".gemini" / "bin" / "agy"))
    which_agy = shutil.which("agy")
    if which_agy and which_agy not in candidates:
        candidates.append(which_agy)
    if os.name != "nt":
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


def detect_local_gwscli() -> dict[str, object]:
    candidates: list[str] = []
    which_gws = shutil.which("gwscli")
    if which_gws:
        candidates.append(which_gws)
    home = Path.home()
    bin_name = "gwscli.exe" if os.name == "nt" else "gwscli"
    candidates.append(str(home / ".local" / "bin" / bin_name))
    candidates.append(str(home / "bin" / bin_name))

    for cmd in candidates:
        if not Path(cmd).exists():
            continue
        try:
            v_proc = subprocess.run([cmd, "version"], capture_output=True, text=True, timeout=5)
            ver_raw = (v_proc.stdout or v_proc.stderr or "").strip()
            ver = ver_raw.replace("gwscli version", "").strip() if ver_raw else None
            h_proc = subprocess.run([cmd, "--help"], capture_output=True, text=True, timeout=5)
            help_txt = h_proc.stdout or ""
            services: list[str] = []
            in_services = False
            for line in help_txt.splitlines():
                if line.strip().startswith("Available Services:"):
                    in_services = True
                    continue
                if in_services:
                    if not line.strip() or (not line.startswith("  ")):
                        break
                    parts = line.strip().split()
                    if parts:
                        services.append(parts[0])
            return {"installed": True, "version": ver, "services": sorted(services)}
        except Exception:
            continue
    return {"installed": False, "version": None, "services": []}


def fetch_gwscli_upstream_meta(timeout: int = 12) -> dict[str, object]:
    etag = ""
    last_mod = ""
    length = ""
    req = urllib.request.Request(GWSCLI_WIN_URL, method="HEAD", headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=_build_ssl_context()) as resp:
            etag = (resp.headers.get("ETag") or resp.headers.get("Etag") or "").strip('"')
            last_mod = resp.headers.get("Last-Modified") or ""
            length = resp.headers.get("Content-Length") or ""
    except Exception as urllib_exc:
        curl_bin = shutil.which("curl")
        if not curl_bin:
            raise urllib_exc
        proc = subprocess.run(
            [curl_bin, "-fsSI", "--max-time", str(timeout), "-A", USER_AGENT, GWSCLI_WIN_URL],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout + 5,
        )
        if proc.returncode != 0:
            raise urllib_exc
        for line in proc.stdout.splitlines():
            low = line.lower()
            if low.startswith("etag:"):
                etag = line.split(":", 1)[1].strip().strip('"')
            elif low.startswith("last-modified:"):
                last_mod = line.split(":", 1)[1].strip()
            elif low.startswith("content-length:"):
                length = line.split(":", 1)[1].strip()
    readme_txt = fetch_text(GWSCLI_README_URL, timeout=timeout)
    mcp_endpoints = sorted(set(re.findall(r"\b[a-z0-9-]+mcp\.googleapis\.com\b", readme_txt)))
    return {
        "etag": etag,
        "last_modified": last_mod,
        "content_length": length,
        "mcp_endpoints": mcp_endpoints,
    }


def detect_installed_plugins() -> list[str]:
    plugins_dir = Path.home() / ".gemini" / "config" / "plugins"
    if not plugins_dir.exists():
        return []
    return sorted(d.name for d in plugins_dir.iterdir() if d.is_dir())


def detect_residual_superseded_plugins(installed_plugins: list[str]) -> list[str]:
    return sorted(set(SUPERSEDED_BY_GWSCLI_PLUGINS) & set(installed_plugins))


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
    stripped = raw.strip()
    if stripped.startswith(("[", "{")):
        content = stripped
    else:
        try:
            p = Path(stripped)
            content = p.read_text(encoding="utf-8") if p.exists() else stripped
        except OSError:
            content = stripped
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
    local_gws = detect_local_gwscli()
    installed_plugins = detect_installed_plugins()
    builtin_skills = detect_builtin_skills()
    custom_skills = detect_custom_skills(repo_root)
    models_now = load_models_arg(args.models_json)

    network_errors: list[str] = []
    llms_urls: dict[str, str] = prev_state.get("llms_txt_urls", {})
    changelog_latest: dict[str, dict[str, str]] = prev_state.get("changelog_latest", {})
    gws_upstream: dict[str, object] = prev_state.get("gwscli_upstream", {})
    gdev_posts: list[dict[str, str]] = prev_state.get("google_dev_blog_posts", [])

    if not args.offline:
        try:
            llms_urls = parse_llms_txt(fetch_text(LLMS_TXT_URL))
        except Exception as exc:
            network_errors.append(f"llms.txt fetch failed: {exc}")
        try:
            changelog_latest = parse_changelog_latest(fetch_text(CHANGELOG_MD_URL))
        except Exception as exc:
            network_errors.append(f"changelog.md fetch failed: {exc}")
        try:
            gws_upstream = fetch_gwscli_upstream_meta()
        except Exception as exc:
            network_errors.append(f"gwscli upstream fetch failed: {exc}")
        try:
            gdev_posts = parse_google_dev_blog_rss(fetch_text(GOOGLE_DEV_BLOG_RSS_URL))
        except Exception as exc:
            network_errors.append(f"google_dev_blog_rss fetch failed: {exc}")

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

    prev_gws_up = prev_state.get("gwscli_upstream") or {}
    prev_gws_local = prev_state.get("local_gwscli") or {}
    prev_gws_services = set(prev_gws_local.get("services") or [])
    curr_gws_services = set(local_gws.get("services") or [])
    prev_mcp_eps = set(prev_gws_up.get("mcp_endpoints") or [])
    curr_mcp_eps = set(gws_upstream.get("mcp_endpoints") or [])
    gws_etag_changed = bool(
        prev_gws_up.get("etag")
        and gws_upstream.get("etag")
        and prev_gws_up.get("etag") != gws_upstream.get("etag")
    )
    workspace_ecosystem = {
        "local_gwscli": local_gws,
        "gwscli_upstream": gws_upstream,
        "gwscli_binary_updated_upstream": gws_etag_changed,
        "gwscli_services_added": sorted(curr_gws_services - prev_gws_services),
        "gwscli_mcp_endpoints_added": sorted(curr_mcp_eps - prev_mcp_eps),
        "installed_plugins": installed_plugins,
        "uninstalled_official_workspace_plugins": sorted(set(OFFICIAL_WORKSPACE_PLUGINS) - set(installed_plugins)),
        "superseded_by_gwscli_plugins": detect_residual_superseded_plugins(installed_plugins),
    }

    prev_gdev_links = {p.get("link") for p in prev_state.get("google_dev_blog_posts", []) if isinstance(p, dict)}
    gdev_added = [p for p in gdev_posts if p.get("link") not in prev_gdev_links]

    next_state = {
        "schema_version": 2,
        "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
        "local_agy_version": local_agy,
        "local_gwscli": local_gws,
        "gwscli_upstream": gws_upstream,
        "installed_plugins": installed_plugins,
        "changelog_latest": changelog_latest,
        "builtin_skills": builtin_skills,
        "models": models_now if models_now is not None else prev_models,
        "llms_txt_count": len(llms_urls),
        "llms_txt_urls": llms_urls,
        "google_dev_blog_posts": gdev_posts,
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
        "workspace_ecosystem": workspace_ecosystem,
        "changelog_latest": changelog_latest,
        "changelog_updates": version_changes,
        "llms_txt_total_urls": len(llms_urls),
        "llms_txt_added_urls": added_urls,
        "llms_txt_removed_urls": removed_urls,
        "google_dev_blog_latest": gdev_posts[:5],
        "google_dev_blog_added": gdev_added,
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
        with out_p.open("w", encoding="utf-8", newline="\n") as of:
            of.write(payload + "\n")
        print(f"WROTE: {out_p} ({out_p.stat().st_size}B, ok={report['ok']})")
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
