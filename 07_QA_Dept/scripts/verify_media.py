#!/usr/bin/env python3
"""
メディア品質数値監査スクリプト (07_QA_Dept)
- 動画/音声/画像の解像度・fps・尺・コーデック・容量・ラウドネス(LUFS/True Peak)をJSON出力
- Windows / macOS クロスプラットフォーム対応（UTF-8デコード強制・managed venv / WinGet 探索・ffprobe不在時フォールバック完備）
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


def _find_managed_venv_ffmpeg() -> str | None:
    """Locates imageio-ffmpeg binary inside ~/.gemini/venvs/gemini-video even when run from system Python."""
    venv_root = Path.home() / ".gemini" / "venvs" / "gemini-video"
    if not venv_root.exists():
        return None
    bin_dirs = list(venv_root.rglob("imageio_ffmpeg/binaries"))
    for bdir in bin_dirs:
        if not bdir.is_dir():
            continue
        for item in sorted(bdir.iterdir(), reverse=True):
            if item.is_file() and item.name.lower().startswith("ffmpeg") and os.access(item, os.X_OK):
                return str(item)
    return None


def _find_binary(name: str) -> str | None:
    found = shutil.which(name)
    if found:
        return found
    exe = f"{name}.exe" if sys.platform == "win32" else name
    home = Path.home()
    candidates: list[Path] = []
    if sys.platform == "darwin":
        candidates.extend([Path("/opt/homebrew/bin"), Path("/usr/local/bin"), home / ".local/bin"])
    elif sys.platform == "win32":
        local_app = Path(os.environ.get("LOCALAPPDATA", str(home / "AppData/Local")))
        candidates.extend(
            [
                local_app / "Microsoft/WinGet/Links",
                home / "scoop/shims",
                Path("C:/ProgramData/chocolatey/bin"),
                Path("C:/ffmpeg/bin"),
                home / ".local/bin",
            ]
        )
        winget_pkgs = local_app / "Microsoft/WinGet/Packages"
        if winget_pkgs.exists():
            for pkg in winget_pkgs.glob("*FFmpeg*"):
                candidates.extend(pkg.rglob("bin"))
    else:
        candidates.extend([home / ".local/bin", Path("/usr/local/bin")])

    for d in candidates:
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
        managed_ff = _find_managed_venv_ffmpeg()
        if managed_ff:
            return managed_ff
    elif sys.platform == "darwin" and name == "ffprobe":
        for app_cand in (
            Path("/Applications/Topaz Video.app/Contents/MacOS/ffprobe"),
            Path("/Applications/Topaz Video AI.app/Contents/MacOS/ffprobe"),
        ):
            if app_cand.is_file() and os.access(app_cand, os.X_OK):
                return str(app_cand)
    return None


def _probe_via_ffmpeg_stderr(ffmpeg_bin: str, target: Path) -> dict:
    """Fallback media stream parser using `ffmpeg -hide_banner -i` when standalone `ffprobe` is absent."""
    proc = subprocess.run(
        [ffmpeg_bin, "-hide_banner", "-i", str(target)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    stderr = proc.stderr
    out: dict = {"duration_sec": 0.0, "bit_rate": 0, "streams": []}
    m_dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", stderr)
    if m_dur:
        out["duration_sec"] = round(int(m_dur.group(1)) * 3600 + int(m_dur.group(2)) * 60 + float(m_dur.group(3)), 3)
    m_br = re.search(r"bitrate:\s*(\d+)\s*kb/s", stderr)
    if m_br:
        out["bit_rate"] = int(m_br.group(1)) * 1000

    for line in stderr.splitlines():
        if "Stream #" not in line:
            continue
        if "Video:" in line:
            m_codec = re.search(r"Video:\s*([a-zA-Z0-9_\-]+)", line)
            m_res = re.search(r",\s*(\d{2,5})x(\d{2,5})(?:[\s,\[]|$)", line)
            m_fps = re.search(r",\s*(\d+(?:\.\d+)?)\s*fps", line)
            m_pix = re.search(r"Video:\s*[^,]+,\s*([a-zA-Z0-9_]+)", line)
            fps_str = f"{m_fps.group(1)}/1" if m_fps else None
            out["streams"].append(
                {
                    "type": "video",
                    "codec": m_codec.group(1) if m_codec else None,
                    "width": int(m_res.group(1)) if m_res else None,
                    "height": int(m_res.group(2)) if m_res else None,
                    "pix_fmt": m_pix.group(1) if m_pix else None,
                    "r_frame_rate": fps_str,
                }
            )
        elif "Audio:" in line:
            m_acodec = re.search(r"Audio:\s*([a-zA-Z0-9_\-]+)", line)
            m_sr = re.search(r",\s*(\d+)\s*Hz", line)
            ch = 2 if "stereo" in line else (1 if "mono" in line else None)
            out["streams"].append(
                {
                    "type": "audio",
                    "codec": m_acodec.group(1) if m_acodec else None,
                    "sample_rate": m_sr.group(1) if m_sr else None,
                    "channels": ch,
                }
            )
    return out


STREAM_MEDIA_EXTS = {
    ".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v",
    ".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg", ".opus",
}


def probe_media(target: Path, measure_loudness: bool = False) -> dict:
    is_file = target.exists() and target.is_file()
    sz_bytes = target.stat().st_size if is_file else 0
    info: dict = {
        "file": str(target),
        "exists": is_file,
        "size_bytes": sz_bytes,
        "size_mb": round(sz_bytes / (1024 * 1024), 3) if is_file else 0.0,
    }
    if not target.exists():
        info["error"] = "File not found"
        return info
    if not is_file:
        info["error"] = "Target is a directory, not a media file"
        return info
    if sz_bytes == 0:
        info["error"] = "Empty media file (0 bytes)"
        return info

    ffprobe = _find_binary("ffprobe")
    ffmpeg = _find_binary("ffmpeg")

    if ffprobe:
        proc = subprocess.run(
            [ffprobe, "-v", "error", "-show_format", "-show_streams", "-of", "json", str(target)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode == 0:
            data = json.loads(proc.stdout)
            fmt = data.get("format", {})
            info["duration_sec"] = float(fmt.get("duration", 0) or 0)
            info["bit_rate"] = int(fmt.get("bit_rate", 0) or 0)
            streams = []
            for s in data.get("streams", []):
                entry = {
                    "type": s.get("codec_type"),
                    "codec": s.get("codec_name"),
                }
                if s.get("codec_type") == "video":
                    entry.update(
                        {
                            "width": s.get("width"),
                            "height": s.get("height"),
                            "pix_fmt": s.get("pix_fmt"),
                            "r_frame_rate": s.get("r_frame_rate"),
                        }
                    )
                elif s.get("codec_type") == "audio":
                    entry.update(
                        {
                            "sample_rate": s.get("sample_rate"),
                            "channels": s.get("channels"),
                        }
                    )
                streams.append(entry)
            info["streams"] = streams
        else:
            info["ffprobe_error"] = proc.stderr.strip()
    elif ffmpeg:
        info.update(_probe_via_ffmpeg_stderr(ffmpeg, target))
        info["probe_backend"] = "ffmpeg_stderr_fallback"
    else:
        info["ffprobe_warning"] = "Neither ffprobe nor ffmpeg found in PATH"

    if measure_loudness and ffmpeg:
        proc = subprocess.run(
            [
                ffmpeg,
                "-hide_banner",
                "-nostats",
                "-i",
                str(target),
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
        stderr = proc.stderr
        m_i = re.search(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", stderr)
        m_tp = re.search(r"Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", stderr)
        info["loudness"] = {
            "integrated_lufs": float(m_i.group(1)) if m_i else None,
            "true_peak_dbfs": float(m_tp.group(1)) if m_tp else None,
        }

    if target.suffix.lower() in STREAM_MEDIA_EXTS:
        if info.get("ffprobe_error"):
            info["error"] = f"ffprobe failed: {info['ffprobe_error']}"
        elif (ffprobe or ffmpeg) and not info.get("streams"):
            info["error"] = "No valid media streams detected (empty/corrupt media container)"

    return info


def main() -> int:
    parser = argparse.ArgumentParser(description="Probe media quality metrics as JSON")
    parser.add_argument("files", nargs="+", help="Target media files")
    parser.add_argument("--loudness", action="store_true", help="Measure integrated LUFS via ffmpeg ebur128")
    args = parser.parse_args()

    results = [probe_media(Path(f), measure_loudness=args.loudness) for f in args.files]
    print(json.dumps(results, ensure_ascii=False, indent=2))
    ok = bool(results) and all(r.get("exists") and not r.get("error") for r in results)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
