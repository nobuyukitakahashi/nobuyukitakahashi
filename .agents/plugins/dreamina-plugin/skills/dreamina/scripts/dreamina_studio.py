#!/usr/bin/env python3
"""
Dreamina x Antigravity Hybrid Video & Image Production CLI (`dreamina_studio.py`)
=================================================================================
Cross-platform (Windows & macOS) zero-external-Python-dependency studio engine for:
  1. Seedance 2.0/2.5 cinematic storyboard & prompt compilation (6-part structured formula)
  2. Hybrid Execution Bridge:
     - Engine A (Default / Web Subscription): AGY `browser` subagent brief + Chrome CDP diagnostics + Downloads diff ingestion
     - Engine B (Official Enterprise API): BytePlus ModelArk REST API (`/contents/generations/tasks` & `/images/generations`)
  3. NLE Mastering Factory: FFmpeg CFR normalization (H.264 / Apple ProRes 422 HQ) + guaranteed 48kHz stereo audio / EBU R128 loudnorm
  4. Visual QA Board (`dreamina_audit_board.png` <= 1.5 MiB contact sheet + `dreamina_audit.json` stream/LUFS metrics)
  5. NLE Timeline Export: DaVinci Resolve FCPXML v1.10 (`timeline_davinci.fcpxml`), Premiere/DaVinci CMX3600 EDL (`timeline.edl`), and `/gemini-video` storyboard binding
"""
from __future__ import annotations

import argparse
import base64
from datetime import datetime
import hashlib
import html
import json
import math
import mimetypes
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from typing import Any
import urllib.error
import urllib.parse
import urllib.request
import zipfile

DREAMINA_HOME_URL = "https://dreamina.capcut.com/ai-tool/home"
DREAMINA_MCP_URL = "https://www.dreamina.com/mcp"
DREAMINA_MCP_URL_HASH = hashlib.md5(DREAMINA_MCP_URL.encode("utf-8")).hexdigest()
DREAMINA_MCP_INSTALL_URL = "https://dreamina.capcut.com/ai-tool/install?from_page=explore&tab=mcp"
DREAMINA_MCP_METADATA_URL = "https://www.dreamina.com/.well-known/oauth-protected-resource"
DREAMINA_CANVAS_INSTALL_PS1 = "https://dreamina.capcut.com/canvas-cli/install.ps1"
DREAMINA_CANVAS_INSTALL_SH = "https://dreamina.capcut.com/canvas-cli/install.sh"
DEFAULT_ARK_BASE_URL = "https://ark.ap-southeast.bytepluses.com/api/v3"

TEMP_DOWNLOAD_SUFFIXES = (".crdownload", ".part", ".download", ".tmp", ".opdownload")
VIDEO_EXTENSIONS = (".mp4", ".mov", ".webm", ".m4v", ".mkv")
IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp")
ARCHIVE_EXTENSIONS = (".zip",)
ALLOWED_GENRES = ("davinci", "premiere", "aftereffects", "blender", "moho", "web")
MAX_QA_IMAGE_BYTES = 1_500_000  # Keep strictly under org_guard.js 1.5 MiB (1,572,864 B) limit


def script_dir() -> Path:
    return Path(__file__).resolve().parent


def skill_dir() -> Path:
    return script_dir().parent


def presets_path() -> Path:
    return skill_dir() / "references" / "presets.json"


def load_presets() -> dict[str, Any]:
    p = presets_path()
    if not p.is_file():
        raise FileNotFoundError(f"Presets file not found: {p}")
    return json.loads(p.read_text(encoding="utf-8"))


def slugify(text: str, fallback: str = "dreamina_project") -> str:
    s = re.sub(r"[^\w\-]+", "_", str(text or "").strip(), flags=re.UNICODE)
    s = re.sub(r"_+", "_", s).strip("_")
    return s[:64] if s else fallback


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_workspace_root(explicit: str | None = None) -> Path:
    if explicit:
        return Path(explicit).expanduser().resolve()
    env_root = os.environ.get("AGY_WORKSPACE_ROOT")
    if env_root and Path(env_root).exists():
        return Path(env_root).expanduser().resolve()
    for base in (Path.cwd().resolve(), Path(__file__).resolve()):
        for cand in [base, *base.parents]:
            if (cand / "02_Creative_Dept").is_dir() and (cand / "04_Delivery_Dept").is_dir():
                return cand
    return Path.cwd().resolve()


def resolve_project_dir(project_name: str, genre: str, ws_root: Path, explicit_out: str | None = None) -> Path:
    if explicit_out:
        return Path(explicit_out).expanduser().resolve()
    return (ws_root / "02_Creative_Dept" / genre / "drafts" / slugify(project_name)).resolve()


def resolve_downloads_dir(custom_dir: str | Path | None = None) -> Path:
    if custom_dir:
        return Path(custom_dir).expanduser().resolve()
    for env_k in ("DREAMINA_DOWNLOADS_DIR", "FLOW_DOWNLOADS_DIR"):
        v = os.environ.get(env_k)
        if v:
            return Path(v).expanduser().resolve()
    if sys.platform == "win32":
        try:
            import winreg  # type: ignore[import-not-found]

            sub_key = r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
            downloads_guid = "{374DE290-123F-4565-9164-39C4925E467B}"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, sub_key) as key:
                val, _ = winreg.QueryValueEx(key, downloads_guid)
                if val:
                    cand = Path(os.path.expandvars(str(val))).expanduser()
                    if cand.exists():
                        return cand.resolve()
        except Exception:
            pass
    xdg = os.environ.get("XDG_DOWNLOAD_DIR")
    if xdg:
        cand = Path(os.path.expandvars(xdg)).expanduser()
        if cand.exists():
            return cand.resolve()
    return (Path.home() / "Downloads").resolve()


def find_media_binary(name: str) -> str | None:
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

            ff = imageio_ffmpeg.get_ffmpeg_exe()
            if ff and Path(ff).is_file():
                return str(ff)
        except Exception:
            pass
        venv_root = home / ".gemini" / "venvs" / "gemini-video"
        if venv_root.exists():
            for bdir in venv_root.rglob("imageio_ffmpeg/binaries"):
                if bdir.is_dir():
                    for item in sorted(bdir.iterdir(), reverse=True):
                        if item.is_file() and item.name.lower().startswith("ffmpeg") and os.access(item, os.X_OK):
                            return str(item)
    return None


def find_chrome_executable() -> str | None:
    candidates: list[Path] = []
    if sys.platform == "darwin":
        candidates.extend(
            [
                Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
                Path.home() / "Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            ]
        )
    elif sys.platform == "win32":
        for env_k in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            base = os.environ.get(env_k)
            if base:
                candidates.append(Path(base) / "Google/Chrome/Application/chrome.exe")
    for c in candidates:
        if c.is_file():
            return str(c)
    for b in ("google-chrome", "chrome", "chromium"):
        w = shutil.which(b)
        if w:
            return w
    return None


def inspect_devtools_port() -> dict[str, Any]:
    home = Path.home()
    candidates: list[Path] = []
    if sys.platform == "win32":
        local_app = Path(os.environ.get("LOCALAPPDATA", str(home / "AppData/Local")))
        candidates.extend(
            [
                local_app / "Google/Chrome/User Data/DevToolsActivePort",
                local_app / "Microsoft/Edge/User Data/DevToolsActivePort",
            ]
        )
    elif sys.platform == "darwin":
        sup = home / "Library/Application Support"
        candidates.extend(
            [
                sup / "Google/Chrome/DevToolsActivePort",
                sup / "Microsoft Edge/DevToolsActivePort",
            ]
        )
    else:
        candidates.append(home / ".config/google-chrome/DevToolsActivePort")

    for p in candidates:
        try:
            if p.is_file():
                lines = [ln.strip() for ln in p.read_text(encoding="utf-8", errors="replace").splitlines() if ln.strip()]
                port = int(lines[0]) if lines and lines[0].isdigit() else None
                reachable = False
                if port:
                    try:
                        with socket.create_connection(("127.0.0.1", port), timeout=0.6):
                            reachable = True
                    except OSError:
                        reachable = False
                return {
                    "port_file_exists": True,
                    "port_file": str(p),
                    "port": port,
                    "tcp_reachable": reachable,
                    "devtools_ready": bool(port and reachable),
                }
        except Exception:
            continue
    return {
        "port_file_exists": False,
        "port_file": str(candidates[0]) if candidates else None,
        "port": None,
        "tcp_reachable": False,
        "devtools_ready": False,
    }


def safe_extract_zip(zip_path: Path, target_dir: Path) -> list[Path]:
    """Extracts media files from ZIP while strictly blocking Zip Slip path traversal."""
    target_resolved = target_dir.resolve()
    target_resolved.mkdir(parents=True, exist_ok=True)
    extracted: list[Path] = []
    allowed_exts = VIDEO_EXTENSIONS + IMAGE_EXTENSIONS
    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            if member.is_dir():
                continue
            member_rel = Path(member.filename)
            if member_rel.is_absolute() or ".." in member_rel.parts:
                raise ValueError(f"Blocked unsafe ZIP path traversal entry: {member.filename}")
            dest = (target_resolved / member_rel.name).resolve()
            if not dest.is_relative_to(target_resolved):
                raise ValueError(f"Blocked Zip Slip outside target directory: {member.filename}")
            if dest.suffix.lower() not in allowed_exts:
                continue
            with zf.open(member, "r") as src, dest.open("wb") as out:
                shutil.copyfileobj(src, out)
            extracted.append(dest)
    return extracted


def probe_media_file(path: Path, measure_loudness: bool = False) -> dict[str, Any]:
    if not path.is_file():
        raise FileNotFoundError(f"Media file not found: {path}")
    ffmpeg = find_media_binary("ffmpeg")
    ffprobe = find_media_binary("ffprobe")
    info: dict[str, Any] = {
        "file": str(path),
        "size_bytes": path.stat().st_size,
        "duration_sec": 0.0,
        "has_video": False,
        "has_audio": False,
        "width": None,
        "height": None,
        "fps": None,
        "video_codec": None,
        "pix_fmt": None,
        "audio_codec": None,
        "sample_rate": None,
        "channels": None,
        "integrated_lufs": None,
        "true_peak_dbtp": None,
    }

    if ffprobe:
        proc = subprocess.run(
            [ffprobe, "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if proc.returncode == 0 and proc.stdout.strip():
            data = json.loads(proc.stdout)
            fmt = data.get("format", {})
            info["duration_sec"] = round(float(fmt.get("duration", 0) or 0), 3)
            for s in data.get("streams", []):
                ctype = s.get("codec_type")
                if ctype == "video" and not info["has_video"]:
                    info["has_video"] = True
                    info["video_codec"] = s.get("codec_name")
                    info["width"] = int(s["width"]) if s.get("width") else None
                    info["height"] = int(s["height"]) if s.get("height") else None
                    info["pix_fmt"] = s.get("pix_fmt")
                    rfr = str(s.get("avg_frame_rate") or s.get("r_frame_rate") or "")
                    if "/" in rfr:
                        num, den = rfr.split("/", 1)
                        if float(den or 0) > 0:
                            info["fps"] = round(float(num) / float(den), 3)
                    elif rfr:
                        try:
                            info["fps"] = round(float(rfr), 3)
                        except ValueError:
                            pass
                elif ctype == "audio" and not info["has_audio"]:
                    info["has_audio"] = True
                    info["audio_codec"] = s.get("codec_name")
                    info["sample_rate"] = int(s["sample_rate"]) if s.get("sample_rate") else None
                    info["channels"] = int(s["channels"]) if s.get("channels") else None
    elif ffmpeg:
        proc = subprocess.run(
            [ffmpeg, "-hide_banner", "-i", str(path)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        stderr = proc.stderr
        m_dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", stderr)
        if m_dur:
            info["duration_sec"] = round(
                int(m_dur.group(1)) * 3600 + int(m_dur.group(2)) * 60 + float(m_dur.group(3)), 3
            )
        for line in stderr.splitlines():
            if "Stream #" not in line:
                continue
            if "Video:" in line and not info["has_video"]:
                info["has_video"] = True
                m_c = re.search(r"Video:\s*([a-zA-Z0-9_\-]+)", line)
                m_r = re.search(r",\s*(\d{2,5})x(\d{2,5})(?:[\s,\[]|$)", line)
                m_f = re.search(r",\s*(\d+(?:\.\d+)?)\s*fps", line)
                info["video_codec"] = m_c.group(1) if m_c else None
                info["width"] = int(m_r.group(1)) if m_r else None
                info["height"] = int(m_r.group(2)) if m_r else None
                info["fps"] = round(float(m_f.group(1)), 3) if m_f else None
            elif "Audio:" in line and not info["has_audio"]:
                info["has_audio"] = True
                m_ac = re.search(r"Audio:\s*([a-zA-Z0-9_\-]+)", line)
                m_sr = re.search(r",\s*(\d+)\s*Hz", line)
                info["audio_codec"] = m_ac.group(1) if m_ac else None
                info["sample_rate"] = int(m_sr.group(1)) if m_sr else None
                info["channels"] = 2 if "stereo" in line else (1 if "mono" in line else None)

    if measure_loudness and info["has_audio"] and ffmpeg:
        proc = subprocess.run(
            [ffmpeg, "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        m_i = re.findall(r"I:\s*(-?\d+(?:\.\d+)?)\s*LUFS", proc.stderr)
        m_tp = re.findall(r"Peak:\s*(-?\d+(?:\.\d+)?)\s*dBFS", proc.stderr)
        if m_i:
            info["integrated_lufs"] = float(m_i[-1])
        if m_tp:
            info["true_peak_dbtp"] = float(m_tp[-1])

    return info


def compile_seedance_prompt(scene: dict[str, Any], index: int) -> str:
    """Compiles the 6-part Seedance 2.0/2.5 structured cinematic prompt."""
    if scene.get("compiled_prompt_override"):
        return str(scene["compiled_prompt_override"]).strip()
    dur = int(scene.get("duration_sec", 5) or 5)
    timeline = scene.get("timeline") or (f"[0-{dur}s] Shot {index}" if dur > 0 else f"Shot {index}")
    subject = str(scene.get("subject") or "Primary subject").strip()
    action = str(scene.get("action") or "moves naturally with coherent physics").strip()
    environment = str(scene.get("environment") or "cinematic environment").strip()
    camera = str(scene.get("camera_movement") or "Slow push-in at eye level").strip()
    aesthetics = str(
        scene.get("aesthetics")
        or "Cinematic lighting, rich material micro-textures, clean frame, no embedded text, no watermark"
    ).strip()

    frame_prefix = ""
    if scene.get("first_frame") and scene.get("last_frame"):
        frame_prefix = "<Image 1> is the first frame, and <Image 2> is the last frame. Smoothly transition between them. "
    elif scene.get("first_frame"):
        frame_prefix = "Starting from <Image 1> as the first frame, "
    elif scene.get("last_frame"):
        frame_prefix = "Converging smoothly into <Image 1> as the last frame, "

    parts = [
        f"{timeline}: {frame_prefix}{subject} {action}.",
        f"Environment: {environment}.",
        f"Camera: {camera}.",
        f"Style: {aesthetics}.",
    ]
    return " ".join(p.replace("..", ".") for p in parts)


def get_ark_api_key() -> str | None:
    for k in ("ARK_API_KEY", "BYTEPLUS_API_KEY", "DREAMINA_ARK_API_KEY"):
        v = os.environ.get(k, "").strip()
        if v:
            return v
    return None


def resolve_isolated_canvas_skill_root() -> Path:
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local")))
        return (base / "dreamina-canvas" / "skills").resolve()
    return (Path.home() / ".local" / "share" / "dreamina-canvas" / "skills").resolve()


def find_dreamina_canvas_binary() -> str | None:
    exe = "dreamina-canvas.exe" if sys.platform == "win32" else "dreamina-canvas"
    found = shutil.which("dreamina-canvas") or shutil.which(exe)
    if found:
        return found
    for cand in (
        Path.home() / ".local" / "bin" / exe,
        Path.home() / "bin" / exe,
    ):
        if cand.is_file():
            return str(cand)
    return None


def _inspect_token_file_safe(path: Path, required_keys: tuple[str, ...]) -> dict[str, Any]:
    """Checks token JSON validity without ever returning secret values."""
    if not path.is_file():
        return {"exists": False, "valid": False, "mtime": None}
    try:
        obj = json.loads(path.read_text(encoding="utf-8"))
        valid = isinstance(obj, dict) and any(bool(obj.get(k)) for k in required_keys)
        mtime = datetime.fromtimestamp(path.stat().st_mtime).isoformat(timespec="seconds")
        return {"exists": True, "valid": valid, "mtime": mtime}
    except Exception:
        return {"exists": True, "valid": False, "mtime": None}


def inspect_official_mcp_status(probe_remote: bool = False) -> dict[str, Any]:
    plugin_root = skill_dir().parent.parent
    mcp_cfg_path = plugin_root / "mcp_config.json"
    mcp_config_valid = False
    configured_url = None
    if mcp_cfg_path.is_file():
        try:
            cfg = json.loads(mcp_cfg_path.read_text(encoding="utf-8"))
            srv = (cfg.get("mcpServers") or {}).get("dreamina") or {}
            args = srv.get("args") or []
            if srv.get("url") == DREAMINA_MCP_URL:
                mcp_config_valid = True
                configured_url = srv.get("url")
            elif isinstance(args, list) and DREAMINA_MCP_URL in args:
                mcp_config_valid = True
                configured_url = DREAMINA_MCP_URL
        except Exception:
            mcp_config_valid = False

    npx_bin = shutil.which("npx.cmd") or shutil.which("npx")
    agy_cfg_path = Path.home() / ".gemini" / "config" / "config.json"
    plugin_enabled = False
    if agy_cfg_path.is_file():
        try:
            ac = json.loads(agy_cfg_path.read_text(encoding="utf-8"))
            entry = (ac.get("plugins") or {}).get("dreamina-plugin")
            if isinstance(entry, dict) and "enabled" in entry:
                plugin_enabled = bool(entry["enabled"])
        except Exception:
            pass

    auth_dir = Path.home() / ".mcp-auth" / "mcp-remote-v1"
    tokens_path = auth_dir / f"{DREAMINA_MCP_URL_HASH}_tokens.json"
    client_path = auth_dir / f"{DREAMINA_MCP_URL_HASH}_client_info.json"
    tok_state = _inspect_token_file_safe(tokens_path, ("access_token", "refresh_token"))
    cli_state = _inspect_token_file_safe(client_path, ("client_id",))

    remote_probe = None
    if probe_remote:
        try:
            req = urllib.request.Request(DREAMINA_MCP_METADATA_URL, headers={"User-Agent": "dreamina-studio/2.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                meta = json.loads(resp.read().decode("utf-8", errors="replace"))
                remote_probe = {
                    "reachable": resp.status == 200,
                    "resource": meta.get("resource"),
                    "authorization_servers": meta.get("authorization_servers"),
                    "scopes_supported": meta.get("scopes_supported"),
                }
        except Exception as exc:
            remote_probe = {"reachable": False, "error": str(exc)}

    return {
        "endpoint_url": DREAMINA_MCP_URL,
        "url_hash": DREAMINA_MCP_URL_HASH,
        "mcp_config_path": str(mcp_cfg_path),
        "mcp_config_valid": mcp_config_valid,
        "configured_url": configured_url,
        "npx_executable": npx_bin,
        "plugin_enabled": plugin_enabled,
        "tokens_file": str(tokens_path),
        "authenticated": bool(tok_state["valid"]),
        "token_mtime": tok_state["mtime"],
        "client_registered": bool(cli_state["valid"]),
        "remote_probe": remote_probe,
    }


def inspect_official_canvas_cli(skip_live: bool = False) -> dict[str, Any]:
    bin_path = find_dreamina_canvas_binary()
    iso_skill_md = resolve_isolated_canvas_skill_root() / "dreamina-canvas-cli" / "SKILL.md"
    result: dict[str, Any] = {
        "installed": bool(bin_path),
        "executable": bin_path,
        "isolated_skill_md": str(iso_skill_md),
        "isolated_skill_present": iso_skill_md.is_file(),
        "version": None,
        "logged_in": False,
        "auth_mode": None,
        "profile": None,
    }
    if bin_path and not skip_live:
        try:
            proc = subprocess.run(
                [bin_path, "auth", "status", "--format", "json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=8,
            )
            if proc.stdout.strip():
                payload = json.loads(proc.stdout.strip())
                data = payload.get("data") or {}
                result["version"] = data.get("version")
                result["logged_in"] = bool(data.get("loggedIn"))
                result["auth_mode"] = data.get("authMode")
                result["profile"] = data.get("profile")
        except Exception as exc:
            result["live_error"] = str(exc)
    return result


def cmd_cli_install(args: argparse.Namespace) -> int:
    install_dir = Path(args.install_dir).expanduser().resolve() if args.install_dir else (Path.home() / ".local" / "bin").resolve()
    skill_root = Path(args.skill_dir).expanduser().resolve() if args.skill_dir else resolve_isolated_canvas_skill_root()
    installer_url = DREAMINA_CANVAS_INSTALL_PS1 if sys.platform == "win32" else DREAMINA_CANVAS_INSTALL_SH

    if args.dry_run:
        print(
            json.dumps(
                {
                    "ok": True,
                    "dry_run": True,
                    "platform": sys.platform,
                    "installer_url": installer_url,
                    "install_dir": str(install_dir),
                    "isolated_skill_dir": str(skill_root),
                    "skip_path_mutation": True,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    install_dir.mkdir(parents=True, exist_ok=True)
    skill_root.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env["DREAMINA_CANVAS_INSTALL_DIR"] = str(install_dir)
    env["DREAMINA_CANVAS_SKILL_DIR"] = str(skill_root)
    env["DREAMINA_CANVAS_SKIP_PATH"] = "1"

    req = urllib.request.Request(installer_url, headers={"User-Agent": "dreamina-studio/2.0"})
    script_text = urllib.request.urlopen(req, timeout=20).read().decode("utf-8")

    with tempfile.TemporaryDirectory() as tmp:
        if sys.platform == "win32":
            script_file = Path(tmp) / "install_dreamina_canvas.ps1"
            script_file.write_text(script_text, encoding="utf-8")
            cmd = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script_file)]
        else:
            script_file = Path(tmp) / "install_dreamina_canvas.sh"
            script_file.write_text(script_text, encoding="utf-8")
            cmd = ["bash", str(script_file)]
        proc = subprocess.run(cmd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
        if proc.returncode != 0:
            raise RuntimeError(f"dreamina-canvas installer failed (rc={proc.returncode}): {proc.stderr or proc.stdout}")

    cli_state = inspect_official_canvas_cli(skip_live=False)
    print(
        json.dumps(
            {
                "ok": bool(cli_state["installed"]),
                "installer_url": installer_url,
                "canvas_cli": cli_state,
                "next_step": "Run `dreamina-canvas auth login --format json` and then `dreamina-canvas auth wait --device-code <deviceCode> --timeout 5m --format json`."
                if not cli_state["logged_in"]
                else "Ready for immediate use.",
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if cli_state["installed"] else 1


def cmd_doctor(args: argparse.Namespace) -> int:
    ws_root = resolve_workspace_root(args.workspace_root)
    dl_dir = resolve_downloads_dir(args.downloads_dir)
    ffmpeg_bin = find_media_binary("ffmpeg")
    ffprobe_bin = find_media_binary("ffprobe")
    chrome_bin = find_chrome_executable()
    cdp = inspect_devtools_port()
    ark_key_set = bool(get_ark_api_key())
    official_mcp = inspect_official_mcp_status(probe_remote=bool(getattr(args, "probe_remote", False)))
    official_cli = inspect_official_canvas_cli(skip_live=bool(getattr(args, "skip_live_cli", False)))
    banana_cli = Path.home() / ".local" / "bin" / "banana_image.py"
    if not banana_cli.is_file():
        banana_cli = ws_root / ".agents" / "scripts" / "banana_image.py"

    if official_mcp["plugin_enabled"] and official_mcp["authenticated"]:
        recommended_engine = "official_mcp"
    elif official_cli["installed"] and official_cli["logged_in"]:
        recommended_engine = "official_canvas_cli"
    elif official_mcp["mcp_config_valid"] and official_mcp["npx_executable"] and official_mcp["plugin_enabled"]:
        recommended_engine = "official_mcp_pending_auth"
    elif ark_key_set:
        recommended_engine = "modelark_api"
    elif cdp["devtools_ready"]:
        recommended_engine = "agy_browser"
    else:
        recommended_engine = "official_mcp_or_cli_setup"

    hints: list[str] = []
    if not official_mcp["plugin_enabled"]:
        hints.append("Enable Dreamina official MCP when needed: `agy plugin enable dreamina-plugin` (auto-disables on /pc-env-sync).")
    if not official_mcp["authenticated"]:
        hints.append(
            f"Official MCP OAuth not completed yet ({DREAMINA_MCP_URL}); enable dreamina-plugin and approve browser sign-in at https://dreamina.capcut.com/ai-tool/mcp-auth"
        )
    if not official_cli["installed"]:
        hints.append("Install official dreamina-canvas CLI into ~/.local/bin with isolated skills: `python dreamina_studio.py cli-install`")
    elif not official_cli["logged_in"]:
        hints.append("Authenticate official CLI: `dreamina-canvas auth login` (then `dreamina-canvas auth wait --device-code <deviceCode> --timeout 5m --format json`).")
    if not ffmpeg_bin:
        hints.append("FFmpeg not found; install FFmpeg for CFR/ProRes mastering and visual QA audit boards.")

    report = {
        "ok": bool(ffmpeg_bin),
        "platform": sys.platform,
        "workspace_root": str(ws_root),
        "downloads_dir": str(dl_dir),
        "downloads_dir_exists": dl_dir.is_dir(),
        "ffmpeg": ffmpeg_bin,
        "ffprobe": ffprobe_bin,
        "official_mcp": official_mcp,
        "official_canvas_cli": official_cli,
        "chrome_executable": chrome_bin,
        "chrome_devtools": cdp,
        "modelark_api_key_configured": ark_key_set,
        "modelark_base_url": os.environ.get("ARK_BASE_URL", DEFAULT_ARK_BASE_URL),
        "banana_keyframe_cli_available": banana_cli.is_file(),
        "dreamina_home_url": DREAMINA_HOME_URL,
        "dreamina_mcp_install_url": DREAMINA_MCP_INSTALL_URL,
        "recommended_engine": recommended_engine,
        "action_hints": hints,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


def cmd_open_browser(args: argparse.Namespace) -> int:
    url = args.url or DREAMINA_HOME_URL
    chrome = find_chrome_executable()
    if args.dry_run:
        print(json.dumps({"ok": True, "dry_run": True, "chrome": chrome, "url": url}, ensure_ascii=False, indent=2))
        return 0
    if chrome:
        subprocess.Popen([chrome, url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        import webbrowser

        webbrowser.open(url)
    print(
        json.dumps(
            {
                "ok": True,
                "launched": chrome or "system_default_browser",
                "url": url,
                "next_step": "Ensure you are signed in to Dreamina and enable chrome://inspect/#remote-debugging before invoking the AGY browser subagent.",
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def cmd_plan(args: argparse.Namespace) -> int:
    presets_doc = load_presets()
    presets = presets_doc.get("presets", {})
    if args.preset not in presets:
        raise ValueError(f"Unknown preset '{args.preset}'. Available: {', '.join(sorted(presets))}")
    p = presets[args.preset]
    ws_root = resolve_workspace_root(args.workspace_root)
    project_slug = slugify(args.project or args.title)
    project_dir = resolve_project_dir(project_slug, args.genre, ws_root, args.out_dir)
    project_dir.mkdir(parents=True, exist_ok=True)

    num_scenes = max(1, int(args.scenes))
    clip_dur = int(args.duration if args.duration is not None else p.get("clip_duration_sec", 5))
    aspect = args.aspect_ratio or p.get("aspect_ratio", "16:9")
    if args.first_frame or args.last_frame:
        aspect = "adaptive"

    theme_text = (args.theme or args.title).strip()
    scenes: list[dict[str, Any]] = []
    for idx in range(1, num_scenes + 1):
        sc: dict[str, Any] = {
            "scene_id": f"S{idx:02d}",
            "tool_mode": p.get("tool_mode", "video"),
            "duration_sec": clip_dur,
            "timeline": f"[0-{clip_dur}s] Shot {idx}" if clip_dur > 0 else f"Frame {idx}",
            "subject": f"{theme_text} (@Image 1)" if (args.ref_image or args.first_frame) else theme_text,
            "action": f"executes phase {idx} motion smoothly with natural physical momentum",
            "environment": f"cinematic setting matching '{theme_text}'",
            "camera_movement": p.get("camera_default", "Slow push-in at eye level"),
            "aesthetics": f"{p.get('aesthetics_default', 'Cinematic lighting')}, clean frame, no embedded text",
            "first_frame": args.first_frame if idx == 1 and args.first_frame else None,
            "last_frame": args.last_frame if idx == num_scenes and args.last_frame else None,
            "reference_images": list(args.ref_image or []),
            "lipsync_audio": args.audio if p.get("tool_mode") == "avatar_lipsync" else None,
            "return_last_frame": True if num_scenes > 1 and idx < num_scenes else False,
        }
        sc["compiled_prompt"] = compile_seedance_prompt(sc, idx)
        scenes.append(sc)

    spec: dict[str, Any] = {
        "schema_version": 1,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "project": project_slug,
        "title": args.title,
        "theme": theme_text,
        "genre": args.genre,
        "preset": args.preset,
        "engine_preference": args.engine,
        "web_model_hint": p.get("web_model_hint", "Video 3.0 Pro / Seedance 2.5"),
        "api_model": args.api_model or p.get("api_model", "dreamina-seedance-2-5-260628"),
        "aspect_ratio": aspect,
        "resolution": args.resolution or p.get("resolution", "1080p"),
        "target_fps": int(args.fps or p.get("target_fps", 24)),
        "nle_codec": p.get("nle_codec", "h264"),
        "target_lufs": float(p.get("target_lufs", -14.0)),
        "scenes": scenes,
    }

    out_path = Path(args.out).expanduser().resolve() if args.out else (project_dir / "dreamina_spec.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "ok": True,
                "spec_path": str(out_path),
                "project_dir": str(project_dir),
                "scenes_count": len(scenes),
                "aspect_ratio": aspect,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def validate_spec_dict(spec: dict[str, Any], base_dir: Path) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []

    scenes = spec.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        errors.append("`scenes` must be a non-empty list.")
        return {"ok": False, "errors": errors, "warnings": warnings}

    aspect = str(spec.get("aspect_ratio") or "16:9")
    valid_ratios = {"16:9", "9:16", "1:1", "4:3", "3:4", "21:9", "adaptive"}
    if aspect not in valid_ratios:
        errors.append(f"Invalid aspect_ratio '{aspect}'. Allowed: {sorted(valid_ratios)}")

    for i, sc in enumerate(scenes, start=1):
        sid = sc.get("scene_id") or f"S{i:02d}"
        mode = str(sc.get("tool_mode") or "video")
        dur = int(sc.get("duration_sec", 5) or 0)
        if mode != "image" and not (1 <= dur <= 30):
            errors.append(f"{sid}: duration_sec ({dur}) must be between 1 and 30 seconds for video modes.")

        ff = sc.get("first_frame")
        lf = sc.get("last_frame")
        if (ff or lf) and aspect != "adaptive":
            warnings.append(
                f"{sid}: first_frame/last_frame is set while aspect_ratio='{aspect}'; Dreamina/Seedance locks ratio to 'adaptive' matching the input frame dimensions."
            )
        for label, fpath in (("first_frame", ff), ("last_frame", lf), ("lipsync_audio", sc.get("lipsync_audio"))):
            if fpath and not str(fpath).startswith(("http://", "https://")):
                p = Path(fpath) if Path(fpath).is_absolute() else (base_dir / fpath)
                if not p.is_file():
                    warnings.append(f"{sid}: {label} file does not exist yet: {p}")

        refs = sc.get("reference_images") or []
        if len(refs) > 30:
            errors.append(f"{sid}: Seedance supports at most 30 reference_images (got {len(refs)}).")
        for rf in refs:
            if rf and not str(rf).startswith(("http://", "https://")):
                rp = Path(rf) if Path(rf).is_absolute() else (base_dir / rf)
                if not rp.is_file():
                    warnings.append(f"{sid}: reference_image does not exist yet: {rp}")

        cam = str(sc.get("camera_movement") or "")
        if re.search(r"\b(?:360|270|180)\s*(?:deg|degree|°)", cam, re.I):
            warnings.append(f"{sid}: camera orbit >=180 deg risks subject deformation unless side reference frames are bound.")
        if re.search(r"\bdynamic\s+camera\b", cam, re.I):
            warnings.append(f"{sid}: avoid vague 'dynamic camera'; use measurable film verbs (e.g., 'Slow push-in over 5s').")

        prompt = str(sc.get("compiled_prompt") or "")
        if re.search(r"(?:テロップ|字幕|タイトル文字|ロゴ文字).*?(?:表示|入れ|描)", prompt):
            warnings.append(
                f"{sid}: detected embedded Japanese text instruction in video prompt; generate clean video without text and overlay typography in DaVinci/Premiere/AE."
            )

    return {"ok": len(errors) == 0, "errors": errors, "warnings": warnings, "scenes_checked": len(scenes)}


def cmd_validate(args: argparse.Namespace) -> int:
    spec_path = Path(args.spec).expanduser().resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    res = validate_spec_dict(spec, spec_path.parent)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["ok"] else 1


def snapshot_downloads(dl_dir: Path) -> dict[str, dict[str, float]]:
    snap: dict[str, dict[str, float]] = {}
    if not dl_dir.is_dir():
        return snap
    allowed = VIDEO_EXTENSIONS + IMAGE_EXTENSIONS + ARCHIVE_EXTENSIONS
    for entry in dl_dir.iterdir():
        if not entry.is_file():
            continue
        low = entry.name.lower()
        if any(low.endswith(s) for s in TEMP_DOWNLOAD_SUFFIXES):
            continue
        if low.endswith(allowed):
            try:
                st = entry.stat()
                snap[entry.name] = {"size": float(st.st_size), "mtime": float(st.st_mtime)}
            except OSError:
                continue
    return snap


def cmd_prep(args: argparse.Namespace) -> int:
    spec_path = Path(args.spec).expanduser().resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    val = validate_spec_dict(spec, spec_path.parent)
    if not val["ok"]:
        print(json.dumps(val, ensure_ascii=False, indent=2))
        return 1

    ws_root = resolve_workspace_root(args.workspace_root)
    project_name = slugify(args.project or spec.get("project") or spec.get("title"))
    genre = args.genre or spec.get("genre", "davinci")
    project_dir = resolve_project_dir(project_name, genre, ws_root, args.out_dir)
    project_dir.mkdir(parents=True, exist_ok=True)
    (project_dir / "keyframes").mkdir(exist_ok=True)

    dl_dir = resolve_downloads_dir(args.downloads_dir)
    session_path = project_dir / "dreamina_session.json"
    existing_hashes: list[str] = []
    if session_path.is_file() and not args.force:
        try:
            old_s = json.loads(session_path.read_text(encoding="utf-8"))
            existing_hashes = list(old_s.get("ingested_hashes", []))
        except Exception:
            existing_hashes = []

    session = {
        "schema_version": 1,
        "project": project_name,
        "genre": genre,
        "spec_path": str(spec_path),
        "downloads_dir": str(dl_dir),
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "created_epoch": time.time(),
        "baseline_files": snapshot_downloads(dl_dir),
        "ingested_hashes": existing_hashes,
    }
    session_path.write_text(json.dumps(session, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Refresh compiled prompts
    for idx, sc in enumerate(spec.get("scenes", []), start=1):
        sc["compiled_prompt"] = compile_seedance_prompt(sc, idx)
    spec_path.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    lines = [
        f"# Dreamina AGY `browser` Subagent Brief — {spec.get('title', project_name)}",
        "",
        "## Mandatory Safety & Credit Governance (STRICT)",
        f"1. Navigate to `{DREAMINA_HOME_URL}`.",
        "2. **HUMAN-IN-THE-LOOP GATE**: If a login screen or ANY CAPTCHA / anti-bot puzzle appears, **STOP IMMEDIATELY** and ask the user to complete it in the visible browser. NEVER attempt to solve or bypass CAPTCHAs.",
        "3. **2-STAGE CREDIT PROTECTION**:",
        "   - **Stage 1 (Draft)**: Generate standard preview first and report preview readiness / thumbnail.",
        "   - **Stage 2 (Export)**: Only click `HD Upscale` / `Interpolate` / `Download` on user-approved takes (or immediately if user pre-authorized direct download for all scenes).",
        "",
        "## Global Generation Settings",
        f"- **Target Model**: `{spec.get('web_model_hint', 'Video 3.0 Pro / Seedance 2.5')}`",
        f"- **Aspect Ratio**: `{spec.get('aspect_ratio', '16:9')}`",
        f"- **Resolution**: `{spec.get('resolution', '1080p')}`",
        f"- **Target NLE FPS**: `{spec.get('target_fps', 24)} fps`",
        "",
        "## Scene-by-Scene Execution Plan",
    ]
    for idx, sc in enumerate(spec.get("scenes", []), start=1):
        sid = sc.get("scene_id", f"S{idx:02d}")
        lines.extend(
            [
                f"### {sid} (`{sc.get('tool_mode', 'video')}` / `{sc.get('duration_sec', 5)}s`)",
                f"- **First Frame**: `{sc.get('first_frame') or '(none)'}`",
                f"- **Last Frame**: `{sc.get('last_frame') or '(none)'}`",
                f"- **Reference Images**: `{', '.join(sc.get('reference_images') or []) or '(none)'}`",
                f"- **Lip-Sync Audio**: `{sc.get('lipsync_audio') or '(none)'}`",
                "- **Prompt to Paste**:",
                "```text",
                sc["compiled_prompt"],
                "```",
                "",
            ]
        )

    lines.extend(
        [
            "## Optional Pre-Keyframe Command (Nano Banana 3 Master Density)",
            "```powershell",
            f'python ~/.local/bin/banana_image.py --prompt "{spec.get("theme", spec.get("title"))}" --no-embedded-text --out "{(project_dir / "keyframes" / "S01_first.png").as_posix()}"',
            "```",
        ]
    )

    brief_path = project_dir / "dreamina_agent_brief.md"
    brief_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    cdp = inspect_devtools_port()
    print(
        json.dumps(
            {
                "ok": True,
                "brief_path": str(brief_path),
                "session_path": str(session_path),
                "baseline_downloads_count": len(session["baseline_files"]),
                "devtools_ready": cdp["devtools_ready"],
                "warnings": val["warnings"],
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def encode_image_url_or_data_uri(path_or_url: str, base_dir: Path, mask_for_dry_run: bool = False) -> str:
    s = str(path_or_url).strip()
    if s.startswith(("http://", "https://", "data:")):
        return s
    p = Path(s) if Path(s).is_absolute() else (base_dir / s)
    if not p.is_file():
        if mask_for_dry_run:
            return f"<missing-local-file:{p}>"
        raise FileNotFoundError(f"Reference frame not found for API upload: {p}")
    mime = mimetypes.guess_type(p.name)[0] or "image/png"
    raw = p.read_bytes()
    if mask_for_dry_run:
        return f"data:{mime};base64,<{len(raw)}_bytes_from_{p.name}>"
    b64 = base64.b64encode(raw).decode("ascii")
    return f"data:{mime};base64,{b64}"


def build_modelark_payload(spec: dict[str, Any], scene: dict[str, Any], base_dir: Path, dry_run: bool) -> tuple[str, dict[str, Any]]:
    base_url = os.environ.get("ARK_BASE_URL", DEFAULT_ARK_BASE_URL).rstrip("/")
    mode = str(scene.get("tool_mode") or "video")
    model = str(scene.get("api_model") or spec.get("api_model") or "dreamina-seedance-2-5-260628")
    prompt = str(scene.get("compiled_prompt") or compile_seedance_prompt(scene, 1))

    if mode == "image":
        endpoint = f"{base_url}/images/generations"
        payload: dict[str, Any] = {
            "model": model,
            "prompt": prompt,
            "response_format": "url",
            "size": "2K" if str(spec.get("resolution", "")).upper() in ("2K", "4K") else "1920x1080",
        }
        return endpoint, payload

    endpoint = f"{base_url}/contents/generations/tasks"
    content: list[dict[str, Any]] = [{"type": "text", "text": prompt}]
    if scene.get("first_frame"):
        content.append(
            {
                "type": "image_url",
                "image_url": {"url": encode_image_url_or_data_uri(scene["first_frame"], base_dir, dry_run)},
                "role": "first_frame",
            }
        )
    if scene.get("last_frame"):
        content.append(
            {
                "type": "image_url",
                "image_url": {"url": encode_image_url_or_data_uri(scene["last_frame"], base_dir, dry_run)},
                "role": "last_frame",
            }
        )
    for rf in scene.get("reference_images") or []:
        content.append(
            {
                "type": "image_url",
                "image_url": {"url": encode_image_url_or_data_uri(rf, base_dir, dry_run)},
                "role": "reference_image",
            }
        )

    ratio = "adaptive" if (scene.get("first_frame") or scene.get("last_frame")) else str(spec.get("aspect_ratio", "16:9"))
    res_raw = str(spec.get("resolution", "1080p")).lower()
    resolution = res_raw if res_raw in ("480p", "720p", "1080p") else "1080p"
    payload = {
        "model": model,
        "content": content,
        "ratio": ratio,
        "resolution": resolution,
        "duration": int(scene.get("duration_sec", 5) or 5),
        "return_last_frame": bool(scene.get("return_last_frame", False)),
    }
    return endpoint, payload


def ark_http_json(method: str, url: str, api_key: str, body: dict[str, Any] | None = None) -> dict[str, Any]:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "User-Agent": "AGY-Dreamina-Studio/1.0",
    }
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req, timeout=45) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def cmd_api_run(args: argparse.Namespace) -> int:
    spec_path = Path(args.spec).expanduser().resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    ws_root = resolve_workspace_root(args.workspace_root)
    project_name = slugify(args.project or spec.get("project") or spec.get("title"))
    genre = args.genre or spec.get("genre", "davinci")
    project_dir = resolve_project_dir(project_name, genre, ws_root, args.out_dir)

    requests_preview = []
    for sc in spec.get("scenes", []):
        ep, pl = build_modelark_payload(spec, sc, spec_path.parent, dry_run=args.dry_run)
        requests_preview.append({"scene_id": sc.get("scene_id"), "endpoint": ep, "payload": pl})

    if args.dry_run:
        print(
            json.dumps(
                {
                    "ok": True,
                    "dry_run": True,
                    "api_key_configured": bool(get_ark_api_key()),
                    "requests": requests_preview,
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    api_key = get_ark_api_key()
    if not api_key:
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": "ARK_API_KEY (BytePlus ModelArk official API key) is not set. Use AGY `browser` engine via `prep` or export ARK_API_KEY.",
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1

    raw_dir = project_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    base_url = os.environ.get("ARK_BASE_URL", DEFAULT_ARK_BASE_URL).rstrip("/")
    downloaded: list[str] = []

    for item, sc in zip(requests_preview, spec.get("scenes", [])):
        sid = sc.get("scene_id", "S01")
        ep = item["endpoint"]
        pl = item["payload"]
        resp = ark_http_json("POST", ep, api_key, pl)
        if ep.endswith("/images/generations"):
            img_list = resp.get("data") or []
            if img_list and img_list[0].get("url"):
                dst = raw_dir / f"{sid}_seedream.png"
                urllib.request.urlretrieve(img_list[0]["url"], str(dst))
                downloaded.append(str(dst))
            continue

        task_id = resp.get("id") or (resp.get("data") or {}).get("id")
        if not task_id:
            raise RuntimeError(f"ModelArk did not return a task id for {sid}: {resp}")

        status_url = f"{base_url}/contents/generations/tasks/{urllib.parse.quote(str(task_id))}"
        deadline = time.time() + float(args.timeout_sec)
        while time.time() < deadline:
            st_resp = ark_http_json("GET", status_url, api_key)
            status = str(st_resp.get("status") or (st_resp.get("data") or {}).get("status") or "").lower()
            if status == "succeeded":
                content_obj = st_resp.get("content") or (st_resp.get("data") or {}).get("content") or {}
                video_url = content_obj.get("video_url") if isinstance(content_obj, dict) else None
                if not video_url:
                    raise RuntimeError(f"Task {task_id} succeeded without video_url")
                dst = raw_dir / f"{sid}_seedance.mp4"
                urllib.request.urlretrieve(video_url, str(dst))
                downloaded.append(str(dst))
                break
            if status in ("failed", "canceled", "cancelled"):
                raise RuntimeError(f"ModelArk task {task_id} {status}: {st_resp.get('error')}")
            time.sleep(float(args.poll_interval))
        else:
            raise TimeoutError(f"ModelArk task {task_id} timed out after {args.timeout_sec}s")

    print(json.dumps({"ok": True, "downloaded": downloaded, "raw_dir": str(raw_dir)}, ensure_ascii=False, indent=2))
    return 0


def find_new_media_downloads(dl_dir: Path, session: dict[str, Any]) -> list[Path]:
    baseline: dict[str, dict[str, float]] = session.get("baseline_files", {})
    created_epoch = float(session.get("created_epoch", 0.0))
    allowed = VIDEO_EXTENSIONS + IMAGE_EXTENSIONS + ARCHIVE_EXTENSIONS
    found: list[tuple[float, Path]] = []
    if not dl_dir.is_dir():
        return []
    for entry in dl_dir.iterdir():
        if not entry.is_file():
            continue
        low = entry.name.lower()
        if any(low.endswith(s) for s in TEMP_DOWNLOAD_SUFFIXES):
            continue
        if not low.endswith(allowed):
            continue
        try:
            st = entry.stat()
        except OSError:
            continue
        prev = baseline.get(entry.name)
        if prev is None:
            if st.st_mtime >= created_epoch - 2.0:
                found.append((st.st_mtime, entry))
        elif st.st_size != prev.get("size") or st.st_mtime > float(prev.get("mtime", 0.0)) + 0.5:
            found.append((st.st_mtime, entry))
    found.sort(key=lambda x: x[0])
    return [p for _, p in found]


def master_video_for_nle(
    input_video: Path,
    output_dir: Path,
    stem_name: str,
    codec: str = "h264",
    target_fps: int = 24,
    target_lufs: float = -14.0,
) -> dict[str, Any]:
    ffmpeg = find_media_binary("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg is required for NLE video mastering.")
    output_dir.mkdir(parents=True, exist_ok=True)
    meta = probe_media_file(input_video, measure_loudness=False)

    is_prores = codec.lower() == "prores"
    out_path = output_dir / f"{stem_name}_master_{target_fps}fps{'.mov' if is_prores else '.mp4'}"

    # Force even dimensions & constant frame rate (CFR) for DaVinci Resolve / Premiere stability
    vf_chain = f"fps={target_fps},scale=trunc(iw/2)*2:trunc(ih/2)*2,format={'yuv422p10le' if is_prores else 'yuv420p'}"

    cmd = [ffmpeg, "-y", "-hide_banner"]
    if meta["has_audio"]:
        cmd.extend(["-i", str(input_video)])
        af_chain = f"loudnorm=I={target_lufs}:TP=-1.5:LRA=11,aresample=48000"
        cmd.extend(["-vf", vf_chain, "-af", af_chain])
    else:
        # Inject clean 48kHz stereo silence matching exact video duration so NLE timelines never break on missing audio tracks
        dur = max(0.5, float(meta["duration_sec"] or 5.0))
        cmd.extend(
            [
                "-i",
                str(input_video),
                "-f",
                "lavfi",
                "-t",
                f"{dur:.3f}",
                "-i",
                "anullsrc=channel_layout=stereo:sample_rate=48000",
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-vf",
                vf_chain,
                "-shortest",
            ]
        )

    if is_prores:
        cmd.extend(["-c:v", "prores_ks", "-profile:v", "3", "-c:a", "pcm_s24le", "-ar", "48000", "-ac", "2"])
    else:
        cmd.extend(
            [
                "-c:v",
                "libx264",
                "-preset",
                "medium",
                "-crf",
                "16",
                "-movflags",
                "+faststart",
                "-c:a",
                "aac",
                "-b:a",
                "256k",
                "-ar",
                "48000",
                "-ac",
                "2",
            ]
        )
    cmd.append(str(out_path))
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"FFmpeg NLE mastering failed for {input_video.name}: {proc.stderr[-500:]}")

    out_meta = probe_media_file(out_path, measure_loudness=meta["has_audio"])
    return {
        "source": str(input_video),
        "master_path": str(out_path),
        "codec": codec,
        "injected_silent_48khz_track": not meta["has_audio"],
        "probe": out_meta,
    }


def generate_visual_audit_board(media_path: Path, out_png: Path, out_json: Path) -> dict[str, Any]:
    ffmpeg = find_media_binary("ffmpeg")
    if not ffmpeg:
        raise RuntimeError("FFmpeg is required to generate dreamina_audit_board.png")
    out_png.parent.mkdir(parents=True, exist_ok=True)
    meta = probe_media_file(media_path, measure_loudness=True)

    is_image = media_path.suffix.lower() in IMAGE_EXTENSIONS or (meta["has_video"] and (meta["duration_sec"] or 0) == 0)
    if is_image:
        vf = "scale='min(1280,iw)':-2"
    else:
        dur = max(0.4, float(meta["duration_sec"] or 4.0))
        sample_fps = 6.0 / dur
        vf = f"fps={sample_fps:.4f},scale=420:-2,tile=3x2:padding=6:margin=6:color=black"

    cmd = [ffmpeg, "-y", "-hide_banner", "-i", str(media_path), "-frames:v", "1", "-vf", vf, str(out_png)]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0 or not out_png.is_file():
        raise RuntimeError(f"Failed to render visual audit board: {proc.stderr[-400:]}")

    # Strictly enforce < 1.5 MiB guardrail for org_guard.js read_file compatibility
    if out_png.stat().st_size > MAX_QA_IMAGE_BYTES:
        shrunk = out_png.with_name(out_png.stem + "_compact.png")
        subprocess.run(
            [ffmpeg, "-y", "-hide_banner", "-i", str(out_png), "-vf", "scale=960:-2", str(shrunk)],
            capture_output=True,
            check=True,
        )
        shutil.move(str(shrunk), str(out_png))

    warnings: list[str] = []
    if not is_image and (meta["duration_sec"] or 0) <= 0.1:
        warnings.append("Video duration is <= 0.1s; check for corrupt download.")
    if not meta["width"] or not meta["height"]:
        warnings.append("Could not verify pixel dimensions.")

    report = {
        "ok": len(warnings) == 0,
        "media_path": str(media_path),
        "audit_board_png": str(out_png),
        "audit_board_bytes": out_png.stat().st_size,
        "within_1_5_mib_guard": out_png.stat().st_size <= MAX_QA_IMAGE_BYTES,
        "probe": meta,
        "warnings": warnings,
    }
    out_json.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return report


def cmd_ingest(args: argparse.Namespace) -> int:
    spec_path = Path(args.spec).expanduser().resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    ws_root = resolve_workspace_root(args.workspace_root)
    project_name = slugify(args.project or spec.get("project") or spec.get("title"))
    genre = args.genre or spec.get("genre", "davinci")
    project_dir = resolve_project_dir(project_name, genre, ws_root, args.out_dir)
    raw_dir = project_dir / "raw"
    masters_dir = project_dir / "masters"
    raw_dir.mkdir(parents=True, exist_ok=True)

    session_path = project_dir / "dreamina_session.json"
    session = (
        json.loads(session_path.read_text(encoding="utf-8"))
        if session_path.is_file()
        else {"baseline_files": {}, "created_epoch": 0.0, "ingested_hashes": []}
    )
    ingested_hashes: set[str] = set(session.get("ingested_hashes", []))

    candidates: list[Path] = []
    for item in args.input or []:
        p = Path(item).expanduser().resolve()
        if not p.is_file():
            raise FileNotFoundError(f"Input file not found: {p}")
        candidates.append(p)
    if args.from_downloads:
        dl_dir = resolve_downloads_dir(args.downloads_dir or session.get("downloads_dir"))
        candidates.extend(find_new_media_downloads(dl_dir, session))

    if not candidates:
        print(
            json.dumps(
                {"ok": False, "error": "No new Dreamina video/image files found. Pass --input <file> or download first."},
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1

    ingested_videos: list[Path] = []
    ingested_images: list[Path] = []
    skipped_duplicates: list[str] = []

    for src in candidates:
        h = sha256_file(src)
        if h in ingested_hashes and not args.allow_duplicate:
            skipped_duplicates.append(str(src))
            continue
        ingested_hashes.add(h)

        ext = src.suffix.lower()
        if ext in ARCHIVE_EXTENSIONS:
            extracted = safe_extract_zip(src, raw_dir)
            for ef in extracted:
                if ef.suffix.lower() in VIDEO_EXTENSIONS:
                    ingested_videos.append(ef)
                elif ef.suffix.lower() in IMAGE_EXTENSIONS:
                    ingested_images.append(ef)
        else:
            dst = raw_dir / src.name
            if dst.exists() and sha256_file(dst) != h:
                dst = raw_dir / f"{src.stem}_{h[:8]}{src.suffix}"
            if src.resolve() != dst.resolve():
                shutil.copy2(src, dst)
            if ext in VIDEO_EXTENSIONS:
                ingested_videos.append(dst)
            elif ext in IMAGE_EXTENSIONS:
                ingested_images.append(dst)

    session["ingested_hashes"] = sorted(ingested_hashes)
    session["last_ingest_at"] = datetime.now().isoformat(timespec="seconds")
    session_path.write_text(json.dumps(session, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    codec = args.codec or spec.get("nle_codec", "h264")
    fps = int(args.fps or spec.get("target_fps", 24))
    lufs = float(args.target_lufs if args.target_lufs is not None else spec.get("target_lufs", -14.0))

    masters: list[dict[str, Any]] = []
    audits: list[dict[str, Any]] = []
    scenes = spec.get("scenes", [])

    if args.master and ingested_videos:
        for idx, vf in enumerate(ingested_videos, start=1):
            sid = scenes[idx - 1].get("scene_id", f"S{idx:02d}") if idx <= len(scenes) else f"S{idx:02d}"
            m_res = master_video_for_nle(vf, masters_dir, f"{sid}_{slugify(vf.stem)}", codec=codec, target_fps=fps, target_lufs=lufs)
            masters.append(m_res)
            if args.audit:
                m_path = Path(m_res["master_path"])
                audits.append(
                    generate_visual_audit_board(
                        m_path,
                        masters_dir / f"dreamina_audit_board_{sid}.png",
                        masters_dir / f"dreamina_audit_{sid}.json",
                    )
                )
    elif args.audit:
        targets = ingested_videos + ingested_images
        for idx, mf in enumerate(targets, start=1):
            sid = f"S{idx:02d}"
            audits.append(
                generate_visual_audit_board(
                    mf,
                    project_dir / f"dreamina_audit_board_{sid}.png",
                    project_dir / f"dreamina_audit_{sid}.json",
                )
            )

    print(
        json.dumps(
            {
                "ok": True,
                "project_dir": str(project_dir),
                "ingested_videos": [str(p) for p in ingested_videos],
                "ingested_images": [str(p) for p in ingested_images],
                "skipped_duplicates": skipped_duplicates,
                "masters": masters,
                "audits": audits,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def cmd_audit(args: argparse.Namespace) -> int:
    media_path = Path(args.media).expanduser().resolve()
    out_png = Path(args.out_png).expanduser().resolve() if args.out_png else (media_path.parent / "dreamina_audit_board.png")
    out_json = Path(args.out_json).expanduser().resolve() if args.out_json else (media_path.parent / "dreamina_audit.json")
    res = generate_visual_audit_board(media_path, out_png, out_json)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["ok"] else 1


def frames_to_smpte(total_frames: int, fps: int) -> str:
    f = total_frames % fps
    tot_sec = total_frames // fps
    s = tot_sec % 60
    m = (tot_sec // 60) % 60
    h = tot_sec // 3600
    return f"{h:02d}:{m:02d}:{s:02d}:{f:02d}"


def write_fcpxml_v110(out_xml: Path, project_title: str, clips: list[dict[str, Any]], fps: int, width: int, height: int) -> None:
    frame_dur = f"100/{fps * 100}s"
    total_frames = sum(int(c["frames"]) for c in clips)
    seq_dur = f"{total_frames * 100}/{fps * 100}s"

    res_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        "<!DOCTYPE fcpxml>",
        '<fcpxml version="1.10">',
        "  <resources>",
        f'    <format id="r1" name="FFVideoFormat{height}p{fps}" frameDuration="{frame_dur}" width="{width}" height="{height}"/>',
    ]
    for idx, c in enumerate(clips, start=1):
        uri = Path(c["file"]).resolve().as_uri()
        dur_rat = f"{int(c['frames']) * 100}/{fps * 100}s"
        name_esc = html.escape(Path(c["file"]).stem, quote=True)
        uri_esc = html.escape(uri, quote=True)
        res_lines.append(
            f'    <asset id="a{idx}" name="{name_esc}" start="0s" duration="{dur_rat}" hasVideo="1" hasAudio="1" format="r1" audioSources="1" audioChannels="2" audioRate="48000">'
        )
        res_lines.append(f'      <media-rep kind="original-media" src="{uri_esc}"/>')
        res_lines.append("    </asset>")
    res_lines.extend(
        [
            "  </resources>",
            "  <library>",
            f'    <event name="{html.escape(project_title, quote=True)}">',
            f'      <project name="{html.escape(project_title, quote=True)}">',
            f'        <sequence format="r1" duration="{seq_dur}" tcStart="0s" tcFormat="NDF" audioLayout="stereo" audioRate="48k">',
            "          <spine>",
        ]
    )
    offset_frames = 0
    for idx, c in enumerate(clips, start=1):
        name_esc = html.escape(c["clip_name"], quote=True)
        off_rat = f"{offset_frames * 100}/{fps * 100}s"
        dur_rat = f"{int(c['frames']) * 100}/{fps * 100}s"
        res_lines.append(
            f'            <asset-clip name="{name_esc}" ref="a{idx}" offset="{off_rat}" start="0s" duration="{dur_rat}" format="r1" tcFormat="NDF"/>'
        )
        offset_frames += int(c["frames"])

    res_lines.extend(
        [
            "          </spine>",
            "        </sequence>",
            "      </project>",
            "    </event>",
            "  </library>",
            "</fcpxml>",
        ]
    )
    out_xml.write_text("\n".join(res_lines) + "\n", encoding="utf-8")


def write_cmx3600_edl(out_edl: Path, project_title: str, clips: list[dict[str, Any]], fps: int) -> None:
    lines = [f"TITLE: {project_title}", "FCM: NON-DROP FRAME", ""]
    rec_frame = 3600 * fps  # Start record timeline at 01:00:00:00
    for idx, c in enumerate(clips, start=1):
        f_cnt = int(c["frames"])
        src_in = frames_to_smpte(0, fps)
        src_out = frames_to_smpte(f_cnt, fps)
        rec_in = frames_to_smpte(rec_frame, fps)
        rec_out = frames_to_smpte(rec_frame + f_cnt, fps)
        lines.append(f"{idx:03d}  AX       AA/V  C        {src_in} {src_out} {rec_in} {rec_out}")
        lines.append(f"* FROM CLIP NAME: {Path(c['file']).name}")
        lines.append("")
        rec_frame += f_cnt
    out_edl.write_text("\n".join(lines), encoding="utf-8")


def cmd_export_nle(args: argparse.Namespace) -> int:
    spec_path = Path(args.spec).expanduser().resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    ws_root = resolve_workspace_root(args.workspace_root)
    project_name = slugify(args.project or spec.get("project") or spec.get("title"))
    genre = args.genre or spec.get("genre", "davinci")
    project_dir = resolve_project_dir(project_name, genre, ws_root, args.out_dir)

    masters_dir = project_dir / "masters"
    raw_dir = project_dir / "raw"
    nle_dir = project_dir / "nle"
    nle_dir.mkdir(parents=True, exist_ok=True)

    video_files: list[Path] = []
    if masters_dir.is_dir():
        video_files = sorted(p for p in masters_dir.iterdir() if p.is_file() and p.suffix.lower() in (".mp4", ".mov"))
    if not video_files and raw_dir.is_dir():
        video_files = sorted(p for p in raw_dir.iterdir() if p.is_file() and p.suffix.lower() in VIDEO_EXTENSIONS)
    if not video_files:
        raise FileNotFoundError(f"No mastered or raw video clips found under {project_dir}. Run `ingest --master` first.")

    fps = int(spec.get("target_fps", 24) or 24)
    clips_meta: list[dict[str, Any]] = []
    width = 1920
    height = 1080
    for idx, vf in enumerate(video_files, start=1):
        m = probe_media_file(vf, measure_loudness=False)
        if idx == 1 and m["width"] and m["height"]:
            width, height = int(m["width"]), int(m["height"])
        dur = max(1.0 / fps, float(m["duration_sec"] or 5.0))
        frames = max(1, int(round(dur * fps)))
        clips_meta.append(
            {
                "index": idx,
                "clip_name": f"S{idx:02d}_{vf.stem}",
                "file": str(vf),
                "duration_sec": round(frames / fps, 3),
                "frames": frames,
                "width": m["width"] or width,
                "height": m["height"] or height,
            }
        )

    fcpxml_path = None
    edl_path = None
    if args.target in ("davinci", "all"):
        fcpxml_path = nle_dir / "timeline_davinci.fcpxml"
        write_fcpxml_v110(fcpxml_path, spec.get("title", project_name), clips_meta, fps, width, height)
    if args.target in ("premiere", "davinci", "all"):
        edl_path = nle_dir / "timeline.edl"
        write_cmx3600_edl(edl_path, spec.get("title", project_name), clips_meta, fps)

    storyboard_updated = None
    if args.update_storyboard:
        sb_path = Path(args.update_storyboard).expanduser().resolve()
        sb = json.loads(sb_path.read_text(encoding="utf-8"))
        sb_scenes = sb.get("scenes") or []
        for idx, cm in enumerate(clips_meta):
            if idx < len(sb_scenes) and isinstance(sb_scenes[idx], dict):
                sb_scenes[idx]["external_video_path"] = cm["file"]
                sb_scenes[idx]["video_source"] = "dreamina_seedance_hybrid"
        sb["dreamina_nle_clips"] = [cm["file"] for cm in clips_meta]
        sb_path.write_text(json.dumps(sb, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        storyboard_updated = str(sb_path)

    manifest = {
        "schema_version": 1,
        "exported_at": datetime.now().isoformat(timespec="seconds"),
        "project": project_name,
        "title": spec.get("title", project_name),
        "genre": genre,
        "target_nle": args.target,
        "fps": fps,
        "resolution": f"{width}x{height}",
        "clips": clips_meta,
        "fcpxml_v110": str(fcpxml_path) if fcpxml_path else None,
        "cmx3600_edl": str(edl_path) if edl_path else None,
        "storyboard_updated": storyboard_updated,
        "davinci_import_command": "File > Import > Timeline... -> timeline_davinci.fcpxml",
        "premiere_import_command": "File > Import... -> timeline.edl (or timeline_davinci.fcpxml via XML bridge)",
    }
    manifest_path = nle_dir / "nle_video_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(
        json.dumps(
            {
                "ok": True,
                "nle_dir": str(nle_dir),
                "manifest_path": str(manifest_path),
                "fcpxml_path": str(fcpxml_path) if fcpxml_path else None,
                "edl_path": str(edl_path) if edl_path else None,
                "clips_count": len(clips_meta),
                "storyboard_updated": storyboard_updated,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Dreamina x AGY Hybrid Video & Image Production CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_doc = sub.add_parser("doctor", help="Diagnose Official MCP, dreamina-canvas CLI, FFmpeg, Chrome CDP & ModelArk API")
    p_doc.add_argument("--downloads-dir", default=None)
    p_doc.add_argument("--workspace-root", default=None)
    p_doc.add_argument("--probe-remote", action="store_true", help="Probe Dreamina OAuth protected-resource metadata over HTTPS")
    p_doc.add_argument("--skip-live-cli", action="store_true", help="Skip live `dreamina-canvas auth status` subprocess call")
    p_doc.set_defaults(func=cmd_doctor)

    p_cli_inst = sub.add_parser("cli-install", help="Install/update official dreamina-canvas CLI into ~/.local/bin with isolated skills")
    p_cli_inst.add_argument("--install-dir", default=None)
    p_cli_inst.add_argument("--skill-dir", default=None)
    p_cli_inst.add_argument("--dry-run", action="store_true")
    p_cli_inst.set_defaults(func=cmd_cli_install)

    p_open = sub.add_parser("open-browser", help="Open Dreamina home in Chrome for login / remote-debugging setup")
    p_open.add_argument("--url", default=DREAMINA_HOME_URL)
    p_open.add_argument("--dry-run", action="store_true")
    p_open.set_defaults(func=cmd_open_browser)

    p_plan = sub.add_parser("plan", help="Generate Seedance/Seedream dreamina_spec.json from presets")
    p_plan.add_argument("--preset", default="cm_16_9_seedance")
    p_plan.add_argument("--title", required=True)
    p_plan.add_argument("--theme", default="")
    p_plan.add_argument("--project", default=None)
    p_plan.add_argument("--genre", default="davinci", choices=ALLOWED_GENRES)
    p_plan.add_argument("--scenes", type=int, default=1)
    p_plan.add_argument("--duration", type=int, default=None)
    p_plan.add_argument("--aspect-ratio", default=None)
    p_plan.add_argument("--resolution", default=None)
    p_plan.add_argument("--fps", type=int, default=None)
    p_plan.add_argument("--engine", default="hybrid", choices=("mcp", "canvas_cli", "browser", "modelark_api", "hybrid"))
    p_plan.add_argument("--api-model", default=None)
    p_plan.add_argument("--first-frame", default=None)
    p_plan.add_argument("--last-frame", default=None)
    p_plan.add_argument("--ref-image", action="append", default=[])
    p_plan.add_argument("--audio", default=None)
    p_plan.add_argument("--workspace-root", default=None)
    p_plan.add_argument("--out-dir", default=None)
    p_plan.add_argument("--out", default=None)
    p_plan.set_defaults(func=cmd_plan)

    p_val = sub.add_parser("validate", help="Validate dreamina_spec.json constraints, frame locking & camera rules")
    p_val.add_argument("spec")
    p_val.set_defaults(func=cmd_validate)

    p_prep = sub.add_parser("prep", help="Create AGY browser subagent brief & lock Downloads baseline")
    p_prep.add_argument("spec")
    p_prep.add_argument("--project", default=None)
    p_prep.add_argument("--genre", default=None, choices=ALLOWED_GENRES)
    p_prep.add_argument("--downloads-dir", default=None)
    p_prep.add_argument("--workspace-root", default=None)
    p_prep.add_argument("--out-dir", default=None)
    p_prep.add_argument("--force", action="store_true")
    p_prep.set_defaults(func=cmd_prep)

    p_api = sub.add_parser("api-run", help="Submit/poll official BytePlus ModelArk Seedance/Seedream tasks (or --dry-run)")
    p_api.add_argument("spec")
    p_api.add_argument("--project", default=None)
    p_api.add_argument("--genre", default=None, choices=ALLOWED_GENRES)
    p_api.add_argument("--workspace-root", default=None)
    p_api.add_argument("--out-dir", default=None)
    p_api.add_argument("--timeout-sec", type=float, default=600.0)
    p_api.add_argument("--poll-interval", type=float, default=5.0)
    p_api.add_argument("--dry-run", action="store_true")
    p_api.set_defaults(func=cmd_api_run)

    p_ing = sub.add_parser("ingest", help="Ingest Dreamina clips/images, master to CFR/48kHz (H.264/ProRes) & visual QA")
    p_ing.add_argument("spec")
    p_ing.add_argument("--project", default=None)
    p_ing.add_argument("--genre", default=None, choices=ALLOWED_GENRES)
    p_ing.add_argument("--input", action="append", default=[])
    p_ing.add_argument("--from-downloads", action="store_true")
    p_ing.add_argument("--downloads-dir", default=None)
    p_ing.add_argument("--workspace-root", default=None)
    p_ing.add_argument("--out-dir", default=None)
    p_ing.add_argument("--master", action="store_true")
    p_ing.add_argument("--codec", default=None, choices=("h264", "prores"))
    p_ing.add_argument("--fps", type=int, default=None)
    p_ing.add_argument("--target-lufs", type=float, default=None)
    p_ing.add_argument("--audit", action="store_true")
    p_ing.add_argument("--allow-duplicate", action="store_true")
    p_ing.set_defaults(func=cmd_ingest)

    p_aud = sub.add_parser("audit", help="Render visual QA contact sheet PNG (<=1.5MiB) & stream/LUFS JSON")
    p_aud.add_argument("media")
    p_aud.add_argument("--out-png", default=None)
    p_aud.add_argument("--out-json", default=None)
    p_aud.set_defaults(func=cmd_audit)

    p_nle = sub.add_parser("export-nle", help="Export DaVinci FCPXML v1.10, Premiere CMX3600 EDL & gemini-video binding")
    p_nle.add_argument("spec")
    p_nle.add_argument("--project", default=None)
    p_nle.add_argument("--genre", default=None, choices=ALLOWED_GENRES)
    p_nle.add_argument("--target", default="all", choices=("davinci", "premiere", "gemini-video", "all"))
    p_nle.add_argument("--update-storyboard", default=None)
    p_nle.add_argument("--workspace-root", default=None)
    p_nle.add_argument("--out-dir", default=None)
    p_nle.set_defaults(func=cmd_export_nle)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
