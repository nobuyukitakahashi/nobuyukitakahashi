#!/usr/bin/env python3
"""
FFmpeg / FFprobe media processing utilities for the Gemini Video pipeline.
Handles:
- Media inspection (resolution, fps, duration, codecs, audio presence, loudness)
- Input video pre-processing (trim, scale, fps normalize, audio strip)
- Multi-clip concatenation (hard cut or xfade crossfade with audio crossfade)
- Audio mastering (narration TTS + BGM ducking + loudnorm)
- Visual QA contact sheet (audit_board.png) generation
"""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


def require_binary(name: str) -> str:
    """Resolves media binaries (`ffmpeg`, `ffprobe`) across Windows and macOS even under minimal GUI PATHs."""
    path = shutil.which(name)
    if path:
        return path

    exe = f"{name}.exe" if sys.platform == "win32" else name
    home = Path.home()
    extra_dirs: list[Path] = []
    if sys.platform == "darwin":
        extra_dirs.extend(
            [
                Path("/opt/homebrew/bin"),
                Path("/usr/local/bin"),
                home / ".local/bin",
            ]
        )
    elif sys.platform == "win32":
        local_app = Path(os.environ.get("LOCALAPPDATA", str(home / "AppData/Local")))
        extra_dirs.extend(
            [
                local_app / "Microsoft/WinGet/Links",
                home / "scoop/shims",
                Path("C:/ProgramData/chocolatey/bin"),
                Path("C:/ffmpeg/bin"),
                home / ".local/bin",
            ]
        )
        # Check WinGet package subdirectories if Links shim is absent
        winget_pkgs = local_app / "Microsoft/WinGet/Packages"
        if winget_pkgs.exists():
            for pkg in winget_pkgs.glob("*FFmpeg*"):
                extra_dirs.extend(pkg.rglob("bin"))
    else:
        extra_dirs.extend([home / ".local/bin", Path("/usr/local/bin")])

    for d in extra_dirs:
        cand = d / exe
        if cand.is_file() and os.access(cand, os.X_OK):
            return str(cand)

    if name == "ffmpeg":
        try:
            import imageio_ffmpeg  # type: ignore[import-not-found]

            ff_exe = imageio_ffmpeg.get_ffmpeg_exe()
            if ff_exe and Path(ff_exe).is_file():
                return str(ff_exe)
        except Exception:
            pass
        venv_root = home / ".gemini" / "venvs" / "gemini-video"
        if venv_root.exists():
            for bdir in venv_root.rglob("imageio_ffmpeg/binaries"):
                if bdir.is_dir():
                    for item in sorted(bdir.iterdir(), reverse=True):
                        if item.is_file() and item.name.lower().startswith("ffmpeg") and os.access(item, os.X_OK):
                            return str(item)

    if sys.platform == "darwin" and name == "ffprobe":
        for app_cand in (
            Path("/Applications/Topaz Video.app/Contents/MacOS/ffprobe"),
            Path("/Applications/Topaz Video AI.app/Contents/MacOS/ffprobe"),
        ):
            if app_cand.is_file() and os.access(app_cand, os.X_OK):
                return str(app_cand)

    raise RuntimeError(f"Required binary '{name}' not found in PATH.")


def _probe_via_ffmpeg_stderr(ffmpeg_bin: str, path: Path) -> dict[str, Any]:
    """Cross-platform fallback media probe using `ffmpeg -hide_banner -i` when standalone `ffprobe` is absent."""
    proc = subprocess.run(
        [ffmpeg_bin, "-hide_banner", "-i", str(path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    stderr = proc.stderr
    dur_sec = 0.0
    bit_rate = 0
    m_dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", stderr)
    if m_dur:
        dur_sec = round(int(m_dur.group(1)) * 3600 + int(m_dur.group(2)) * 60 + float(m_dur.group(3)), 3)
    m_br = re.search(r"bitrate:\s*(\d+)\s*kb/s", stderr)
    if m_br:
        bit_rate = int(m_br.group(1)) * 1000

    has_video = False
    has_audio = False
    width = None
    height = None
    fps_val = None
    streams: list[dict[str, Any]] = []

    for line in stderr.splitlines():
        if "Stream #" not in line:
            continue
        if "Video:" in line:
            has_video = True
            m_codec = re.search(r"Video:\s*([a-zA-Z0-9_\-]+)", line)
            m_res = re.search(r",\s*(\d{2,5})x(\d{2,5})(?:[\s,\[]|$)", line)
            m_fps = re.search(r",\s*(\d+(?:\.\d+)?)\s*fps", line)
            m_pix = re.search(r"Video:\s*[^,]+,\s*([a-zA-Z0-9_]+)", line)
            w_v = int(m_res.group(1)) if m_res else None
            h_v = int(m_res.group(2)) if m_res else None
            f_v = round(float(m_fps.group(1)), 3) if m_fps else None
            width = width or w_v
            height = height or h_v
            fps_val = fps_val or f_v
            streams.append(
                {
                    "type": "video",
                    "codec": m_codec.group(1) if m_codec else None,
                    "width": w_v,
                    "height": h_v,
                    "pix_fmt": m_pix.group(1) if m_pix else None,
                    "fps": f_v,
                }
            )
        elif "Audio:" in line:
            has_audio = True
            m_acodec = re.search(r"Audio:\s*([a-zA-Z0-9_\-]+)", line)
            m_sr = re.search(r",\s*(\d+)\s*Hz", line)
            ch = 2 if "stereo" in line else (1 if "mono" in line else None)
            streams.append(
                {
                    "type": "audio",
                    "codec": m_acodec.group(1) if m_acodec else None,
                    "sample_rate": int(m_sr.group(1)) if m_sr else 0,
                    "channels": ch,
                }
            )

    return {
        "duration_sec": dur_sec,
        "bit_rate": bit_rate,
        "format_name": path.suffix.lstrip(".").lower(),
        "width": width,
        "height": height,
        "fps": fps_val,
        "has_video": has_video,
        "has_audio": has_audio,
        "streams": streams,
    }


def parse_timecode(tc: str | float | int | None) -> float:
    if tc is None:
        return 0.0
    if isinstance(tc, (int, float)):
        return float(tc)
    s = str(tc).strip()
    if not s:
        return 0.0
    parts = s.split(":")
    if len(parts) == 1:
        return float(parts[0])
    if len(parts) == 2:
        return int(parts[0]) * 60.0 + float(parts[1])
    if len(parts) == 3:
        return int(parts[0]) * 3600.0 + int(parts[1]) * 60.0 + float(parts[2])
    raise ValueError(f"Invalid timecode: {tc}")


def probe_media(target: str | Path, measure_loudness: bool = False) -> dict[str, Any]:
    path = Path(target)
    info: dict[str, Any] = {
        "file": str(path),
        "exists": path.exists(),
        "size_bytes": path.stat().st_size if path.exists() else 0,
        "size_mb": round(path.stat().st_size / (1024 * 1024), 3) if path.exists() else 0.0,
    }
    if not path.exists():
        info["error"] = "File not found"
        return info

    try:
        ffprobe = require_binary("ffprobe")
    except RuntimeError:
        ffprobe = None

    if ffprobe:
        proc = subprocess.run(
            [ffprobe, "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode != 0:
            raise RuntimeError(f"ffprobe failed on '{path}': {proc.stderr.strip()}")

        data = json.loads(proc.stdout)
        fmt = data.get("format", {})
        info["duration_sec"] = round(float(fmt.get("duration", 0) or 0), 3)
        info["bit_rate"] = int(fmt.get("bit_rate", 0) or 0)
        info["format_name"] = fmt.get("format_name", "")

        has_video = False
        has_audio = False
        streams = []
        for s in data.get("streams", []):
            ctype = s.get("codec_type")
            entry: dict[str, Any] = {"type": ctype, "codec": s.get("codec_name")}
            if ctype == "video":
                has_video = True
                r_rate = s.get("r_frame_rate", "0/1")
                fps_val = None
                if "/" in r_rate:
                    num, den = r_rate.split("/", 1)
                    if float(den) > 0:
                        fps_val = round(float(num) / float(den), 3)
                entry.update(
                    {
                        "width": s.get("width"),
                        "height": s.get("height"),
                        "pix_fmt": s.get("pix_fmt"),
                        "r_frame_rate": r_rate,
                        "fps": fps_val,
                    }
                )
                info["width"] = s.get("width")
                info["height"] = s.get("height")
                info["fps"] = fps_val
            elif ctype == "audio":
                has_audio = True
                entry.update(
                    {
                        "sample_rate": int(s.get("sample_rate", 0) or 0),
                        "channels": s.get("channels"),
                    }
                )
            streams.append(entry)

        info["has_video"] = has_video
        info["has_audio"] = has_audio
        info["streams"] = streams
    else:
        ffmpeg_bin = require_binary("ffmpeg")
        info.update(_probe_via_ffmpeg_stderr(ffmpeg_bin, path))

    if measure_loudness and has_audio:
        ffmpeg = require_binary("ffmpeg")
        lproc = subprocess.run(
            [
                ffmpeg,
                "-hide_banner",
                "-nostats",
                "-i",
                str(path),
                "-filter_complex",
                "ebur128=peak=true",
                "-f",
                "null",
                "-",
            ],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        m_i = re.search(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", lproc.stderr)
        m_tp = re.search(r"Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", lproc.stderr)
        info["loudness"] = {
            "integrated_lufs": float(m_i.group(1)) if m_i else None,
            "true_peak_dbfs": float(m_tp.group(1)) if m_tp else None,
        }

    return info


def prep_video(
    input_path: str | Path,
    output_path: str | Path,
    start: str | float | None = None,
    duration: float | None = 10.0,
    max_width: int = 1280,
    max_height: int = 720,
    fps: int | None = 24,
    strip_audio: bool = False,
) -> dict[str, Any]:
    """Trims, scales proportionally, normalizes fps, and optionally strips audio for Gemini Omni."""
    ffmpeg = require_binary("ffmpeg")
    src = Path(input_path)
    dst = Path(output_path)
    if not src.exists():
        raise FileNotFoundError(f"Source video not found: {src}")
    dst.parent.mkdir(parents=True, exist_ok=True)

    meta = probe_media(src)
    total_dur = float(meta.get("duration_sec", 0.0) or 0.0)
    w = int(meta.get("width") or 1280)
    h = int(meta.get("height") or 720)

    # Swap bounding box if portrait video
    if h > w and max_width > max_height:
        max_width, max_height = max_height, max_width

    if isinstance(start, str) and start.strip().lower() == "last":
        dur_use = float(duration or 10.0)
        start_sec = max(0.0, total_dur - dur_use)
    else:
        start_sec = parse_timecode(start)

    vf_parts = [
        f"scale='min({max_width},iw)':'min({max_height},ih)':force_original_aspect_ratio=decrease",
        "scale=trunc(iw/2)*2:trunc(ih/2)*2",
    ]
    if fps:
        vf_parts.append(f"fps={int(fps)}")

    cmd = [ffmpeg, "-y"]
    if start_sec > 0:
        cmd += ["-ss", f"{start_sec:.3f}"]
    cmd += ["-i", str(src)]
    if duration is not None and duration > 0:
        cmd += ["-t", f"{float(duration):.3f}"]
    cmd += [
        "-vf",
        ",".join(vf_parts),
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
    ]
    if strip_audio:
        cmd += ["-an"]
    else:
        cmd += ["-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
    cmd += ["-movflags", "+faststart", str(dst)]

    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg prep_video failed: {proc.stderr[-800:]}")
    return probe_media(dst)


def strip_audio_copy(input_path: str | Path, output_path: str | Path) -> Path:
    """Fast lossless audio removal for full sound regeneration."""
    ffmpeg = require_binary("ffmpeg")
    dst = Path(output_path)
    dst.parent.mkdir(parents=True, exist_ok=True)
    cmd = [ffmpeg, "-y", "-i", str(input_path), "-c:v", "copy", "-an", str(dst)]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"ffmpeg strip_audio failed: {proc.stderr[-800:]}")
    return dst


def _normalize_clip_for_compose(
    clip: Path,
    out_path: Path,
    width: int,
    height: int,
    fps: int,
) -> dict[str, Any]:
    ffmpeg = require_binary("ffmpeg")
    meta = probe_media(clip)
    vf = (
        f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black,"
        f"fps={fps},format=yuv420p"
    )
    cmd = [ffmpeg, "-y", "-i", str(clip)]
    if not meta.get("has_audio"):
        cmd += ["-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=48000"]
        cmd += [
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-shortest",
        ]
    else:
        cmd += ["-map", "0:v:0", "-map", "0:a:0"]

    cmd += [
        "-vf",
        vf,
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "18",
        "-c:a",
        "aac",
        "-ar",
        "48000",
        "-ac",
        "2",
        "-b:a",
        "192k",
        str(out_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"Failed normalizing clip '{clip}': {proc.stderr[-800:]}")
    return probe_media(out_path)


def compose_videos(
    clips: list[str | Path],
    output_path: str | Path,
    transition: str = "fade",
    transition_duration: float = 0.5,
    width: int | None = None,
    height: int | None = None,
    fps: int = 24,
    narration_path: str | Path | None = None,
    bgm_path: str | Path | None = None,
    keep_original_audio: bool = True,
    original_volume: float = 0.6,
    bgm_volume: float = 0.25,
    narration_volume: float = 1.0,
    target_lufs: float | None = -14.0,
) -> dict[str, Any]:
    """
    Concatenates 1..N video clips (with optional xfade transitions), optionally mixes
    narration TTS (with BGM auto-ducking) and applies EBU R128 loudness normalization.
    """
    if not clips:
        raise ValueError("At least one clip is required for compose_videos.")
    ffmpeg = require_binary("ffmpeg")
    dst = Path(output_path)
    dst.parent.mkdir(parents=True, exist_ok=True)

    clip_paths = [Path(c) for c in clips]
    for cp in clip_paths:
        if not cp.exists():
            raise FileNotFoundError(f"Clip not found: {cp}")

    first_meta = probe_media(clip_paths[0])
    target_w = int(width or first_meta.get("width") or 1280)
    target_h = int(height or first_meta.get("height") or 720)
    target_w = (target_w // 2) * 2
    target_h = (target_h // 2) * 2

    with tempfile.TemporaryDirectory(prefix="gemini_video_compose_") as tmpdir:
        tmp = Path(tmpdir)
        norm_clips: list[Path] = []
        durations: list[float] = []
        for idx, cp in enumerate(clip_paths):
            norm = tmp / f"clip_{idx:03d}.mp4"
            m = _normalize_clip_for_compose(cp, norm, target_w, target_h, fps)
            norm_clips.append(norm)
            durations.append(float(m.get("duration_sec") or 0.0))

        # Step 1: Concatenate video & original audio track
        concat_path = tmp / "concat_base.mp4"
        if len(norm_clips) == 1:
            shutil.copy2(norm_clips[0], concat_path)
        elif transition and transition.lower() != "none" and transition_duration > 0:
            # Verify each clip is long enough for xfade
            td = float(transition_duration)
            if any(d <= td * 1.5 for d in durations):
                transition = "none"

        if len(norm_clips) > 1:
            if transition and transition.lower() != "none" and transition_duration > 0:
                td = float(transition_duration)
                cmd = [ffmpeg, "-y"]
                for nc in norm_clips:
                    cmd += ["-i", str(nc)]
                v_filters = []
                a_filters = []
                cur_v = "[0:v]"
                cur_a = "[0:a]"
                acc_dur = durations[0]
                for i in range(1, len(norm_clips)):
                    offset = max(0.0, acc_dur - td)
                    out_v = f"[v{i}]" if i < len(norm_clips) - 1 else "[vout]"
                    out_a = f"[a{i}]" if i < len(norm_clips) - 1 else "[aout]"
                    v_filters.append(
                        f"{cur_v}[{i}:v]xfade=transition={transition}:duration={td:.3f}:offset={offset:.3f}{out_v}"
                    )
                    a_filters.append(
                        f"{cur_a}[{i}:a]acrossfade=d={td:.3f}:c1=tri:c2=tri{out_a}"
                    )
                    cur_v = out_v
                    cur_a = out_a
                    acc_dur = offset + durations[i]
                fc = ";".join(v_filters + a_filters)
                cmd += [
                    "-filter_complex",
                    fc,
                    "-map",
                    "[vout]",
                    "-map",
                    "[aout]",
                    "-c:v",
                    "libx264",
                    "-preset",
                    "medium",
                    "-crf",
                    "18",
                    "-pix_fmt",
                    "yuv420p",
                    "-c:a",
                    "aac",
                    "-ar",
                    "48000",
                    "-ac",
                    "2",
                    "-b:a",
                    "192k",
                    str(concat_path),
                ]
                proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
                if proc.returncode != 0:
                    raise RuntimeError(f"ffmpeg xfade compose failed: {proc.stderr[-800:]}")
            else:
                list_file = tmp / "concat_list.txt"
                lines = [f"file '{nc.as_posix()}'" for nc in norm_clips]
                list_file.write_text("\n".join(lines) + "\n", encoding="utf-8")
                cmd = [
                    ffmpeg,
                    "-y",
                    "-f",
                    "concat",
                    "-safe",
                    "0",
                    "-i",
                    str(list_file),
                    "-c",
                    "copy",
                    str(concat_path),
                ]
                proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
                if proc.returncode != 0:
                    raise RuntimeError(f"ffmpeg concat failed: {proc.stderr[-800:]}")

        # Step 2: Audio mix (narration / BGM / ducking / loudness normalization)
        has_narr = narration_path is not None and Path(narration_path).exists()
        has_bgm = bgm_path is not None and Path(bgm_path).exists()

        if not has_narr and not has_bgm and target_lufs is None and keep_original_audio:
            shutil.copy2(concat_path, dst)
            return probe_media(dst, measure_loudness=True)

        base_meta = probe_media(concat_path)
        total_dur = float(base_meta.get("duration_sec") or 10.0)

        cmd = [ffmpeg, "-y", "-i", str(concat_path)]
        input_idx = 1
        narr_idx = None
        bgm_idx = None

        if has_narr:
            cmd += ["-i", str(narration_path)]
            narr_idx = input_idx
            input_idx += 1
        if has_bgm:
            cmd += ["-stream_loop", "-1", "-i", str(bgm_path)]
            bgm_idx = input_idx
            input_idx += 1

        fc_parts = []
        mix_inputs = []

        if keep_original_audio:
            vol = original_volume if (has_narr or has_bgm) else 1.0
            fc_parts.append(
                f"[0:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={vol:.3f}[orig]"
            )
            mix_inputs.append("[orig]")

        if narr_idx is not None:
            fc_parts.append(
                f"[{narr_idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,"
                f"volume={narration_volume:.3f},apad=whole_dur={total_dur:.3f},atrim=0:{total_dur:.3f}[narr_raw]"
            )
            if bgm_idx is not None:
                fc_parts.append("[narr_raw]asplit=2[narr_mix][narr_sc]")
                mix_inputs.append("[narr_mix]")
            else:
                mix_inputs.append("[narr_raw]")

        if bgm_idx is not None:
            fade_out_start = max(0.0, total_dur - 1.2)
            fc_parts.append(
                f"[{bgm_idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,"
                f"atrim=0:{total_dur:.3f},afade=t=in:st=0:d=0.4,afade=t=out:st={fade_out_start:.3f}:d=1.2,"
                f"volume={bgm_volume:.3f}[bgm_prep]"
            )
            if narr_idx is not None:
                fc_parts.append(
                    "[bgm_prep][narr_sc]sidechaincompress=threshold=0.02:ratio=6:attack=30:release=350[bgm_duck]"
                )
                mix_inputs.append("[bgm_duck]")
            else:
                mix_inputs.append("[bgm_prep]")

        if not mix_inputs:
            fc_parts.append(
                f"anullsrc=channel_layout=stereo:sample_rate=48000,atrim=0:{total_dur:.3f}[amix_out]"
            )
        elif len(mix_inputs) == 1:
            fc_parts.append(f"{mix_inputs[0]}acopy[amix_out]")
        else:
            joined = "".join(mix_inputs)
            fc_parts.append(
                f"{joined}amix=inputs={len(mix_inputs)}:duration=first:dropout_transition=0:normalize=0[amix_out]"
            )

        if target_lufs is not None:
            fc_parts.append(
                f"[amix_out]loudnorm=I={float(target_lufs):.1f}:TP=-1.5:LRA=11[afinal]"
            )
            final_audio_pad = "[afinal]"
        else:
            final_audio_pad = "[amix_out]"

        cmd += [
            "-filter_complex",
            ";".join(fc_parts),
            "-map",
            "0:v:0",
            "-map",
            final_audio_pad,
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-b:a",
            "192k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(dst),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg audio mix/mastering failed: {proc.stderr[-800:]}")

    return probe_media(dst, measure_loudness=True)


def create_audit_board(
    video_path: str | Path,
    output_image: str | Path,
    cols: int = 3,
    rows: int = 2,
    tile_width: int = 480,
) -> Path:
    """Extracts evenly spaced keyframes from a video and stitches a QA contact sheet PNG."""
    ffmpeg = require_binary("ffmpeg")
    src = Path(video_path)
    dst = Path(output_image)
    if not src.exists():
        raise FileNotFoundError(f"Video not found for audit board: {src}")
    dst.parent.mkdir(parents=True, exist_ok=True)

    meta = probe_media(src)
    dur = max(float(meta.get("duration_sec") or 1.0), 0.2)
    total_tiles = cols * rows
    sample_fps = max(total_tiles / dur, 0.25)

    vf = (
        f"fps={sample_fps:.4f},"
        f"scale={tile_width}:-2,"
        f"tile={cols}x{rows}:padding=6:margin=8:color=0x1e1e1e"
    )
    cmd = [
        ffmpeg,
        "-y",
        "-i",
        str(src),
        "-vf",
        vf,
        "-frames:v",
        "1",
        str(dst),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0 or not dst.exists():
        raise RuntimeError(f"ffmpeg audit board generation failed: {proc.stderr[-800:]}")
    return dst
