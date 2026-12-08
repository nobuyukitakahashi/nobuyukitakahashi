#!/usr/bin/env python3
"""
Suno x Antigravity Hybrid Music Production CLI (`suno_studio.py`)
=================================================================
Cross-platform (Windows & macOS) zero-external-Python-dependency studio engine for:
  1. CM / Video Instrumental BGM planning & EBU R128 mastering (48kHz / 24bit PCM WAV)
  2. Japanese Vocal (MV / Theme Song) dual-lyrics (Display + Suno Phonetic) validation
  3. Hybrid Execution Bridge:
     - Engine A (Primary when approved): Official Suno Remote MCP (`https://api.suno.com/mcp`)
     - Engine B (Immediate / Studio Precision): AGY `browser` subagent structured brief + Downloads diff ingestion
  4. Visual Audio QA (`audio_audit_board.png`: waveform + spectrogram + LUFS/True Peak metrics)
  5. NLE & Video Suite Bridge (DaVinci Resolve / Premiere Pro / `/gemini-video`)
"""
from __future__ import annotations

import argparse
from datetime import datetime
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Any
import urllib.error
import urllib.request
import zipfile

SUNO_CREATE_URL = "https://suno.com/create"
SUNO_MCP_SIGNUP_URL = "https://suno.com/mcp"
SUNO_MCP_ENDPOINT = "https://api.suno.com/mcp"
SUNO_OAUTH_RESOURCE_META = "https://api.suno.com/.well-known/oauth-protected-resource/mcp"

TEMP_DOWNLOAD_SUFFIXES = (".crdownload", ".part", ".download", ".tmp", ".opdownload")
AUDIO_EXTENSIONS = (".wav", ".mp3", ".flac", ".m4a", ".ogg", ".aac")
ARCHIVE_EXTENSIONS = (".zip",)
ALLOWED_GENRES = ("davinci", "premiere", "aftereffects", "blender", "moho", "web")

# Commonly misread kanji in Suno Japanese vocal synthesis (advisory hints)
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


def resolve_workspace_root(explicit: str | None = None) -> Path:
    if explicit:
        return Path(explicit).expanduser().resolve()
    env_root = os.environ.get("AGY_WORKSPACE_ROOT")
    if env_root and Path(env_root).exists():
        return Path(env_root).expanduser().resolve()
    # Check ancestors of current working directory and script location
    for base in (Path.cwd().resolve(), Path(__file__).resolve()):
        for cand in [base, *base.parents]:
            if (cand / "02_Creative_Dept").is_dir() and (cand / "04_Delivery_Dept").is_dir():
                return cand
    return Path.cwd().resolve()


def resolve_downloads_dir(custom_dir: str | Path | None = None) -> Path:
    """Resolves user Downloads directory across Windows (including redirected Known Folders) and macOS."""
    if custom_dir:
        return Path(custom_dir).expanduser().resolve()
    env_override = os.environ.get("SUNO_DOWNLOADS_DIR") or os.environ.get("FLOW_DOWNLOADS_DIR")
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
    """Resolves `ffmpeg` / `ffprobe` across Windows and macOS even under minimal GUI PATHs."""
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


def slugify(text: str) -> str:
    cleaned = re.sub(r"[^\w\-]+", "_", text.strip(), flags=re.UNICODE)
    cleaned = re.sub(r"_+", "_", cleaned).strip("_")
    return cleaned or "suno_track"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def resolve_project_dir(
    project: str,
    genre: str = "davinci",
    workspace_root: Path | None = None,
    out_dir: str | None = None,
) -> Path:
    if out_dir:
        return Path(out_dir).expanduser().resolve()
    root = workspace_root or resolve_workspace_root()
    g = genre if genre in ALLOWED_GENRES else "davinci"
    return root / "02_Creative_Dept" / g / "drafts" / slugify(project)


def check_suno_mcp_remote(timeout_sec: float = 5.0) -> dict[str, Any]:
    """Read-only probe against public OAuth discovery metadata of official Suno MCP."""
    result: dict[str, Any] = {
        "endpoint": SUNO_MCP_ENDPOINT,
        "oauth_metadata_url": SUNO_OAUTH_RESOURCE_META,
        "reachable": False,
        "scopes_supported": [],
        "error": None,
    }
    try:
        req = urllib.request.Request(
            SUNO_OAUTH_RESOURCE_META,
            headers={"User-Agent": "antigravity-suno-studio/1.0", "Accept": "application/json"},
            method="GET",
        )
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            data = json.loads(raw)
            result["reachable"] = resp.status == 200
            result["scopes_supported"] = data.get("scopes_supported", [])
            result["authorization_servers"] = data.get("authorization_servers", [])
    except Exception as exc:
        result["error"] = str(exc)
    return result


def check_plugin_status() -> dict[str, Any]:
    global_cfg_dir = Path.home() / ".gemini" / "config"
    plugin_dir = global_cfg_dir / "plugins" / "suno-mcp-plugin"
    cfg_path = global_cfg_dir / "config.json"
    installed = (plugin_dir / "plugin.json").is_file()
    enabled = False
    source = "default_disabled"
    if cfg_path.is_file():
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
            p_map = cfg.get("plugins", {}) if isinstance(cfg, dict) else {}
            if isinstance(p_map, dict) and "suno-mcp-plugin" in p_map:
                entry = p_map["suno-mcp-plugin"]
                if isinstance(entry, dict) and "enabled" in entry:
                    enabled = bool(entry["enabled"])
                    source = "config.json"
        except Exception:
            pass
    return {
        "plugin_name": "suno-mcp-plugin",
        "synced_globally": installed,
        "enabled": enabled,
        "status_source": source,
    }


def cmd_doctor(args: argparse.Namespace) -> int:
    ffmpeg_bin = None
    ffprobe_bin = None
    ffmpeg_err = None
    try:
        ffmpeg_bin = require_binary("ffmpeg")
    except Exception as exc:
        ffmpeg_err = str(exc)
    try:
        ffprobe_bin = require_binary("ffprobe")
    except Exception:
        ffprobe_bin = None

    dl_dir = resolve_downloads_dir(args.downloads_dir)
    plugin_state = check_plugin_status()
    mcp_remote = (
        {"skipped": True, "reason": "--offline specified"}
        if args.offline
        else check_suno_mcp_remote()
    )

    primary_engine = "official_mcp" if plugin_state["enabled"] else "browser_hybrid"
    ready = bool(ffmpeg_bin and dl_dir.exists())

    report = {
        "ok": ready,
        "platform": get_platform_id(),
        "python_version": sys.version.split()[0],
        "workspace_root": str(resolve_workspace_root(args.workspace_root)),
        "ffmpeg": ffmpeg_bin,
        "ffprobe": ffprobe_bin,
        "ffmpeg_error": ffmpeg_err,
        "downloads_dir": str(dl_dir),
        "downloads_exists": dl_dir.exists(),
        "suno_mcp_plugin": plugin_state,
        "suno_mcp_remote": mcp_remote,
        "recommended_engine": primary_engine,
        "early_access_signup_url": SUNO_MCP_SIGNUP_URL,
        "guidance": (
            "Official Suno MCP plugin is enabled; use official MCP as primary and AGY browser as Studio fallback."
            if plugin_state["enabled"]
            else (
                "Official Suno MCP is disabled (unapproved or on-demand). "
                "Use AGY built-in `browser` subagent via `suno_studio.py prep` immediately, "
                f"and optionally apply for Early Access at {SUNO_MCP_SIGNUP_URL}."
            )
        ),
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if ready else 1


def estimate_mora_count(line: str) -> int:
    """Estimates Japanese mora count for lyric rhythm checking (ignores brackets and punctuation)."""
    clean = re.sub(r"\[[^\]]*\]", "", line)
    clean = re.sub(r"\([^)]*\)", "", clean)
    clean = re.sub(r"[\s、。,.!?！？「」『』・…ー〜\-]+", "", clean)
    if not clean:
        return 0
    small_kana = set("ゃゅょぁぃぅぇぉャュョァィゥェォ")
    mora = 0
    i = 0
    while i < len(clean):
        ch = clean[i]
        if ch in small_kana:
            i += 1
            continue
        if re.match(r"[A-Za-z0-9]", ch):
            # Group contiguous ASCII word and estimate ~1.5 syllables per 4 chars
            j = i
            while j < len(clean) and re.match(r"[A-Za-z0-9]", clean[j]):
                j += 1
            word = clean[i:j]
            vowels = len(re.findall(r"[aeiouyAEIOUY]+", word))
            mora += max(1, vowels)
            i = j
            continue
        # Kanji roughly averages 2 mora; kana is 1 mora
        if "\u4e00" <= ch <= "\u9fff":
            mora += 2
        else:
            mora += 1
        i += 1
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

    style_tags = str(spec.get("style_tags", "")).strip()
    if not style_tags:
        errors.append("Missing required field: `style_tags`.")
    elif len(style_tags) > 1000:
        errors.append(f"`style_tags` exceeds 1000 chars ({len(style_tags)} chars).")

    lp = str(spec.get("loudness_profile", "bgm_under_narration"))
    if lp not in loudness_profiles:
        errors.append(f"Unknown `loudness_profile`: {lp}. Allowed: {list(loudness_profiles.keys())}")

    instrumental = bool(spec.get("instrumental", True))
    exclude_styles = str(spec.get("exclude_styles", "")).lower()

    if instrumental:
        if "vocal" not in exclude_styles and "singing" not in exclude_styles:
            warnings.append(
                "Instrumental track should include `vocals, singing` in `exclude_styles` to prevent unwanted humming."
            )
    else:
        lyrics_display = str(spec.get("lyrics_display", "")).strip()
        lyrics_phonetic = str(spec.get("lyrics_phonetic_suno", "")).strip()
        if not lyrics_display:
            warnings.append("`lyrics_display` is empty (recommended for MV subtitles / lyrics sheet).")
        if not lyrics_phonetic:
            errors.append("Vocal track requires `lyrics_phonetic_suno` (Suno-optimized phonetic lyrics).")
        else:
            # Check bracket balance
            open_b = lyrics_phonetic.count("[")
            close_b = lyrics_phonetic.count("]")
            if open_b != close_b:
                errors.append(f"Unbalanced metatag brackets in `lyrics_phonetic_suno`: '['={open_b}, ']'={close_b}.")

            has_section_tag = bool(re.search(r"\[(Intro|Verse|Pre-Chorus|Chorus|Bridge|Outro)", lyrics_phonetic, re.I))
            if not has_section_tag:
                warnings.append("No standard section metatags ([Intro]/[Verse]/[Chorus]/[Outro]) found in lyrics.")

            for idx, raw_line in enumerate(lyrics_phonetic.splitlines(), start=1):
                line = raw_line.strip()
                if not line or (line.startswith("[") and line.endswith("]")):
                    continue
                mora = estimate_mora_count(line)
                mora_stats.append({"line": idx, "mora": mora, "text": line[:40]})
                if mora > 22:
                    warnings.append(
                        f"Line {idx} has ~{mora} mora (>22); consider splitting into two lines for clearer Suno phrasing: '{line[:30]}...'"
                    )

            # Advisory check for ambiguous kanji in phonetic lyrics
            found_ambiguous: list[str] = []
            for kanji, reading in AMBIGUOUS_KANJI_HINTS.items():
                if kanji in lyrics_phonetic:
                    found_ambiguous.append(f"{kanji} ({reading})")
            if found_ambiguous:
                warnings.append(
                    "Potentially ambiguous kanji in `lyrics_phonetic_suno` (consider opening to hiragana): "
                    + ", ".join(found_ambiguous[:8])
                )

    return {
        "ok": len(errors) == 0,
        "errors": errors,
        "warnings": warnings,
        "instrumental": instrumental,
        "style_tags_length": len(style_tags),
        "lyric_line_count": len(mora_stats),
        "max_mora": max((m["mora"] for m in mora_stats), default=0),
    }


def cmd_plan(args: argparse.Namespace) -> int:
    presets_data = load_presets()
    presets = presets_data["presets"]
    if args.preset not in presets:
        raise ValueError(f"Unknown preset '{args.preset}'. Available: {', '.join(presets.keys())}")
    p = presets[args.preset]

    instrumental = p["instrumental"]
    if args.vocal:
        instrumental = False
    elif args.instrumental:
        instrumental = True

    duration_sec = args.duration if args.duration is not None else p["default_duration_sec"]
    loudness_profile = args.loudness_profile or p["loudness_profile"]
    project_name = slugify(args.project or args.title)
    out_dir = resolve_project_dir(project_name, args.genre, resolve_workspace_root(args.workspace_root), args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = Path(args.out).expanduser().resolve() if args.out else (out_dir / "song_spec.json")

    structure_lines = p.get("structure_template", [])
    if instrumental:
        lyrics_display = ""
        lyrics_phonetic = "\n".join(structure_lines)
    else:
        theme = args.theme or args.title
        lyrics_display = (
            f"[Intro]\n\n"
            f"[Verse 1]\n{theme}の朝に 静かに息を吸う\nまだ見えない未来へ 一歩踏み出す\n\n"
            f"[Chorus]\n響けこの想い 空の向こうまで\n僕らの物語が 今ここから始まる\n\n"
            f"[Outro]\n"
        )
        lyrics_phonetic = (
            f"{structure_lines[0] if structure_lines else '[Intro]'}\n\n"
            f"[Verse 1 - Intimate Clear Vocal]\n"
            f"あさの ひかりに しずかに いきをすう\n"
            f"まだ みえない みらいへ いっぽ ふみだす\n\n"
            f"[Chorus - Anthemic Soaring Vocal]\n"
            f"ひびけ このおもい そらの むこうまで\n"
            f"ぼくらの ものがたりが いま ここから はじまる\n\n"
            f"[Outro - Clean Natural End]\n"
        )

    spec = {
        "schema_version": 1,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "project": project_name,
        "genre": args.genre,
        "preset": args.preset,
        "title": args.title,
        "theme_ja": args.theme or p["label"],
        "suno_plan": "Pro",
        "suno_model": args.model or p.get("suno_model", "v5.5"),
        "instrumental": instrumental,
        "target_duration_sec": duration_sec,
        "bpm": args.bpm or p.get("bpm", 110),
        "key": p.get("key", "C Major"),
        "loudness_profile": loudness_profile,
        "persona_name": args.persona or "",
        "style_tags": p["style_tags"],
        "exclude_styles": p["exclude_styles"],
        "structure_notes": structure_lines,
        "lyrics_display": lyrics_display,
        "lyrics_phonetic_suno": lyrics_phonetic,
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
                "ok": True,
                "song_spec_path": str(out_path),
                "project_dir": str(out_dir),
                "validation": validation,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def cmd_validate(args: argparse.Namespace) -> int:
    spec_path = Path(args.spec).expanduser().resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    res = validate_song_spec(spec)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["ok"] else 1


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
            snap[entry.name] = {
                "size": st.st_size,
                "mtime": st.st_mtime,
            }
        except OSError:
            continue
    return snap


def build_agent_brief(spec: dict[str, Any], session_path: Path, project_dir: Path) -> str:
    instrumental = bool(spec.get("instrumental", True))
    mode_label = "Instrumental ON (CM / Video BGM)" if instrumental else "Instrumental OFF (Vocal Track)"
    persona = str(spec.get("persona_name", "")).strip()
    stems_req = bool(spec.get("nle_export", {}).get("stems_requested", False))

    lines = [
        f"# Suno Pro Browser Agent Brief: {spec.get('title', 'Untitled')}",
        "",
        "## 0. Mandatory Safety & Quota Governance Rules",
        "1. **NO CAPTCHA / ANTI-BOT BYPASS**: If Cloudflare Turnstile, hCaptcha, 'verify you are human', or a login screen appears, **STOP IMMEDIATELY** and report `BLOCKED_NEEDS_USER_ACTION` so the human operator can complete authentication directly in the visible browser window.",
        "2. **2-STAGE SELECTION GATE (Pro Monthly Download Protection)**:",
        "   - **Stage 1 (Generate & Preview ONLY)**: Submit the generation, wait for the 2 candidate tracks to finish, and return their titles, durations, and Suno Web URLs to the user. **DO NOT click Download WAV / MP3 / Stems yet.**",
        "   - **Stage 2 (Approved Export ONLY)**: After the user approves a specific take, open the approved track menu (`...`) and click **Download -> WAV Audio**"
        + (" (and **Get Stems -> Vocal + Instrumental** if requested)." if stems_req else "."),
        "",
        "## 1. Target URL & Mode",
        f"- **URL**: `{SUNO_CREATE_URL}`",
        "- **Mode**: Switch **Custom** mode **ON**.",
        f"- **Model**: Select **`{spec.get('suno_model', 'v5.5')}`** (or latest available Pro model).",
        f"- **Vocal / Instrumental Toggle**: **{mode_label}**",
    ]
    if persona:
        lines.append(f"- **Persona / Voice**: Select saved Persona **`{persona}`**")

    lines.extend(
        [
            "",
            "## 2. Exact Input Fields to Populate",
            f"- **Title**: `{spec.get('title', '')}`",
            "",
            "### Style of Music (`Styles`)",
            "```text",
            str(spec.get("style_tags", "")),
            "```",
            "",
            "### Exclude Styles (Advanced Options -> `Exclude styles`)",
            "```text",
            str(spec.get("exclude_styles", "")),
            "```",
        ]
    )

    if not instrumental:
        lines.extend(
            [
                "",
                "### Lyrics (Suno Phonetic-Optimized Text)",
                "```text",
                str(spec.get("lyrics_phonetic_suno", "")),
                "```",
            ]
        )
    else:
        lines.extend(
            [
                "",
                "### Instrumental Structure Reference",
                "*(Ensure `Instrumental` toggle is ON. If Suno Studio / Custom allows structural prompt cues alongside instrumental mode, keep structure aligned with below:)*",
                "```text",
                "\n".join(spec.get("structure_notes", [])),
                "```",
            ]
        )

    lines.extend(
        [
            "",
            "## 3. Session & Post-Download Ingest Metadata",
            f"- **Project Dir**: `{project_dir}`",
            f"- **Session Snapshot**: `{session_path}`",
            f"- **Next Command (after Stage 2 WAV download)**:",
            f"  `python suno_studio.py ingest \"{project_dir / 'song_spec.json'}\" --project \"{spec.get('project', '')}\" --genre \"{spec.get('genre', 'davinci')}\" --from-downloads --master --audit`",
        ]
    )
    return "\n".join(lines) + "\n"


def cmd_prep(args: argparse.Namespace) -> int:
    spec_path = Path(args.spec).expanduser().resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    val = validate_song_spec(spec)
    if not val["ok"] and not args.force:
        print(json.dumps({"ok": False, "error": "Validation failed", "validation": val}, ensure_ascii=False, indent=2))
        return 1

    project_name = slugify(args.project or spec.get("project") or spec.get("title") or "suno_project")
    genre = args.genre or spec.get("genre", "davinci")
    project_dir = resolve_project_dir(project_name, genre, resolve_workspace_root(args.workspace_root), args.out_dir)
    project_dir.mkdir(parents=True, exist_ok=True)

    # Copy spec into project dir if stored elsewhere
    local_spec = project_dir / "song_spec.json"
    if spec_path != local_spec:
        shutil.copy2(spec_path, local_spec)

    # Save display lyrics file for NLE subtitles if present
    lyrics_disp = str(spec.get("lyrics_display", "")).strip()
    if lyrics_disp:
        (project_dir / "lyrics_display.txt").write_text(lyrics_disp + "\n", encoding="utf-8")

    dl_dir = resolve_downloads_dir(args.downloads_dir)
    baseline = snapshot_downloads(dl_dir)
    session_path = project_dir / "suno_session.json"
    session = {
        "schema_version": 1,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "created_epoch": datetime.now().timestamp(),
        "project": project_name,
        "genre": genre,
        "downloads_dir": str(dl_dir),
        "baseline_files": baseline,
        "ingested_hashes": [],
    }
    session_path.write_text(json.dumps(session, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    brief_path = project_dir / "suno_agent_brief.md"
    brief_path.write_text(build_agent_brief(spec, session_path, project_dir), encoding="utf-8")

    plugin_state = check_plugin_status()
    print(
        json.dumps(
            {
                "ok": True,
                "project_dir": str(project_dir),
                "song_spec_path": str(local_spec),
                "session_path": str(session_path),
                "agent_brief_path": str(brief_path),
                "downloads_baseline_count": len(baseline),
                "recommended_engine": "official_mcp" if plugin_state["enabled"] else "browser_hybrid",
                "validation": val,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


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

    # Fallback via ffmpeg stderr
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
    return {
        "path": str(path),
        "duration_sec": round(dur, 3),
        "codec_name": "unknown",
        "sample_rate": sr,
        "channels": ch,
        "bits_per_sample": 0,
        "bit_rate": 0,
        "size_bytes": path.stat().st_size,
    }


def measure_loudness(ffmpeg_bin: str, path: Path, target_i: float = -16.0, target_tp: float = -1.0, target_lra: float = 8.0) -> dict[str, Any]:
    """Runs FFmpeg loudnorm measurement pass and parses JSON metrics."""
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
    stderr = proc.stderr
    # Extract the JSON object emitted by loudnorm filter
    matches = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", stderr, flags=re.DOTALL)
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

    with tempfile.TemporaryDirectory(prefix="suno_master_") as tmpdir:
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

        # Pass 1: Measure loudness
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

        # Pass 2: Render 48kHz / 24bit PCM WAV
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
    header_line1 = (
        f"SUNO AUDIO QA BOARD | {audio_path.name} | "
        f"{probe['duration_sec']:.2f}s | {probe['sample_rate']}Hz {probe['channels']}ch {probe['codec_name']}"
    )
    header_line2 = (
        f"Integrated: {lufs if lufs is not None else 'N/A'} LUFS | "
        f"True Peak: {tp if tp is not None else 'N/A'} dBTP | "
        f"LRA: {loud.get('input_lra', 'N/A')} LU | "
        f"Profile: {expected_profile or 'custom'} | Verdict: {verdict}"
    )

    with tempfile.TemporaryDirectory(prefix="suno_audit_") as tmpdir:
        wave_png = Path(tmpdir) / "wave.png"
        spec_png = Path(tmpdir) / "spec.png"
        banner_png = Path(tmpdir) / "banner.png"

        # 1. Waveform (1200x240 on dark slate background)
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
                "[0:a]aformat=channel_layouts=stereo,showwavespic=s=1200x240:colors=#38bdf8|#818cf8:scale=sqrt:split_channels=1[w];"
                "[bg][w]overlay=0:0:shortest=1",
                "-frames:v",
                "1",
                str(wave_png),
            ],
            check=True,
        )

        # 2. Spectrogram (scaled to exact 1200px width including legend)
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

        # 3. Header banner with text (graceful fallback if font/drawtext unavailable)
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
                [
                    ffmpeg_bin,
                    "-y",
                    "-hide_banner",
                    "-loglevel",
                    "error",
                    "-f",
                    "lavfi",
                    "-i",
                    dt,
                    "-frames:v",
                    "1",
                    str(banner_png),
                ],
                capture_output=True,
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

    audit_report = {
        "ok": verdict == "PASS",
        "verdict": verdict,
        "issues": issues,
        "audio_path": str(audio_path),
        "audit_board_png": str(out_png),
        "audit_board_bytes": out_png.stat().st_size,
        "probe": probe,
        "loudness": loud,
        "expected_profile": expected_profile,
    }
    if out_json:
        out_json.parent.mkdir(parents=True, exist_ok=True)
        out_json.write_text(json.dumps(audit_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return audit_report


def safe_extract_zip(zip_path: Path, dest_dir: Path) -> list[Path]:
    """Extracts audio files from a Suno stems ZIP archive with Zip Slip protection."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    extracted: list[Path] = []
    dest_resolved = dest_dir.resolve()
    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            if member.is_dir():
                continue
            member_name = Path(member.filename).name
            if not member_name or not member_name.lower().endswith(AUDIO_EXTENSIONS):
                continue
            target = (dest_dir / member_name).resolve()
            if not str(target).startswith(str(dest_resolved)):
                raise RuntimeError(f"Unsafe zip path detected: {member.filename}")
            with zf.open(member, "r") as src, target.open("wb") as dst:
                shutil.copyfileobj(src, dst)
            extracted.append(target)
    return extracted


def find_new_downloads(dl_dir: Path, session: dict[str, Any]) -> list[Path]:
    baseline = session.get("baseline_files", {})
    created_epoch = float(session.get("created_epoch", 0.0))
    candidates: list[tuple[float, Path]] = []
    if not dl_dir.is_dir():
        return []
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
        except OSError:
            continue
        prev = baseline.get(entry.name)
        if prev is None:
            if st.st_mtime >= created_epoch - 2.0:
                candidates.append((st.st_mtime, entry))
        else:
            if st.st_size != prev.get("size") or st.st_mtime > float(prev.get("mtime", 0.0)) + 0.5:
                candidates.append((st.st_mtime, entry))
    candidates.sort(key=lambda x: x[0])
    return [p for _, p in candidates]


def cmd_ingest(args: argparse.Namespace) -> int:
    spec_path = Path(args.spec).expanduser().resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    project_name = slugify(args.project or spec.get("project") or spec.get("title") or "suno_project")
    genre = args.genre or spec.get("genre", "davinci")
    project_dir = resolve_project_dir(project_name, genre, resolve_workspace_root(args.workspace_root), args.out_dir)
    raw_dir = project_dir / "raw"
    stems_dir = raw_dir / "stems"
    masters_dir = project_dir / "masters"
    raw_dir.mkdir(parents=True, exist_ok=True)
    masters_dir.mkdir(parents=True, exist_ok=True)

    session_path = project_dir / "suno_session.json"
    session: dict[str, Any] = (
        json.loads(session_path.read_text(encoding="utf-8"))
        if session_path.is_file()
        else {"baseline_files": {}, "created_epoch": 0.0, "ingested_hashes": []}
    )
    ingested_hashes: set[str] = set(session.get("ingested_hashes", []))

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
                    "error": "No new audio/archive files found to ingest. Pass --input <file> or download approved WAV first.",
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
            extracted = safe_extract_zip(copied_zip, stems_dir)
            ingested_stems.extend(extracted)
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
                a_res = generate_audio_audit_board(out_wav, board_png, board_json, expected_profile=profile_name)
                audit_results.append(a_res)
    elif args.audit:
        for idx, audio_file in enumerate(targets_for_master, start=1):
            suffix = "" if len(targets_for_master) == 1 else f"_take{idx:02d}"
            board_png = project_dir / f"audio_audit_board{suffix}.png"
            board_json = project_dir / f"audio_audit{suffix}.json"
            a_res = generate_audio_audit_board(audio_file, board_png, board_json, expected_profile=profile_name)
            audit_results.append(a_res)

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
    return "other"


def cmd_export_nle(args: argparse.Namespace) -> int:
    spec_path = Path(args.spec).expanduser().resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    project_name = slugify(args.project or spec.get("project") or spec.get("title") or "suno_project")
    genre = args.genre or spec.get("genre", "davinci")
    project_dir = resolve_project_dir(project_name, genre, resolve_workspace_root(args.workspace_root), args.out_dir)
    masters_dir = project_dir / "masters"
    stems_dir = project_dir / "raw" / "stems"
    nle_audio_dir = project_dir / "audio"
    nle_audio_dir.mkdir(parents=True, exist_ok=True)

    master_wavs = sorted(masters_dir.glob("*_master_48k24b.wav")) if masters_dir.is_dir() else []
    if not master_wavs:
        raise FileNotFoundError(f"No mastered 48kHz/24bit WAV found in {masters_dir}. Run `ingest --master` first.")

    primary_master = master_wavs[0]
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
                exported_stems.append(
                    {
                        "track_slot": f"A{slot_idx}",
                        "role": f"stem_{role}",
                        "file": str(dst_stem),
                    }
                )
                slot_idx += 1

    lyrics_file = project_dir / "lyrics_display.txt"
    nle_lyrics = None
    if lyrics_file.is_file():
        nle_lyrics = nle_audio_dir / "lyrics_display.txt"
        shutil.copy2(lyrics_file, nle_lyrics)

    manifest = {
        "schema_version": 1,
        "exported_at": datetime.now().isoformat(timespec="seconds"),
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
            "replaces_lyria_bgm": True,
        },
        "davinci_import_hint": {
            "media_pool_folder": f"Audio_Suno_{project_name}",
            "timeline_audio_track_index": 2 if spec.get("instrumental", True) else 1,
        },
        "premiere_import_hint": {
            "bin_name": f"Audio_Suno_{project_name}",
            "audio_track_index": 1 if spec.get("instrumental", True) else 0,
        },
    }
    manifest_path = nle_audio_dir / "nle_audio_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Optional direct hook into gemini-video storyboard.json
    storyboard_updated = None
    if args.update_storyboard:
        sb_path = Path(args.update_storyboard).expanduser().resolve()
        sb = json.loads(sb_path.read_text(encoding="utf-8"))
        sb["external_bgm_wav"] = str(exported_master)
        sb["bgm_source"] = "suno_pro_hybrid"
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


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Suno x AGY Hybrid Music Production CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_doc = sub.add_parser("doctor", help="Check FFmpeg, Downloads, Suno MCP remote & plugin state")
    p_doc.add_argument("--downloads-dir", default=None)
    p_doc.add_argument("--workspace-root", default=None)
    p_doc.add_argument("--offline", action="store_true")
    p_doc.set_defaults(func=cmd_doctor)

    p_plan = sub.add_parser("plan", help="Generate song_spec.json from CM/Vocal presets")
    p_plan.add_argument("--preset", default="cm_30s_cinematic")
    p_plan.add_argument("--title", required=True)
    p_plan.add_argument("--theme", default="")
    p_plan.add_argument("--project", default=None)
    p_plan.add_argument("--genre", default="davinci", choices=ALLOWED_GENRES)
    p_plan.add_argument("--duration", type=float, default=None)
    p_plan.add_argument("--bpm", type=int, default=None)
    p_plan.add_argument("--model", default=None)
    p_plan.add_argument("--persona", default="")
    p_plan.add_argument("--loudness-profile", default=None)
    p_plan.add_argument("--vocal", action="store_true")
    p_plan.add_argument("--instrumental", action="store_true")
    p_plan.add_argument("--stems", action="store_true")
    p_plan.add_argument("--workspace-root", default=None)
    p_plan.add_argument("--out-dir", default=None)
    p_plan.add_argument("--out", default=None)
    p_plan.set_defaults(func=cmd_plan)

    p_val = sub.add_parser("validate", help="Validate song_spec.json, Japanese mora balance & metatags")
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

    p_ing = sub.add_parser("ingest", help="Ingest approved Suno WAV/Stems, master to 48k/24b & audit")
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
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
