#!/usr/bin/env python3
"""
07_QA_Dept: Read-Only Deliverable Preflight Verifier (verify_deliverables.py)
Deterministically checks target files/directories BEFORE or DURING qa-verifier inspection:
1. Exact file count, byte sizes (B / KiB / MiB), and SHA-256 short hashes (prevents summary count/size drift)
2. UTF-8 BOM check on text/code deliverables
3. Relative path & #anchor resolution inside .html / .htm / .md files
4. Unresolved placeholder tokens & intra-document homophone inconsistencies (e.g., 電気 vs 電機)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

TEXT_EXTS = {".md", ".html", ".htm", ".css", ".js", ".ts", ".tsx", ".jsx", ".json", ".py", ".ps1", ".sh", ".xml", ".svg", ".txt"}
DOC_PROSE_EXTS = {".md", ".html", ".htm", ".txt", ".xml", ".svg"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv"}

MD_FENCE_RE = re.compile(r"```[\s\S]*?```")
MD_INLINE_RE = re.compile(r"`[^`\n]+`")
HTML_NON_PROSE_RE = re.compile(r"<(?:script|style|code|pre)\b[^>]*>[\s\S]*?</(?:script|style|code|pre)>", re.IGNORECASE)
MD_LINK_RE = re.compile(r"\]\(([^)]+)\)")
HTML_ATTR_RE = re.compile(r"""\b(?:href|src)\s*=\s*["']([^"']+)["']""", re.IGNORECASE)
HTML_ID_RE = re.compile(r"""\b(?:id|name)\s*=\s*["']([^"']+)["']""", re.IGNORECASE)
PLACEHOLDER_RE = re.compile(r"(?:\bTODO\b|\bFIXME\b|\bTBD\b|\[要記入\]|\[要確認箇所\]|〇〇〇)")

HOMOPHONE_PAIRS = [
    ("電気学園", "電機学園"),
    ("名古屋電気", "名古屋電機"),
]


def human_size(n: int) -> str:
    if n >= 1024 * 1024:
        return f"{n / (1024 * 1024):.2f} MiB"
    if n >= 1024:
        return f"{n / 1024:.1f} KiB"
    return f"{n} B"


def sha256_short(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:12]


def collect_files(targets: list[str]) -> tuple[list[Path], list[str]]:
    files: list[Path] = []
    missing: list[str] = []
    seen: set[Path] = set()
    for raw in targets:
        p = Path(raw)
        if not p.exists():
            missing.append(raw)
            continue
        if p.is_file():
            rp = p.resolve()
            if rp not in seen:
                files.append(rp)
                seen.add(rp)
        elif p.is_dir():
            for sub in sorted(p.rglob("*")):
                if any(part in SKIP_DIRS for part in sub.parts):
                    continue
                if sub.is_file():
                    rp = sub.resolve()
                    if rp not in seen:
                        files.append(rp)
                        seen.add(rp)
    return files, missing


def extract_html_ids(html_path: Path) -> set[str]:
    try:
        txt = html_path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return set()
    return {m.group(1) for m in HTML_ID_RE.finditer(txt)}


def check_links_and_content(fpath: Path, html_id_cache: dict[Path, set[str]]) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    ext = fpath.suffix.lower()
    if ext not in TEXT_EXTS:
        return errors, warnings

    try:
        raw_bytes = fpath.read_bytes()
    except OSError as exc:
        errors.append(f"{fpath.name}: read error ({exc})")
        return errors, warnings

    if raw_bytes.startswith(b"\xef\xbb\xbf"):
        warnings.append(f"{fpath.name}: UTF-8 BOM detected")

    text = raw_bytes.decode("utf-8", errors="replace")

    if ext in DOC_PROSE_EXTS:
        if ext == ".md":
            prose_text = MD_INLINE_RE.sub("", MD_FENCE_RE.sub("", text))
        elif ext in (".html", ".htm"):
            prose_text = HTML_NON_PROSE_RE.sub("", text)
        else:
            prose_text = text
        for left_term, right_term in HOMOPHONE_PAIRS:
            if left_term in prose_text and right_term in prose_text:
                errors.append(f"{fpath.name}: conflicting entity spelling ('{left_term}' vs '{right_term}') in same document")

    if ext in (".md", ".html", ".htm"):
        clean_for_ph = MD_INLINE_RE.sub("", MD_FENCE_RE.sub("", text)) if ext == ".md" else text
        ph_hits = sorted(set(PLACEHOLDER_RE.findall(clean_for_ph)))
        if ph_hits:
            warnings.append(f"{fpath.name}: unresolved placeholder candidate(s): {', '.join(ph_hits)}")

    refs: list[str] = []
    if ext == ".md":
        cleaned = MD_INLINE_RE.sub("", MD_FENCE_RE.sub("", text))
        refs = [m.group(1).strip() for m in MD_LINK_RE.finditer(cleaned)]
    elif ext in (".html", ".htm"):
        refs = [m.group(1).strip() for m in HTML_ATTR_RE.finditer(text)]

    for ref in refs:
        if not ref or ref.startswith(("http://", "https://", "mailto:", "tel:", "javascript:", "data:", "file:///", "conversation://")):
            continue
        path_part, sep, anchor = ref.partition("#")
        path_part = unquote(path_part.strip())
        anchor = unquote(anchor.strip()) if sep else ""

        target_file = fpath if not path_part else (fpath.parent / path_part).resolve()
        if path_part and not target_file.exists():
            errors.append(f"{fpath.name}: broken relative reference -> '{ref}'")
            continue

        if anchor and target_file.suffix.lower() in (".html", ".htm") and target_file.exists():
            if target_file not in html_id_cache:
                html_id_cache[target_file] = extract_html_ids(target_file)
            if anchor not in html_id_cache[target_file]:
                errors.append(f"{fpath.name}: missing HTML #anchor '{anchor}' in '{target_file.name}'")

    return errors, warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only deliverable preflight verifier (07_QA_Dept)")
    parser.add_argument("targets", nargs="+", help="Target files or directories to inspect")
    parser.add_argument("--json", action="store_true", help="Print full JSON to stdout")
    parser.add_argument("--out", default="", help="Write UTF-8 JSON report directly to file path")
    args = parser.parse_args()

    files, missing = collect_files(args.targets)
    errors: list[str] = [f"Target does not exist: {m}" for m in missing]
    warnings: list[str] = []
    html_id_cache: dict[Path, set[str]] = {}

    inventory = []
    total_bytes = 0
    for f in files:
        sz = f.stat().st_size
        total_bytes += sz
        inventory.append({
            "path": f.as_posix(),
            "name": f.name,
            "bytes": sz,
            "human_size": human_size(sz),
            "sha256_12": sha256_short(f),
        })
        f_err, f_warn = check_links_and_content(f, html_id_cache)
        errors.extend(f_err)
        warnings.extend(f_warn)

    report = {
        "status": "PASS" if not errors else "FAIL",
        "summary": {
            "files_count": len(files),
            "total_bytes": total_bytes,
            "total_human_size": human_size(total_bytes),
            "errors_count": len(errors),
            "warnings_count": len(warnings),
        },
        "errors": errors,
        "warnings": warnings,
        "files": inventory,
    }

    payload = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        out_p = Path(args.out).resolve()
        out_p.parent.mkdir(parents=True, exist_ok=True)
        out_p.write_text(payload + "\n", encoding="utf-8", newline="\n")
        print(f"WROTE: {out_p} (status={report['status']}, files={len(files)}, errors={len(errors)})")
    elif args.json:
        print(payload)
    else:
        print(f"STATUS: {report['status']} (files={len(files)}, total={human_size(total_bytes)})")
        for w in warnings:
            print(f"  WARN: {w}")
        for e in errors:
            print(f"  ERROR: {e}")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
