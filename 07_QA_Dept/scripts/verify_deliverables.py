#!/usr/bin/env python3
"""
07_QA_Dept: Read-Only Deliverable Preflight Verifier (verify_deliverables.py)
Deterministically checks target files/directories BEFORE or DURING qa-verifier inspection:
1. Exact file count, byte sizes (B / KiB / MiB), and SHA-256 short hashes (prevents summary count/size drift)
2. UTF-8 BOM check on text/code deliverables
3. Relative path & #anchor resolution inside .html / .htm / .md files
4. Unresolved placeholder tokens & intra-document homophone inconsistencies (e.g., 電気 vs 電機)
5. QA context-budget preflight (image count <=3, total image <=4 MiB, single image <=1.5 MiB, text lines <=600) with batch plan
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import unquote

VIDEO_EXTS = {".mp4", ".mov", ".webm", ".mkv"}
TEMP_RESIDUE_NAME_RE = re.compile(
    r"^(?:~\$.*|~.*\.ai|\.DS_Store|Thumbs\.db|desktop\.ini)$|\.(?:tmp|temp|bak|swp|part|crdownload)$",
    re.IGNORECASE,
)
PDF_OBJ_RE = re.compile(rb"\b\d+\s+\d+\s+obj\b([\s\S]*?)\bendobj\b")
PDF_VECTOR_ANNOT_SUBTYPE_RE = re.compile(rb"/Subtype\s*/(Line|Square|Circle|PolyLine|Polygon|Ink)\b")
PDF_RECT_RE = re.compile(rb"/Rect\s*\[\s*([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s*\]")

TEXT_EXTS = {".md", ".html", ".htm", ".css", ".js", ".ts", ".tsx", ".jsx", ".json", ".py", ".ps1", ".sh", ".xml", ".svg", ".txt"}
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp"}
DOC_PROSE_EXTS = {".md", ".html", ".htm", ".txt", ".xml", ".svg"}
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv"}

QA_MAX_IMAGES_PER_PASS = 3
QA_MAX_IMAGE_TOTAL_BYTES = 4 * 1024 * 1024
QA_MAX_SINGLE_IMAGE_BYTES = int(1.5 * 1024 * 1024)
QA_MAX_TEXT_LINES = 600

MD_FENCE_RE = re.compile(r"```[\s\S]*?```")
MD_INLINE_RE = re.compile(r"`[^`\n]+`")
HTML_NON_PROSE_RE = re.compile(r"<(?:script|style|code|pre)\b[^>]*>[\s\S]*?</(?:script|style|code|pre)>", re.IGNORECASE)
MD_LINK_RE = re.compile(r"\]\(([^)]+)\)")
HTML_ATTR_RE = re.compile(r"""\b(?:href|src)\s*=\s*["']([^"']+)["']""", re.IGNORECASE)
HTML_ID_RE = re.compile(r"""\b(?:id|name)\s*=\s*["']([^"']+)["']""", re.IGNORECASE)
PLACEHOLDER_RE = re.compile(r"(?:\bTODO\b|\bFIXME\b|\bTBD\b|\[要記入\]|\[要確認箇所\]|〇〇〇)")
UNDEFINED_TIER_RE = re.compile(r"\bTier\s*([5-9]|\d{2,})\b", re.IGNORECASE)
DOC_PREFIX_TIER_RE = re.compile(r"\b(\d{2}_[^\s`、。()（）]{0,24})[^\n]{0,40}?\bTier\s*([1-4])\b", re.IGNORECASE)
SIG_NUMBER_RE = re.compile(r"\d+(?:[.,]\d+)*(?:\s*(?:%|％|ch|CH|mm|cm|pt|px|円|万円|億円|年|月|日|時|分|秒|名|人|件|社|回|倍|号))|\b\d{2,}(?:[.,]\d+)+\b|\b\d{3,}\b")
HTML_TAG_STRIP_RE = re.compile(r"<[^>]+>")

HOMOPHONE_PAIRS = [
    ("電気学園", "電機学園"),
    ("名古屋電気", "名古屋電機"),
    ("電気工業", "電機工業"),
    ("制作委員会", "製作委員会"),
    ("附属高校", "付属高校"),
    ("附属大学", "付属大学"),
]

LABELED_METRIC_RE = re.compile(
    r"(肩高|頭頂|目線|身長|全高|全幅|奥行|定員|参加(?:予定)?企業(?:数)?|出展企業(?:数)?)"
    r"[\s:：＝=は約およそ(（\[]*"
    r"(\d+(?:\.\d+)?\s*(?:cm|mm|m|社|名|人|件|%))"
)

DECISION_PREFLIGHT_QUESTIONS: dict[str, dict] = {
    "cheap_handdrawn_svg_look": {
        "type": "noul",
        "instructions": (
            "Does this visual look like a flat, amateur hand-coded SVG diagram or primitive clipart "
            "(simple colored boxes/circles/arrows with low drawing density) rather than a high-density "
            "professional illustration, real photograph, or refined editorial typographic layout?"
        ),
    },
    "cramped_edge_push_layout": {
        "type": "noul",
        "instructions": (
            "Is the primary subject or main typography awkwardly cramped or pushed into <40% of one edge/corner "
            "with accidental unbalanced dead space, clipped text, or broken alignment?"
        ),
    },
    "excessive_visual_clutter": {
        "type": "noul",
        "instructions": (
            "Is this single visual/page overloaded with excessive competing decorations, too many rainbow accent colors, "
            "or cluttered equal-sized cards that destroy focal hierarchy?"
        ),
    },
}


def _load_gemini_decision_module():
    import importlib.util

    repo_root = Path(__file__).resolve().parents[2]
    gd_path = repo_root / ".agents" / "scripts" / "gemini_decision.py"
    if not gd_path.is_file():
        raise FileNotFoundError(f"gemini_decision.py not found at {gd_path}")
    spec = importlib.util.spec_from_file_location("gemini_decision", gd_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Failed to load module spec for {gd_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def run_decision_preflight(
    image_paths: list[str],
    *,
    threshold: float = 0.70,
    max_images: int = 6,
    strict_errors: bool = False,
    decision_caller=None,
    api_key_override: str | None = None,
) -> tuple[dict, list[str], list[str]]:
    """
    Screens deliverable images/screenshots via `gemini-decision-2` (`v1beta/decisions`, 0 output tokens)
    before invoking `qa-verifier` so obvious visual FAIL anti-patterns are caught in ~300ms.
    """
    p_errors: list[str] = []
    p_warnings: list[str] = []
    selected = image_paths[: max(0, int(max_images))]
    if not selected:
        return {
            "enabled": True,
            "evaluated_count": 0,
            "threshold": threshold,
            "results": [],
        }, p_errors, p_warnings

    gd = _load_gemini_decision_module()
    api_key = api_key_override if api_key_override is not None else gd.get_api_key()
    call_fn = decision_caller or gd.call_decisions_api

    eval_rows: list[dict] = []
    for img_p in selected:
        inp = gd.build_multimodal_input(
            text="Evaluate this visual deliverable strictly against professional editorial/web/graphic design QA standards.",
            files=[img_p],
            resolution="medium",
        )
        res, elapsed_ms = call_fn(
            api_key=api_key,
            model=gd.DEFAULT_MODEL,
            input_data=inp,
            questions=DECISION_PREFLIGHT_QUESTIONS,
        )
        usage = res.get("usage") or {}
        out_tok = int(usage.get("total_output_tokens", usage.get("totalOutputTokens", 0)))
        if out_tok != 0:
            raise RuntimeError(f"Expected 0 output tokens from {gd.DEFAULT_MODEL}, got {out_tok}")
        answers = res.get("answers") or {}
        probs: dict[str, float] = {}
        flagged_keys: list[str] = []
        for qk in DECISION_PREFLIGHT_QUESTIONS:
            ans = answers.get(qk) or {}
            raw_p = ans.get("noul", ans.get("probability", 0.0))
            prob = round(float(raw_p or 0.0), 4)
            probs[qk] = prob
            if prob >= threshold:
                flagged_keys.append(f"{qk}={prob:.2f}")

        img_name = Path(img_p).name
        eval_rows.append(
            {
                "file": img_name,
                "path": img_p,
                "elapsed_ms": round(float(elapsed_ms), 1),
                "output_tokens": out_tok,
                "probabilities": probs,
                "flagged": flagged_keys,
            }
        )
        if flagged_keys:
            msg = (
                f"Gemini Decision 2 visual preflight flagged {img_name} "
                f"({', '.join(flagged_keys)} >= {threshold:.2f}) -> fix visual anti-pattern before qa-verifier."
            )
            if strict_errors:
                p_errors.append(msg)
            else:
                p_warnings.append(msg)

    return {
        "enabled": True,
        "model": gd.DEFAULT_MODEL,
        "evaluated_count": len(eval_rows),
        "skipped_count": max(0, len(image_paths) - len(selected)),
        "threshold": threshold,
        "results": eval_rows,
    }, p_errors, p_warnings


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
        bad_tiers = sorted(set(UNDEFINED_TIER_RE.findall(prose_text)))
        if bad_tiers:
            warnings.append(f"{fpath.name}: undefined Tier level(s) detected: Tier {', Tier '.join(bad_tiers)} (valid: system Tier 0-2 / evidence Tier 1-4)")
        prefix_tiers: dict[str, set[str]] = {}
        for pfx, tnum in DOC_PREFIX_TIER_RE.findall(prose_text):
            key = pfx[:3]  # e.g. "70_"
            prefix_tiers.setdefault(key, set()).add(tnum)
        for key, tset in prefix_tiers.items():
            if "4" in tset and (tset & {"1", "2", "3"}):
                warnings.append(
                    f"{fpath.name}: conflicting evidence Tier classification for '{key}*' (both unverified Tier 4 and citable Tier {sorted(tset - {'4'})} appear)"
                )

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


def check_pdf_vector_annotations(pdf_path: Path) -> list[str]:
    """Detect non-degenerate PDF vector annotations (/Line, /Square, etc.) lacking an /AP appearance stream."""
    issues: list[str] = []
    try:
        raw = pdf_path.read_bytes()
    except OSError:
        return issues
    missing_counts: dict[str, int] = {}
    for m in PDF_OBJ_RE.finditer(raw):
        body = m.group(1)
        sm = PDF_VECTOR_ANNOT_SUBTYPE_RE.search(body)
        if not sm:
            continue
        if re.search(rb"/AP\b", body):
            continue
        rm = PDF_RECT_RE.search(body)
        if rm:
            try:
                x1, y1, x2, y2 = (float(rm.group(i)) for i in range(1, 5))
                if abs(x2 - x1) < 0.5 and abs(y2 - y1) < 0.5:
                    continue
            except ValueError:
                pass
        subtype = sm.group(1).decode("ascii", errors="ignore")
        missing_counts[subtype] = missing_counts.get(subtype, 0) + 1
    if missing_counts:
        summary = ", ".join(f"/{k} x{v}" for k, v in sorted(missing_counts.items()))
        issues.append(
            f"{pdf_path.name}: PDF vector annotation(s) missing /AP appearance stream ({summary}) — bake/flatten into content paths before Illustrator DTP import"
        )
    return issues


def _parse_ppm_p6(ppm_bytes: bytes) -> bytes:
    """Extract raw RGB bytes from a binary P6 PPM image using stdlib only."""
    if not ppm_bytes.startswith(b"P6"):
        raise ValueError("Invalid PPM header (expected P6)")
    idx = 2
    tokens: list[bytes] = []
    n = len(ppm_bytes)
    while len(tokens) < 3 and idx < n:
        while idx < n and ppm_bytes[idx] in b" \t\r\n":
            idx += 1
        if idx < n and ppm_bytes[idx] == ord("#"):
            while idx < n and ppm_bytes[idx] not in b"\r\n":
                idx += 1
            continue
        start = idx
        while idx < n and ppm_bytes[idx] not in b" \t\r\n#":
            idx += 1
        if idx > start:
            tokens.append(ppm_bytes[start:idx])
    if len(tokens) < 3:
        raise ValueError("Truncated PPM header")
    w = int(tokens[0])
    h = int(tokens[1])
    if idx < n and ppm_bytes[idx] in b" \t\r\n":
        idx += 1
    expected = w * h * 3
    pixel_data = ppm_bytes[idx : idx + expected]
    if len(pixel_data) < expected:
        raise ValueError(f"PPM pixel data truncated ({len(pixel_data)} < {expected})")
    return pixel_data


def check_video_loop_boundary(video_path: Path, max_mae: float = 1.0) -> tuple[dict, list[str]]:
    """Measure exact RGB pixel MAE (0..255 scale) between first frame f0 and final frame using ffmpeg + stdlib PPM."""
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        return {"skipped": "ffmpeg not found"}, []
    with tempfile.TemporaryDirectory() as td:
        d = Path(td)
        f_first = d / "first.ppm"
        proc_first = subprocess.run(
            [ffmpeg_bin, "-y", "-v", "error", "-i", str(video_path), "-frames:v", "1", "-f", "image2", str(f_first)],
            capture_output=True,
            timeout=25,
        )
        seq_pattern = str(d / "tail_%04d.ppm")
        proc_tail = subprocess.run(
            [ffmpeg_bin, "-y", "-v", "error", "-sseof", "-0.5", "-i", str(video_path), "-f", "image2", seq_pattern],
            capture_output=True,
            timeout=25,
        )
        tail_frames = sorted(d.glob("tail_*.ppm"))
        if not tail_frames:
            proc_tail = subprocess.run(
                [ffmpeg_bin, "-y", "-v", "error", "-i", str(video_path), "-f", "image2", seq_pattern],
                capture_output=True,
                timeout=30,
            )
            tail_frames = sorted(d.glob("tail_*.ppm"))
        if proc_first.returncode != 0 or not f_first.is_file() or not tail_frames:
            return {"error": f"Failed to extract boundary frames from {video_path.name}"}, [
                f"{video_path.name}: failed to extract loop boundary frames via ffmpeg"
            ]
        if len(tail_frames) == 1 and tail_frames[0].read_bytes() == f_first.read_bytes():
            # Ensure multi-frame video actually had >=2 frames
            all_pat = str(d / "all_%04d.ppm")
            subprocess.run(
                [ffmpeg_bin, "-y", "-v", "error", "-i", str(video_path), "-f", "image2", all_pat],
                capture_output=True,
                timeout=30,
            )
            all_frames = sorted(d.glob("all_*.ppm"))
            if all_frames:
                tail_frames = all_frames
        rgb_first = _parse_ppm_p6(f_first.read_bytes())
        rgb_last = _parse_ppm_p6(tail_frames[-1].read_bytes())
        if len(rgb_first) != len(rgb_last) or not rgb_first:
            return {"error": "Frame byte size mismatch"}, [f"{video_path.name}: loop boundary frame dimension mismatch"]
        total_diff = sum(abs(a - b) for a, b in zip(rgb_first, rgb_last))
        mae = round(total_diff / len(rgb_first), 4)
        errs: list[str] = []
        if mae >= max_mae:
            errs.append(
                f"{video_path.name}: loop boundary mismatch (f0 vs last-frame MAE={mae:.3f} >= {max_mae:.3f}) — align f0/last frame velocity & motion blur"
            )
        return {"file": video_path.name, "mae": mae, "max_mae": max_mae, "passed": mae < max_mae}, errs


def extract_clean_prose(fpath: Path) -> str:
    ext = fpath.suffix.lower()
    raw = fpath.read_text(encoding="utf-8", errors="replace")
    if ext == ".md":
        return MD_INLINE_RE.sub(" ", MD_FENCE_RE.sub(" ", raw))
    if ext in (".html", ".htm", ".svg", ".xml"):
        return HTML_TAG_STRIP_RE.sub(" ", HTML_NON_PROSE_RE.sub(" ", raw))
    return raw


def check_cross_file_consistency(target_files: list[Path]) -> tuple[list[str], list[str]]:
    """Detect cross-document / summary-table vs SVG-figure entity & metric drift across a deliverable set."""
    cross_errors: list[str] = []
    cross_warnings: list[str] = []
    prose_by_file: dict[str, str] = {}

    for tf in target_files:
        if tf.suffix.lower() not in DOC_PROSE_EXTS:
            continue
        try:
            prose_by_file[tf.name] = extract_clean_prose(tf)
        except OSError:
            continue

    if not prose_by_file:
        return cross_errors, cross_warnings

    # 1. Cross-file homophone / entity spelling drift across the deliverable folder
    for left_term, right_term in HOMOPHONE_PAIRS:
        left_files = sorted([fn for fn, txt in prose_by_file.items() if left_term in txt])
        right_files = sorted([fn for fn, txt in prose_by_file.items() if right_term in txt])
        if left_files and right_files and set(left_files) != set(right_files):
            cross_errors.append(
                f"Cross-file entity spelling conflict: '{left_term}' in {left_files} vs '{right_term}' in {right_files}"
            )

    # 2. Cross-file & intra-HTML (<table> summary vs <svg> diagram) labeled unit-metric drift
    metric_sources: dict[str, dict[str, list[str]]] = {}
    for tf in target_files:
        ext = tf.suffix.lower()
        if ext not in DOC_PROSE_EXTS:
            continue
        try:
            raw = tf.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        segments: list[tuple[str, str]] = []
        if ext in (".html", ".htm"):
            tables = re.findall(r"<table\b[^>]*>[\s\S]*?</table>", raw, flags=re.IGNORECASE)
            svgs = re.findall(r"<svg\b[^>]*>[\s\S]*?</svg>", raw, flags=re.IGNORECASE)
            if tables:
                segments.append((f"{tf.name}[table]", HTML_TAG_STRIP_RE.sub(" ", " ".join(tables))))
            if svgs:
                segments.append((f"{tf.name}[svg]", HTML_TAG_STRIP_RE.sub(" ", " ".join(svgs))))
        segments.append((tf.name, prose_by_file.get(tf.name, "")))

        for seg_label, seg_txt in segments:
            for lbl, val in LABELED_METRIC_RE.findall(seg_txt):
                norm_val = re.sub(r"\s+", "", val)
                by_val = metric_sources.setdefault(lbl, {})
                locs = by_val.setdefault(norm_val, [])
                if seg_label not in locs:
                    locs.append(seg_label)

    for lbl, by_val in sorted(metric_sources.items()):
        # Flag when table vs svg or MD vs HTML disagree on a single-valued metric
        distinct_vals = sorted(by_val.keys())
        if len(distinct_vals) >= 2:
            has_multi_source = len({loc for locs in by_val.values() for loc in locs}) >= 2
            if has_multi_source:
                detail = ", ".join(f"{v} ({'/'.join(by_val[v][:2])})" for v in distinct_vals[:4])
                cross_warnings.append(
                    f"Cross-document / table-vs-figure metric check for '{lbl}': multiple values detected [{detail}] — verify intentionality"
                )

    return cross_errors, cross_warnings


def compare_against_source_doc(source_path: Path, target_files: list[Path]) -> tuple[dict, list[str]]:
    diff_warnings: list[str] = []
    if not source_path.exists() or not source_path.is_file():
        return {"error": f"Source document not found: {source_path.as_posix()}"}, [
            f"--source-doc file not found: {source_path.as_posix()}"
        ]
    src_text = extract_clean_prose(source_path)
    src_norm = re.sub(r"\s+", "", src_text)
    src_nums = {re.sub(r"\s+", "", m.group(0)) for m in SIG_NUMBER_RE.finditer(src_text)}

    per_file: list[dict] = []
    for tf in target_files:
        if tf.resolve() == source_path.resolve() or tf.suffix.lower() not in DOC_PROSE_EXTS:
            continue
        t_text = extract_clean_prose(tf)
        t_nums = sorted({re.sub(r"\s+", "", m.group(0)) for m in SIG_NUMBER_RE.finditer(t_text)})
        unverified_nums = [n for n in t_nums if n not in src_nums and n not in src_norm]
        unverified_claims = []
        for claim_kw in ("アナウンサー一同", "スタッフ一同", "公式認定", "No.1", "日本一", "世界初", "業界初"):
            if claim_kw in t_text and claim_kw not in src_text:
                unverified_claims.append(claim_kw)
        if unverified_nums or unverified_claims:
            per_file.append({
                "file": tf.name,
                "novel_numeric_tokens": unverified_nums[:25],
                "novel_claim_keywords": unverified_claims,
            })
            parts = []
            if unverified_nums:
                parts.append(f"novel numbers={unverified_nums[:8]}")
            if unverified_claims:
                parts.append(f"novel claims={unverified_claims}")
            diff_warnings.append(
                f"{tf.name}: unverified additions vs source '{source_path.name}' ({'; '.join(parts)}) — verify fidelity"
            )
    return {
        "source_doc": source_path.as_posix(),
        "source_numeric_tokens_count": len(src_nums),
        "flagged_files": per_file,
    }, diff_warnings


def main() -> int:
    parser = argparse.ArgumentParser(description="Read-only deliverable preflight verifier (07_QA_Dept)")
    parser.add_argument("targets", nargs="+", help="Target files or directories to inspect")
    parser.add_argument("--json", action="store_true", help="Print full JSON to stdout")
    parser.add_argument("--out", default="", help="Write UTF-8 JSON report directly to file path")
    parser.add_argument("--source-doc", default="", help="Optional reference/original text document to flag unverified numeric/claim additions")
    parser.add_argument("--decision-preflight", action="store_true", help="Run zero-output-token Gemini Decision 2 visual preflight screening on deliverable images")
    parser.add_argument("--decision-strict", action="store_true", help="Promote Gemini Decision 2 visual preflight flags from warnings to errors")
    parser.add_argument("--decision-threshold", type=float, default=0.70, help="Probability threshold (0..1) for flagging visual anti-patterns (default: 0.70)")
    parser.add_argument("--decision-max-images", type=int, default=6, help="Max images to screen via Gemini Decision 2 per run (default: 6)")
    parser.add_argument("--strict-pdf-annots", action="store_true", help="Promote missing PDF vector annotation /AP warnings to errors")
    parser.add_argument("--check-loop", action="store_true", help="Verify video loop seamlessness (f0 vs final frame RGB MAE < --loop-max-mae)")
    parser.add_argument("--loop-max-mae", type=float, default=1.0, help="Max allowed RGB MAE (0..255) between first and last video frame when --check-loop is enabled")
    args = parser.parse_args()

    files, missing = collect_files(args.targets)
    errors: list[str] = [f"Target does not exist: {m}" for m in missing]
    warnings: list[str] = []
    html_id_cache: dict[Path, set[str]] = {}

    inventory = []
    total_bytes = 0
    image_paths: list[str] = []
    image_total_bytes = 0
    oversized_images: list[dict] = []
    long_text_files: list[dict] = []

    for f in files:
        sz = f.stat().st_size
        total_bytes += sz
        ext = f.suffix.lower()
        if sz == 0 and f.name not in (".gitkeep", "__init__.py"):
            errors.append(f"{f.name}: 0-byte empty/incomplete file detected — remove or finish writing before QA/delivery")
        if TEMP_RESIDUE_NAME_RE.search(f.name):
            errors.append(f"{f.name}: temporary artifact residue detected — remove before QA/delivery")
        if ext == ".pdf":
            pdf_issues = check_pdf_vector_annotations(f)
            if args.strict_pdf_annots:
                errors.extend(pdf_issues)
            else:
                warnings.extend(pdf_issues)
        item: dict = {
            "path": f.as_posix(),
            "name": f.name,
            "bytes": sz,
            "human_size": human_size(sz),
            "sha256_12": sha256_short(f),
        }
        if ext in IMAGE_EXTS:
            image_paths.append(f.as_posix())
            image_total_bytes += sz
            if sz > QA_MAX_SINGLE_IMAGE_BYTES:
                oversized_images.append({"name": f.name, "bytes": sz, "human_size": human_size(sz)})
        elif ext in TEXT_EXTS:
            try:
                txt_for_lines = f.read_text(encoding="utf-8", errors="replace")
                line_cnt = txt_for_lines.count("\n") + (1 if txt_for_lines and not txt_for_lines.endswith("\n") else 0)
                item["lines"] = line_cnt
                if line_cnt > QA_MAX_TEXT_LINES:
                    ranges = [
                        f"{start}-{min(start + 399, line_cnt)}"
                        for start in range(1, line_cnt + 1, 400)
                    ]
                    long_text_files.append({"name": f.name, "lines": line_cnt, "suggested_line_ranges": ranges})
            except OSError:
                pass

        inventory.append(item)
        f_err, f_warn = check_links_and_content(f, html_id_cache)
        errors.extend(f_err)
        warnings.extend(f_warn)

    image_batches = [
        image_paths[i : i + QA_MAX_IMAGES_PER_PASS]
        for i in range(0, len(image_paths), QA_MAX_IMAGES_PER_PASS)
    ]
    single_pass_safe = (
        len(image_paths) <= QA_MAX_IMAGES_PER_PASS
        and image_total_bytes <= QA_MAX_IMAGE_TOTAL_BYTES
        and not oversized_images
        and not long_text_files
    )
    if not single_pass_safe:
        reasons: list[str] = []
        if len(image_paths) > QA_MAX_IMAGES_PER_PASS:
            reasons.append(f"images={len(image_paths)} (>{QA_MAX_IMAGES_PER_PASS})")
        if image_total_bytes > QA_MAX_IMAGE_TOTAL_BYTES:
            reasons.append(f"image_bytes={human_size(image_total_bytes)} (>4.00 MiB)")
        if oversized_images:
            reasons.append(f"oversized_single_image={len(oversized_images)} (>1.50 MiB)")
        if long_text_files:
            reasons.append(f"long_text_files={len(long_text_files)} (>{QA_MAX_TEXT_LINES} lines)")
        warnings.append(
            "QA context budget preflight: "
            + ", ".join(reasons)
            + " -> pass <=3 downscaled/contact-sheet images + StartLine/EndLine slices, or split via run_workflow parallel()."
        )

    qa_batch_plan = {
        "single_pass_safe": single_pass_safe,
        "recommended_strategy": "single_qa_pass" if single_pass_safe else "chunked_or_parallel_workflow",
        "image_count": len(image_paths),
        "image_total_bytes": image_total_bytes,
        "image_total_human_size": human_size(image_total_bytes),
        "image_batches_max3": image_batches,
        "oversized_images": oversized_images,
        "long_text_files": long_text_files,
    }

    source_doc_diff = None
    if args.source_doc:
        source_doc_diff, src_warns = compare_against_source_doc(Path(args.source_doc), files)
        warnings.extend(src_warns)

    c_errs, c_warns = check_cross_file_consistency(files)
    errors.extend(c_errs)
    warnings.extend(c_warns)

    loop_checks: list[dict] = []
    if args.check_loop:
        for f in files:
            if f.suffix.lower() in VIDEO_EXTS and f.stat().st_size > 0:
                l_info, l_errs = check_video_loop_boundary(f, max_mae=args.loop_max_mae)
                loop_checks.append(l_info)
                errors.extend(l_errs)

    decision_preflight = None
    if args.decision_preflight:
        try:
            decision_preflight, d_errs, d_warns = run_decision_preflight(
                image_paths,
                threshold=args.decision_threshold,
                max_images=args.decision_max_images,
                strict_errors=args.decision_strict,
            )
            errors.extend(d_errs)
            warnings.extend(d_warns)
        except Exception as exc:
            errors.append(f"Gemini Decision 2 preflight execution error: {exc}")

    report = {
        "status": "PASS" if not errors else "FAIL",
        "summary": {
            "files_count": len(files),
            "total_bytes": total_bytes,
            "total_human_size": human_size(total_bytes),
            "errors_count": len(errors),
            "warnings_count": len(warnings),
        },
        "qa_batch_plan": qa_batch_plan,
        "source_doc_diff": source_doc_diff,
        "decision_preflight": decision_preflight,
        "loop_checks": loop_checks if args.check_loop else None,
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
