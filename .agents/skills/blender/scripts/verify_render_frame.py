#!/usr/bin/env python3
"""
Blender Render Pre-Flight Verifier (.agents/skills/blender/scripts/verify_render_frame.py)
- Deterministically inspects PNG/JPG/WebP still renders, frame directories, and transparent/opaque videos (.mov/.mp4/.webm)
- Detects top QA FAIL causes before submitting to qa-verifier:
  1. 4-edge frame clipping (especially y=0 top-edge cutoff on transparent ProRes 4444 .mov / PNG overlays & studio-bg renders)
  2. Blown-out / overexposed highlight regions (Standard view transform + excessive emission/lighting)
  3. Empty / fully transparent or black frames
  4. Buried / missing bottom Solidify dark outline (--check-outline or automatic warning)
- Follows Silent Success / Loud Failure CLI ergonomics (compact 1-line PASS; detailed frame/edge diagnostics on FAIL).
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
VIDEO_EXTS = {".mov", ".mp4", ".webm", ".mkv", ".avi"}


def _probe_video_stream(ffprobe_bin: str, video_path: Path) -> dict[str, Any]:
    cmd = [
        ffprobe_bin,
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=width,height,pix_fmt,nb_frames,r_frame_rate,duration",
        "-of",
        "json",
        str(video_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
    if proc.returncode != 0:
        raise RuntimeError(f"ffprobe failed on {video_path.name}: {proc.stderr.strip()[:200]}")
    data = json.loads(proc.stdout or "{}")
    streams = data.get("streams") or []
    if not streams:
        raise RuntimeError(f"No video stream found in {video_path.name}")
    st = streams[0]
    w = int(st.get("width") or 0)
    h = int(st.get("height") or 0)
    if w <= 0 or h <= 0:
        raise RuntimeError(f"Invalid video dimensions {w}x{h} in {video_path.name}")
    return {
        "width": w,
        "height": h,
        "pix_fmt": str(st.get("pix_fmt") or ""),
    }


def _analyze_rgba_bytes(
    rgba: bytes,
    width: int,
    height: int,
    *,
    alpha_threshold: int,
    max_edge_touch_px: int,
    allowed_edges: set[str],
    strict_edges: bool,
    max_blown_ratio: float,
    check_outline: bool,
    check_halo: bool = False,
) -> dict[str, Any]:
    """Analyze a single WxH RGBA8888 frame using numpy (fast path) or pure Python fallback."""
    try:
        import numpy as np  # type: ignore[import-not-found]

        arr = np.frombuffer(rgba, dtype=np.uint8).reshape((height, width, 4))
        r = arr[:, :, 0].astype(np.int16)
        g = arr[:, :, 1].astype(np.int16)
        b = arr[:, :, 2].astype(np.int16)
        a = arr[:, :, 3]

        total_px = width * height
        transparent_px = int(np.count_nonzero(a < 250))
        has_alpha_bg = (transparent_px / max(1, total_px)) >= 0.05

        bg_is_uniform_studio = False
        bg_is_bright_white = False
        if has_alpha_bg:
            fg_mask = a >= alpha_threshold
        else:
            patch = max(2, min(12, width // 20, height // 20))
            corners = np.concatenate(
                [
                    arr[:patch, :patch, :3].reshape(-1, 3),
                    arr[:patch, -patch:, :3].reshape(-1, 3),
                    arr[-patch:, :patch, :3].reshape(-1, 3),
                    arr[-patch:, -patch:, :3].reshape(-1, 3),
                ],
                axis=0,
            ).astype(np.int16)
            bg_med = np.median(corners, axis=0)
            corner_spread = float(np.percentile(np.max(np.abs(corners - bg_med), axis=1), 90))
            bg_is_uniform_studio = corner_spread <= 18.0
            bg_is_bright_white = bool(bg_is_uniform_studio and np.min(bg_med) >= 245)
            diff = np.maximum(np.maximum(np.abs(r - int(bg_med[0])), np.abs(g - int(bg_med[1]))), np.abs(b - int(bg_med[2])))
            fg_mask = diff > 22

        fg_count = int(np.count_nonzero(fg_mask))
        luma_std = float(np.std(0.299 * r + 0.587 * g + 0.114 * b))

        edge_touches = {
            "top": int(np.count_nonzero(fg_mask[0, :])),
            "bottom": int(np.count_nonzero(fg_mask[height - 1, :])),
            "left": int(np.count_nonzero(fg_mask[:, 0])),
            "right": int(np.count_nonzero(fg_mask[:, width - 1])),
        }

        bbox = None
        margins = None
        outline_ratio = None
        top_dark_px = 0
        bottom_dark_px = 0
        if fg_count > 0:
            ys, xs = np.nonzero(fg_mask)
            y0, y1 = int(ys.min()), int(ys.max())
            x0, x1 = int(xs.min()), int(xs.max())
            bbox = [x0, y0, x1, y1]
            margins = {
                "top": y0,
                "bottom": (height - 1) - y1,
                "left": x0,
                "right": (width - 1) - x1,
            }
            bbox_h = (y1 - y0) + 1
            if bbox_h >= 40:
                band = max(3, int(round(bbox_h * 0.08)))
                solid_mask = fg_mask & (a >= 128)
                dark_mask = solid_mask & (r < 68) & (g < 68) & (b < 68)
                top_dark_px = int(np.count_nonzero(dark_mask[y0 : y0 + band, x0 : x1 + 1]))
                bottom_dark_px = int(np.count_nonzero(dark_mask[max(y0, y1 - band + 1) : y1 + 1, x0 : x1 + 1]))
                if top_dark_px >= 120:
                    outline_ratio = round(bottom_dark_px / float(top_dark_px), 4)

        # Overexposure (blown highlights) inside solid foreground
        if has_alpha_bg:
            eval_mask = a >= 128
        elif bg_is_bright_white:
            eval_mask = fg_mask
        else:
            eval_mask = fg_mask if (bg_is_uniform_studio and fg_count > 0) else (a >= 128)

        eval_count = int(np.count_nonzero(eval_mask))
        blown_px = int(np.count_nonzero(eval_mask & (r >= 252) & (g >= 252) & (b >= 252)))
        blown_ratio = round(blown_px / float(max(1, eval_count)), 4) if eval_count >= 64 else 0.0

        # Alpha-edge white halo detection (fringing / uncleaned white background cutout)
        halo_ratio = 0.0
        halo_white_px = 0
        halo_border_px = 0
        halo_detected = False
        if has_alpha_bg and fg_count >= 64:
            padded_bg = np.pad(~fg_mask, ((1, 1), (1, 1)), mode="constant", constant_values=True)
            adj_bg = padded_bg[:-2, 1:-1] | padded_bg[2:, 1:-1] | padded_bg[1:-1, :-2] | padded_bg[1:-1, 2:]
            border_mask = fg_mask & adj_bg
            interior_mask = fg_mask & (~border_mask)
            c_min = np.minimum(np.minimum(r, g), b)
            c_max = np.maximum(np.maximum(r, g), b)
            near_white = (c_min >= 230) & ((c_max - c_min) <= 28)
            halo_border_px = int(np.count_nonzero(border_mask))
            halo_white_px = int(np.count_nonzero(border_mask & near_white))
            if halo_border_px >= 40:
                halo_ratio = round(halo_white_px / float(halo_border_px), 4)
                int_count = int(np.count_nonzero(interior_mask))
                int_white_ratio = (
                    float(np.count_nonzero(interior_mask & near_white)) / float(int_count)
                    if int_count >= 40
                    else 0.0
                )
                if halo_white_px >= 30 and halo_ratio >= 0.30 and (halo_ratio - int_white_ratio) >= 0.20:
                    halo_detected = True
                else:
                    fringe_mask = (a >= alpha_threshold) & (a <= 220)
                    fringe_px = int(np.count_nonzero(fringe_mask))
                    fringe_white_px = int(np.count_nonzero(fringe_mask & near_white))
                    if fringe_px >= 40 and (fringe_white_px / float(fringe_px)) >= 0.60 and int_white_ratio < 0.45:
                        halo_ratio = round(fringe_white_px / float(fringe_px), 4)
                        halo_white_px = fringe_white_px
                        halo_border_px = fringe_px
                        halo_detected = True

    except ImportError:
        # Pure-Python fallback if numpy is unavailable
        total_px = width * height
        mv = memoryview(rgba)
        transparent_px = 0
        fg_count = 0
        edge_touches = {"top": 0, "bottom": 0, "left": 0, "right": 0}
        blown_px = 0
        eval_count = 0
        x0, y0, x1, y1 = width, height, -1, -1
        for idx in range(0, len(mv), 4):
            av = mv[idx + 3]
            if av < 250:
                transparent_px += 1
        has_alpha_bg = (transparent_px / max(1, total_px)) >= 0.05
        bg_is_uniform_studio = False
        for y in range(height):
            row_off = y * width * 4
            for x in range(width):
                off = row_off + x * 4
                rv, gv, bv, av = mv[off], mv[off + 1], mv[off + 2], mv[off + 3]
                is_fg = (av >= alpha_threshold) if has_alpha_bg else True
                if is_fg:
                    fg_count += 1
                    if x < x0:
                        x0 = x
                    if x > x1:
                        x1 = x
                    if y < y0:
                        y0 = y
                    if y > y1:
                        y1 = y
                    if has_alpha_bg:
                        if y == 0:
                            edge_touches["top"] += 1
                        if y == height - 1:
                            edge_touches["bottom"] += 1
                        if x == 0:
                            edge_touches["left"] += 1
                        if x == width - 1:
                            edge_touches["right"] += 1
                if av >= 128:
                    eval_count += 1
                    if rv >= 252 and gv >= 252 and bv >= 252:
                        blown_px += 1
        bbox = [x0, y0, x1, y1] if fg_count > 0 else None
        margins = (
            {"top": y0, "bottom": (height - 1) - y1, "left": x0, "right": (width - 1) - x1}
            if fg_count > 0
            else None
        )
        luma_std = 10.0 if fg_count > 0 else 0.0
        blown_ratio = round(blown_px / float(max(1, eval_count)), 4) if eval_count >= 64 else 0.0
        outline_ratio = None
        top_dark_px = 0
        bottom_dark_px = 0
        halo_ratio = 0.0
        halo_white_px = 0
        halo_border_px = 0
        halo_detected = False

    enforce_edges = has_alpha_bg or strict_edges or bg_is_uniform_studio
    clipped_edges: dict[str, int] = {}
    if enforce_edges and fg_count > 0:
        for edge_name, touch_px in edge_touches.items():
            if edge_name in allowed_edges:
                continue
            if touch_px > max_edge_touch_px:
                clipped_edges[edge_name] = touch_px

    asymmetry_warn = None
    if enforce_edges and margins is not None:
        if margins["top"] <= max(3, int(height * 0.015)) and margins["bottom"] >= int(height * 0.16) and "top" not in allowed_edges:
            asymmetry_warn = f"top_tight(top={margins['top']}px vs bottom={margins['bottom']}px)"
        elif margins["bottom"] <= max(3, int(height * 0.015)) and margins["top"] >= int(height * 0.16) and "bottom" not in allowed_edges:
            asymmetry_warn = f"bottom_tight(bottom={margins['bottom']}px vs top={margins['top']}px)"

    outline_buried = bool(outline_ratio is not None and outline_ratio < 0.10)
    is_empty = (fg_count == 0) if has_alpha_bg else (luma_std < 1.0)
    is_blown = blown_ratio > max_blown_ratio

    return {
        "has_alpha_bg": has_alpha_bg,
        "bg_is_uniform_studio": bg_is_uniform_studio,
        "fg_pixels": fg_count,
        "is_empty": is_empty,
        "bbox": bbox,
        "margins": margins,
        "edge_touches": edge_touches,
        "clipped_edges": clipped_edges,
        "blown_ratio": blown_ratio,
        "is_blown": is_blown,
        "outline_bottom_to_top_ratio": outline_ratio,
        "top_dark_px": top_dark_px,
        "bottom_dark_px": bottom_dark_px,
        "outline_buried": outline_buried,
        "halo_detected": halo_detected,
        "halo_ratio": halo_ratio,
        "halo_white_px": halo_white_px,
        "halo_border_px": halo_border_px,
        "asymmetry_warn": asymmetry_warn,
    }


def _load_image_rgba(img_path: Path, ffmpeg_bin: str | None) -> tuple[bytes, int, int]:
    try:
        from PIL import Image  # type: ignore[import-not-found]

        with Image.open(img_path) as im:
            rgba_im = im.convert("RGBA")
            w, h = rgba_im.size
            return rgba_im.tobytes(), w, h
    except ImportError:
        if not ffmpeg_bin:
            raise RuntimeError("Neither Pillow (PIL) nor ffmpeg is installed to decode image")
        ffprobe_bin = shutil.which("ffprobe") or "ffprobe"
        meta = _probe_video_stream(ffprobe_bin, img_path)
        w, h = meta["width"], meta["height"]
        proc = subprocess.run(
            [ffmpeg_bin, "-v", "error", "-i", str(img_path), "-f", "rawvideo", "-pix_fmt", "rgba", "-frames:v", "1", "-"],
            capture_output=True,
            timeout=20,
        )
        if proc.returncode != 0 or len(proc.stdout) != w * h * 4:
            raise RuntimeError(f"ffmpeg image decode failed for {img_path.name}")
        return proc.stdout, w, h


def inspect_target(
    target_path: Path,
    *,
    alpha_threshold: int,
    max_edge_touch_px: int,
    allowed_edges: set[str],
    strict_edges: bool,
    max_blown_ratio: float,
    check_outline: bool,
    check_halo: bool,
    allow_empty_frames: bool,
    max_frames: int,
) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    ffmpeg_bin = shutil.which("ffmpeg")
    ffprobe_bin = shutil.which("ffprobe")

    if not target_path.exists():
        return {
            "target": str(target_path),
            "status": "FAIL",
            "frames_checked": 0,
            "errors": [f"File not found: {target_path}"],
            "warnings": [],
        }

    # Expand directory of frame images
    if target_path.is_dir():
        frame_files = sorted(p for p in target_path.iterdir() if p.is_file() and p.suffix.lower() in IMAGE_EXTS)
        if not frame_files:
            return {
                "target": str(target_path),
                "status": "FAIL",
                "frames_checked": 0,
                "errors": [f"No image frames found in directory: {target_path.name}"],
                "warnings": [],
            }
        if max_frames > 0 and len(frame_files) > max_frames:
            step = max(1, len(frame_files) // max_frames)
            frame_files = frame_files[::step][:max_frames]

        frame_reports = []
        for idx, fp in enumerate(frame_files):
            raw, w, h = _load_image_rgba(fp, ffmpeg_bin)
            f_rep = _analyze_rgba_bytes(
                raw,
                w,
                h,
                alpha_threshold=alpha_threshold,
                max_edge_touch_px=max_edge_touch_px,
                allowed_edges=allowed_edges,
                strict_edges=strict_edges,
                max_blown_ratio=max_blown_ratio,
                check_outline=check_outline,
                check_halo=check_halo,
            )
            f_rep["frame_index"] = idx
            f_rep["frame_label"] = fp.name
            frame_reports.append(f_rep)
        return _summarize_frames(target_path, frame_reports, allow_empty_frames, check_outline, check_halo, max_blown_ratio)

    ext = target_path.suffix.lower()
    if ext in IMAGE_EXTS:
        raw, w, h = _load_image_rgba(target_path, ffmpeg_bin)
        f_rep = _analyze_rgba_bytes(
            raw,
            w,
            h,
            alpha_threshold=alpha_threshold,
            max_edge_touch_px=max_edge_touch_px,
            allowed_edges=allowed_edges,
            strict_edges=strict_edges,
            max_blown_ratio=max_blown_ratio,
            check_outline=check_outline,
            check_halo=check_halo,
        )
        f_rep["frame_index"] = 0
        f_rep["frame_label"] = target_path.name
        return _summarize_frames(
            target_path,
            [f_rep],
            allow_empty_frames,
            check_outline,
            check_halo,
            max_blown_ratio,
            dimensions=f"{w}x{h}",
        )

    if ext in VIDEO_EXTS:
        if not ffmpeg_bin or not ffprobe_bin:
            return {
                "target": str(target_path),
                "status": "FAIL",
                "frames_checked": 0,
                "errors": ["ffmpeg/ffprobe required for video frame verification"],
                "warnings": [],
            }
        meta = _probe_video_stream(ffprobe_bin, target_path)
        w, h = meta["width"], meta["height"]
        frame_bytes = w * h * 4

        cmd = [ffmpeg_bin, "-v", "error", "-i", str(target_path), "-f", "rawvideo", "-pix_fmt", "rgba", "-"]
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        frame_reports = []
        raw_idx = 0
        try:
            assert proc.stdout is not None
            while True:
                buf = proc.stdout.read(frame_bytes)
                if not buf or len(buf) < frame_bytes:
                    break
                f_rep = _analyze_rgba_bytes(
                    buf,
                    w,
                    h,
                    alpha_threshold=alpha_threshold,
                    max_edge_touch_px=max_edge_touch_px,
                    allowed_edges=allowed_edges,
                    strict_edges=strict_edges,
                    max_blown_ratio=max_blown_ratio,
                    check_outline=check_outline,
                    check_halo=check_halo,
                )
                f_rep["frame_index"] = raw_idx
                f_rep["frame_label"] = f"f{raw_idx:04d}"
                frame_reports.append(f_rep)
                raw_idx += 1
                if max_frames > 0 and raw_idx >= max_frames:
                    proc.kill()
                    break
        finally:
            try:
                proc.wait(timeout=5)
            except Exception:
                proc.kill()

        if not frame_reports:
            return {
                "target": str(target_path),
                "status": "FAIL",
                "frames_checked": 0,
                "errors": [f"Decoded 0 frames from video {target_path.name}"],
                "warnings": warnings,
            }
        return _summarize_frames(
            target_path,
            frame_reports,
            allow_empty_frames,
            check_outline,
            check_halo,
            max_blown_ratio,
            dimensions=f"{w}x{h}",
            pix_fmt=meta["pix_fmt"],
        )

    errors.append(f"Unsupported file extension '{ext}' for {target_path.name}")
    return {
        "target": str(target_path),
        "status": "FAIL",
        "frames_checked": 0,
        "errors": errors,
        "warnings": warnings,
    }


def _summarize_frames(
    target_path: Path,
    frame_reports: list[dict[str, Any]],
    allow_empty_frames: bool,
    check_outline: bool,
    check_halo: bool,
    max_blown_ratio: float,
    dimensions: str = "",
    pix_fmt: str = "",
) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    total = len(frame_reports)

    clipped_by_edge: dict[str, list[tuple[str, int]]] = {"top": [], "bottom": [], "left": [], "right": []}
    empty_frames: list[str] = []
    blown_frames: list[tuple[str, float]] = []
    warn_blown_frames: list[tuple[str, float]] = []
    buried_frames: list[tuple[str, float, int, int]] = []
    halo_frames: list[tuple[str, float, int, int]] = []
    asym_frames: list[tuple[str, str]] = []

    for fr in frame_reports:
        lbl = fr["frame_label"]
        if fr["is_empty"]:
            empty_frames.append(lbl)
        for edge, px in fr["clipped_edges"].items():
            clipped_by_edge[edge].append((lbl, px))
        if fr["is_blown"]:
            blown_frames.append((lbl, fr["blown_ratio"]))
        elif fr["blown_ratio"] >= max(0.05, max_blown_ratio * 0.5):
            warn_blown_frames.append((lbl, fr["blown_ratio"]))
        if fr["outline_buried"]:
            buried_frames.append((lbl, fr["outline_bottom_to_top_ratio"], fr["top_dark_px"], fr["bottom_dark_px"]))
        if fr.get("halo_detected"):
            halo_frames.append((lbl, fr["halo_ratio"], fr["halo_white_px"], fr["halo_border_px"]))
        if fr["asymmetry_warn"]:
            asym_frames.append((lbl, fr["asymmetry_warn"]))

    for edge in ("top", "bottom", "left", "right"):
        hits = clipped_by_edge[edge]
        if hits:
            worst_lbl, worst_px = max(hits, key=lambda x: x[1])
            first_lbl = hits[0][0]
            errors.append(
                f"Edge clipping on '{edge}' border in {len(hits)}/{total} frame(s) "
                f"(first={first_lbl}, max_cut_width={worst_px}px at {worst_lbl}). "
                "Fix: pull camera back / widen ortho_scale or adjust lens (16:9 lens = 4:3 * 0.75) to leave >=5% safe margin."
            )

    if len(empty_frames) == total:
        errors.append(f"All {total} frame(s) are empty/transparent or blank in {target_path.name}.")
    elif empty_frames and not allow_empty_frames and total == 1:
        errors.append(f"Frame is completely empty/transparent in {target_path.name}.")
    elif empty_frames and not allow_empty_frames:
        warnings.append(f"{len(empty_frames)}/{total} frame(s) are empty/transparent (e.g. {empty_frames[0]}).")

    if blown_frames:
        worst_lbl, worst_r = max(blown_frames, key=lambda x: x[1])
        errors.append(
            f"Overexposed / blown highlights in {len(blown_frames)}/{total} frame(s) "
            f"(max={worst_r * 100:.1f}% saturated RGB>=252 at {worst_lbl} > {max_blown_ratio * 100:.1f}% cap). "
            "Fix: lower Emission strength / Sun energy under 'Standard' view_transform."
        )
    elif warn_blown_frames:
        worst_lbl, worst_r = max(warn_blown_frames, key=lambda x: x[1])
        warnings.append(
            f"Near-saturation highlights in {len(warn_blown_frames)}/{total} frame(s) (max={worst_r * 100:.1f}% at {worst_lbl})."
        )

    if buried_frames:
        worst_lbl, worst_ratio, top_d, bot_d = min(buried_frames, key=lambda x: x[1])
        msg = (
            f"Bottom dark outline nearly absent vs top outline in {len(buried_frames)}/{total} frame(s) "
            f"(ratio={worst_ratio:.3f}, top_dark={top_d}px vs bottom_dark={bot_d}px at {worst_lbl}). "
            "Check if Solidify outline is buried below floor z=0.0 (raise mesh by >= solidify_thickness)."
        )
        if check_outline:
            errors.append(msg)
        else:
            warnings.append(msg)

    if halo_frames:
        worst_lbl, worst_ratio, w_px, b_px = max(halo_frames, key=lambda x: x[1])
        h_msg = (
            f"White alpha-edge halo detected in {len(halo_frames)}/{total} frame(s) "
            f"(ratio={worst_ratio * 100:.1f}%, white_px={w_px}/{b_px} at {worst_lbl}). "
            "Fix: defringe/erode alpha matte by 1-2px or premultiply edges before compositing."
        )
        if check_halo:
            errors.append(h_msg)
        else:
            warnings.append(h_msg)

    if asym_frames and not any(clipped_by_edge.values()):
        lbl0, detail0 = asym_frames[0]
        warnings.append(f"Asymmetric tight framing in {len(asym_frames)}/{total} frame(s) (e.g. {lbl0}: {detail0}).")

    return {
        "target": str(target_path),
        "name": target_path.name,
        "status": "PASS" if not errors else "FAIL",
        "dimensions": dimensions,
        "pix_fmt": pix_fmt,
        "has_alpha_bg": bool(frame_reports[0]["has_alpha_bg"]),
        "frames_checked": total,
        "errors": errors,
        "warnings": warnings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Blender render pre-flight quality gate (4-edge clipping, blown highlights, Solidify floor burial)"
    )
    parser.add_argument("inputs", nargs="+", help="PNG/JPG image(s), frame directory, or .mov/.mp4 video path(s)")
    parser.add_argument("--alpha-threshold", type=int, default=16, help="Alpha threshold (0-255) for foreground mask (default: 16)")
    parser.add_argument("--max-edge-touch-px", type=int, default=4, help="Max allowed foreground pixels touching a border (default: 4)")
    parser.add_argument(
        "--allow-edges",
        default="",
        help="Comma-separated borders allowed to touch frame edge, e.g. 'bottom' or 'left,right'",
    )
    parser.add_argument("--strict-edges", action="store_true", help="Enforce 4-edge clipping check even on non-uniform opaque scenes")
    parser.add_argument("--max-blown-ratio", type=float, default=0.12, help="Max saturated white ratio in foreground (default: 0.12)")
    parser.add_argument("--check-outline", action="store_true", help="Treat missing bottom Solidify dark outline as FAIL instead of WARN")
    parser.add_argument("--check-halo", action="store_true", help="Treat white alpha-edge halo/fringing on transparent cutouts as FAIL instead of WARN")
    parser.add_argument("--allow-empty-frames", action="store_true", help="Allow leading/trailing fully transparent fade frames in video")
    parser.add_argument("--max-frames", type=int, default=0, help="Cap video frames inspected (0 = inspect all frames)")
    parser.add_argument("--json", action="store_true", help="Emit full JSON report")
    args = parser.parse_args()

    allowed_edges = {e.strip().lower() for e in args.allow_edges.split(",") if e.strip()}
    reports = []
    total_frames = 0
    all_ok = True

    for raw_in in args.inputs:
        rep = inspect_target(
            Path(raw_in).expanduser().resolve(),
            alpha_threshold=args.alpha_threshold,
            max_edge_touch_px=args.max_edge_touch_px,
            allowed_edges=allowed_edges,
            strict_edges=args.strict_edges,
            max_blown_ratio=args.max_blown_ratio,
            check_outline=args.check_outline,
            check_halo=args.check_halo,
            allow_empty_frames=args.allow_empty_frames,
            max_frames=args.max_frames,
        )
        reports.append(rep)
        total_frames += int(rep.get("frames_checked") or 0)
        if rep["status"] != "PASS":
            all_ok = False

    summary = {
        "status": "PASS" if all_ok else "FAIL",
        "targets_checked": len(reports),
        "total_frames_checked": total_frames,
        "reports": reports,
    }

    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        any_warnings = any(r.get("warnings") for r in reports)
        if all_ok and not any_warnings:
            # Silent Success: 1 compact line to preserve context window
            print(f"PASS: {len(reports)} target(s), {total_frames} frame(s) verified (0 errors)")
        else:
            print(f"{summary['status']}: {len(reports)} target(s), {total_frames} frame(s) verified")
            for r in reports:
                for e in r.get("errors", []):
                    print(f"  [ERROR] {r.get('name', r['target'])}: {e}")
                for w in r.get("warnings", []):
                    print(f"  [WARN]  {r.get('name', r['target'])}: {w}")

    return 0 if all_ok else 1


if __name__ == "__main__":
    sys.exit(main())
