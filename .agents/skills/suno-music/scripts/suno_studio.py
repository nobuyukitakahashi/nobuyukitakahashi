#!/usr/bin/env python3
"""
Suno Premier x Antigravity Hybrid Music & Studio Production CLI (`suno_studio.py`)
==================================================================================
Cross-platform (Windows & macOS) zero-external-Python-dependency studio engine for:
  1. 3-Layer Hybrid Control Orchestration (Suno Premier + Suno Studio 2.1):
     - Layer 1 (MCP API): Official Suno Remote MCP (`https://api.suno.com/mcp`, OAuth 2.1, ~63 tools)
       for library search, credit check, generation, covers, 12-part stem separation & MIDI extraction
     - Layer 2 (Browser DAW): AGY `browser` subagent structured briefs for **Suno Studio (`https://suno.com/studio`)**
       multitrack editing, 12-stem remixing, Video Track scoring, Vocal Tune, MIDI-as-Prompt & uncapped exports
     - Layer 3 (Local Post & QA): FFmpeg 48kHz/24bit EBU R128 mastering, unity-gain 48k/24b stem prep & MIDI ingest
  2. Commercial Rights Provenance Guard (`06_Legal_Dept` compliance: Premier/Pro native vs Free-tier remake check)
  3. Japanese Vocal (MV / Theme Song / Brand Jingle) dual-lyrics (Display + Suno Phonetic) & mora validation
  4. Visual Audio QA (`audio_audit_board.png`: waveform + spectrogram + LUFS/True Peak metrics)
  5. NLE & Video Suite Bridge (DaVinci Resolve / Premiere Pro / After Effects / `/gemini-video`)
"""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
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
SUNO_STUDIO_URL = "https://suno.com/studio"
SUNO_LIBRARY_URL = "https://suno.com/me"
SUNO_MCP_INFO_URL = "https://suno.com/mcp"
SUNO_MCP_ENDPOINT = "https://api.suno.com/mcp"
SUNO_OAUTH_RESOURCE_META = "https://api.suno.com/.well-known/oauth-protected-resource/mcp"

TEMP_DOWNLOAD_SUFFIXES = (".crdownload", ".part", ".download", ".tmp", ".opdownload")
AUDIO_EXTENSIONS = (".wav", ".mp3", ".flac", ".m4a", ".ogg", ".aac")
MIDI_EXTENSIONS = (".mid", ".midi")
ARCHIVE_EXTENSIONS = (".zip",)
ALLOWED_GENRES = ("davinci", "premiere", "aftereffects", "blender", "moho", "web")
WORKFLOW_MODES = ("create", "studio", "stems-midi", "cover-remake")
SOURCE_TIERS = ("premier", "pro", "free_unknown")
SUNO_PLANS = ("Premier", "Pro")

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
    "飯田": "いいだ",
    "電力": "でんりょく / でんりき",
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


def get_local_agy_state_file() -> Path:
    override = os.environ.get("AGY_LOCAL_STATE_DIR", "").strip()
    if override:
        return Path(override).expanduser().resolve() / "fleet_local_state.json"
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA", str(Path.home() / "AppData/Local")))
        return base / "agy" / "fleet_local_state.json"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "agy" / "fleet_local_state.json"
    return Path.home() / ".local" / "state" / "agy" / "fleet_local_state.json"


def read_mcp_lease_status() -> dict[str, Any]:
    sf = get_local_agy_state_file()
    if not sf.is_file():
        return {"profile": "core", "active_for_suno": False, "expires_at": None, "sticky": False, "state_file": str(sf)}
    try:
        st = json.loads(sf.read_text(encoding="utf-8"))
    except Exception:
        return {"profile": "core", "active_for_suno": False, "expires_at": None, "sticky": False, "state_file": str(sf)}
    raw_prof = str(st.get("pluginProfile") or "core").lower()
    if raw_prof not in ("design", "suno", "media"):
        return {"profile": "core", "active_for_suno": False, "expires_at": None, "sticky": False, "state_file": str(sf)}
    if st.get("pluginProfileSticky") is True:
        return {
            "profile": raw_prof,
            "active_for_suno": raw_prof in ("suno", "media"),
            "expires_at": None,
            "sticky": True,
            "state_file": str(sf),
        }
    exp_s = str(st.get("pluginProfileExpiresAt") or "").strip()
    if exp_s:
        try:
            exp_dt = datetime.fromisoformat(exp_s.replace("Z", "+00:00"))
            if exp_dt.tzinfo is None:
                exp_dt = exp_dt.replace(tzinfo=timezone.utc)
            if exp_dt > datetime.now(timezone.utc):
                return {
                    "profile": raw_prof,
                    "active_for_suno": raw_prof in ("suno", "media"),
                    "expires_at": exp_s,
                    "sticky": False,
                    "state_file": str(sf),
                }
        except Exception:
            pass
    return {"profile": "core", "active_for_suno": False, "expires_at": None, "sticky": False, "state_file": str(sf)}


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
            headers={"User-Agent": "antigravity-suno-studio/2.0", "Accept": "application/json"},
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
    """Checks `suno-mcp-plugin` installation & enablement via `agy plugin list --json` (without reading config.json)."""
    global_cfg_dir = Path.home() / ".gemini" / "config"
    plugin_dir = global_cfg_dir / "plugins" / "suno-mcp-plugin"
    installed = (plugin_dir / "plugin.json").is_file()
    enabled = False
    source = "disk_manifest_default"

    agy_candidates = ["agy.exe", "agy"] if sys.platform == "win32" else ["agy"]
    agy_bin = None
    for name in agy_candidates:
        found = shutil.which(name)
        if found:
            agy_bin = found
            break
    if not agy_bin:
        for cand in [
            Path.home() / ".gemini" / "bin" / ("agy.exe" if sys.platform == "win32" else "agy"),
            Path(os.environ.get("LOCALAPPDATA", "")) / "agy" / "bin" / "agy.exe",
        ]:
            if cand.is_file():
                agy_bin = str(cand)
                break

    if agy_bin:
        try:
            proc = subprocess.run(
                [agy_bin, "plugin", "list", "--json"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=8,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                items = json.loads(proc.stdout)
                if isinstance(items, list):
                    for item in items:
                        if isinstance(item, dict) and str(item.get("name") or item.get("id") or "") == "suno-mcp-plugin":
                            installed = True
                            enabled = bool(item.get("enabled", False))
                            source = "agy_plugin_list"
                            break
        except Exception:
            pass

    return {
        "plugin_name": "suno-mcp-plugin",
        "customization_uri": "customization://suno-mcp-plugin",
        "synced_globally": installed,
        "enabled": enabled,
        "status_source": source,
    }


def cmd_mcp_lease(args: argparse.Namespace) -> int:
    """Manages 12-hour TTL JIT plugin profile lease in fleet_local_state.json so SessionStart auto-sync preserves Suno MCP."""
    action = args.action
    sf = get_local_agy_state_file()
    if action == "status":
        status = read_mcp_lease_status()
        status["plugin"] = check_plugin_status()
        print(json.dumps({"ok": True, **status}, ensure_ascii=False, indent=2))
        return 0

    sf.parent.mkdir(parents=True, exist_ok=True)
    prev: dict[str, Any] = {}
    if sf.is_file():
        try:
            loaded = json.loads(sf.read_text(encoding="utf-8"))
            if isinstance(loaded, dict):
                prev = loaded
        except Exception:
            prev = {}

    now_utc = datetime.now(timezone.utc)
    if action == "hold":
        hrs = max(0.25, float(args.hours))
        exp = (now_utc + timedelta(hours=hrs)).isoformat().replace("+00:00", "Z")
        target_prof = "media" if args.media else "suno"
        prev["pluginProfile"] = target_prof
        prev["pluginProfileUpdatedAt"] = now_utc.isoformat().replace("+00:00", "Z")
        prev["pluginProfileSticky"] = False
        prev["pluginProfileExpiresAt"] = exp
    elif action == "release":
        prev["pluginProfile"] = "core"
        prev["pluginProfileUpdatedAt"] = now_utc.isoformat().replace("+00:00", "Z")
        prev["pluginProfileSticky"] = False
        prev["pluginProfileExpiresAt"] = None

    sf.write_text(json.dumps(prev, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    res = read_mcp_lease_status()
    res["plugin"] = check_plugin_status()
    res["ui_toggle_hint"] = "Toggle `suno-mcp-plugin` live at customization://suno-mcp-plugin"
    print(json.dumps({"ok": True, "action": action, **res}, ensure_ascii=False, indent=2))
    return 0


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
    lease_state = read_mcp_lease_status()
    mcp_remote = (
        {"skipped": True, "reason": "--offline specified"}
        if args.offline
        else check_suno_mcp_remote()
    )

    primary_engine = "official_mcp_plus_studio_browser" if plugin_state["enabled"] else "studio_browser_hybrid"
    ready = bool(ffmpeg_bin and dl_dir.exists())

    report = {
        "ok": ready,
        "suno_subscription_tier": "Premier",
        "premier_capabilities": {
            "monthly_credits": 10000,
            "standard_library_downloads_per_month": 60,
            "suno_studio_url": SUNO_STUDIO_URL,
            "suno_studio_exports_uncapped": True,
            "multi_stem_separation_parts": 12,
            "midi_transcription": True,
            "video_track_scoring": True,
        },
        "platform": get_platform_id(),
        "python_version": sys.version.split()[0],
        "workspace_root": str(resolve_workspace_root(args.workspace_root)),
        "ffmpeg": ffmpeg_bin,
        "ffprobe": ffprobe_bin,
        "ffmpeg_error": ffmpeg_err,
        "downloads_dir": str(dl_dir),
        "downloads_exists": dl_dir.exists(),
        "suno_mcp_plugin": plugin_state,
        "suno_mcp_jit_lease": lease_state,
        "suno_mcp_remote": mcp_remote,
        "recommended_engine": primary_engine,
        "mcp_info_url": SUNO_MCP_INFO_URL,
        "guidance": (
            "Official Suno MCP (`suno-mcp-plugin`) is ENABLED. Use MCP tools (`library-search`, `account-usage`, "
            "`audio-create`, `audio-covers-create`, `audio-stems-create`, `audio-midi`) for API actions, and AGY "
            f"`browser` subagent on {SUNO_STUDIO_URL} for Suno Studio multitrack DAW timeline, Video Track scoring & Vocal Tune."
            if plugin_state["enabled"]
            else (
                "Official Suno MCP (`suno-mcp-plugin`) is currently disabled (0-token idle isolation). "
                "To use MCP + Studio hybrid control: 1) run `python suno_studio.py mcp-lease hold`, "
                "2) toggle [suno-mcp-plugin](customization://suno-mcp-plugin) ON in Antigravity UI (live, no restart), "
                f"or proceed immediately via `suno_studio.py prep --mode studio` + AGY `browser` subagent on {SUNO_STUDIO_URL}."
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
            j = i
            while j < len(clean) and re.match(r"[A-Za-z0-9]", clean[j]):
                j += 1
            word = clean[i:j]
            vowels = len(re.findall(r"[aeiouyAEIOUY]+", word))
            mora += max(1, vowels)
            i = j
            continue
        if "\u4e00" <= ch <= "\u9fff":
            mora += 2
        else:
            mora += 1
        i += 1
    return mora


def validate_song_spec(spec: dict[str, Any], strict_commercial: bool = False) -> dict[str, Any]:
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

    # Commercial rights provenance check (06_Legal_Dept safeguard)
    prov = spec.get("commercial_provenance") if isinstance(spec.get("commercial_provenance"), dict) else {}
    source_tier = str(prov.get("source_tier") or spec.get("source_tier") or "premier").strip().lower()
    remake_resolved = bool(prov.get("premier_remake_completed", False))
    if source_tier not in SOURCE_TIERS:
        warnings.append(f"Unrecognized `source_tier` '{source_tier}' (expected one of {list(SOURCE_TIERS)}).")
    elif source_tier == "free_unknown" and not remake_resolved:
        legal_msg = (
            "[06_Legal_Dept Commercial Rights Guard] Track has `source_tier=free_unknown`. "
            "Suno Terms do NOT automatically grant retroactive commercial rights to songs originally created on Free tier. "
            "Before commercial CM / monetized release, re-generate via `audio-covers-create` or Reuse Style & Lyrics inside active Premier session."
        )
        if strict_commercial:
            errors.append(legal_msg)
        else:
            warnings.append(legal_msg)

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
            open_b = lyrics_phonetic.count("[")
            close_b = lyrics_phonetic.count("]")
            if open_b != close_b:
                errors.append(f"Unbalanced metatag brackets in `lyrics_phonetic_suno`: '['={open_b}, ']'={close_b}.")

            has_section_tag = bool(
                re.search(r"\[(Intro|Verse|Pre-Chorus|Chorus|Interlude|Bridge|Brand Jingle|Outro)", lyrics_phonetic, re.I)
            )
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
        "source_tier": source_tier,
        "commercial_ready": source_tier in ("premier", "pro") or remake_resolved,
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

    stem_mode = "12_stems" if (args.twelve_stems or args.mode in ("studio", "stems-midi")) else ("2_stems" if args.stems else "none")
    midi_req = bool(args.midi or args.mode in ("studio", "stems-midi"))

    spec: dict[str, Any] = {
        "schema_version": 2,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "project": project_name,
        "genre": args.genre,
        "workflow_mode": args.mode,
        "preset": args.preset,
        "title": args.title,
        "theme_ja": args.theme or p["label"],
        "suno_plan": args.plan,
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
        "commercial_provenance": {
            "source_tier": args.source_tier,
            "source_song_query": args.source_query or "",
            "source_clip_id": args.source_clip_id or "",
            "premier_remake_completed": False,
        },
        "studio_workflow": {
            "enabled": args.mode in ("studio", "stems-midi"),
            "studio_url": SUNO_STUDIO_URL,
            "stem_separation": stem_mode,
            "midi_transcription": midi_req,
            "vocal_tune": not instrumental,
            "reference_video_path": args.reference_video or "",
            "cut_markers_sec": [],
            "narration_duck_window_sec": [],
            "brand_jingle_cue_sec": None,
        },
        "nle_export": {
            "sample_rate": 48000,
            "bit_depth": 24,
            "stems_requested": stem_mode != "none",
            "stem_mode": stem_mode,
            "midi_requested": midi_req,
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
                "workflow_mode": args.mode,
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
    res = validate_song_spec(spec, strict_commercial=args.strict_commercial)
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
        if not (low.endswith(AUDIO_EXTENSIONS) or low.endswith(MIDI_EXTENSIONS) or low.endswith(ARCHIVE_EXTENSIONS)):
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


def build_agent_brief(
    spec: dict[str, Any],
    session_path: Path,
    project_dir: Path,
    mode_override: str | None = None,
    plugin_enabled: bool = False,
) -> str:
    mode = mode_override or str(spec.get("workflow_mode") or "create")
    if mode not in WORKFLOW_MODES:
        mode = "create"
    suno_plan = str(spec.get("suno_plan") or "Premier")
    instrumental = bool(spec.get("instrumental", True))
    mode_label = "Instrumental ON (CM / Video BGM)" if instrumental else "Instrumental OFF (Vocal Track)"
    persona = str(spec.get("persona_name", "")).strip()
    nle_cfg = spec.get("nle_export") if isinstance(spec.get("nle_export"), dict) else {}
    studio_cfg = spec.get("studio_workflow") if isinstance(spec.get("studio_workflow"), dict) else {}
    prov_cfg = spec.get("commercial_provenance") if isinstance(spec.get("commercial_provenance"), dict) else {}

    stem_mode = str(studio_cfg.get("stem_separation") or nle_cfg.get("stem_mode") or ("2_stems" if nle_cfg.get("stems_requested") else "none"))
    midi_req = bool(studio_cfg.get("midi_transcription") or nle_cfg.get("midi_requested"))
    source_query = str(prov_cfg.get("source_song_query") or spec.get("title") or "").strip()
    source_clip_id = str(prov_cfg.get("source_clip_id") or "").strip()
    source_tier = str(prov_cfg.get("source_tier") or "premier").strip().lower()
    ref_video = str(studio_cfg.get("reference_video_path") or "").strip()
    cut_markers = studio_cfg.get("cut_markers_sec") or []
    duck_win = studio_cfg.get("narration_duck_window_sec") or []
    jingle_cue = studio_cfg.get("brand_jingle_cue_sec")

    lines = [
        f"# Suno {suno_plan} Hybrid Control Brief ({mode.upper()}): {spec.get('title', 'Untitled')}",
        "",
        "## 0. Mandatory Safety, Commercial Rights & Quota Governance Rules",
        "1. **NO CAPTCHA / ANTI-BOT BYPASS**: If Cloudflare Turnstile, hCaptcha, 'verify you are human', or a login screen appears, **STOP IMMEDIATELY** and report `BLOCKED_NEEDS_USER_ACTION` so the human operator can complete authentication directly in the visible browser window.",
        "2. **2-STAGE SELECTION & PREMIER EXPORT GOVERNANCE**:",
        "   - **Standard Library (`suno.com/create` / `suno.com/me`, 60 DL/month cap on Premier)**:",
        "     - **Stage 1 (Generate & Preview ONLY)**: Generate/locate candidates and return titles, durations, creation tier, and Suno Web URLs. **DO NOT click Library Download WAV yet.**",
        "     - **Stage 2 (Approved Export)**: Only download approved takes from Library, OR open the track in **Suno Studio (`suno.com/studio`)** where direct Studio exports are **uncapped on Premier**.",
    ]
    if source_tier == "free_unknown" and not prov_cfg.get("premier_remake_completed"):
        lines.append(
            "3. **COMMERCIAL RIGHTS REMAKE GATE (`06_Legal_Dept`)**: Source track tier is `free_unknown`. Verify whether the original track on Suno was generated under an active Pro/Premier subscription. If it was generated on Free tier, execute **Cover / Reuse Style & Lyrics (`v5.5`)** inside this active Premier session so clean commercial rights attach before client/monetized delivery."
        )

    # Layer 1: Official MCP Playbook
    lines.extend(
        [
            "",
            f"## 1. Layer 1 — Official Suno MCP Control (`{SUNO_MCP_ENDPOINT}`, Status: {'ENABLED' if plugin_enabled else 'ON-DEMAND / ENABLE VIA customization://suno-mcp-plugin'})",
            "When `suno-mcp-plugin` is active, execute API-native steps via MCP first (zero DOM fragility):",
            "- **Step M1 (Quota Check)**: Call `account-usage` to confirm remaining Premier credits (10,000/mo pool).",
        ]
    )
    if mode in ("studio", "stems-midi", "cover-remake") or source_query or source_clip_id:
        target_ref = f"clip ID `{source_clip_id}`" if source_clip_id else f"query `\"{source_query}\"`"
        lines.append(f"- **Step M2 (Library Lookup)**: Call `library-search` / `library-list` to locate {target_ref} and verify metadata & creation date.")
    if mode == "create":
        lines.append(
            f"- **Step M3 (Custom Generation)**: Call `audio-create` in Custom mode (`model={spec.get('suno_model', 'v5.5')}`, `instrumental={instrumental}`, title/style/lyrics below)."
        )
    elif mode == "cover-remake":
        lines.append(
            "- **Step M3 (Premier Commercial Cover / Variation)**: Call `audio-covers-create` (or `audio-extensions-create`) from the located source clip ID using the updated style/persona below."
        )
    if stem_mode != "none":
        lines.append(
            f"- **Step M4 (Multi-Stem Extraction)**: Call `audio-stems-create` (`mode={stem_mode}` — 12-part Premier stem split preferred for CM midrange ducking)."
        )
    if midi_req:
        lines.append("- **Step M5 (Audio-to-MIDI)**: Call `audio-midi` to transcribe multitrack `.mid` notes for motif preservation & Studio MIDI-as-Prompt.")
    if persona:
        lines.append(f"- **Step M6 (Persona / Voice Lock)**: Use `voices-list` / `voices-start` to apply or save official vocal persona `{persona}`.")

    # Layer 2: Browser Control (Suno Studio DAW vs Create UI)
    if mode in ("studio", "stems-midi"):
        lines.extend(
            [
                "",
                f"## 2. Layer 2 — Suno Studio 2.1 Browser DAW Control (`{SUNO_STUDIO_URL}`)",
                "Use AGY built-in `browser` subagent for multitrack timeline operations that MCP API does not expose:",
                f"1. **Open Track in Studio**: Navigate to `{SUNO_LIBRARY_URL}`, find **`{source_query}`**"
                + (f" (`{source_clip_id}`)" if source_clip_id else "")
                + f", open context menu (`...`) -> click **`Open in Studio`** (or open `{SUNO_STUDIO_URL}` and import from Library / upload local WAV).",
                f"2. **Tempo & Grid Lock**: Set/verify Studio global tempo around **`{spec.get('bpm', 116)} BPM`** (`{spec.get('key', 'C Major')}`) with Auto-Stretch enabled only where rhythmic alignment is needed.",
                f"3. **12-Part Stem Decomposition**: Trigger **Stems -> Extract All Stems (12-part)** onto discrete timeline tracks (`Lead Vocals`, `Backing Vocals`, `Drums`, `Percussion`, `Bass`, `Guitar`, `Keys/Piano`, `Strings`, `Brass`, `Synth`, `FX`, `Other`).",
            ]
        )
        step_n = 4
        if midi_req:
            lines.append(
                f"{step_n}. **MIDI Transcription**: Right-click the primary melody / chord / jingle stem -> **Convert Audio to MIDI** and export `.mid` so the exact brand motif notes are preserved."
            )
            step_n += 1
        if ref_video or cut_markers:
            lines.append(
                f"{step_n}. **Studio 2.1 Video Track Scoring**: "
                + (f"Drop reference video `{ref_video}` onto Studio's **Video Track** and align " if ref_video else "Align ")
                + f"timeline markers to visual cuts `{cut_markers}` (target duration: `{spec.get('target_duration_sec')}s`)."
            )
            step_n += 1
        if duck_win or jingle_cue is not None:
            lines.append(
                f"{step_n}. **CM Narration Midrange Carving & Brand Jingle Lock**: "
                + (f"During narration window `{duck_win}s`, mute/automate down busy 1–4kHz lead stems (`Lead Vocals` / busy `Guitar` or `Piano` melody) while keeping warm `Bass`, light `Percussion`, and airy `Strings` active. " if duck_win else "")
                + (f"Restore full arrangement + Lead Vocal brand jingle cleanly at **`{jingle_cue}s`** through natural ending." if jingle_cue is not None else "")
            )
            step_n += 1
        if not instrumental:
            lines.append(
                f"{step_n}. **Vocal Tune (Japanese Pitch Accent Polish)**: Open **Vocal Tune** on `Lead Vocals` only if pitch-accent drift occurs on brand nouns, keeping natural human warmth (avoid robotic hard-snap)."
            )
            step_n += 1
        lines.append(
            f"{step_n}. **Uncapped Premier Studio Export**: From Studio Export menu, export **Full Mix WAV** + **All Stems (ZIP/WAV)**"
            + (" + **MIDI (`.mid`)**" if midi_req else "")
            + " into Downloads."
        )
    else:
        lines.extend(
            [
                "",
                f"## 2. Layer 2 — Web Create / Cover UI Fallback (`{SUNO_CREATE_URL}`)",
                f"- **URL**: `{SUNO_CREATE_URL}`",
                "- **Mode**: Switch **Custom** mode **ON**.",
                f"- **Model**: Select **`{spec.get('suno_model', 'v5.5')}`**.",
                f"- **Vocal / Instrumental Toggle**: **{mode_label}**",
            ]
        )
        if persona:
            lines.append(f"- **Persona / Voice**: Select saved Persona **`{persona}`**")

    lines.extend(
        [
            "",
            "## 3. Canonical Musical & Lyric Parameters",
            f"- **Title**: `{spec.get('title', '')}`",
            f"- **Target Duration**: `{spec.get('target_duration_sec', 30)}s` | **BPM**: `{spec.get('bpm', 110)}` | **Key**: `{spec.get('key', 'C Major')}`",
            "",
            "### Style of Music (`Styles`)",
            "```text",
            str(spec.get("style_tags", "")),
            "```",
            "",
            "### Exclude Styles (`Exclude styles`)",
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
                "```text",
                "\n".join(spec.get("structure_notes", [])),
                "```",
            ]
        )

    master_stems_flag = " --master-stems" if stem_mode != "none" else ""
    lines.extend(
        [
            "",
            "## 4. Layer 3 — Post-Export Local Mastering, 12-Stem Prep & Visual QA",
            f"- **Project Dir**: `{project_dir}`",
            f"- **Session Snapshot**: `{session_path}`",
            "- **Ingest + 48kHz/24bit EBU R128 Mastering + Visual QA Command**:",
            f"  `python suno_studio.py ingest \"{project_dir / 'song_spec.json'}\" --project \"{spec.get('project', '')}\" --genre \"{spec.get('genre', 'davinci')}\" --from-downloads --master{master_stems_flag} --audit`",
        ]
    )
    return "\n".join(lines) + "\n"


def cmd_prep(args: argparse.Namespace) -> int:
    spec_path = Path(args.spec).expanduser().resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    if args.mode:
        spec["workflow_mode"] = args.mode
    val = validate_song_spec(spec)
    if not val["ok"] and not args.force:
        print(json.dumps({"ok": False, "error": "Validation failed", "validation": val}, ensure_ascii=False, indent=2))
        return 1

    project_name = slugify(args.project or spec.get("project") or spec.get("title") or "suno_project")
    genre = args.genre or spec.get("genre", "davinci")
    project_dir = resolve_project_dir(project_name, genre, resolve_workspace_root(args.workspace_root), args.out_dir)
    project_dir.mkdir(parents=True, exist_ok=True)

    local_spec = project_dir / "song_spec.json"
    if args.mode:
        local_spec.write_text(json.dumps(spec, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    elif spec_path != local_spec:
        shutil.copy2(spec_path, local_spec)

    lyrics_disp = str(spec.get("lyrics_display", "")).strip()
    if lyrics_disp:
        (project_dir / "lyrics_display.txt").write_text(lyrics_disp + "\n", encoding="utf-8")

    dl_dir = resolve_downloads_dir(args.downloads_dir)
    baseline = snapshot_downloads(dl_dir)
    eff_mode = args.mode or str(spec.get("workflow_mode") or "create")
    session_path = project_dir / "suno_session.json"
    session = {
        "schema_version": 2,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "created_epoch": datetime.now().timestamp(),
        "project": project_name,
        "genre": genre,
        "workflow_mode": eff_mode,
        "downloads_dir": str(dl_dir),
        "baseline_files": baseline,
        "ingested_hashes": [],
    }
    session_path.write_text(json.dumps(session, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    plugin_state = check_plugin_status()
    brief_path = project_dir / "suno_agent_brief.md"
    brief_path.write_text(
        build_agent_brief(spec, session_path, project_dir, mode_override=eff_mode, plugin_enabled=plugin_state["enabled"]),
        encoding="utf-8",
    )

    print(
        json.dumps(
            {
                "ok": True,
                "project_dir": str(project_dir),
                "workflow_mode": eff_mode,
                "song_spec_path": str(local_spec),
                "session_path": str(session_path),
                "agent_brief_path": str(brief_path),
                "downloads_baseline_count": len(baseline),
                "suno_mcp_enabled": plugin_state["enabled"],
                "recommended_engine": "official_mcp_plus_studio_browser" if plugin_state["enabled"] else "studio_browser_hybrid",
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


def measure_loudness(
    ffmpeg_bin: str,
    path: Path,
    target_i: float = -16.0,
    target_tp: float = -1.0,
    target_lra: float = 8.0,
) -> dict[str, Any]:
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


def convert_stem_unity_48k24b(
    input_path: Path,
    output_wav: Path,
    sample_rate: int = 48000,
    channels: int = 2,
    target_duration: float | None = None,
    fade_out_sec: float = 0.0,
) -> dict[str, Any]:
    """Converts an individual stem to 48kHz/24bit PCM WAV at UNITY GAIN (0 dB) so multi-stem sum balance is preserved."""
    ffmpeg_bin = require_binary("ffmpeg")
    output_wav.parent.mkdir(parents=True, exist_ok=True)
    probe_in = probe_audio(input_path)
    filters: list[str] = []
    eff_dur = probe_in["duration_sec"]
    if target_duration is not None and target_duration > 0 and (eff_dur <= 0 or target_duration < eff_dur):
        filters.append(f"atrim=0:{target_duration:.3f}")
        filters.append("asetpts=PTS-STARTPTS")
        eff_dur = target_duration
    if fade_out_sec > 0 and eff_dur > fade_out_sec + 0.2:
        fade_start = max(0.0, eff_dur - fade_out_sec)
        filters.append(f"afade=t=out:st={fade_start:.3f}:d={fade_out_sec:.3f}")

    cmd = [
        ffmpeg_bin,
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(input_path),
    ]
    if filters:
        cmd.extend(["-af", ",".join(filters)])
    cmd.extend(["-ar", str(sample_rate), "-ac", str(channels), "-c:a", "pcm_s24le", str(output_wav)])
    subprocess.run(cmd, check=True)
    probe_out = probe_audio(output_wav)
    return {
        "ok": True,
        "role": classify_stem(input_path.name),
        "input_path": str(input_path),
        "output_wav": str(output_wav),
        "unity_gain_preserved": True,
        "probe_out": probe_out,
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
    header_line1 = (
        f"SUNO PREMIER AUDIO QA BOARD | {audio_path.name} | "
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


def safe_extract_zip(zip_path: Path, stems_dir: Path, midi_dir: Path | None = None) -> tuple[list[Path], list[Path]]:
    """Extracts audio stems and MIDI files from a Suno/Studio ZIP archive with strict Zip Slip protection."""
    stems_dir.mkdir(parents=True, exist_ok=True)
    eff_midi_dir = midi_dir or (stems_dir.parent / "midi")
    extracted_audio: list[Path] = []
    extracted_midi: list[Path] = []
    stems_resolved = stems_dir.resolve()
    midi_resolved = eff_midi_dir.resolve()

    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            if member.is_dir():
                continue
            # Reject raw traversal entries explicitly before basename extraction
            norm_parts = Path(member.filename).parts
            if ".." in norm_parts:
                raise RuntimeError(f"Unsafe zip path detected: {member.filename}")
            member_name = Path(member.filename).name
            if not member_name:
                continue
            low = member_name.lower()
            if low.endswith(AUDIO_EXTENSIONS):
                target = (stems_dir / member_name).resolve()
                if target.parent != stems_resolved:
                    raise RuntimeError(f"Unsafe zip path detected: {member.filename}")
                with zf.open(member, "r") as src, target.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
                extracted_audio.append(target)
            elif low.endswith(MIDI_EXTENSIONS):
                eff_midi_dir.mkdir(parents=True, exist_ok=True)
                target = (eff_midi_dir / member_name).resolve()
                if target.parent != midi_resolved:
                    raise RuntimeError(f"Unsafe zip path detected: {member.filename}")
                with zf.open(member, "r") as src, target.open("wb") as dst:
                    shutil.copyfileobj(src, dst)
                extracted_midi.append(target)
    return extracted_audio, extracted_midi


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
        if not (low.endswith(AUDIO_EXTENSIONS) or low.endswith(MIDI_EXTENSIONS) or low.endswith(ARCHIVE_EXTENSIONS)):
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
    midi_dir = raw_dir / "midi"
    masters_dir = project_dir / "masters"
    master_stems_dir = masters_dir / "stems"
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
                    "error": "No new audio/MIDI/archive files found to ingest. Pass --input <file> or export from Suno/Studio first.",
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 1

    ingested_audio: list[Path] = []
    ingested_stems: list[Path] = []
    ingested_midi: list[Path] = []
    skipped_duplicates: list[str] = []

    for src in source_files:
        h = sha256_file(src)
        if h in ingested_hashes and not args.allow_duplicate:
            skipped_duplicates.append(str(src))
            continue
        ingested_hashes.add(h)

        low_suf = src.suffix.lower()
        if low_suf in ARCHIVE_EXTENSIONS:
            copied_zip = raw_dir / src.name
            if src.resolve() != copied_zip.resolve():
                shutil.copy2(src, copied_zip)
            ext_audio, ext_midi = safe_extract_zip(copied_zip, stems_dir, midi_dir)
            ingested_stems.extend(ext_audio)
            ingested_midi.extend(ext_midi)
        elif low_suf in MIDI_EXTENSIONS:
            midi_dir.mkdir(parents=True, exist_ok=True)
            dst_mid = midi_dir / src.name
            if dst_mid.exists() and sha256_file(dst_mid) != h:
                dst_mid = midi_dir / f"{src.stem}_{h[:8]}{src.suffix}"
            if src.resolve() != dst_mid.resolve():
                shutil.copy2(src, dst_mid)
            ingested_midi.append(dst_mid)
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
    master_stem_results: list[dict[str, Any]] = []
    audit_results: list[dict[str, Any]] = []

    profile_name = args.loudness_profile or spec.get("loudness_profile", "bgm_under_narration")
    target_dur = args.target_duration
    fade_out = args.fade_out if args.fade_out is not None else float(spec.get("nle_export", {}).get("fade_out_sec", 1.5))

    targets_for_master = ingested_audio if ingested_audio else ingested_stems
    if args.master and targets_for_master:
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
    elif args.audit and targets_for_master:
        for idx, audio_file in enumerate(targets_for_master, start=1):
            suffix = "" if len(targets_for_master) == 1 else f"_take{idx:02d}"
            board_png = project_dir / f"audio_audit_board{suffix}.png"
            board_json = project_dir / f"audio_audit{suffix}.json"
            a_res = generate_audio_audit_board(audio_file, board_png, board_json, expected_profile=profile_name)
            audit_results.append(a_res)

    if args.master_stems and ingested_stems:
        for stem_file in ingested_stems:
            role = classify_stem(stem_file.name)
            out_stem = master_stems_dir / f"stem_{role}_{slugify(stem_file.stem)}_48k24b.wav"
            s_res = convert_stem_unity_48k24b(
                input_path=stem_file,
                output_wav=out_stem,
                sample_rate=48000,
                channels=2,
                target_duration=target_dur,
                fade_out_sec=fade_out if args.target_duration else 0.0,
            )
            master_stem_results.append(s_res)

    print(
        json.dumps(
            {
                "ok": True,
                "project_dir": str(project_dir),
                "ingested_audio": [str(p) for p in ingested_audio],
                "ingested_stems": [str(p) for p in ingested_stems],
                "ingested_midi": [str(p) for p in ingested_midi],
                "skipped_duplicates": skipped_duplicates,
                "masters": master_results,
                "mastered_stems": master_stem_results,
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
    """Classifies 2-part and 12-part Suno Premier / Suno Studio stem names deterministically."""
    low = name.lower()
    if any(k in low for k in ("backing_vocal", "backing vocal", "harmony", "choir", "bgv", "back_vocal")):
        return "backing_vocals"
    if any(k in low for k in ("lead_vocal", "lead vocal", "main_vocal")):
        return "lead_vocals"
    if "vocal" in low or "voice" in low:
        return "vocal"
    if any(k in low for k in ("instrumental", "inst", "karaoke", "backing_track")):
        return "instrumental"
    if any(k in low for k in ("percussion", "perc", "clap", "shaker", "tamb", "conga", "bongo")):
        return "percussion"
    if any(k in low for k in ("drum", "kick", "snare", "hihat", "cymbal", "kit")):
        return "drums"
    if "bass" in low or "sub" in low:
        return "bass"
    if any(k in low for k in ("guitar", "gtr")):
        return "guitar"
    if any(k in low for k in ("piano", "keys", "keyboard", "rhodes", "organ", "epiano", "clav")):
        return "keys"
    if any(k in low for k in ("string", "violin", "cello", "viola", "orchestra")):
        return "strings"
    if any(k in low for k in ("brass", "horn", "trumpet", "trombone", "sax", "woodwind", "flute")):
        return "brass"
    if any(k in low for k in ("synth", "pad", "arp", "wavetable")):
        return "synth"
    if any(k in low for k in ("sfx", "fx", "riser", "impact", "sweep")):
        return "fx"
    return "other"


def cmd_export_nle(args: argparse.Namespace) -> int:
    spec_path = Path(args.spec).expanduser().resolve()
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    project_name = slugify(args.project or spec.get("project") or spec.get("title") or "suno_project")
    genre = args.genre or spec.get("genre", "davinci")
    project_dir = resolve_project_dir(project_name, genre, resolve_workspace_root(args.workspace_root), args.out_dir)
    masters_dir = project_dir / "masters"
    master_stems_dir = masters_dir / "stems"
    raw_stems_dir = project_dir / "raw" / "stems"
    raw_midi_dir = project_dir / "raw" / "midi"
    nle_audio_dir = project_dir / "audio"
    nle_midi_dir = nle_audio_dir / "midi"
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
    preferred_stems_dir = master_stems_dir if (master_stems_dir.is_dir() and any(master_stems_dir.iterdir())) else raw_stems_dir
    if preferred_stems_dir.is_dir():
        slot_idx = 3
        for stem_file in sorted(preferred_stems_dir.iterdir()):
            if stem_file.is_file() and stem_file.suffix.lower() in AUDIO_EXTENSIONS:
                role = classify_stem(stem_file.name)
                out_name = stem_file.name if stem_file.name.startswith("stem_") else f"stem_{role}_{stem_file.name}"
                dst_stem = nle_audio_dir / out_name
                if stem_file.resolve() != dst_stem.resolve():
                    shutil.copy2(stem_file, dst_stem)
                exported_stems.append(
                    {
                        "track_slot": f"A{slot_idx}",
                        "role": f"stem_{role}",
                        "file": str(dst_stem),
                        "unity_48k24b": preferred_stems_dir == master_stems_dir,
                    }
                )
                slot_idx += 1

    exported_midi: list[str] = []
    if raw_midi_dir.is_dir():
        for mid_file in sorted(raw_midi_dir.iterdir()):
            if mid_file.is_file() and mid_file.suffix.lower() in MIDI_EXTENSIONS:
                nle_midi_dir.mkdir(parents=True, exist_ok=True)
                dst_mid = nle_midi_dir / mid_file.name
                if mid_file.resolve() != dst_mid.resolve():
                    shutil.copy2(mid_file, dst_mid)
                exported_midi.append(str(dst_mid))

    lyrics_file = project_dir / "lyrics_display.txt"
    nle_lyrics = None
    if lyrics_file.is_file():
        nle_lyrics = nle_audio_dir / "lyrics_display.txt"
        shutil.copy2(lyrics_file, nle_lyrics)

    suno_plan = str(spec.get("suno_plan") or "Premier").lower()
    bgm_source_tag = f"suno_{suno_plan}_hybrid"

    manifest = {
        "schema_version": 2,
        "exported_at": datetime.now().isoformat(timespec="seconds"),
        "target_nle": args.target,
        "project": project_name,
        "genre": genre,
        "suno_plan": spec.get("suno_plan", "Premier"),
        "workflow_mode": spec.get("workflow_mode", "create"),
        "title": spec.get("title", project_name),
        "bpm": spec.get("bpm"),
        "key": spec.get("key"),
        "loudness_profile": spec.get("loudness_profile"),
        "primary_master_wav": str(exported_master),
        "tracks": tracks + exported_stems,
        "midi_files": exported_midi,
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

    storyboard_updated = None
    if args.update_storyboard:
        sb_path = Path(args.update_storyboard).expanduser().resolve()
        sb = json.loads(sb_path.read_text(encoding="utf-8"))
        sb["external_bgm_wav"] = str(exported_master)
        sb["bgm_source"] = bgm_source_tag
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
                "midi_count": len(exported_midi),
                "storyboard_updated": storyboard_updated,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Suno Premier x AGY Hybrid Music & Studio Production CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    p_doc = sub.add_parser("doctor", help="Check FFmpeg, Downloads, Suno Premier/Studio, MCP remote & JIT lease")
    p_doc.add_argument("--downloads-dir", default=None)
    p_doc.add_argument("--workspace-root", default=None)
    p_doc.add_argument("--offline", action="store_true")
    p_doc.set_defaults(func=cmd_doctor)

    p_lease = sub.add_parser("mcp-lease", help="Hold/release 12h Suno MCP JIT profile lease so auto-sync keeps MCP active")
    p_lease.add_argument("action", choices=("status", "hold", "release"))
    p_lease.add_argument("--hours", type=float, default=12.0)
    p_lease.add_argument("--media", action="store_true", help="Hold full media profile (suno + dreamina + kling-ai)")
    p_lease.set_defaults(func=cmd_mcp_lease)

    p_plan = sub.add_parser("plan", help="Generate song_spec.json for Create, Suno Studio, 12-Stems/MIDI, or Cover Remake")
    p_plan.add_argument("--preset", default="cm_30s_cinematic")
    p_plan.add_argument("--mode", default="create", choices=WORKFLOW_MODES)
    p_plan.add_argument("--plan", default="Premier", choices=SUNO_PLANS)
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
    p_plan.add_argument("--stems", action="store_true", help="Request 2-part stems (Vocal + Instrumental)")
    p_plan.add_argument("--twelve-stems", action="store_true", help="Request 12-part Premier Studio stems")
    p_plan.add_argument("--midi", action="store_true", help="Request Audio-to-MIDI (.mid) transcription")
    p_plan.add_argument("--source-tier", default="premier", choices=SOURCE_TIERS)
    p_plan.add_argument("--source-query", default="", help="Existing Suno library song title/query to open in Studio or Cover")
    p_plan.add_argument("--source-clip-id", default="", help="Existing Suno track clip UUID if known")
    p_plan.add_argument("--reference-video", default="", help="Optional video file path to drop onto Suno Studio 2.1 Video Track")
    p_plan.add_argument("--workspace-root", default=None)
    p_plan.add_argument("--out-dir", default=None)
    p_plan.add_argument("--out", default=None)
    p_plan.set_defaults(func=cmd_plan)

    p_val = sub.add_parser("validate", help="Validate song_spec.json, Japanese mora, metatags & commercial provenance")
    p_val.add_argument("spec")
    p_val.add_argument("--strict-commercial", action="store_true")
    p_val.set_defaults(func=cmd_validate)

    p_prep = sub.add_parser("prep", help="Create 3-layer Hybrid (MCP + Suno Studio/Browser) brief & lock Downloads baseline")
    p_prep.add_argument("spec")
    p_prep.add_argument("--mode", default=None, choices=WORKFLOW_MODES)
    p_prep.add_argument("--project", default=None)
    p_prep.add_argument("--genre", default=None, choices=ALLOWED_GENRES)
    p_prep.add_argument("--downloads-dir", default=None)
    p_prep.add_argument("--workspace-root", default=None)
    p_prep.add_argument("--out-dir", default=None)
    p_prep.add_argument("--force", action="store_true")
    p_prep.set_defaults(func=cmd_prep)

    p_ing = sub.add_parser("ingest", help="Ingest Suno/Studio WAV, 12-Stems ZIP & MIDI, master to 48k/24b & audit")
    p_ing.add_argument("spec")
    p_ing.add_argument("--project", default=None)
    p_ing.add_argument("--genre", default=None, choices=ALLOWED_GENRES)
    p_ing.add_argument("--input", action="append", default=[])
    p_ing.add_argument("--from-downloads", action="store_true")
    p_ing.add_argument("--downloads-dir", default=None)
    p_ing.add_argument("--workspace-root", default=None)
    p_ing.add_argument("--out-dir", default=None)
    p_ing.add_argument("--master", action="store_true")
    p_ing.add_argument("--master-stems", action="store_true", help="Convert extracted stems to 48kHz/24bit PCM at unity gain")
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

    p_nle = sub.add_parser("export-nle", help="Export mastered WAV, 12-Stems, MIDI & manifest for DaVinci/Premiere/gemini-video")
    p_nle.add_argument("spec")
    p_nle.add_argument("--project", default=None)
    p_nle.add_argument("--genre", default=None, choices=ALLOWED_GENRES)
    p_nle.add_argument("--target", default="davinci", choices=("davinci", "premiere", "aftereffects", "gemini-video", "all"))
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
