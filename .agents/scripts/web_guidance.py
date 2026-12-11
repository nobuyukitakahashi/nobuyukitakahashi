#!/usr/bin/env python3
"""
web_guidance.py — Zero-Idle-Token Dynamic Modern Web Guidance Bridge (Win/Mac)

- Keeps `modern-web-guidance-plugin` disabled (`enabled: false` = 0 B idle `<skills>` cost)
  during normal work, while allowing any Web creation / maintenance / modernization task
  across all workspaces to query Google Chrome's official Modern Web Guidance corpus
  on demand in ~100ms.
- Stages `modern-web-guidance` locally on SSD (`~/.gemini/runtime/modern-web-guidance/`)
  outside Google Drive (`node_modules` never touches Drive or Git).
- Subcommands:
    status [--json]
    setup [--refresh]
    search <query1> [<query2> ...] [--top 6]
    retrieve <id1,id2,...> [--out <path>]
    brief <query1> [<query2> ...] [--top 2] [--discipline <ids>] [--out <path>]
    scan <target_path> [--out <path>]
    list [--categories | -c <category>]
    plugin-on
    plugin-off
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

PLUGIN_NAME = "modern-web-guidance-plugin"
PLUGIN_CATALOG_ID = "antigravity-plugins-official/plugin/modern-web-guidance-plugin"
DEFAULT_TTL_DAYS = 14


def get_enriched_env() -> dict[str, str]:
    home = Path.home()
    is_win = os.name == "nt"
    sep = ";" if is_win else ":"
    if is_win:
        local_app = os.environ.get("LOCALAPPDATA", str(home / "AppData" / "Local"))
        prog_files = os.environ.get("ProgramFiles", r"C:\Program Files")
        appdata = os.environ.get("APPDATA", str(home / "AppData" / "Roaming"))
        extras = [
            str(home / ".gemini" / "bin"),
            str(home / ".local" / "bin"),
            str(Path(local_app) / "agy" / "bin"),
            str(Path(local_app) / "Programs" / "nodejs"),
            str(Path(prog_files) / "nodejs"),
            str(Path(appdata) / "npm"),
        ]
    else:
        extras = [
            str(home / ".gemini" / "bin"),
            str(home / ".local" / "bin"),
            "/opt/homebrew/bin",
            "/usr/local/bin",
        ]
    existing = [p for p in os.environ.get("PATH", "").split(sep) if p]
    merged = [p for p in extras if os.path.isdir(p) and p not in existing] + existing
    env = dict(os.environ)
    env["PATH"] = sep.join(merged)
    return env


def find_bin(names: list[str], env: dict[str, str]) -> str | None:
    path_val = env.get("PATH", "")
    for name in names:
        found = shutil.which(name, path=path_val)
        if found:
            return found
    return None


def get_runtime_dir() -> Path:
    override = os.environ.get("WEB_GUIDANCE_RUNTIME_DIR", "").strip()
    if override:
        return Path(override).expanduser().resolve()
    return Path.home() / ".gemini" / "runtime" / "modern-web-guidance"


def get_bundle_paths(runtime_dir: Path) -> tuple[Path, Path, Path]:
    pkg_dir = runtime_dir / "node_modules" / "modern-web-guidance"
    mjs_path = pkg_dir / "skills" / "modern-web-guidance" / "modern-web.mjs"
    pkg_json = pkg_dir / "package.json"
    stamp_path = runtime_dir / ".last_sync.json"
    return mjs_path, pkg_json, stamp_path


def read_json_safe(path: Path) -> dict:
    try:
        if path.is_file():
            return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {}


def get_plugin_state() -> dict:
    cfg_dir = Path.home() / ".gemini" / "config"
    cfg = read_json_safe(cfg_dir / "config.json")
    plugins = cfg.get("plugins") if isinstance(cfg.get("plugins"), dict) else {}
    entry = plugins.get(PLUGIN_NAME) if isinstance(plugins, dict) else None
    plugin_dir = cfg_dir / "plugins" / PLUGIN_NAME
    dir_exists = plugin_dir.is_dir()
    installed = bool(entry is not None or dir_exists)
    if isinstance(entry, dict) and "enabled" in entry:
        enabled = bool(entry.get("enabled"))
    else:
        enabled = bool(entry is not None or dir_exists)
    return {
        "pluginName": PLUGIN_NAME,
        "installed": installed,
        "enabled": enabled if installed else False,
        "idleZeroTokenMode": not (enabled if installed else False),
    }


def ensure_runtime(env: dict[str, str], force_refresh: bool = False, ttl_days: int = DEFAULT_TTL_DAYS) -> Path:
    override_mjs = os.environ.get("WEB_GUIDANCE_MJS_PATH", "").strip()
    if override_mjs:
        p = Path(override_mjs).expanduser().resolve()
        if p.is_file():
            return p
        raise RuntimeError(f"WEB_GUIDANCE_MJS_PATH does not exist: {p}")

    runtime_dir = get_runtime_dir()
    mjs_path, pkg_json, stamp_path = get_bundle_paths(runtime_dir)
    now = time.time()

    if mjs_path.is_file() and not force_refresh:
        stamp = read_json_safe(stamp_path)
        installed_at = float(stamp.get("installed_at", 0) or 0)
        if installed_at > 0 and (now - installed_at) < ttl_days * 86400:
            return mjs_path
        if installed_at == 0:
            try:
                if (now - mjs_path.stat().st_mtime) < ttl_days * 86400:
                    return mjs_path
            except OSError:
                return mjs_path

    npm_bin = find_bin(["npm.cmd", "npm"] if os.name == "nt" else ["npm"], env)
    if not npm_bin:
        if mjs_path.is_file():
            return mjs_path
        raise RuntimeError("npm binary not found in PATH. Install Node.js >= 22.")

    runtime_dir.mkdir(parents=True, exist_ok=True)
    cmd = [
        npm_bin,
        "install",
        "--prefix",
        str(runtime_dir),
        "modern-web-guidance@latest",
        "--no-audit",
        "--no-fund",
        "--loglevel=error",
    ]
    proc = subprocess.run(
        cmd,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=90,
    )
    if proc.returncode != 0:
        if mjs_path.is_file():
            sys.stderr.write(
                f"[web_guidance] WARN: npm refresh failed (offline?); using cached bundle: {mjs_path}\n"
            )
            return mjs_path
        err_msg = (proc.stderr or proc.stdout or "").strip()
        raise RuntimeError(f"Failed to stage modern-web-guidance in {runtime_dir}: {err_msg}")

    if not mjs_path.is_file():
        raise RuntimeError(f"modern-web.mjs missing after install: {mjs_path}")

    pkg_meta = read_json_safe(pkg_json)
    stamp_data = {
        "installed_at": now,
        "version": pkg_meta.get("version", "unknown"),
    }
    stamp_path.write_text(json.dumps(stamp_data, indent=2) + "\n", encoding="utf-8", newline="\n")
    return mjs_path


def run_mjs(mjs_path: Path, args: list[str], env: dict[str, str], out_file: Path | None = None) -> tuple[int, str, str]:
    node_bin = find_bin(["node.exe", "node"] if os.name == "nt" else ["node"], env)
    if not node_bin:
        raise RuntimeError("node binary not found in PATH. Node.js >= 22 is required.")

    if out_file is not None:
        out_file.parent.mkdir(parents=True, exist_ok=True)
        with out_file.open("w", encoding="utf-8", newline="\n") as fh:
            proc = subprocess.run(
                [node_bin, str(mjs_path), *args],
                env=env,
                stdout=fh,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=60,
            )
        content = out_file.read_text(encoding="utf-8", errors="replace") if out_file.is_file() else ""
        return proc.returncode, content, (proc.stderr or "").strip()

    with tempfile.NamedTemporaryFile(mode="w+", encoding="utf-8", newline="\n", delete=False, suffix=".md") as tf:
        tmp_path = Path(tf.name)
    try:
        with tmp_path.open("w", encoding="utf-8", newline="\n") as fh:
            proc = subprocess.run(
                [node_bin, str(mjs_path), *args],
                env=env,
                stdout=fh,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=60,
            )
        stdout_text = tmp_path.read_text(encoding="utf-8", errors="replace")
        return proc.returncode, stdout_text, (proc.stderr or "").strip()
    finally:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass


def write_utf8(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    normalized = text.replace("\r\n", "\n")
    if not normalized.endswith("\n"):
        normalized += "\n"
    path.write_text(normalized, encoding="utf-8", newline="\n")


def cmd_status(env: dict[str, str]) -> int:
    node_bin = find_bin(["node.exe", "node"] if os.name == "nt" else ["node"], env)
    agy_bin = find_bin(["agy.exe", "agy"] if os.name == "nt" else ["agy"], env)
    node_ver = None
    if node_bin:
        p = subprocess.run([node_bin, "-v"], env=env, capture_output=True, text=True, timeout=5)
        if p.returncode == 0:
            node_ver = p.stdout.strip()

    runtime_dir = get_runtime_dir()
    mjs_path, pkg_json, stamp_path = get_bundle_paths(runtime_dir)
    pkg_meta = read_json_safe(pkg_json)
    stamp = read_json_safe(stamp_path)
    report = {
        "ok": bool(node_bin),
        "nodeVersion": node_ver,
        "agyCliFound": bool(agy_bin),
        "runtime": {
            "runtimeDir": str(runtime_dir),
            "staged": mjs_path.is_file(),
            "mjsPath": str(mjs_path),
            "packageVersion": pkg_meta.get("version"),
            "installedAtEpoch": stamp.get("installed_at"),
        },
        "plugin": get_plugin_state(),
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


def search_queries(mjs_path: Path, queries: list[str], top_per_query: int, env: dict[str, str]) -> list[dict]:
    seen: set[str] = set()
    merged: list[dict] = []
    for q in queries:
        q_clean = q.strip()
        if not q_clean:
            continue
        rc, out, err = run_mjs(mjs_path, ["search", q_clean], env)
        if rc != 0:
            raise RuntimeError(f"search failed for '{q_clean}': {err or out}")
        items = json.loads(out) if out.strip() else []
        count = 0
        for item in items:
            gid = str(item.get("id", "")).strip()
            if not gid or gid in seen:
                continue
            seen.add(gid)
            merged.append({
                "id": gid,
                "description": item.get("description", ""),
                "matchedQuery": q_clean,
            })
            count += 1
            if top_per_query > 0 and count >= top_per_query:
                break
    return merged


def normalize_ids(raw_ids: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for token in raw_ids:
        for part in token.replace(";", ",").split(","):
            gid = part.strip()
            if gid and gid not in seen:
                seen.add(gid)
                result.append(gid)
    return result


def cmd_plugin_toggle(enable: bool, env: dict[str, str]) -> int:
    agy_bin = find_bin(["agy.exe", "agy"] if os.name == "nt" else ["agy"], env)
    if not agy_bin:
        sys.stderr.write("ERROR: agy CLI not found in PATH.\n")
        return 1

    state = get_plugin_state()
    actions: list[str] = []
    if enable and not state["installed"]:
        inst = subprocess.run(
            [agy_bin, "plugin", "install", PLUGIN_CATALOG_ID],
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
        )
        if inst.returncode != 0:
            sys.stderr.write(f"ERROR: agy plugin install failed: {(inst.stderr or inst.stdout).strip()}\n")
            return 1
        actions.append(f"installed {PLUGIN_CATALOG_ID}")

    sub = "enable" if enable else "disable"
    proc = subprocess.run(
        [agy_bin, "plugin", sub, PLUGIN_NAME],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=20,
    )
    if proc.returncode != 0:
        sys.stderr.write(f"ERROR: agy plugin {sub} {PLUGIN_NAME} failed: {(proc.stderr or proc.stdout).strip()}\n")
        return 1
    actions.append(f"{sub}d {PLUGIN_NAME}")
    print(json.dumps({"ok": True, "actions": actions, "plugin": get_plugin_state()}, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        description="On-demand Modern Web Guidance CLI (0-token idle overhead, local SSD staging)"
    )
    sub = p.add_subparsers(dest="cmd", required=True)

    sub.add_parser("status", help="Show local SSD runtime and AGY plugin idle-zero status")

    p_setup = sub.add_parser("setup", help="Stage or refresh modern-web-guidance in local SSD runtime")
    p_setup.add_argument("--refresh", action="store_true", help="Force npm update to @latest")

    p_search = sub.add_parser("search", help="Search 2-5 word English UI/platform queries")
    p_search.add_argument("queries", nargs="+", help="English UI/platform capability queries")
    p_search.add_argument("--top", type=int, default=6, help="Max results per query (default: 6)")

    p_ret = sub.add_parser("retrieve", help="Retrieve full Markdown guides by ID")
    p_ret.add_argument("ids", nargs="+", help="Guide IDs (comma or space separated)")
    p_ret.add_argument("--out", default="", help="Write full Markdown directly to UTF-8 file")

    p_brief = sub.add_parser(
        "brief",
        help="1-turn preflight: search queries -> retrieve top matching guides automatically",
    )
    p_brief.add_argument("queries", nargs="+", help="2-5 word English UI/platform queries")
    p_brief.add_argument("--top", type=int, default=2, help="Top guides per query to retrieve (default: 2)")
    p_brief.add_argument(
        "--discipline",
        default="",
        help="Optional comma-separated discipline guides (e.g. css,accessibility,forms,performance)",
    )
    p_brief.add_argument("--out", default="", help="Write combined Markdown brief to UTF-8 file")

    p_scan = sub.add_parser("scan", help="Run legacy-scan on an existing HTML/CSS/JS file or directory")
    p_scan.add_argument("target", help="File or directory path to scan for legacy web patterns")
    p_scan.add_argument("--out", default="", help="Write JSON report directly to UTF-8 file")

    p_list = sub.add_parser("list", help="List categories or guides in a category")
    p_list.add_argument("--categories", action="store_true", help="List guide categories and counts")
    p_list.add_argument("-c", "--category", default="", help="Filter guides by category slug")

    sub.add_parser("plugin-on", help="Temporarily enable modern-web-guidance-plugin in AGY")
    sub.add_parser("plugin-off", help="Disable modern-web-guidance-plugin (restore 0-token idle mode)")
    return p


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    env = get_enriched_env()

    try:
        if args.cmd == "status":
            return cmd_status(env)

        if args.cmd == "plugin-on":
            return cmd_plugin_toggle(True, env)

        if args.cmd == "plugin-off":
            return cmd_plugin_toggle(False, env)

        if args.cmd == "setup":
            mjs_path = ensure_runtime(env, force_refresh=bool(args.refresh))
            _, pkg_json, _ = get_bundle_paths(get_runtime_dir())
            meta = read_json_safe(pkg_json)
            print(
                json.dumps(
                    {
                        "ok": True,
                        "mjsPath": str(mjs_path),
                        "version": meta.get("version"),
                        "plugin": get_plugin_state(),
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return 0

        mjs_path = ensure_runtime(env, force_refresh=False)

        if args.cmd == "search":
            matches = search_queries(mjs_path, args.queries, args.top, env)
            print(json.dumps(matches, ensure_ascii=False, indent=2))
            return 0

        if args.cmd == "retrieve":
            ids = normalize_ids(args.ids)
            if not ids:
                sys.stderr.write("ERROR: No valid guide IDs provided.\n")
                return 1
            joined = ",".join(ids)
            if args.out:
                out_p = Path(args.out).expanduser().resolve()
                rc, content, err = run_mjs(mjs_path, ["retrieve", joined], env, out_file=out_p)
                if rc != 0:
                    sys.stderr.write(f"ERROR: retrieve failed: {err}\n")
                    return rc
                write_utf8(out_p, content.lstrip("\n"))
                text_final = out_p.read_text(encoding="utf-8")
                print(
                    json.dumps(
                        {
                            "ok": True,
                            "ids": ids,
                            "out": str(out_p),
                            "bytes": len(text_final.encode("utf-8")),
                            "lines": len(text_final.splitlines()),
                        },
                        ensure_ascii=False,
                    )
                )
                return 0
            rc, content, err = run_mjs(mjs_path, ["retrieve", joined], env)
            if rc != 0:
                sys.stderr.write(f"ERROR: retrieve failed: {err}\n")
                return rc
            sys.stdout.write(content.lstrip("\n"))
            return 0

        if args.cmd == "brief":
            matches = search_queries(mjs_path, args.queries, max(1, args.top), env)
            ids = [m["id"] for m in matches]
            if args.discipline:
                for did in normalize_ids([args.discipline]):
                    if did not in ids:
                        ids.append(did)
            if not ids:
                result_obj = {"ok": True, "matched": [], "note": "No matching guides found."}
                if args.out:
                    out_p = Path(args.out).expanduser().resolve()
                    write_utf8(out_p, "# Modern Web Guidance Brief\n\nNo matching guides found.\n")
                    result_obj["out"] = str(out_p)
                print(json.dumps(result_obj, ensure_ascii=False, indent=2))
                return 0

            rc, content, err = run_mjs(mjs_path, ["retrieve", ",".join(ids)], env)
            if rc != 0:
                sys.stderr.write(f"ERROR: brief retrieve failed: {err}\n")
                return rc

            header_lines = [
                "# Modern Web Guidance Dynamic Brief",
                "",
                "## Matched Guides",
            ]
            for m in matches:
                header_lines.append(f"- `{m['id']}` (query: `{m['matchedQuery']}`): {m['description']}")
            if args.discipline:
                header_lines.append(f"- Discipline guides included: `{args.discipline}`")
            header_lines.append("")
            full_doc = "\n".join(header_lines) + content.lstrip("\n")

            if args.out:
                out_p = Path(args.out).expanduser().resolve()
                write_utf8(out_p, full_doc)
                text_final = out_p.read_text(encoding="utf-8")
                print(
                    json.dumps(
                        {
                            "ok": True,
                            "ids": ids,
                            "matched": matches,
                            "out": str(out_p),
                            "bytes": len(text_final.encode("utf-8")),
                            "lines": len(text_final.splitlines()),
                        },
                        ensure_ascii=False,
                        indent=2,
                    )
                )
                return 0

            sys.stdout.write(full_doc)
            return 0

        if args.cmd == "scan":
            target = str(Path(args.target).expanduser().resolve())
            rc, content, err = run_mjs(mjs_path, ["legacy-scan", target, "--json"], env)
            if rc not in (0, 1) and not content.strip():
                sys.stderr.write(f"ERROR: legacy-scan failed: {err}\n")
                return rc or 1
            if args.out:
                out_p = Path(args.out).expanduser().resolve()
                write_utf8(out_p, content.strip())
                print(
                    json.dumps(
                        {
                            "ok": True,
                            "target": target,
                            "out": str(out_p),
                            "bytes": out_p.stat().st_size,
                        },
                        ensure_ascii=False,
                    )
                )
                return 0
            sys.stdout.write(content)
            return 0

        if args.cmd == "list":
            mjs_args = ["list"]
            if args.categories:
                mjs_args.append("--categories")
            elif args.category:
                mjs_args.extend(["-c", args.category])
            rc, content, err = run_mjs(mjs_path, mjs_args, env)
            if rc != 0:
                sys.stderr.write(f"ERROR: list failed: {err}\n")
                return rc
            sys.stdout.write(content)
            return 0

    except Exception as exc:
        sys.stderr.write(f"ERROR: {exc}\n")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
