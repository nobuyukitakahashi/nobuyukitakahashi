#!/usr/bin/env python3
"""
全プロジェクト横断 健康診断スクリプト (07_QA_Dept)
G:/マイドライブ/git 配下（nobuyukitakahashi除く）＋ G:/マイドライブ/obsidian の
Git健全性・偽テンプレート・旧ツール名・BOM・参照ズレ・秘密情報追跡・SQL肥大化を一括監査する。
"""
from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

PRUNE_DIRS = {".git", "node_modules", ".venv", "venv", "env", "__pycache__", "vendor", "wp-includes", "wp-admin", ".obsidian"}
OLD_TOOLS_RE = re.compile(r"\b(write_to_file|replace_file_content|view_file|multi_replace_file_content)\b")
STALE_REF_RE = re.compile(r"(global-master-rules`?\s*§6|user_global`?\s*§3|user_global`?\s*§8)", re.I)
SECRET_NAME_RE = re.compile(r"(^\.env($|\.(?!example$|sample$|template$))|wp-config\.php$|\.(sql|sql\.gz|key|pem|ppk|wpress|bak|pfx)$)", re.I)
HARDCODED_WIN_BIN_RE = re.compile(r"[A-Za-z]:\\Users\\[^\"'\r\n]+?\.(?:exe|phar)\b", re.I)


def _kill_process_tree(proc: subprocess.Popen[str]) -> None:
    try:
        if os.name == "nt":
            subprocess.run(
                ["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                capture_output=True,
                timeout=5,
            )
        else:
            proc.kill()
    except Exception:
        try:
            proc.kill()
        except Exception:
            pass


def run_git(cwd: Path, args: list[str], retries: int = 1, timeout_sec: int = 25) -> tuple[int, str, str]:
    last_rc, last_out, last_err = -1, "", ""
    cmd = ["git", "-c", "core.fsmonitor=false", "--no-optional-locks", "-C", str(cwd)] + args
    creationflags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) if os.name == "nt" else 0
    for attempt in range(retries + 1):
        proc: subprocess.Popen[str] | None = None
        try:
            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                encoding="utf-8",
                errors="replace",
                creationflags=creationflags,
            )
            out, err = proc.communicate(timeout=timeout_sec)
            if proc.returncode == 0:
                return 0, (out or "").strip(), (err or "").strip()
            last_rc, last_out, last_err = proc.returncode, (out or "").strip(), (err or "").strip()
        except subprocess.TimeoutExpired:
            if proc is not None:
                _kill_process_tree(proc)
                try:
                    proc.communicate(timeout=2)
                except Exception:
                    pass
            last_rc, last_out, last_err = -1, "", f"git timed out after {timeout_sec}s"
        except Exception as e:
            if proc is not None:
                _kill_process_tree(proc)
            last_rc, last_out, last_err = -1, "", str(e)
        if attempt < retries:
            time.sleep(0.8 * (attempt + 1))
    return last_rc, last_out, last_err


def refresh_git_index_on_hydration_timeout(cwd: Path, timeout_sec: int = 60) -> bool:
    """
    When cross-PC commits on Google Drive Streaming leave many tracked files with mismatched stat metadata
    in .git/index, `--no-optional-locks` forces `git status` to re-download and re-hash every file on every run.
    If `.git/index.lock` is absent, perform one lock-permitted `git update-index -q --refresh` hydration pass
    so `.git/index` stat cache is persisted cleanly.
    """
    lock_file = cwd / ".git" / "index.lock"
    if lock_file.exists():
        return False
    cmd = ["git", "-c", "core.fsmonitor=false", "-C", str(cwd), "update-index", "-q", "--refresh"]
    creationflags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) if os.name == "nt" else 0
    proc: subprocess.Popen[str] | None = None
    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=creationflags,
        )
        proc.communicate(timeout=timeout_sec)
        # Exit code 0 (all clean) or 1 (some files genuinely modified) both refresh clean stat entries in .git/index
        return proc.returncode in (0, 1) and not lock_file.exists()
    except subprocess.TimeoutExpired:
        if proc is not None:
            _kill_process_tree(proc)
            try:
                proc.communicate(timeout=2)
            except Exception:
                pass
        return False
    except Exception:
        if proc is not None:
            _kill_process_tree(proc)
        return False


def _audit_single_project(item: tuple[str, str, Path]) -> tuple[dict, list[str], list[str]]:
    grp, name, path = item
    label = f"{grp}/{name}"
    has_git = (path / ".git").exists()
    rec: dict = {"project": label, "has_git": has_git, "dirty": 0, "issues": []}
    proj_critical: list[str] = []
    proj_warn: list[str] = []

    # Git health
    if has_git:
        rc, st, err = run_git(path, ["status", "--porcelain"])
        if rc != 0 and "timed out" in err.lower():
            if refresh_git_index_on_hydration_timeout(path, timeout_sec=60):
                rc, st, err = run_git(path, ["status", "--porcelain"], retries=0, timeout_sec=25)
        if rc != 0:
            msg = f"{label}: git status error ({err[:80]})"
            proj_critical.append(msg)
            rec["issues"].append(msg)
        else:
            lines = [l for l in st.splitlines() if l.strip()]
            rec["dirty"] = len(lines)
            if len(lines) > 50:
                msg = f"{label}: excessive uncommitted changes ({len(lines)})"
                proj_warn.append(msg)
                rec["issues"].append(msg)
        rc2, tr, _ = run_git(path, ["ls-files"])
        if rc2 == 0:
            for l in tr.splitlines():
                if SECRET_NAME_RE.search(os.path.basename(l)):
                    msg = f"{label}: tracked sensitive/backup file ({l})"
                    proj_critical.append(msg)
                    rec["issues"].append(msg)

    # Rules & legacy template checks
    am = path / "AGENTS.md"
    if am.exists():
        raw = am.read_bytes()
        if raw.startswith(b"\xef\xbb\xbf"):
            msg = f"{label}: UTF-8 BOM in AGENTS.md"
            proj_critical.append(msg)
            rec["issues"].append(msg)
        if len(raw) > 24000:
            msg = f"{label}: AGENTS.md exceeds 24,000B ({len(raw)}B)"
            proj_critical.append(msg)
            rec["issues"].append(msg)
        txt = raw.decode("utf-8", errors="ignore")
        if "Framework: Streamlit" in txt and name != "your-project-template":
            msg = f"{label}: fake Streamlit template left in AGENTS.md"
            proj_critical.append(msg)
            rec["issues"].append(msg)
        if OLD_TOOLS_RE.search(txt):
            msg = f"{label}: deprecated tool names in AGENTS.md"
            proj_critical.append(msg)
            rec["issues"].append(msg)
        if STALE_REF_RE.search(txt):
            msg = f"{label}: stale rule section reference in AGENTS.md"
            proj_critical.append(msg)
            rec["issues"].append(msg)

    # Legacy 3 copied skills
    sk_dir = path / ".agents" / "skills"
    if sk_dir.exists():
        legacy = [d.name for d in sk_dir.iterdir() if d.is_dir() and d.name in ("loop-step", "plan", "review")]
        if legacy:
            msg = f"{label}: legacy duplicated skills {legacy}"
            proj_warn.append(msg)
            rec["issues"].append(msg)

    # Wrapper hardcoded user-specific binary path drift check (*.bat / *.ps1 at project root)
    for wf in sorted(path.glob("*.bat")) + sorted(path.glob("*.ps1")):
        try:
            wtxt = wf.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for m_bin in HARDCODED_WIN_BIN_RE.finditer(wtxt):
            raw_bin = m_bin.group(0)
            if os.name == "nt" and not Path(raw_bin).exists():
                msg = f"{label}: broken hardcoded binary path in {wf.name} ({raw_bin})"
            else:
                msg = f"{label}: non-portable hardcoded user binary path in {wf.name} ({raw_bin})"
            proj_warn.append(msg)
            rec["issues"].append(msg)

    # Uncompressed SQL dumps
    sql_mb = 0.0
    sql_cnt = 0
    bkp = path / "backups"
    if bkp.exists():
        for f in bkp.rglob("*.sql"):
            try:
                sql_mb += f.stat().st_size / 1048576
                sql_cnt += 1
            except OSError:
                pass
    if sql_cnt > 0:
        msg = f"{label}: {sql_cnt} uncompressed .sql backups ({round(sql_mb, 1)}MB)"
        proj_warn.append(msg)
        rec["issues"].append(msg)

    # Obsidian misplaced org dirs
    if grp == "obsidian":
        for bad_d in ("02_Creative_Dept", "04_Delivery_Dept"):
            if (path / bad_d).exists():
                msg = f"{label}: misplaced org directory '{bad_d}'"
                proj_critical.append(msg)
                rec["issues"].append(msg)

    return rec, proj_critical, proj_warn


def audit_all(git_base: Path, obsidian_dir: Path, max_workers: int = 4) -> dict:
    projects: list[tuple[str, str, Path]] = []
    if git_base.exists():
        for grp in sorted(git_base.iterdir()):
            if not grp.is_dir() or grp.name == "nobuyukitakahashi":
                continue
            for sub in sorted(grp.iterdir()):
                if sub.is_dir():
                    projects.append((grp.name, sub.name, sub))
    if obsidian_dir.exists():
        projects.append(("obsidian", "obsidian", obsidian_dir))

    issues_critical: list[str] = []
    issues_warn: list[str] = []
    summary: list[dict] = []

    workers = max(1, min(int(max_workers or 1), 8))
    if workers > 1 and len(projects) > 1:
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
            results = list(pool.map(_audit_single_project, projects))
    else:
        results = [_audit_single_project(p) for p in projects]

    for rec, p_crit, p_warn in results:
        summary.append(rec)
        issues_critical.extend(p_crit)
        issues_warn.extend(p_warn)

    if not summary:
        issues_critical.append(
            f"Empty project audit: 0 projects found (git_base={git_base}, obsidian={obsidian_dir})"
        )

    return {
        "status": "PASS" if not issues_critical else "FAIL",
        "audited_count": len(summary),
        "critical_count": len(issues_critical),
        "warning_count": len(issues_warn),
        "critical": issues_critical,
        "warnings": issues_warn,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Cross-project health audit")
    parser.add_argument("--git-base", default=r"G:\マイドライブ\git")
    parser.add_argument("--obsidian", default=r"G:\マイドライブ\obsidian")
    parser.add_argument("--workers", type=int, default=4, help="Parallel worker count (default: 4)")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args()

    res = audit_all(Path(args.git_base), Path(args.obsidian), max_workers=args.workers)
    if args.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(f"STATUS: {res['status']} (audited={res['audited_count']}, critical={res['critical_count']}, warnings={res['warning_count']})")
        if res["critical"]:
            print("CRITICAL:")
            for c in res["critical"]:
                print(f"  - {c}")
        if res["warnings"]:
            print("WARNINGS:")
            for w in res["warnings"]:
                print(f"  - {w}")
    return 0 if res["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
