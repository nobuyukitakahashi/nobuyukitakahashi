#!/usr/bin/env python3
"""
Google Flow Music x Lyria 4 Hybrid Music Production CLI (`flow_music.py`)
=========================================================================
Cross-platform (Windows & macOS) hybrid studio engine unifying:
  - Engine A (Primary / Zero Extra API Cost): Google Flow Music (`www.flowmusic.app`,
    Member/Ultra credits) via AGY `browser` subagent structured brief & Downloads diff ingestion
  - Engine B (Automation / Batch / CI): Gemini Developer API (`v1beta` Interactions API,
    `lyria-4`, 48kHz stereo WAV/MP3, instrumental audio references, multi-turn stem/section editing)
  - Engine C (Local Factory): FFmpeg 2-pass EBU R128 mastering (48kHz / 24bit PCM WAV),
    visual audio QA (`audio_audit_board.png`), and NLE / `/gemini-video` export
"""
from __future__ import annotations

import argparse
import base64
from datetime import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import tempfile
from typing import Any
import urllib.parse
import zipfile

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)

FLOW_MUSIC_HOME_URL = "https://www.flowmusic.app/"
FLOW_MUSIC_LIBRARY_URL = "https://www.flowmusic.app/library/my-songs"
FLOW_MUSIC_SETTINGS_URL = "https://www.flowmusic.app/settings"

DEFAULT_LYRIA_MODEL = "lyria-4"
LYRIA_API_VERSION = "v1beta"
MIN_GENAI_VERSION = (3, 10, 0)
MIN_LYRIA_SEC = 45
MAX_LYRIA_SEC = 300
MIN_REF_AUDIO_SEC = 3.0
MAX_REF_AUDIO_SEC = 300.0

TEMP_DOWNLOAD_SUFFIXES = (".crdownload", ".part", ".download", ".tmp", ".opdownload")
AUDIO_EXTENSIONS = (".wav", ".mp3", ".m4a", ".flac", ".ogg", ".aac")
REFERENCE_AUDIO_EXTENSIONS = (".wav", ".mp3")
ARCHIVE_EXTENSIONS = (".zip",)
ALLOWED_GENRES = ("davinci", "premiere", "aftereffects", "blender", "moho", "web")

AMBIGUOUS_KANJI_HINTS: dict[str, str] = {
    "明日": "あした / あす",
    "今日": "きょう",
    "昨日": "きのう",
    "空": "そら / から",
    "風": "かぜ / ふう",
    "星屑": "ほしくず",
    "未来": "みらい",
    "世界": "せかい",
    "言葉": "ことば",
    "心": "こころ",
    "笑顔": "えがお",
    "涙": "なみだ",
    "季節": "きせつ",
    "記憶": "きおく",
    "光": "ひかり",
}


# ---------------------------------------------------------------------------
# Environment, Managed Venv Re-exec & Binary Resolution
# ---------------------------------------------------------------------------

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


def get_platform_id() -> str:
    if sys.platform == "win32":
        return "windows"
    if sys.platform == "darwin":
        return "macos"
    return "linux"


def _parse_version_tuple(ver: str | None) -> tuple[int, int, int]:
    nums = [int(x) for x in re.findall(r"\d+", str(ver or "0"))[:3]]
    while len(nums) < 3:
        nums.append(0)
    return (nums[0], nums[1], nums[2])


def _is_genai_version_current(ver: str | None) -> bool:
    return _parse_version_tuple(ver) >= MIN_GENAI_VERSION


def find_managed_venv_python() -> Path | None:
    venv_root = Path.home() / ".gemini" / "venvs" / "gemini-video"
    candidates = [
        venv_root / "Scripts" / "python.exe",
        venv_root / "bin" / "python",
        venv_root / "bin" / "python3",
    ]
    for c in candidates:
        if c.is_file():
            return c
    return None


def _maybe_reexec_in_managed_venv(argv: list[str] | None = None) -> int | None:
    """Transparently re-execs inside ~/.gemini/venvs/gemini-video if current Python lacks google-genai>=3.10.0 or ffmpeg."""
    if os.environ.get("FLOW_MUSIC_NO_REEXEC") == "1":
        return None
    has_genai = False
    genai_current = False
    try:
        import google.genai as _gg  # type: ignore[import-not-found]

        has_genai = True
        genai_current = _is_genai_version_current(getattr(_gg, "__version__", None))
    except ImportError:
        pass

    has_ffmpeg = False
    try:
        require_binary("ffmpeg")
        has_ffmpeg = True
    except Exception:
        pass

    if has_genai and genai_current and has_ffmpeg:
        return None

    venv_py = find_managed_venv_python()
    if not venv_py:
        return None
    try:
        if venv_py.resolve() == Path(sys.executable).resolve():
            return None
    except OSError:
        pass

    args_to_pass = list(sys.argv[1:]) if argv is None else list(argv)
    env = dict(os.environ)
    env["FLOW_MUSIC_NO_REEXEC"] = "1"
    if sys.platform == "win32":
        proc = subprocess.run([str(venv_py), str(Path(__file__).resolve()), *args_to_pass], env=env)
        return proc.returncode
    os.execve(str(venv_py), [str(venv_py), str(Path(__file__).resolve()), *args_to_pass], env)
    return 0


def get_api_key() -> str | None:
    val = os.environ.get("GEMINI_API_KEY", "").strip()
    return val or None


def sanitize_error(err: Any) -> str:
    """Redacts API keys, OAuth tokens, and sensitive query parameters from error strings."""
    if not err:
        return ""
    text = str(err)
    key = get_api_key()
    if key and len(key) >= 8:
        text = text.replace(key, "[REDACTED_KEY]")
    text = re.sub(r"AIza[0-9A-Za-z_\-]{20,}", "[REDACTED_KEY]", text)
    text = re.sub(r"AQ\.[0-9A-Za-z_\-]{16,}", "[REDACTED_KEY]", text)
    text = re.sub(r"ya29\.[0-9A-Za-z_\-]+", "[REDACTED_TOKEN]", text)
    text = re.sub(r"Bearer\s+[A-Za-z0-9_\-\.]+", "Bearer [REDACTED_TOKEN]", text, flags=re.IGNORECASE)
    text = re.sub(
        r"([?&](?:key|api_key|apiKey|access_token|auth|signature)=)[^&\s\"'<>()]+",
        r"\1[REDACTED]",
        text,
    )
    return text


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


def resolve_project_dir(project_name: str, genre: str, workspace_root: Path, out_dir: str | None = None) -> Path:
    if out_dir:
        return Path(out_dir).expanduser().resolve()
    return workspace_root / "02_Creative_Dept" / genre / "drafts" / project_name


def slugify(text: str) -> str:
    s = re.sub(r"[^\w\-]+", "_", (text or "").strip())
    s = re.sub(r"_+", "_", s).strip("_")
    return s or "flow_music_project"


def resolve_downloads_dir(custom_dir: str | Path | None = None) -> Path:
    """Resolves Downloads directory across Windows (including Known Folder redirection) and macOS."""
    if custom_dir:
        return Path(custom_dir).expanduser().resolve()
    env_override = os.environ.get("FLOW_MUSIC_DOWNLOADS_DIR") or os.environ.get("FLOW_DOWNLOADS_DIR")
    if env_override:
        return Path(env_override).expanduser().resolve()

    if sys.platform == "win32":
        try:
            import winreg  # type: ignore[import-not-found]

            sub_key = r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
            downloads_guid = "{374DE290-123F-4565-9164-39C4925E467B}"
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, sub_key) as key:
                val, _ = winreg.QueryValueEx(key, downloads_guid)
                if val:
                    expanded = os.path.expandvars(str(val))
                    cand = Path(expanded).expanduser()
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


def require_binary(name: str) -> str:
    """Resolves ffmpeg / ffprobe across Windows and macOS including managed venv static binaries."""
    found = shutil.which(name)
    if found:
        return found

    exe = f"{name}.exe" if sys.platform == "win32" else name
    home = Path.home()
    extra_dirs: list[Path] = []
    if sys.platform == "darwin":
        extra_dirs.extend([Path("/opt/homebrew/bin"), Path("/usr/local/bin"), home / ".local/bin"])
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
        venv_root = home / ".gemini" / "venvs" / "gemini-video"
        if venv_root.exists():
            for bdir in venv_root.rglob("imageio_ffmpeg/binaries"):
                if bdir.is_dir():
                    for item in sorted(bdir.iterdir(), reverse=True):
                        if item.is_file() and item.name.lower().startswith("ffmpeg") and os.access(item, os.X_OK):
                            return str(item)

    raise RuntimeError(f"Required binary '{name}' not found in PATH.")


def check_chrome_cdp() -> dict[str, Any]:
    """Inspects Chrome DevToolsActivePort file & live TCP listener without mutating Chrome state."""
    home = Path.home()
    if sys.platform == "darwin":
        base = home / "Library/Application Support/Google"
        candidates = [
            base / "Chrome/DevToolsActivePort",
            base / "Chrome Canary/DevToolsActivePort",
            base / "Chrome Beta/DevToolsActivePort",
        ]
    elif sys.platform == "win32":
        local_app = Path(os.environ.get("LOCALAPPDATA", str(home / "AppData/Local")))
        base = local_app / "Google"
        candidates = [
            base / "Chrome/User Data/DevToolsActivePort",
            base / "Chrome SxS/User Data/DevToolsActivePort",
            base / "Chrome Beta/User Data/DevToolsActivePort",
        ]
    else:
        cfg = Path(os.environ.get("XDG_CONFIG_HOME", str(home / ".config")))
        candidates = [
            cfg / "google-chrome/DevToolsActivePort",
            cfg / "chromium/DevToolsActivePort",
        ]

    for p in candidates:
        try:
            if not p.exists():
                continue
            lines = [ln.strip() for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()]
            port = int(lines[0]) if lines and lines[0].isdigit() else 0
            if port > 0:
                alive = False
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=0.4):
                        alive = True
                except OSError:
                    alive = False
                return {
                    "status": "READY" if alive else "STALE_PORT_FILE",
                    "port_file": str(p),
                    "port": port,
                    "alive": alive,
                }
        except PermissionError:
            return {"status": "PERMISSION_BLOCKED", "port_file": str(p), "alive": False}
        except Exception:
            continue

    return {
        "status": "NOT_ENABLED_OR_BUILT_IN_BROWSER_ONLY",
        "port_file": None,
        "alive": False,
        "note": "AGY built-in `browser` subagent can still operate www.flowmusic.app directly.",
    }


def check_gemini_api_plugin_status() -> dict[str, Any]:
    """Checks installed/disabled state of official `gemini-api` plugin (advisory; disabled by default is intentional)."""
    cfg_dir = Path.home() / ".gemini" / "config" / "plugins" / "gemini-api"
    cache_dir = (
        Path.home()
        / ".gemini"
        / "antigravity"
        / "cache"
        / "marketplaces"
        / "antigravity-plugins-official"
        / "plugins"
        / "gemini-api"
    )
    installed = cfg_dir.is_dir() or cache_dir.is_dir()
    disabled = None
    plugin_json = cfg_dir / "plugin.json"
    if plugin_json.is_file():
        try:
            meta = json.loads(plugin_json.read_text(encoding="utf-8"))
            disabled = bool(meta.get("disabled", False))
        except Exception:
            pass
    return {
        "plugin_id": "antigravity-plugins-official/plugin/gemini-api",
        "installed": installed,
        "config_dir_exists": cfg_dir.is_dir(),
        "disabled_flag": disabled,
        "governance_note": "On-demand plugin (disabled by default for context budget). `flow_music.py` works directly via google-genai SDK regardless of plugin state.",
    }


# ---------------------------------------------------------------------------
# Spec Validation & Prompt Building
# ---------------------------------------------------------------------------

def estimate_mora_count(line: str) -> int:
    cleaned = re.sub(r"[\s、。,.!?！？「」『』()（）\[\]・\-〜~]", "", line)
    small = set("ゃゅょぁぃぅぇぉャュョァィゥェォ")
    mora = 0
    for ch in cleaned:
        if ch in small:
            continue
        mora += 1
    return mora


def validate_song_spec(spec: dict[str, Any]) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    mora_stats: list[dict[str, Any]] = []

    presets_data = load_presets()
    loudness_profiles = presets_data.get("loudness_profiles", {})

    title = str(spec.get("title", "")).strip()
    if not title:
        errors.append("Missing required field: `title`.")

    style_prompt = str(spec.get("style_prompt", "")).strip()
    if not style_prompt:
        errors.append("Missing required field: `style_prompt`.")

    lp = str(spec.get("loudness_profile", "bgm_under_narration"))
    if lp not in loudness_profiles:
        errors.append(f"Unknown `loudness_profile`: {lp}. Allowed: {list(loudness_profiles.keys())}")

    gen_dur = float(spec.get("generation_duration_sec", 60))
    if gen_dur < MIN_LYRIA_SEC or gen_dur > MAX_LYRIA_SEC:
        errors.append(
            f"`generation_duration_sec` ({gen_dur}s) must be within Lyria 4 supported range ({MIN_LYRIA_SEC}s-{MAX_LYRIA_SEC}s)."
        )

    target_dur = float(spec.get("target_duration_sec", gen_dur))
    if target_dur <= 0:
        errors.append("`target_duration_sec` must be > 0.")
    elif target_dur < MIN_LYRIA_SEC:
        warnings.append(
            f"Target duration ({target_dur}s) is shorter than Lyria 4 minimum ({MIN_LYRIA_SEC}s); "
            f"generate at {gen_dur:.0f}s with a clean resolution cue at {target_dur:.0f}s and trim in `ingest --master`."
        )

    instrumental = bool(spec.get("instrumental", True))
    neg = str(spec.get("negative_constraints", "")).lower()
    style_low = style_prompt.lower()

    if instrumental:
        if "no vocal" not in neg and "instrumental" not in style_low:
            warnings.append(
                "Instrumental track should state `strictly instrumental` in `style_prompt` and `no vocals` in `negative_constraints`."
            )
    else:
        lyrics_display = str(spec.get("lyrics_display", "")).strip()
        lyrics_guide = str(spec.get("lyrics_vocal_guide", "")).strip()
        if not lyrics_display:
            warnings.append("`lyrics_display` is empty (recommended for MV subtitles / lyrics sheet).")
        if not lyrics_guide:
            errors.append("Vocal track requires `lyrics_vocal_guide` (or lyrics text).")
        else:
            for idx, raw_line in enumerate(lyrics_guide.splitlines(), start=1):
                line = raw_line.strip()
                if not line or (line.startswith("[") and line.endswith("]")):
                    continue
                mora = estimate_mora_count(line)
                mora_stats.append({"line": idx, "mora": mora, "text": line[:40]})
                if mora > 22:
                    warnings.append(
                        f"Line {idx} has ~{mora} mora (>22); consider splitting into two shorter lines for clearer phrasing: '{line[:30]}...'"
                    )
            found_amb = [f"{k} ({v})" for k, v in AMBIGUOUS_KANJI_HINTS.items() if k in lyrics_guide]
            if found_amb:
                warnings.append(
                    "Potentially ambiguous kanji in `lyrics_vocal_guide` (consider opening to hiragana): "
                    + ", ".join(found_amb[:8])
                )

    ref_audio = spec.get("reference_audio")
    if ref_audio:
        ref_list = [ref_audio] if isinstance(ref_audio, str) else list(ref_audio)
        for rp in ref_list:
            p = Path(rp)
            if p.suffix.lower() not in REFERENCE_AUDIO_EXTENSIONS:
                errors.append(f"Reference audio '{rp}' must be WAV or MP3 (Lyria 4 requirement).")

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "instrumental": instrumental,
        "generation_duration_sec": gen_dur,
        "target_duration_sec": target_dur,
        "lyric_line_count": len(mora_stats),
        "max_mora": max((m["mora"] for m in mora_stats), default=0),
    }


def compile_lyria_prompt_from_spec(spec: dict[str, Any]) -> str:
    """Compiles a structured song_spec.json into a clean, high-adherence Lyria 4 prompt."""
    instrumental = bool(spec.get("instrumental", True))
    gen_dur = int(round(float(spec.get("generation_duration_sec", 60))))
    target_dur = int(round(float(spec.get("target_duration_sec", gen_dur))))
    bpm = spec.get("bpm")
    key = spec.get("key")
    title = str(spec.get("title", "")).strip()
    theme_ja = str(spec.get("theme_ja", "")).strip()
    style_prompt = str(spec.get("style_prompt", "")).strip()
    neg = str(spec.get("negative_constraints", "")).strip()
    sections = spec.get("song_plan_sections") or []

    parts: list[str] = []
    mode_str = "strictly instrumental track (no vocals, no singing, no humming)" if instrumental else "full vocal song"
    header = f"Create a {gen_dur}-second {mode_str}"
    if bpm:
        header += f" at {bpm} BPM"
    if key:
        header += f" in {key}"
    header += "."
    parts.append(header)

    if title or theme_ja:
        parts.append(f"Title / Theme: {title} ({theme_ja})" if theme_ja else f"Title: {title}")
    if target_dur < gen_dur:
        parts.append(
            f"Editing Note: Deliver a complete musical arc with a clean, resolved cadence right at {target_dur} seconds, "
            f"followed by a gentle low-energy outro tail until {gen_dur} seconds so it can be cleanly edited to {target_dur}s."
        )

    parts.append(f"Style & Arrangement: {style_prompt}")
    if neg:
        parts.append(f"Avoid / Negative Constraints: {neg}")

    if sections:
        parts.append("Song Plan Structure:\n" + "\n".join(f"- {s}" for s in sections))

    if not instrumental:
        lyrics_text = str(spec.get("lyrics_vocal_guide") or spec.get("lyrics_display") or "").strip()
        if lyrics_text:
            parts.append("Lyrics:\n" + lyrics_text)

    return "\n\n".join(parts)


# ---------------------------------------------------------------------------
# Engine A: Google Flow Music (www.flowmusic.app) Browser Brief & Downloads
# ---------------------------------------------------------------------------

def snapshot_downloads(dl_dir: Path) -> dict[str, dict[str, Any]]:
    snap: dict[str, dict[str, Any]] = {}
    if not dl_dir.is_dir():
        return snap
    for entry in dl_dir.iterdir():
        if not entry.is_file():
            continue
        low = entry.name.lower()
        if any(low.endswith(suf) for suf in TEMP_DOWNLOAD_SUFFIXES):
            continue
        if not (low.endswith(AUDIO_EXTENSIONS) or low.endswith(ARCHIVE_EXTENSIONS)):
            continue
        try:
            st = entry.stat()
            snap[entry.name] = {"size": st.st_size, "mtime": st.st_mtime}
        except OSError:
            continue
    return snap


def find_new_downloads(dl_dir: Path, session: dict[str, Any]) -> list[Path]:
    baseline = session.get("baseline_files") or {}
    created_epoch = float(session.get("created_epoch") or 0.0)
    found: list[Path] = []
    if not dl_dir.is_dir():
        return found
    for entry in sorted(dl_dir.iterdir(), key=lambda p: p.stat().st_mtime if p.exists() else 0.0):
        if not entry.is_file():
            continue
        low = entry.name.lower()
        if any(low.endswith(suf) for suf in TEMP_DOWNLOAD_SUFFIXES):
            continue
        if not (low.endswith(AUDIO_EXTENSIONS) or low.endswith(ARCHIVE_EXTENSIONS)):
            continue
        try:
            st = entry.stat()
        except OSError:
            continue
        prev = baseline.get(entry.name)
        if prev is None:
            if st.st_mtime >= created_epoch - 2.0:
                found.append(entry)
        else:
            if st.st_mtime > float(prev.get("mtime", 0)) + 0.5 or st.st_size != int(prev.get("size", -1)):
                found.append(entry)
    return found


def build_flow_music_agent_brief(spec: dict[str, Any], session_path: Path, project_dir: Path) -> str:
    instrumental = bool(spec.get("instrumental", True))
    stems_req = bool(spec.get("nle_export", {}).get("stems_requested", False))
    compiled_prompt = compile_lyria_prompt_from_spec(spec)
    ref_audios = spec.get("reference_audio") or []
    if isinstance(ref_audios, str):
        ref_audios = [ref_audios]

    lines = [
        f"# Google Flow Music (Lyria 4) Browser Agent Brief: {spec.get('title', 'Untitled')}",
        "",
        "## 0. Mandatory Safety & Quota Governance Rules",
        "1. **NO CAPTCHA / LOGIN BYPASS**: If a Google sign-in screen, 2FA prompt, or anti-bot challenge appears, **STOP IMMEDIATELY** and report `BLOCKED_NEEDS_USER_ACTION` so the user can authenticate directly in the visible Chrome window.",
        "2. **ISOLATE PROJECT IN A SIDE CHAT**: Click `新しいサイドチャット` (New side chat) in the left navigation so this project does not pollute the main chat history.",
        "3. **VERIFY MODEL = `Lyria 4`**: Click `Producer settings` in the session header and verify `Music model` is set to **`Lyria 4`** (switch from `Lyria 3.5` if needed).",
        "4. **2-STAGE SELECTION GATE**:",
        "   - **Stage 1 (Generate, Review Song Plan & Iterate)**: Submit the prompt, wait for generation to complete, inspect the generated Song Plan and track duration, and report the `/song/<uuid>` URL(s) and summary back to the user. If edits are requested, refine iteratively via chat (`Remix` / stem swap / section rewrite).",
        "   - **Stage 2 (Approved Export ONLY)**: After user approval, open the track menu (`More options`) or `/library/my-songs` and download **WAV** (uncompressed 48 kHz)"
        + (" and **Stem downloads** (vocal/instrumental/drums/bass)." if stems_req else "."),
        "",
        "## 1. Target URLs & Verified DOM Landmarks",
        f"- **Home / Session**: `{FLOW_MUSIC_HOME_URL}`",
        f"- **My Songs Library**: `{FLOW_MUSIC_LIBRARY_URL}`",
        f"- **Account / Credits**: `{FLOW_MUSIC_SETTINGS_URL}` (Member / Google AI Ultra quota)",
        "- **Input Controls**:",
        "  - Text prompt box: `textbox \"Chat message\"`",
        "  - Attachment / structured tools button: `button \"Add audio or image\"` -> menu items: `Record`, `Lyrics`, `Style`, `Remix`, `Audio`, `Image`",
        "  - Submit button: `button \"Send message\"`",
        "",
        "## 2. Prompt Payload to Submit",
        f"- **Mode**: {'Instrumental BGM (Strictly No Vocals)' if instrumental else 'Japanese Vocal Track'}",
        f"- **Target Duration**: `{spec.get('target_duration_sec')}s` (Lyria 4 Generation Length: `{spec.get('generation_duration_sec')}s`)",
        f"- **BPM / Key**: `{spec.get('bpm')}` BPM / `{spec.get('key')}`",
    ]
    if ref_audios:
        lines.append("- **Instrumental Reference Audio Upload (`Add audio or image` -> `Audio`)**:")
        for rp in ref_audios:
            lines.append(f"  - `{Path(rp).expanduser().resolve()}`")

    lines.extend(
        [
            "",
            "### Chat Message / Prompt (Paste into `Chat message`)",
            "```text",
            compiled_prompt,
            "```",
        ]
    )

    if not instrumental and spec.get("lyrics_vocal_guide"):
        lines.extend(
            [
                "",
                "### Optional Dedicated Lyrics Field (`Add audio or image` -> `Lyrics`)",
                "```text",
                str(spec.get("lyrics_vocal_guide", "")),
                "```",
            ]
        )

    lines.extend(
        [
            "",
            "## 3. Session & Post-Download Ingest Command",
            f"- **Project Dir**: `{project_dir}`",
            f"- **Session Snapshot**: `{session_path}`",
            "- **Next Command (after Stage 2 WAV/Stems download)**:",
            f"  `python flow_music.py ingest \"{project_dir / 'song_spec.json'}\" --project \"{spec.get('project', '')}\" --genre \"{spec.get('genre', 'davinci')}\" --from-downloads --master --audit`",
        ]
    )
    return "\n".join(lines) + "\n"


# ---------------------------------------------------------------------------
# Engine B: Gemini Developer API (v1beta / lyria-4)
# ---------------------------------------------------------------------------

def _import_genai():
    try:
        from google import genai  # type: ignore[import-not-found]
        from google.genai import errors, types  # type: ignore[import-not-found]

        return genai, types, errors
    except ImportError as exc:
        raise RuntimeError(
            "google-genai SDK is not installed. Run `sync_pc_env.ps1` / `sync_mac_env.sh` or `pip install -U google-genai`."
        ) from exc


def build_genai_client(timeout_sec: int = 300):
    api_key = get_api_key()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY environment variable is not set.")
    genai, _, _ = _import_genai()
    return genai.Client(
        api_key=api_key,
        http_options={"api_version": LYRIA_API_VERSION, "timeout": timeout_sec * 1000},
    )


def detect_audio_mime(path: str | Path) -> str:
    suf = Path(path).suffix.lower()
    if suf == ".wav":
        return "audio/wav"
    if suf == ".mp3":
        return "audio/mpeg"
    if suf == ".m4a":
        return "audio/mp4"
    if suf == ".ogg":
        return "audio/ogg"
    if suf == ".flac":
        return "audio/flac"
    return "audio/mpeg"


def validate_reference_audio_files(ref_paths: list[str], check_duration: bool = True) -> list[Path]:
    validated: list[Path] = []
    for raw in ref_paths:
        p = Path(raw).expanduser().resolve()
        if not p.is_file():
            raise FileNotFoundError(f"Reference audio file not found: {p}")
        if p.suffix.lower() not in REFERENCE_AUDIO_EXTENSIONS:
            raise ValueError(
                f"Lyria 4 reference audio must be WAV or MP3 (purely instrumental). Got: {p.name}"
            )
        if check_duration:
            try:
                info = probe_audio(p)
                dur = float(info.get("duration_sec") or 0.0)
                if dur > 0 and (dur < MIN_REF_AUDIO_SEC or dur > MAX_REF_AUDIO_SEC):
                    raise ValueError(
                        f"Reference audio '{p.name}' duration ({dur:.2f}s) is outside Lyria 4 bounds ({MIN_REF_AUDIO_SEC}s-{MAX_REF_AUDIO_SEC}s)."
                    )
            except RuntimeError:
                # If ffprobe/ffmpeg not yet available during pure offline dry-run, skip duration check
                pass
        validated.append(p)
    return validated


def upload_reference_audio(client: Any, path: Path) -> tuple[str, str]:
    mime = detect_audio_mime(path)
    uploaded = client.files.upload(file=str(path), config={"mime_type": mime})
    uri = getattr(uploaded, "uri", None)
    if not uri:
        raise RuntimeError(f"Files API upload returned no URI for {path.name}.")
    return str(uri), mime


def build_lyria_request_payload(
    prompt: str,
    model: str = DEFAULT_LYRIA_MODEL,
    audio_format: str = "mp3",
    reference_audio: list[str] | None = None,
    previous_interaction_id: str | None = None,
    client: Any = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    prompt_text = (prompt or "").strip()
    if not prompt_text:
        raise ValueError("Music prompt must not be empty.")

    fmt = (audio_format or "mp3").lower().strip()
    if fmt not in ("mp3", "wav"):
        raise ValueError(f"Unsupported output format '{fmt}'. Choose 'mp3' or 'wav'.")

    ref_list = [r for r in (reference_audio or []) if str(r).strip()]
    if ref_list:
        ref_files = validate_reference_audio_files(ref_list, check_duration=True)
        input_parts: list[dict[str, Any]] = []
        for rp in ref_files:
            if dry_run:
                input_parts.append(
                    {
                        "type": "audio",
                        "uri": f"[DRY_RUN_UPLOAD:{rp}]",
                        "mime_type": detect_audio_mime(rp),
                    }
                )
            else:
                uri, mime = upload_reference_audio(client, rp)
                input_parts.append({"type": "audio", "uri": uri, "mime_type": mime})
        input_parts.append({"type": "text", "text": prompt_text})
        input_val: Any = input_parts
    else:
        input_val = prompt_text

    payload: dict[str, Any] = {
        "model": model,
        "input": input_val,
    }
    if fmt == "wav":
        payload["response_format"] = {
            "type": "audio",
            "mime_type": "audio/wav",
        }
    prev_id = (previous_interaction_id or "").strip()
    if prev_id:
        payload["previous_interaction_id"] = prev_id
    return payload


def _download_audio_uri(client: Any, uri: str) -> bytes:
    """Downloads audio bytes from a Gemini Files API URI returned by Interactions API."""
    # Try official SDK client.files.download first
    try:
        data = client.files.download(file=uri)
        if isinstance(data, (bytes, bytearray)) and len(data) > 0:
            return bytes(data)
    except Exception:
        pass
    # Fallback: authenticated GET via x-goog-api-key header (never put key in URL logs)
    import urllib.request

    api_key = get_api_key()
    if not api_key:
        raise RuntimeError("Cannot download audio URI without GEMINI_API_KEY.")
    dl_url = uri if "alt=media" in uri else (f"{uri}&alt=media" if "?" in uri else f"{uri}?alt=media")
    req = urllib.request.Request(dl_url, headers={"x-goog-api-key": api_key})
    with urllib.request.urlopen(req, timeout=180) as resp:
        raw = resp.read()
        if not raw:
            raise RuntimeError("Downloaded audio URI returned empty body.")
        return raw


def extract_lyria_outputs(client: Any, interaction: Any) -> tuple[bytes, str, str]:
    """Extracts audio bytes (inline base64 or URI), mime_type, and song plan / lyrics text."""
    audio_bytes: bytes | None = None
    audio_mime = "audio/mpeg"
    text_parts: list[str] = []

    def _consume_audio_obj(obj: Any) -> None:
        nonlocal audio_bytes, audio_mime
        if obj is None or audio_bytes is not None:
            return
        mime_val = getattr(obj, "mime_type", None) or (obj.get("mime_type") if isinstance(obj, dict) else None)
        if mime_val:
            audio_mime = str(mime_val)
        data_val = getattr(obj, "data", None) or (obj.get("data") if isinstance(obj, dict) else None)
        uri_val = getattr(obj, "uri", None) or (obj.get("uri") if isinstance(obj, dict) else None)
        if data_val:
            audio_bytes = bytes(data_val) if isinstance(data_val, (bytes, bytearray)) else base64.b64decode(data_val)
        elif uri_val:
            audio_bytes = _download_audio_uri(client, str(uri_val))

    _consume_audio_obj(getattr(interaction, "output_audio", None))

    out_text = getattr(interaction, "output_text", None)
    if out_text:
        text_parts.append(str(out_text))

    for step in getattr(interaction, "steps", None) or []:
        if getattr(step, "type", None) == "model_output":
            for block in getattr(step, "content", None) or []:
                btype = getattr(block, "type", None)
                if btype == "audio" and audio_bytes is None:
                    _consume_audio_obj(block)
                elif btype == "text" and getattr(block, "text", None) and not out_text:
                    text_parts.append(str(block.text))

    if not audio_bytes:
        raise RuntimeError("Lyria 4 returned no audio payload (neither inline data nor URI).")

    return audio_bytes, audio_mime, "\n".join(text_parts).strip()


def load_interactions_history(project_dir: Path) -> dict[str, Any]:
    hist_path = project_dir / "interactions_history.json"
    if hist_path.is_file():
        try:
            return json.loads(hist_path.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"schema_version": 1, "turns": []}


def append_interactions_history(project_dir: Path, entry: dict[str, Any]) -> Path:
    project_dir.mkdir(parents=True, exist_ok=True)
    hist_path = project_dir / "interactions_history.json"
    hist = load_interactions_history(project_dir)
    turns = hist.setdefault("turns", [])
    entry["turn"] = len(turns) + 1
    turns.append(entry)
    hist["latest_interaction_id"] = entry.get("interaction_id")
    hist["updated_at"] = datetime.now().isoformat(timespec="seconds")
    hist_path.write_text(json.dumps(hist, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return hist_path


# ---------------------------------------------------------------------------
# Engine C: FFmpeg Probing, EBU R128 2-Pass Mastering & Visual Audio QA
# ---------------------------------------------------------------------------

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_extract_zip(zip_path: Path, dest_dir: Path) -> list[Path]:
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_resolved = dest_dir.resolve()
    extracted: list[Path] = []
    with zipfile.ZipFile(zip_path, "r") as zf:
        for info in zf.infolist():
            if info.is_dir():
                continue
            member_name = Path(info.filename).name
            if not member_name or not member_name.lower().endswith(AUDIO_EXTENSIONS):
                continue
            target = (dest_dir / member_name).resolve()
            if not target.is_relative_to(dest_resolved):
                raise RuntimeError(f"Unsafe zip member blocked (Zip Slip): {info.filename}")
            with zf.open(info, "r") as src_f, target.open("wb") as dst_f:
                shutil.copyfileobj(src_f, dst_f)
            extracted.append(target)
    return extracted


def probe_audio(path: Path) -> dict[str, Any]:
    ffprobe_bin = None
    try:
        ffprobe_bin = require_binary("ffprobe")
    except Exception:
        ffprobe_bin = None

    if ffprobe_bin:
        cmd = [
            ffprobe_bin,
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(path),
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
        if proc.returncode == 0 and proc.stdout.strip():
            data = json.loads(proc.stdout)
            audio_streams = [s for s in data.get("streams", []) if s.get("codec_type") == "audio"]
            a0 = audio_streams[0] if audio_streams else {}
            fmt = data.get("format", {})
            dur = float(fmt.get("duration") or a0.get("duration") or 0.0)
            return {
                "path": str(path),
                "duration_sec": round(dur, 3),
                "codec_name": a0.get("codec_name", "unknown"),
                "sample_rate": int(a0.get("sample_rate") or 0),
                "channels": int(a0.get("channels") or 0),
                "bits_per_sample": int(a0.get("bits_per_raw_sample") or a0.get("bits_per_sample") or 0),
                "bit_rate": int(fmt.get("bit_rate") or a0.get("bit_rate") or 0),
                "size_bytes": path.stat().st_size,
            }

    ffmpeg_bin = require_binary("ffmpeg")
    proc = subprocess.run(
        [ffmpeg_bin, "-hide_banner", "-i", str(path)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    stderr = proc.stderr
    dur = 0.0
    m_dur = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", stderr)
    if m_dur:
        dur = int(m_dur.group(1)) * 3600 + int(m_dur.group(2)) * 60 + float(m_dur.group(3))
    sr = 0
    m_sr = re.search(r"(\d+)\s*Hz", stderr)
    if m_sr:
        sr = int(m_sr.group(1))
    ch = 2 if "stereo" in stderr.lower() else (1 if "mono" in stderr.lower() else 0)
    codec = "unknown"
    m_cod = re.search(r"Audio:\s*([a-zA-Z0-9_]+)", stderr)
    if m_cod:
        codec = m_cod.group(1)
    return {
        "path": str(path),
        "duration_sec": round(dur, 3),
        "codec_name": codec,
        "sample_rate": sr,
        "channels": ch,
        "bits_per_sample": 24 if "s24" in codec else (16 if "s16" in codec else 0),
        "bit_rate": 0,
        "size_bytes": path.stat().st_size,
    }


def measure_loudness(
    ffmpeg_bin: str,
    path: Path,
    target_i: float = -16.0,
    target_tp: float = -1.0,
    target_lra: float = 8.0,
) -> dict[str, Any]:
    cmd = [
        ffmpeg_bin,
        "-hide_banner",
        "-i",
        str(path),
        "-af",
        f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}:print_format=json",
        "-f",
        "null",
        "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    matches = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", proc.stderr, flags=re.DOTALL)
    if not matches:
        return {"ok": False, "error": "Could not parse loudnorm JSON output"}
    raw = json.loads(matches[-1])

    def _to_float(val: Any) -> float | None:
        try:
            f = float(val)
            return None if (math.isnan(f) or math.isinf(f)) else round(f, 2)
        except Exception:
            return None

    return {
        "ok": True,
        "input_i": _to_float(raw.get("input_i")),
        "input_tp": _to_float(raw.get("input_tp")),
        "input_lra": _to_float(raw.get("input_lra")),
        "input_thresh": _to_float(raw.get("input_thresh")),
        "target_offset": _to_float(raw.get("target_offset")),
    }


def master_audio_file(
    input_path: Path,
    output_wav: Path,
    profile_name: str = "bgm_under_narration",
    target_duration: float | None = None,
    fade_out_sec: float = 1.5,
    fade_in_sec: float = 0.05,
    trim_silence: bool = False,
) -> dict[str, Any]:
    ffmpeg_bin = require_binary("ffmpeg")
    presets_data = load_presets()
    profiles = presets_data["loudness_profiles"]
    if profile_name not in profiles:
        raise ValueError(f"Unknown loudness profile: {profile_name}")
    prof = profiles[profile_name]
    target_i = float(prof["target_i"])
    target_tp = float(prof["target_tp"])
    target_lra = float(prof["target_lra"])
    sr = int(prof["sample_rate"])
    ch = int(prof["channels"])

    output_wav.parent.mkdir(parents=True, exist_ok=True)
    probe_in = probe_audio(input_path)

    with tempfile.TemporaryDirectory(prefix="flow_music_master_") as tmpdir:
        stage_path = Path(tmpdir) / "staged.wav"
        pre_filters: list[str] = []
        if trim_silence:
            pre_filters.append("silenceremove=start_periods=1:start_silence=0.1:start_threshold=-55dB")

        effective_dur = probe_in["duration_sec"]
        if target_duration is not None and target_duration > 0 and (effective_dur <= 0 or target_duration < effective_dur):
            pre_filters.append(f"atrim=0:{target_duration:.3f}")
            pre_filters.append("asetpts=PTS-STARTPTS")
            effective_dur = target_duration

        if fade_in_sec > 0 and effective_dur > fade_in_sec * 2:
            pre_filters.append(f"afade=t=in:st=0:d={fade_in_sec:.3f}")
        if fade_out_sec > 0 and effective_dur > fade_out_sec + 0.2:
            fade_start = max(0.0, effective_dur - fade_out_sec)
            pre_filters.append(f"afade=t=out:st={fade_start:.3f}:d={fade_out_sec:.3f}")

        if pre_filters:
            cmd_stage = [
                ffmpeg_bin,
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(input_path),
                "-af",
                ",".join(pre_filters),
                "-ar",
                str(sr),
                "-ac",
                str(ch),
                "-c:a",
                "pcm_s24le",
                str(stage_path),
            ]
            subprocess.run(cmd_stage, check=True)
            working_in = stage_path
        else:
            working_in = input_path

        meas = measure_loudness(ffmpeg_bin, working_in, target_i, target_tp, target_lra)
        used_two_pass = False
        if (
            meas.get("ok")
            and meas.get("input_i") is not None
            and meas.get("input_tp") is not None
            and meas.get("input_lra") is not None
            and meas.get("input_thresh") is not None
            and meas.get("target_offset") is not None
        ):
            ln_filter = (
                f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}"
                f":measured_I={meas['input_i']}:measured_TP={meas['input_tp']}"
                f":measured_LRA={meas['input_lra']}:measured_thresh={meas['input_thresh']}"
                f":offset={meas['target_offset']}:linear=true"
            )
            used_two_pass = True
        else:
            ln_filter = f"loudnorm=I={target_i}:TP={target_tp}:LRA={target_lra}"

        cmd_out = [
            ffmpeg_bin,
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-i",
            str(working_in),
            "-af",
            ln_filter,
            "-ar",
            str(sr),
            "-ac",
            str(ch),
            "-c:a",
            "pcm_s24le",
            str(output_wav),
        ]
        subprocess.run(cmd_out, check=True)

    probe_out = probe_audio(output_wav)
    meas_out = measure_loudness(ffmpeg_bin, output_wav, target_i, target_tp, target_lra)
    return {
        "ok": True,
        "input_path": str(input_path),
        "output_wav": str(output_wav),
        "loudness_profile": profile_name,
        "target_lufs": target_i,
        "target_tp": target_tp,
        "two_pass_linear": used_two_pass,
        "probe_in": probe_in,
        "probe_out": probe_out,
        "loudness_out": meas_out,
    }


def _find_monospace_font() -> str | None:
    candidates: list[Path] = []
    if sys.platform == "win32":
        candidates.extend(
            [
                Path("C:/Windows/Fonts/consola.ttf"),
                Path("C:/Windows/Fonts/arial.ttf"),
                Path("C:/Windows/Fonts/segoeui.ttf"),
            ]
        )
    elif sys.platform == "darwin":
        candidates.extend(
            [
                Path("/System/Library/Fonts/Menlo.ttc"),
                Path("/System/Library/Fonts/Helvetica.ttc"),
                Path("/Library/Fonts/Arial.ttf"),
            ]
        )
    else:
        candidates.extend(
            [
                Path("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"),
                Path("/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf"),
            ]
        )
    for c in candidates:
        if c.is_file():
            return str(c)
    return None


def _escape_drawtext(text: str) -> str:
    return (
        text.replace("\\", "\\\\")
        .replace(":", "\\:")
        .replace("'", "\\'")
        .replace("%", "\\%")
    )


def generate_audio_audit_board(
    audio_path: Path,
    out_png: Path,
    out_json: Path | None = None,
    expected_profile: str | None = None,
) -> dict[str, Any]:
    ffmpeg_bin = require_binary("ffmpeg")
    out_png.parent.mkdir(parents=True, exist_ok=True)
    probe = probe_audio(audio_path)
    loud = measure_loudness(ffmpeg_bin, audio_path)

    issues: list[str] = []
    if probe["duration_sec"] < 1.0:
        issues.append(f"Audio too short ({probe['duration_sec']}s)")
    if probe["sample_rate"] and probe["sample_rate"] < 44100:
        issues.append(f"Low sample rate ({probe['sample_rate']} Hz)")
    tp = loud.get("input_tp")
    if tp is not None and tp > -0.1:
        issues.append(f"True Peak clipping risk ({tp} dBTP > -0.1 dBTP)")
    lufs = loud.get("input_i")
    if lufs is not None and lufs < -45.0:
        issues.append(f"Near-silent track ({lufs} LUFS)")

    verdict = "PASS" if not issues else "WARN"
    safe_name = re.sub(r"[^\x20-\x7E]", "_", audio_path.name)
    header_line1 = (
        f"FLOW MUSIC / LYRIA 4 QA | {safe_name} | "
        f"{probe['duration_sec']:.2f}s | {probe['sample_rate']}Hz {probe['channels']}ch {probe['codec_name']}"
    )
    header_line2 = (
        f"Integrated: {lufs if lufs is not None else 'N/A'} LUFS | "
        f"True Peak: {tp if tp is not None else 'N/A'} dBTP | "
        f"LRA: {loud.get('input_lra', 'N/A')} LU | "
        f"Profile: {expected_profile or 'custom'} | Verdict: {verdict}"
    )

    with tempfile.TemporaryDirectory(prefix="flow_music_audit_") as tmpdir:
        wave_png = Path(tmpdir) / "wave.png"
        spec_png = Path(tmpdir) / "spec.png"
        banner_png = Path(tmpdir) / "banner.png"

        subprocess.run(
            [
                ffmpeg_bin,
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(audio_path),
                "-filter_complex",
                "color=c=#0f172a:s=1200x240:d=1[bg];"
                "[0:a]aformat=channel_layouts=stereo,showwavespic=s=1200x240:colors=#38bdf8|#a78bfa:scale=sqrt:split_channels=1[w];"
                "[bg][w]overlay=0:0:shortest=1",
                "-frames:v",
                "1",
                str(wave_png),
            ],
            check=True,
        )

        subprocess.run(
            [
                ffmpeg_bin,
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(audio_path),
                "-lavfi",
                "showspectrumpic=s=1200x340:mode=combined:color=intensity:scale=log:legend=1,scale=1200:-1",
                "-frames:v",
                "1",
                str(spec_png),
            ],
            check=True,
        )

        font_file = _find_monospace_font()
        banner_ok = False
        if font_file:
            font_escaped = font_file.replace("\\", "/").replace(":", "\\:")
            color = "#22c55e" if verdict == "PASS" else "#f59e0b"
            dt = (
                f"color=c=#0f172a:s=1200x88:d=1,"
                f"drawtext=fontfile='{font_escaped}':text='{_escape_drawtext(header_line1)}':fontcolor=#f8fafc:fontsize=18:x=20:y=18,"
                f"drawtext=fontfile='{font_escaped}':text='{_escape_drawtext(header_line2)}':fontcolor={color}:fontsize=16:x=20:y=50"
            )
            proc_b = subprocess.run(
                [ffmpeg_bin, "-y", "-hide_banner", "-loglevel", "error", "-f", "lavfi", "-i", dt, "-frames:v", "1", str(banner_png)],
                capture_output=True,
                text=True,
            )
            banner_ok = proc_b.returncode == 0 and banner_png.is_file()

        if banner_ok:
            subprocess.run(
                [
                    ffmpeg_bin,
                    "-y",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-i",
                    str(banner_png),
                    "-i",
                    str(wave_png),
                    "-i",
                    str(spec_png),
                    "-filter_complex",
                    "[0:v][1:v][2:v]vstack=inputs=3",
                    "-frames:v",
                    "1",
                    str(out_png),
                ],
                check=True,
            )
        else:
            subprocess.run(
                [
                    ffmpeg_bin,
                    "-y",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-i",
                    str(wave_png),
                    "-i",
                    str(spec_png),
                    "-filter_complex",
                    "[0:v][1:v]vstack=inputs=2",
                    "-frames:v",
                    "1",
                    str(out_png),
                ],
                check=True,
            )

    result = {
        "ok": len(issues) == 0,
        "verdict": verdict,
        "issues": issues,
        "audio_path": str(audio_path),
        "audit_board_png": str(out_png),
        "probe": probe,
        "loudness": loud,
        "expected_profile": expected_profile,
    }
    if out_json:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        result["audit_json"] = str(out_json)
    return result


# ---------------------------------------------------------------------------
# Subcommand Handlers
# ---------------------------------------------------------------------------

def cmd_doctor(args: argparse.Namespace) -> int:
    platform_id = get_platform_id()
    venv_py = find_managed_venv_python()
    dl_dir = resolve_downloads_dir(args.downloads_dir)
    ws_root = resolve_workspace_root(args.workspace_root)

    ffmpeg_path = None
    ffprobe_path = None
    try:
        ffmpeg_path = require_binary("ffmpeg")
    except Exception:
        pass
    try:
        ffprobe_path = require_binary("ffprobe")
    except Exception:
        pass

    genai_version = None
    genai_ok = False
    try:
        import google.genai as _gg  # type: ignore[import-not-found]

        genai_version = str(getattr(_gg, "__version__", "0.0.0"))
        genai_ok = _is_genai_version_current(genai_version)
    except Exception:
        pass

    api_key_set = bool(get_api_key())
    lyria4_available: bool | None = None
    lyria_models: list[str] = []
    lyria_check_error: str | None = None

    if not args.offline and genai_ok and api_key_set:
        try:
            client = build_genai_client(timeout_sec=30)
            lyria_models = [
                str(m.name)
                for m in client.models.list()
                if "lyria" in str(getattr(m, "name", "")).lower()
            ]
            lyria4_available = any(name.endswith("/lyria-4") or name == "lyria-4" for name in lyria_models)
        except Exception as exc:
            lyria4_available = False
            lyria_check_error = sanitize_error(exc)

    chrome_cdp = check_chrome_cdp()
    plugin_state = check_gemini_api_plugin_status()
    downloads_ready = dl_dir.is_dir()

    engine_a_ready = bool(ffmpeg_path and downloads_ready)
    engine_b_ready = bool(
        genai_ok
        and api_key_set
        and ffmpeg_path
        and (lyria4_available is True if not args.offline else True)
    )
    overall_ok = engine_a_ready and engine_b_ready if args.strict else (engine_a_ready or engine_b_ready)

    report = {
        "ok": overall_ok,
        "strict": bool(args.strict),
        "offline": bool(args.offline),
        "platform": platform_id,
        "python_executable": sys.executable,
        "managed_venv_python": str(venv_py) if venv_py else None,
        "workspace_root": str(ws_root),
        "downloads_dir": str(dl_dir),
        "downloads_ready": downloads_ready,
        "ffmpeg": ffmpeg_path,
        "ffprobe": ffprobe_path,
        "google_genai_version": genai_version,
        "google_genai_ready": genai_ok,
        "gemini_api_key_set": api_key_set,
        "lyria_api_version": LYRIA_API_VERSION,
        "lyria4_model_available": lyria4_available,
        "lyria_models_detected": lyria_models,
        "lyria_check_error": lyria_check_error,
        "chrome_cdp": chrome_cdp,
        "gemini_api_plugin": plugin_state,
        "engine_a_flow_music_ready": engine_a_ready,
        "engine_b_lyria4_api_ready": engine_b_ready,
        "recommended_routing": {
            "interactive_zero_extra_cost": "Engine A: www.flowmusic.app (Member/Ultra credits + browser subagent)",
            "automated_batch_pipeline": "Engine B: Gemini API v1beta / lyria-4 ($0.10/turn, WAV/MP3 + multi-turn edit)",
        },
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if overall_ok else 1


def cmd_plan(args: argparse.Namespace) -> int:
    presets_data = load_presets()
    presets = presets_data["presets"]
    if args.preset not in presets:
        raise ValueError(f"Unknown preset '{args.preset}'. Available: {', '.join(presets.keys())}")
    p = presets[args.preset]

    instrumental = bool(p["instrumental"])
    if args.vocal:
        instrumental = False
    elif args.instrumental:
        instrumental = True

    target_duration = float(args.duration) if args.duration is not None else float(p["target_duration_sec"])
    gen_duration = (
        float(args.gen_duration)
        if args.gen_duration is not None
        else max(float(MIN_LYRIA_SEC), min(float(MAX_LYRIA_SEC), max(target_duration, float(p["generation_duration_sec"]))))
    )
    loudness_profile = args.loudness_profile or p["loudness_profile"]
    project_name = slugify(args.project or args.title)
    out_dir = resolve_project_dir(project_name, args.genre, resolve_workspace_root(args.workspace_root), args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = Path(args.out).expanduser().resolve() if args.out else (out_dir / "song_spec.json")

    if instrumental:
        lyrics_display = ""
        lyrics_vocal_guide = ""
    else:
        theme = args.theme or args.title
        lyrics_display = (
            f"[Verse 1]\n{theme}の朝に 静かに息を吸う\nまだ見えない未来へ 一歩踏み出す\n\n"
            f"[Chorus]\n響けこの想い 空の向こうまで\n僕らの物語が 今ここから始まる\n"
        )
        lyrics_vocal_guide = (
            "[Verse 1]\nあさの ひかりに しずかに いきをすう\nまだ みえない みらいへ いっぽ ふみだす\n\n"
            "[Chorus]\nひびけ このおもい そらの むこうまで\nぼくらの ものがたりが いま ここから はじまる\n"
        )

    spec = {
        "schema_version": 1,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "project": project_name,
        "genre": args.genre,
        "preset": args.preset,
        "engine_preference": args.engine,
        "title": args.title,
        "theme_ja": args.theme or p["label"],
        "lyria_model": args.model or DEFAULT_LYRIA_MODEL,
        "api_version": LYRIA_API_VERSION,
        "instrumental": instrumental,
        "target_duration_sec": target_duration,
        "generation_duration_sec": gen_duration,
        "bpm": args.bpm or p.get("bpm", 110),
        "key": args.key or p.get("key", "C Major"),
        "loudness_profile": loudness_profile,
        "style_prompt": p["style_prompt"],
        "negative_constraints": p["negative_constraints"],
        "song_plan_sections": p.get("song_plan_sections", []),
        "lyrics_display": lyrics_display,
        "lyrics_vocal_guide": lyrics_vocal_guide,
        "reference_audio": [str(Path(r).expanduser().resolve()) for r in (args.reference_audio or [])],
        "nle_export": {
            "sample_rate": 48000,
            "bit_depth": 24,
            "stems_requested": bool(args.stems),
            "fade_out_sec": 1.8 if instrumental else 0.5,
        },
    }
    out_path.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    validation = validate_song_spec(spec)
    print(
        json.dumps(
            {
                "ok": validation["ok"],
                "song_spec_path": str(out_path),
                "project_dir": str(out_dir),
                "validation": validation,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if validation["ok"] else 1


def cmd_validate(args: argparse.Namespace) -> int:
    spec_path = Path(args.spec).expanduser().resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    res = validate_song_spec(spec)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["ok"] else 1


def cmd_prep(args: argparse.Namespace) -> int:
    spec_path = Path(args.spec).expanduser().resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    val = validate_song_spec(spec)
    if not val["ok"] and not args.force:
        print(json.dumps({"ok": False, "error": "Validation failed", "validation": val}, ensure_ascii=False, indent=2))
        return 1

    project_name = slugify(args.project or spec.get("project") or spec.get("title") or "flow_music_project")
    genre = args.genre or spec.get("genre", "davinci")
    project_dir = resolve_project_dir(project_name, genre, resolve_workspace_root(args.workspace_root), args.out_dir)
    project_dir.mkdir(parents=True, exist_ok=True)

    local_spec = project_dir / "song_spec.json"
    if spec_path != local_spec:
        shutil.copy2(spec_path, local_spec)

    lyrics_disp = str(spec.get("lyrics_display", "")).strip()
    if lyrics_disp:
        (project_dir / "lyrics_display.txt").write_text(lyrics_disp + "\n", encoding="utf-8")

    dl_dir = resolve_downloads_dir(args.downloads_dir)
    baseline = snapshot_downloads(dl_dir)
    session_path = project_dir / "flow_music_session.json"

    existing_hashes: list[str] = []
    if session_path.is_file():
        try:
            old_sess = json.loads(session_path.read_text(encoding="utf-8"))
            existing_hashes = list(old_sess.get("ingested_hashes") or [])
        except Exception:
            pass

    session = {
        "schema_version": 1,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "created_epoch": datetime.now().timestamp(),
        "project": project_name,
        "genre": genre,
        "target_url": FLOW_MUSIC_HOME_URL,
        "downloads_dir": str(dl_dir),
        "baseline_files": baseline,
        "ingested_hashes": existing_hashes,
    }
    session_path.write_text(json.dumps(session, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    brief_path = project_dir / "flow_music_agent_brief.md"
    brief_path.write_text(build_flow_music_agent_brief(spec, session_path, project_dir), encoding="utf-8")

    print(
        json.dumps(
            {
                "ok": True,
                "project_dir": str(project_dir),
                "song_spec_path": str(local_spec),
                "session_path": str(session_path),
                "agent_brief_path": str(brief_path),
                "downloads_baseline_count": len(baseline),
                "validation": val,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def _run_api_turn(
    prompt: str,
    model: str,
    audio_format: str,
    reference_audio: list[str],
    previous_interaction_id: str | None,
    project_dir: Path,
    title_slug: str,
    loudness_profile: str,
    target_duration: float | None,
    fade_out_sec: float,
    do_master: bool,
    do_audit: bool,
    output_override: str | None,
    timeout_sec: int,
    dry_run: bool,
) -> dict[str, Any]:
    fmt = audio_format.lower().strip()
    ext = ".wav" if fmt == "wav" else ".mp3"
    hist = load_interactions_history(project_dir)
    next_turn = len(hist.get("turns") or []) + 1
    raw_dir = project_dir / "raw"
    raw_out = (
        Path(output_override).expanduser().resolve()
        if output_override
        else (raw_dir / f"{title_slug}_lyria4_turn{next_turn:02d}{ext}")
    )

    if dry_run:
        payload = build_lyria_request_payload(
            prompt=prompt,
            model=model,
            audio_format=fmt,
            reference_audio=reference_audio,
            previous_interaction_id=previous_interaction_id,
            dry_run=True,
        )
        return {
            "ok": True,
            "status": "DRY_RUN",
            "api_version": LYRIA_API_VERSION,
            "model": model,
            "audio_format": fmt,
            "estimated_cost_usd": 0.10,
            "planned_output_path": str(raw_out),
            "request": payload,
        }

    client = build_genai_client(timeout_sec=timeout_sec)
    payload = build_lyria_request_payload(
        prompt=prompt,
        model=model,
        audio_format=fmt,
        reference_audio=reference_audio,
        previous_interaction_id=previous_interaction_id,
        client=client,
        dry_run=False,
    )
    _, _, errors = _import_genai()
    project_dir.mkdir(parents=True, exist_ok=True)
    raw_out.parent.mkdir(parents=True, exist_ok=True)
    print(f"[Lyria 4] Calling {LYRIA_API_VERSION} interactions.create ({model}, format={fmt}) -> {raw_out.name}")
    try:
        interaction = client.interactions.create(**payload)
    except errors.APIError as exc:
        raise RuntimeError(f"Lyria 4 API error: {sanitize_error(exc)}") from exc

    audio_bytes, audio_mime, plan_text = extract_lyria_outputs(client, interaction)
    raw_out.write_bytes(audio_bytes)

    plan_path: Path | None = None
    if plan_text:
        plan_path = project_dir / f"song_plan_turn{next_turn:02d}.md"
        plan_path.write_text(plan_text + "\n", encoding="utf-8")

    interaction_id = getattr(interaction, "id", None)
    probe_raw = probe_audio(raw_out)
    hist_path = append_interactions_history(
        project_dir,
        {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "interaction_id": interaction_id,
            "previous_interaction_id": previous_interaction_id,
            "model": model,
            "audio_format": fmt,
            "mime_type": audio_mime,
            "prompt_preview": prompt[:300],
            "raw_audio_path": str(raw_out),
            "song_plan_path": str(plan_path) if plan_path else None,
            "duration_sec": probe_raw.get("duration_sec"),
        },
    )

    master_res: dict[str, Any] | None = None
    audit_res: dict[str, Any] | None = None
    if do_master:
        masters_dir = project_dir / "masters"
        out_wav = masters_dir / f"{title_slug}_turn{next_turn:02d}_master_48k24b.wav"
        master_res = master_audio_file(
            input_path=raw_out,
            output_wav=out_wav,
            profile_name=loudness_profile,
            target_duration=target_duration,
            fade_out_sec=fade_out_sec,
        )
        if do_audit:
            board_png = masters_dir / f"audio_audit_board_turn{next_turn:02d}.png"
            board_json = masters_dir / f"audio_audit_turn{next_turn:02d}.json"
            audit_res = generate_audio_audit_board(out_wav, board_png, board_json, expected_profile=loudness_profile)
    elif do_audit:
        board_png = project_dir / f"audio_audit_board_turn{next_turn:02d}.png"
        board_json = project_dir / f"audio_audit_turn{next_turn:02d}.json"
        audit_res = generate_audio_audit_board(raw_out, board_png, board_json, expected_profile=loudness_profile)

    return {
        "ok": True,
        "status": "SUCCESS",
        "interaction_id": interaction_id,
        "previous_interaction_id": previous_interaction_id,
        "model": model,
        "api_version": LYRIA_API_VERSION,
        "mime_type": audio_mime,
        "raw_audio_path": str(raw_out),
        "song_plan_path": str(plan_path) if plan_path else None,
        "history_path": str(hist_path),
        "probe_raw": probe_raw,
        "master": master_res,
        "audit": audit_res,
    }


def cmd_generate(args: argparse.Namespace) -> int:
    spec: dict[str, Any] | None = None
    if args.spec:
        spec_path = Path(args.spec).expanduser().resolve()
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
        val = validate_song_spec(spec)
        if not val["ok"] and not args.force:
            print(json.dumps({"ok": False, "error": "Spec validation failed", "validation": val}, ensure_ascii=False, indent=2))
            return 1
        prompt = args.prompt or compile_lyria_prompt_from_spec(spec)
        project_name = slugify(args.project or spec.get("project") or spec.get("title") or "lyria4_project")
        genre = args.genre or spec.get("genre", "davinci")
        title_slug = slugify(spec.get("title") or project_name)
        loudness_profile = args.loudness_profile or spec.get("loudness_profile", "bgm_under_narration")
        target_dur = args.target_duration if args.target_duration is not None else float(spec.get("target_duration_sec") or 0) or None
        fade_out = args.fade_out if args.fade_out is not None else float(spec.get("nle_export", {}).get("fade_out_sec", 1.5))
        ref_audios = list(args.reference_audio or []) + list(spec.get("reference_audio") or [])
    else:
        if not args.prompt:
            raise ValueError("Provide either a prompt argument or --spec <song_spec.json>.")
        prompt = args.prompt
        project_name = slugify(args.project or "lyria4_direct")
        genre = args.genre or "davinci"
        title_slug = project_name
        loudness_profile = args.loudness_profile or "bgm_under_narration"
        target_dur = args.target_duration
        fade_out = args.fade_out if args.fade_out is not None else 1.5
        ref_audios = list(args.reference_audio or [])

    project_dir = resolve_project_dir(project_name, genre, resolve_workspace_root(args.workspace_root), args.out_dir)
    if not args.dry_run:
        project_dir.mkdir(parents=True, exist_ok=True)

    res = _run_api_turn(
        prompt=prompt,
        model=args.model,
        audio_format=args.format,
        reference_audio=ref_audios,
        previous_interaction_id=None,
        project_dir=project_dir,
        title_slug=title_slug,
        loudness_profile=loudness_profile,
        target_duration=target_dur,
        fade_out_sec=fade_out,
        do_master=bool(args.master),
        do_audit=bool(args.audit),
        output_override=args.output,
        timeout_sec=args.timeout,
        dry_run=bool(args.dry_run),
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_edit(args: argparse.Namespace) -> int:
    spec: dict[str, Any] = {}
    if args.spec:
        spec = json.loads(Path(args.spec).expanduser().resolve().read_text(encoding="utf-8"))
    project_name = slugify(args.project or spec.get("project") or spec.get("title") or "lyria4_direct")
    genre = args.genre or spec.get("genre", "davinci")
    project_dir = resolve_project_dir(project_name, genre, resolve_workspace_root(args.workspace_root), args.out_dir)

    prev_id = (args.previous_interaction_id or "").strip()
    if not prev_id:
        hist = load_interactions_history(project_dir)
        prev_id = str(hist.get("latest_interaction_id") or "").strip()
    if not prev_id:
        raise ValueError(
            f"No --previous-interaction-id provided and no prior interaction found in {project_dir / 'interactions_history.json'}."
        )

    title_slug = slugify(spec.get("title") or project_name)
    loudness_profile = args.loudness_profile or spec.get("loudness_profile", "bgm_under_narration")
    target_dur = args.target_duration if args.target_duration is not None else (float(spec["target_duration_sec"]) if spec.get("target_duration_sec") else None)
    fade_out = args.fade_out if args.fade_out is not None else float(spec.get("nle_export", {}).get("fade_out_sec", 1.5))

    res = _run_api_turn(
        prompt=args.instruction,
        model=args.model,
        audio_format=args.format,
        reference_audio=list(args.reference_audio or []),
        previous_interaction_id=prev_id,
        project_dir=project_dir,
        title_slug=title_slug,
        loudness_profile=loudness_profile,
        target_duration=target_dur,
        fade_out_sec=fade_out,
        do_master=bool(args.master),
        do_audit=bool(args.audit),
        output_override=args.output,
        timeout_sec=args.timeout,
        dry_run=bool(args.dry_run),
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_ingest(args: argparse.Namespace) -> int:
    spec_path = Path(args.spec).expanduser().resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    project_name = slugify(args.project or spec.get("project") or spec.get("title") or "flow_music_project")
    genre = args.genre or spec.get("genre", "davinci")
    project_dir = resolve_project_dir(project_name, genre, resolve_workspace_root(args.workspace_root), args.out_dir)
    raw_dir = project_dir / "raw"
    stems_dir = raw_dir / "stems"
    masters_dir = project_dir / "masters"
    raw_dir.mkdir(parents=True, exist_ok=True)

    session_path = project_dir / "flow_music_session.json"
    session: dict[str, Any] = {}
    if session_path.is_file():
        session = json.loads(session_path.read_text(encoding="utf-8"))
    ingested_hashes = set(session.get("ingested_hashes") or [])

    source_files: list[Path] = []
    if args.input:
        for item in args.input:
            p = Path(item).expanduser().resolve()
            if not p.is_file():
                raise FileNotFoundError(f"Input file not found: {p}")
            source_files.append(p)
    if args.from_downloads:
        dl_dir = resolve_downloads_dir(args.downloads_dir or session.get("downloads_dir"))
        source_files.extend(find_new_downloads(dl_dir, session))

    if not source_files:
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": "No new audio/archive files found to ingest. Pass --input <file> or download approved WAV/Stems first.",
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1

    ingested_audio: list[Path] = []
    ingested_stems: list[Path] = []
    skipped_duplicates: list[str] = []

    for src in source_files:
        h = sha256_file(src)
        if h in ingested_hashes and not args.allow_duplicate:
            skipped_duplicates.append(str(src))
            continue
        ingested_hashes.add(h)

        if src.suffix.lower() in ARCHIVE_EXTENSIONS:
            copied_zip = raw_dir / src.name
            if src.resolve() != copied_zip.resolve():
                shutil.copy2(src, copied_zip)
            ingested_stems.extend(safe_extract_zip(copied_zip, stems_dir))
        else:
            dst = raw_dir / src.name
            if dst.exists() and sha256_file(dst) != h:
                dst = raw_dir / f"{src.stem}_{h[:8]}{src.suffix}"
            if src.resolve() != dst.resolve():
                shutil.copy2(src, dst)
            ingested_audio.append(dst)

    session["ingested_hashes"] = sorted(ingested_hashes)
    session["last_ingest_at"] = datetime.now().isoformat(timespec="seconds")
    session_path.write_text(json.dumps(session, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    master_results: list[dict[str, Any]] = []
    audit_results: list[dict[str, Any]] = []

    profile_name = args.loudness_profile or spec.get("loudness_profile", "bgm_under_narration")
    target_dur = args.target_duration
    if target_dur is None and spec.get("target_duration_sec") and float(spec["target_duration_sec"]) < float(spec.get("generation_duration_sec", 0)):
        target_dur = float(spec["target_duration_sec"])
    fade_out = args.fade_out if args.fade_out is not None else float(spec.get("nle_export", {}).get("fade_out_sec", 1.5))

    targets_for_master = ingested_audio if ingested_audio else ingested_stems
    if args.master:
        for idx, audio_file in enumerate(targets_for_master, start=1):
            suffix = "" if len(targets_for_master) == 1 else f"_take{idx:02d}"
            out_wav = masters_dir / f"{slugify(spec.get('title', project_name))}{suffix}_master_48k24b.wav"
            m_res = master_audio_file(
                input_path=audio_file,
                output_wav=out_wav,
                profile_name=profile_name,
                target_duration=target_dur,
                fade_out_sec=fade_out,
                trim_silence=args.trim_silence,
            )
            master_results.append(m_res)
            if args.audit:
                board_png = masters_dir / f"audio_audit_board{suffix}.png"
                board_json = masters_dir / f"audio_audit{suffix}.json"
                audit_results.append(generate_audio_audit_board(out_wav, board_png, board_json, expected_profile=profile_name))
    elif args.audit:
        for idx, audio_file in enumerate(targets_for_master, start=1):
            suffix = "" if len(targets_for_master) == 1 else f"_take{idx:02d}"
            board_png = project_dir / f"audio_audit_board{suffix}.png"
            board_json = project_dir / f"audio_audit{suffix}.json"
            audit_results.append(generate_audio_audit_board(audio_file, board_png, board_json, expected_profile=profile_name))

    print(
        json.dumps(
            {
                "ok": True,
                "project_dir": str(project_dir),
                "ingested_audio": [str(p) for p in ingested_audio],
                "ingested_stems": [str(p) for p in ingested_stems],
                "skipped_duplicates": skipped_duplicates,
                "masters": master_results,
                "audits": audit_results,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def cmd_audit(args: argparse.Namespace) -> int:
    audio_path = Path(args.audio).expanduser().resolve()
    if not audio_path.is_file():
        raise FileNotFoundError(f"Audio file not found: {audio_path}")
    out_png = Path(args.out_png).expanduser().resolve() if args.out_png else (audio_path.parent / "audio_audit_board.png")
    out_json = Path(args.out_json).expanduser().resolve() if args.out_json else (audio_path.parent / "audio_audit.json")
    res = generate_audio_audit_board(audio_path, out_png, out_json, expected_profile=args.profile)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["ok"] else 1


def classify_stem(name: str) -> str:
    low = name.lower()
    if "vocal" in low or "voice" in low:
        return "vocal"
    if "inst" in low or "backing" in low or "music" in low:
        return "instrumental"
    if "drum" in low or "perc" in low:
        return "drums"
    if "bass" in low:
        return "bass"
    if "guitar" in low:
        return "guitar"
    if "piano" in low or "key" in low:
        return "keys"
    return "other"


def cmd_export_nle(args: argparse.Namespace) -> int:
    spec_path = Path(args.spec).expanduser().resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    project_name = slugify(args.project or spec.get("project") or spec.get("title") or "flow_music_project")
    genre = args.genre or spec.get("genre", "davinci")
    project_dir = resolve_project_dir(project_name, genre, resolve_workspace_root(args.workspace_root), args.out_dir)
    masters_dir = project_dir / "masters"
    stems_dir = project_dir / "raw" / "stems"
    nle_audio_dir = project_dir / "audio"
    nle_audio_dir.mkdir(parents=True, exist_ok=True)

    master_wavs = sorted(masters_dir.glob("*_master_48k24b.wav")) if masters_dir.is_dir() else []
    if not master_wavs:
        raise FileNotFoundError(f"No mastered 48kHz/24bit WAV found in {masters_dir}. Run `ingest --master` or `generate --master` first.")

    primary_master = master_wavs[-1]
    exported_master = nle_audio_dir / primary_master.name
    if primary_master.resolve() != exported_master.resolve():
        shutil.copy2(primary_master, exported_master)

    probe_m = probe_audio(exported_master)
    tracks: list[dict[str, Any]] = [
        {
            "track_slot": "A1" if not spec.get("instrumental", True) else "A2",
            "role": "master_vocal_mix" if not spec.get("instrumental", True) else "bgm_master",
            "file": str(exported_master),
            "duration_sec": probe_m["duration_sec"],
            "sample_rate": probe_m["sample_rate"],
            "ducking_recommended_db": -10.0 if spec.get("instrumental", True) else 0.0,
        }
    ]

    exported_stems: list[dict[str, Any]] = []
    if stems_dir.is_dir():
        slot_idx = 3
        for stem_file in sorted(stems_dir.iterdir()):
            if stem_file.is_file() and stem_file.suffix.lower() in AUDIO_EXTENSIONS:
                role = classify_stem(stem_file.name)
                dst_stem = nle_audio_dir / f"stem_{role}_{stem_file.name}"
                shutil.copy2(stem_file, dst_stem)
                exported_stems.append({"track_slot": f"A{slot_idx}", "role": f"stem_{role}", "file": str(dst_stem)})
                slot_idx += 1

    lyrics_file = project_dir / "lyrics_display.txt"
    nle_lyrics = None
    if lyrics_file.is_file():
        nle_lyrics = nle_audio_dir / "lyrics_display.txt"
        shutil.copy2(lyrics_file, nle_lyrics)

    manifest = {
        "schema_version": 1,
        "exported_at": datetime.now().isoformat(timespec="seconds"),
        "source_engine": "google_flow_music_lyria4_hybrid",
        "target_nle": args.target,
        "project": project_name,
        "genre": genre,
        "title": spec.get("title", project_name),
        "bpm": spec.get("bpm"),
        "key": spec.get("key"),
        "loudness_profile": spec.get("loudness_profile"),
        "primary_master_wav": str(exported_master),
        "tracks": tracks + exported_stems,
        "lyrics_display_file": str(nle_lyrics) if nle_lyrics else None,
        "gemini_video_bgm_override": {
            "bgm_audio_path": str(exported_master),
            "source": "flow_music_lyria4",
        },
        "davinci_import_hint": {
            "media_pool_folder": f"Audio_FlowMusic_{project_name}",
            "timeline_audio_track_index": 2 if spec.get("instrumental", True) else 1,
        },
        "premiere_import_hint": {
            "bin_name": f"Audio_FlowMusic_{project_name}",
            "audio_track_index": 1 if spec.get("instrumental", True) else 0,
        },
    }
    manifest_path = nle_audio_dir / "nle_audio_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    storyboard_updated = None
    if args.update_storyboard:
        sb_path = Path(args.update_storyboard).expanduser().resolve()
        sb = json.loads(sb_path.read_text(encoding="utf-8"))
        sb["external_bgm_wav"] = str(exported_master)
        sb["bgm_source"] = "flow_music_lyria4_hybrid"
        sb_path.write_text(json.dumps(sb, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        storyboard_updated = str(sb_path)

    print(
        json.dumps(
            {
                "ok": True,
                "nle_audio_dir": str(nle_audio_dir),
                "manifest_path": str(manifest_path),
                "primary_master_wav": str(exported_master),
                "stem_count": len(exported_stems),
                "storyboard_updated": storyboard_updated,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


# ---------------------------------------------------------------------------
# CLI Argument Parser
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Google Flow Music x Lyria 4 Hybrid Music Production CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_doc = sub.add_parser("doctor", help="Check venv, google-genai>=3.10.0, lyria-4 API, FFmpeg, Downloads & CDP")
    p_doc.add_argument("--downloads-dir", default=None)
    p_doc.add_argument("--workspace-root", default=None)
    p_doc.add_argument("--offline", action="store_true")
    p_doc.add_argument("--strict", action="store_true", help="Exit non-zero unless both Engine A and Engine B are ready")
    p_doc.set_defaults(func=cmd_doctor)

    p_plan = sub.add_parser("plan", help="Generate Lyria 4 song_spec.json from CM/VP/Vocal presets")
    p_plan.add_argument("--preset", default="cm_30s_cinematic")
    p_plan.add_argument("--title", required=True)
    p_plan.add_argument("--theme", default="")
    p_plan.add_argument("--project", default=None)
    p_plan.add_argument("--genre", default="davinci", choices=ALLOWED_GENRES)
    p_plan.add_argument("--engine", default="flow_music", choices=("flow_music", "api", "hybrid"))
    p_plan.add_argument("--duration", type=float, default=None, help="Final target duration in seconds")
    p_plan.add_argument("--gen-duration", type=float, default=None, help="Lyria 4 generation length (45-300s)")
    p_plan.add_argument("--bpm", type=int, default=None)
    p_plan.add_argument("--key", default=None)
    p_plan.add_argument("--model", default=None)
    p_plan.add_argument("--loudness-profile", default=None)
    p_plan.add_argument("--vocal", action="store_true")
    p_plan.add_argument("--instrumental", action="store_true")
    p_plan.add_argument("--stems", action="store_true")
    p_plan.add_argument("--reference-audio", "-a", action="append", default=[])
    p_plan.add_argument("--workspace-root", default=None)
    p_plan.add_argument("--out-dir", default=None)
    p_plan.add_argument("--out", default=None)
    p_plan.set_defaults(func=cmd_plan)

    p_val = sub.add_parser("validate", help="Validate song_spec.json, Lyria 4 bounds & Japanese mora balance")
    p_val.add_argument("spec")
    p_val.set_defaults(func=cmd_validate)

    p_prep = sub.add_parser("prep", help="Engine A: create www.flowmusic.app browser brief & lock Downloads baseline")
    p_prep.add_argument("spec")
    p_prep.add_argument("--project", default=None)
    p_prep.add_argument("--genre", default=None, choices=ALLOWED_GENRES)
    p_prep.add_argument("--downloads-dir", default=None)
    p_prep.add_argument("--workspace-root", default=None)
    p_prep.add_argument("--out-dir", default=None)
    p_prep.add_argument("--force", action="store_true")
    p_prep.set_defaults(func=cmd_prep)

    p_gen = sub.add_parser("generate", help="Engine B: generate track directly via Gemini API v1beta / lyria-4")
    p_gen.add_argument("prompt", nargs="?", default=None, help="Direct music prompt (optional if --spec is given)")
    p_gen.add_argument("--spec", default=None, help="Path to song_spec.json")
    p_gen.add_argument("--model", default=DEFAULT_LYRIA_MODEL)
    p_gen.add_argument("--format", default="wav", choices=("wav", "mp3"), help="Output audio format (default: wav)")
    p_gen.add_argument("--reference-audio", "-a", action="append", default=[], help="Instrumental reference WAV/MP3 (3s-5m)")
    p_gen.add_argument("--project", default=None)
    p_gen.add_argument("--genre", default=None, choices=ALLOWED_GENRES)
    p_gen.add_argument("--workspace-root", default=None)
    p_gen.add_argument("--out-dir", default=None)
    p_gen.add_argument("--output", "-o", default=None)
    p_gen.add_argument("--master", action="store_true")
    p_gen.add_argument("--audit", action="store_true")
    p_gen.add_argument("--loudness-profile", default=None)
    p_gen.add_argument("--target-duration", type=float, default=None)
    p_gen.add_argument("--fade-out", type=float, default=None)
    p_gen.add_argument("--timeout", type=int, default=300)
    p_gen.add_argument("--force", action="store_true")
    p_gen.add_argument("--dry-run", action="store_true")
    p_gen.set_defaults(func=cmd_generate)

    p_edit = sub.add_parser("edit", help="Engine B: multi-turn stem/section/lyric edit via previous_interaction_id")
    p_edit.add_argument("instruction", help="Edit instruction (stem swap, section rewrite, lyric fix, genre cover, extend)")
    p_edit.add_argument("--previous-interaction-id", default=None, help="Explicit interaction ID (defaults to latest in project)")
    p_edit.add_argument("--spec", default=None)
    p_edit.add_argument("--model", default=DEFAULT_LYRIA_MODEL)
    p_edit.add_argument("--format", default="wav", choices=("wav", "mp3"))
    p_edit.add_argument("--reference-audio", "-a", action="append", default=[])
    p_edit.add_argument("--project", default=None)
    p_edit.add_argument("--genre", default=None, choices=ALLOWED_GENRES)
    p_edit.add_argument("--workspace-root", default=None)
    p_edit.add_argument("--out-dir", default=None)
    p_edit.add_argument("--output", "-o", default=None)
    p_edit.add_argument("--master", action="store_true")
    p_edit.add_argument("--audit", action="store_true")
    p_edit.add_argument("--loudness-profile", default=None)
    p_edit.add_argument("--target-duration", type=float, default=None)
    p_edit.add_argument("--fade-out", type=float, default=None)
    p_edit.add_argument("--timeout", type=int, default=300)
    p_edit.add_argument("--dry-run", action="store_true")
    p_edit.set_defaults(func=cmd_edit)

    p_ing = sub.add_parser("ingest", help="Ingest Flow Music WAV/MP3/Stems, master to 48k/24b & audit")
    p_ing.add_argument("spec")
    p_ing.add_argument("--project", default=None)
    p_ing.add_argument("--genre", default=None, choices=ALLOWED_GENRES)
    p_ing.add_argument("--input", action="append", default=[])
    p_ing.add_argument("--from-downloads", action="store_true")
    p_ing.add_argument("--downloads-dir", default=None)
    p_ing.add_argument("--workspace-root", default=None)
    p_ing.add_argument("--out-dir", default=None)
    p_ing.add_argument("--master", action="store_true")
    p_ing.add_argument("--audit", action="store_true")
    p_ing.add_argument("--loudness-profile", default=None)
    p_ing.add_argument("--target-duration", type=float, default=None)
    p_ing.add_argument("--fade-out", type=float, default=None)
    p_ing.add_argument("--trim-silence", action="store_true")
    p_ing.add_argument("--allow-duplicate", action="store_true")
    p_ing.set_defaults(func=cmd_ingest)

    p_aud = sub.add_parser("audit", help="Generate waveform + spectrogram + LUFS QA board PNG")
    p_aud.add_argument("audio")
    p_aud.add_argument("--out-png", default=None)
    p_aud.add_argument("--out-json", default=None)
    p_aud.add_argument("--profile", default=None)
    p_aud.set_defaults(func=cmd_audit)

    p_nle = sub.add_parser("export-nle", help="Export mastered WAV/Stems & manifest for DaVinci/Premiere/gemini-video")
    p_nle.add_argument("spec")
    p_nle.add_argument("--project", default=None)
    p_nle.add_argument("--genre", default=None, choices=ALLOWED_GENRES)
    p_nle.add_argument("--target", default="davinci", choices=("davinci", "premiere", "gemini-video", "all"))
    p_nle.add_argument("--update-storyboard", default=None)
    p_nle.add_argument("--workspace-root", default=None)
    p_nle.add_argument("--out-dir", default=None)
    p_nle.set_defaults(func=cmd_export_nle)

    return parser


def main(argv: list[str] | None = None) -> int:
    reexec_rc = _maybe_reexec_in_managed_venv(argv)
    if reexec_rc is not None:
        return reexec_rc

    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except Exception as exc:
        print(f"Error: {sanitize_error(exc)}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
