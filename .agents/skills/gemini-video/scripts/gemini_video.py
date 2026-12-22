#!/usr/bin/env python3
"""
Gemini API Complete Video Production Suite for nobuyukitakahashi
================================================================
Uses the official `google-genai` SDK (Interactions API + Files API) and FFmpeg:
- Video generation / editing / extension: gemini-omni-1.2-flash
- Storyboard planning: gemini-4-neon (or gemini-4-hydrogen)
- Keyframe / reference image generation: dynamic latest gemini-nano-banana-* (currently gemini-nano-banana-3)
- Narration TTS: gemini-3.8-flash-tts (v1beta)
- Original BGM: lyria-4 (48 kHz stereo, 45s-5m, multi-turn editing & instrumental audio references)
- Post-production & QA: FFmpeg concat/xfade/ducking/loudnorm, audit_board.png, 07_QA_Dept/scripts/verify_media.py
"""
from __future__ import annotations

import argparse
import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import mimetypes
import os
from pathlib import Path
import re
import sys
import tempfile
import time
import urllib.parse
import uuid
from typing import Any

# Ensure line-buffered stdout for real-time progress logs
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)

SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
PRESETS_PATH = SKILL_DIR / "references" / "presets.json"

if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from media_ops import (
    compose_videos,
    create_audit_board,
    prep_video,
    probe_media,
    strip_audio_copy,
)
from flow_bridge import (
    diagnose_flow_browser,
    get_platform_id,
    ingest_flow_clips,
    init_or_update_flow_session,
    load_flow_session,
    resolve_downloads_dir,
    resolve_scene_asset_path,
    resolve_scene_engine,
    summarize_flow_status,
)
from project_scaffold import (
    VALID_VIDEO_GENRES,
    append_manifest_record,
    find_repo_root,
    resolve_project_dirs,
    run_qa_verify_media,
    safe_slug,
)
from obsidian_bridge import (
    VALID_STATUSES as OBSIDIAN_VALID_STATUSES,
    compile_obsidian_to_storyboard,
    ensure_video_studio_workspace,
    init_obsidian_project,
    resolve_obsidian_vault,
    sync_production_to_obsidian,
)

# Current Gemini API models (2026-12 verified)
DEFAULT_VIDEO_MODEL = "gemini-omni-1.2-flash"
DEFAULT_PLAN_MODEL = "gemini-4-neon"
DEFAULT_IMAGE_MODEL = "auto"
FALLBACK_IMAGE_MODEL = "gemini-nano-banana-3"
KEYFRAME_DENSE_DIRECTIVE = (
    "[Master Visual Quality Standard — GPT-Image 2.6+ Detail Density]: "
    "Prioritize intricate drawing density, crisp linework and micro-edge precision, rich material micro-textures, "
    "nuanced multi-layered lighting, and coherent spatial depth across foreground and background sub-details; "
    "avoid flat generic AI shading or simplified backgrounds."
)


def resolve_latest_image_model(requested_model: str = "auto", dry_run: bool = False) -> str:
    """Dynamically resolves the latest `gemini-nano-banana-*` model (24h cache + live v1beta/models fallback)."""
    req = (requested_model or "auto").strip()
    if req.startswith("models/"):
        req = req[len("models/"):]
    deprecated = {"gemini-2.5-flash-image", "gemini-3.1-flash-image", "gemini-3.1-flash-image-preview"}
    if req and req.lower() != "auto" and req not in deprecated:
        return req

    cache_file = Path.home() / ".gemini" / "cache" / "banana_model_cache.json"
    now = time.time()
    if cache_file.is_file():
        try:
            cached = json.loads(cache_file.read_text(encoding="utf-8"))
            primary = str(cached.get("primary_model") or "").strip()
            ts = float(cached.get("timestamp") or 0)
            if primary and (dry_run or (now - ts) < 86400):
                return primary
        except Exception:
            pass

    if dry_run:
        return FALLBACK_IMAGE_MODEL

    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if key:
        try:
            import urllib.request

            http_req = urllib.request.Request(
                "https://generativelanguage.googleapis.com/v1beta/models?pageSize=200",
                headers={"x-goog-api-key": key, "Accept": "application/json"},
            )
            with urllib.request.urlopen(http_req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
            ranked: list[tuple[tuple[int, int, int, int], str]] = []
            for item in data.get("models") or []:
                mid = str((item or {}).get("name") or "").replace("models/", "")
                m = re.match(r"^gemini-nano-banana-(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:-(.+))?$", mid)
                if m and mid not in deprecated:
                    suf = m.group(4) or ""
                    is_ga = 1 if not suf else 0
                    ranked.append(((int(m.group(1)), int(m.group(2) or 0), int(m.group(3) or 0), is_ga), mid))
            if ranked:
                ranked.sort(key=lambda x: x[0], reverse=True)
                best = ranked[0][1]
                try:
                    cache_file.parent.mkdir(parents=True, exist_ok=True)
                    cache_file.write_text(
                        json.dumps({"timestamp": now, "primary_model": best, "models": [x[1] for x in ranked]}, indent=2) + "\n",
                        encoding="utf-8",
                    )
                except OSError:
                    pass
                return best
        except Exception:
            pass
    return FALLBACK_IMAGE_MODEL
DEFAULT_TTS_MODEL = "gemini-3.8-flash-tts"
DEFAULT_BGM_MODEL = "lyria-4"

MIN_DURATION_SECONDS = 3
MAX_DURATION_SECONDS = 15
MAX_INTERPOLATION_OR_EXTEND_SECONDS = 10
MAX_REFERENCE_IMAGES = 6
MAX_KEYFRAME_REFERENCE_IMAGES = 14
MAX_REFERENCE_VIDEOS_SHORT = 3
MAX_REFERENCE_VIDEOS_LONG = 1
VALID_RESOLUTIONS = {"360p", "720p", "1080p", "4k"}
VALID_ASPECT_RATIOS = {"16:9", "9:16"}
MIN_GENAI_VERSION = (3, 12, 0)
MIN_GENAI_VERSION_STR = "3.12.0"


def _parse_version_tuple(ver_str: str | None) -> tuple[int, ...]:
    if not ver_str:
        return (0, 0, 0)
    nums = [int(x) for x in re.findall(r"\d+", str(ver_str))[:3]]
    while len(nums) < 3:
        nums.append(0)
    return tuple(nums)


def _is_genai_version_current(ver_str: str | None) -> bool:
    return _parse_version_tuple(ver_str) >= MIN_GENAI_VERSION


def find_managed_venv_python() -> Path | None:
    """Locates the cross-platform managed Python venv (`~/.gemini/venvs/gemini-video`) on Windows & macOS."""
    venv_root = Path.home() / ".gemini" / "venvs" / "gemini-video"
    cand = (
        venv_root / "Scripts" / "python.exe"
        if sys.platform == "win32"
        else venv_root / "bin" / "python"
    )
    if cand.is_file() and os.access(cand, os.X_OK):
        return cand
    return None


def _maybe_reexec_in_managed_venv(argv: list[str] | None) -> int | None:
    """
    If invoked with a bare system Python lacking `google-genai >= 3.12.0` or `ffmpeg`,
    transparently delegates execution to `~/.gemini/venvs/gemini-video` when available.
    """
    if argv is not None or os.environ.get("GEMINI_VIDEO_NO_REEXEC") == "1":
        return None
    has_genai = False
    genai_up_to_date = False
    has_ffmpeg = False
    try:
        import google.genai as _gg

        has_genai = True
        genai_up_to_date = _is_genai_version_current(getattr(_gg, "__version__", None))
    except ImportError:
        pass
    try:
        from media_ops import require_binary

        require_binary("ffmpeg")
        has_ffmpeg = True
    except Exception:
        pass

    if has_genai and genai_up_to_date and has_ffmpeg:
        return None

    venv_py = find_managed_venv_python()
    if not venv_py:
        return None
    try:
        if venv_py.resolve() == Path(sys.executable).resolve():
            return None
    except OSError:
        pass

    env = dict(os.environ)
    env["GEMINI_VIDEO_NO_REEXEC"] = "1"
    if sys.platform == "win32":
        import subprocess

        proc = subprocess.run([str(venv_py), str(Path(__file__).resolve()), *sys.argv[1:]], env=env)
        return proc.returncode

    os.execve(str(venv_py), [str(venv_py), str(Path(__file__).resolve()), *sys.argv[1:]], env)
    return 0


def _import_genai():
    try:
        from google import genai
        from google.genai import errors, types

        return genai, types, errors
    except ImportError as exc:
        raise RuntimeError(
            "google-genai SDK is not installed. Run: pip install -U google-genai"
        ) from exc


def get_api_key() -> str | None:
    """Retrieves API key strictly from GEMINI_API_KEY environment variable."""
    return os.environ.get("GEMINI_API_KEY")


def strip_query_params(url: str | None) -> str:
    if not url:
        return ""
    parsed = urllib.parse.urlparse(url)
    return urllib.parse.urlunparse(parsed._replace(query=""))


def sanitize_error(err: Any) -> str:
    """Redacts API keys, tokens, sensitive query params, and oversized raw bodies."""
    if not err:
        return ""

    err_str = str(err)
    try:
        _, _, errors = _import_genai()
        if isinstance(err, errors.APIError):
            parts = []
            if getattr(err, "code", None):
                parts.append(str(err.code))
            if getattr(err, "status", None):
                parts.append(f"({err.status})")
            if getattr(err, "message", None):
                parts.append(f": {err.message}")
            elif getattr(err, "details", None):
                parts.append(f": {err.details}")
            if parts:
                err_str = " ".join(parts)
    except Exception:
        pass

    key = get_api_key()
    if key and len(key) >= 8:
        err_str = err_str.replace(key, "[REDACTED_KEY]")

    err_str = re.sub(r"AIza[0-9A-Za-z_\-]{20,}", "[REDACTED_KEY]", err_str)
    err_str = re.sub(r"AQ\.[0-9A-Za-z_\-]{16,}", "[REDACTED_KEY]", err_str)
    err_str = re.sub(r"ya29\.[0-9A-Za-z_\-]+", "[REDACTED_TOKEN]", err_str)
    err_str = re.sub(r"Bearer\s+[A-Za-z0-9_\-\.]+", "Bearer [REDACTED_TOKEN]", err_str, flags=re.IGNORECASE)
    err_str = re.sub(
        r"([?&](?:key|api_key|apiKey|access_token|auth|signature)=)[^&\s\"'<>()]+",
        r"\1[REDACTED]",
        err_str,
    )
    err_str = re.sub(r"https?://[a-zA-Z0-9.\-_]*\.corp\.goog[^\s\"'<>)]*", "[INTERNAL_HOST]", err_str)
    err_str = re.sub(r"https?://[a-zA-Z0-9.\-_]*\.sandbox\.googleapis\.com[^\s\"'<>)]*", "[SANDBOX_ENDPOINT]", err_str)
    err_str = re.sub(
        r"https?://(?:generativelanguage|aiplatform)\.googleapis\.com/v[0-9a-z_]+/",
        "[API_ENDPOINT]/",
        err_str,
    )
    err_str = re.sub(r"\bbody\s*=.*\Z", "body=[REDACTED_BODY]", err_str, flags=re.IGNORECASE | re.DOTALL)
    if "<html" in err_str.lower() or "<!doctype" in err_str.lower():
        m = re.search(r"<title>(.*?)</title>", err_str, re.IGNORECASE | re.DOTALL)
        err_str = f"HTTP Error Response: {m.group(1).strip()}" if m else re.sub(r"<[^>]+>", " ", err_str)
    err_str = re.sub(r"\s+", " ", err_str).strip()
    if len(err_str) > 500:
        err_str = err_str[:497] + "..."
    return err_str


def load_presets() -> dict[str, Any]:
    if PRESETS_PATH.exists():
        return json.loads(PRESETS_PATH.read_text(encoding="utf-8")).get("presets", {})
    return {}


def is_file_uri(value: str | None) -> bool:
    if not value:
        return False
    return "files/" in value and ("generativelanguage.googleapis.com" in value or value.startswith("files/"))


def normalize_file_uri(uri: str | None) -> str | None:
    if not uri:
        return None
    m = re.search(r"files/([a-zA-Z0-9_\-]+)", uri)
    if m:
        return f"https://generativelanguage.googleapis.com/files/{m.group(1)}"
    return strip_query_params(uri)


def detect_mime_type(file_path: str | Path) -> str:
    ext = Path(file_path).suffix.lower()
    mime_map = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".mp4": "video/mp4",
        ".mov": "video/quicktime",
        ".webm": "video/webm",
        ".mp3": "audio/mpeg",
        ".wav": "audio/wav",
        ".pdf": "application/pdf",
        ".txt": "text/plain",
    }
    if ext in mime_map:
        return mime_map[ext]
    guessed, _ = mimetypes.guess_type(str(file_path))
    return guessed or "application/octet-stream"


def parse_and_validate_duration(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, (int, float)):
        val = float(value)
    else:
        s = str(value).strip().lower()
        if s in ("", "none"):
            return None
        if s.endswith("s"):
            s = s[:-1]
        try:
            val = float(s)
        except ValueError as exc:
            raise ValueError(f"Invalid duration '{value}'. Must be an integer between 3 and 15.") from exc
    if not val.is_integer():
        raise ValueError(f"Duration must be an integer (got {value}).")
    val_int = int(val)
    if val_int < MIN_DURATION_SECONDS or val_int > MAX_DURATION_SECONDS:
        raise ValueError(
            f"Duration must be between {MIN_DURATION_SECONDS} and {MAX_DURATION_SECONDS} seconds (got {val_int})."
        )
    return f"{val_int}s"


def parse_and_validate_resolution(value: Any) -> str | None:
    if value is None:
        return None
    val = str(value).strip().lower()
    if val in ("", "none"):
        return None
    if val not in VALID_RESOLUTIONS:
        raise ValueError(f"Invalid resolution '{value}'. Supported: 360p, 720p, 1080p, 4k.")
    return val


def parse_and_validate_aspect_ratio(value: Any) -> str:
    val = str(value or "16:9").strip()
    if val not in VALID_ASPECT_RATIOS:
        raise ValueError(f"Invalid aspect ratio '{val}'. Supported: 16:9, 9:16.")
    return val


def _as_list(val: Any) -> list[str]:
    if not val:
        return []
    if isinstance(val, (list, tuple)):
        return [str(v) for v in val if v]
    return [str(val)]


def validate_generation_constraints(
    duration: Any = None,
    first_frame: str | None = None,
    last_frame: str | None = None,
    images: list[str] | str | None = None,
    video_path: list[str] | str | None = None,
    extend_video: str | None = None,
    video_references: list[str] | str | None = None,
    task: str | None = None,
    previous_interaction_id: str | None = None,
    is_extend: bool = False,
) -> tuple[str | None, list[str], list[str]]:
    """Validates Gemini Omni 1.2 Flash parameter rules before upload or API call."""
    if last_frame and not first_frame:
        raise ValueError("--last-frame requires --first-frame.")

    norm_duration = parse_and_validate_duration(duration)
    dur_sec = int(norm_duration[:-1]) if norm_duration else None
    extending = bool(is_extend or extend_video or task == "extend")

    if dur_sec is not None and dur_sec > MAX_INTERPOLATION_OR_EXTEND_SECONDS:
        if first_frame and last_frame:
            raise ValueError(
                f"First+last frame transitions support {MIN_DURATION_SECONDS}-{MAX_INTERPOLATION_OR_EXTEND_SECONDS}s max (got {norm_duration})."
            )
        if extending:
            raise ValueError(
                f"Video extensions support {MIN_DURATION_SECONDS}-{MAX_INTERPOLATION_OR_EXTEND_SECONDS}s per turn max (got {norm_duration})."
            )

    ref_images = _as_list(images)
    if len(ref_images) > MAX_REFERENCE_IMAGES:
        raise ValueError(f"Up to {MAX_REFERENCE_IMAGES} reference images are supported (got {len(ref_images)}).")

    ref_videos = _as_list(video_references)
    if ref_videos:
        if extending or video_path or previous_interaction_id or task in ("edit", "extend"):
            raise ValueError(
                "Reference videos (--video-reference) are only supported for new video generation, not edit/extend/previous_interaction_id."
            )
        max_ref_vids = (
            MAX_REFERENCE_VIDEOS_LONG
            if (dur_sec is not None and dur_sec > MAX_INTERPOLATION_OR_EXTEND_SECONDS)
            else MAX_REFERENCE_VIDEOS_SHORT
        )
        if len(ref_videos) > max_ref_vids:
            raise ValueError(
                f"Up to {max_ref_vids} reference video(s) supported for {norm_duration or '10s'} generation (got {len(ref_videos)})."
            )

    return norm_duration, ref_images, ref_videos


DEFAULT_API_VERSION = os.environ.get("GOOGLE_GENAI_API_VERSION", "v1beta")


def build_client(timeout_sec: int = 600, api_version: str | None = DEFAULT_API_VERSION):
    if not get_api_key():
        raise RuntimeError("GEMINI_API_KEY environment variable is not set.")
    if timeout_sec <= 0:
        raise ValueError(f"Timeout must be > 0 (got {timeout_sec}).")
    genai, types, _ = _import_genai()
    opts: dict[str, Any] = {"timeout": int(timeout_sec) * 1000}
    if api_version:
        opts["api_version"] = api_version
    return genai.Client(http_options=types.HttpOptions(**opts))


def upload_and_wait(
    file_path: str | Path,
    client: Any = None,
    strip_audio: bool = False,
    auto_prep: bool = False,
    timeout_sec: int = 300,
) -> tuple[str, str]:
    """Uploads a local media file via Gemini Files API and polls until ACTIVE."""
    _, types, errors = _import_genai()
    if client is None:
        client = build_client(timeout_sec=timeout_sec)

    src = Path(file_path)
    if not src.exists():
        raise FileNotFoundError(f"Local media file not found: {src}")

    mime_type = detect_mime_type(src)
    size_bytes = src.stat().st_size
    upload_target = src
    temp_files: list[Path] = []

    try:
        if mime_type.startswith("video/"):
            size_mb = size_bytes / (1024 * 1024)
            if size_mb > 25.0:
                print(
                    f"[WARN] Source video '{src.name}' is {size_mb:.1f} MB "
                    f"(Gemini Omni is optimized for <=10s 720p/24fps).",
                    file=sys.stderr,
                )
                if auto_prep:
                    prepped = Path(tempfile.gettempdir()) / f"gemini_prep_{uuid.uuid4().hex}.mp4"
                    temp_files.append(prepped)
                    print(f"[INFO] Auto pre-processing large video -> {prepped}")
                    prep_video(src, prepped, duration=10.0, max_width=1280, max_height=720, fps=24, strip_audio=strip_audio)
                    upload_target = prepped
                    mime_type = "video/mp4"
                    strip_audio = False
                elif size_mb > 100.0:
                    raise RuntimeError(
                        f"Video '{src.name}' is {size_mb:.1f} MB (>100MB). "
                        f"Run 'prep' first or pass --auto-prep to prevent upload OOM."
                    )

            if strip_audio:
                stripped = Path(tempfile.gettempdir()) / f"gemini_noaudio_{uuid.uuid4().hex}{src.suffix or '.mp4'}"
                temp_files.append(stripped)
                print(f"[INFO] Stripping audio before upload -> {stripped.name}")
                strip_audio_copy(upload_target, stripped)
                upload_target = stripped

        print(f"[Upload] Uploading '{upload_target.name}' ({upload_target.stat().st_size:,} bytes, {mime_type})...")
        try:
            config = types.UploadFileConfig(display_name=src.name, mime_type=mime_type)
            file_obj = client.files.upload(file=str(upload_target), config=config)
        except errors.APIError as exc:
            raise RuntimeError(f"Files API upload failed: {sanitize_error(exc)}") from exc

        file_name = getattr(file_obj, "name", None)
        if not file_name:
            raise RuntimeError("Files API did not return a file name.")

        deadline = time.time() + timeout_sec
        while True:
            info = client.files.get(name=file_name)
            state_obj = getattr(info, "state", None)
            state = state_obj.name if hasattr(state_obj, "name") else str(state_obj or "")
            if "ACTIVE" in state.upper():
                uri = normalize_file_uri(getattr(info, "uri", None))
                ret_mime = getattr(info, "mime_type", None) or mime_type
                if not uri:
                    raise RuntimeError("Uploaded file became ACTIVE but URI is missing.")
                print(f"[Upload] ACTIVE: {strip_query_params(uri)}")
                return uri, ret_mime
            if "FAILED" in state.upper():
                raise RuntimeError(f"Uploaded file processing FAILED: {file_name}")
            if time.time() > deadline:
                raise RuntimeError(f"Timed out waiting for uploaded file '{file_name}' to become ACTIVE.")
            time.sleep(2)
    finally:
        for tf in temp_files:
            if tf.exists():
                try:
                    tf.unlink()
                except OSError:
                    pass


def resolve_asset(
    asset: str | None,
    default_mime: str,
    client: Any,
    strip_audio: bool = False,
    auto_prep: bool = False,
) -> tuple[str | None, str | None]:
    if not asset:
        return None, None
    if is_file_uri(asset):
        if strip_audio:
            raise ValueError("--strip-audio cannot be applied to a remote File API URI. Pass a local file.")
        norm = normalize_file_uri(asset)
        print(f"[Asset] Using existing File URI: {strip_query_params(norm)}")
        return norm, default_mime
    return upload_and_wait(asset, client=client, strip_audio=strip_audio, auto_prep=auto_prep)


def _append_role_hint(text: str, hint: str) -> str:
    if not text:
        return hint
    sep = "" if text[-1] in ".!?。" else "."
    return f"{text}{sep} {hint}"


def build_video_request_payload(
    prompt: str,
    model: str = DEFAULT_VIDEO_MODEL,
    aspect_ratio: str = "16:9",
    duration: Any = None,
    resolution: str | None = None,
    first_frame: str | None = None,
    last_frame: str | None = None,
    images: list[str] | str | None = None,
    video_path: list[str] | str | None = None,
    extend_video: str | None = None,
    video_references: list[str] | str | None = None,
    task: str | None = None,
    previous_interaction_id: str | None = None,
    client: Any = None,
    strip_audio: bool = False,
    auto_prep: bool = False,
    dry_run: bool = False,
    is_extend: bool = False,
) -> dict[str, Any]:
    """Validates inputs, resolves/uploads media (unless dry_run), and returns interactions.create kwargs."""
    extending = bool(is_extend or extend_video or task == "extend")
    norm_dur, ref_images, ref_videos = validate_generation_constraints(
        duration=duration,
        first_frame=first_frame,
        last_frame=last_frame,
        images=images,
        video_path=video_path,
        extend_video=extend_video,
        video_references=video_references,
        task=task,
        previous_interaction_id=previous_interaction_id,
        is_extend=extending,
    )
    norm_res = parse_and_validate_resolution(resolution)
    norm_ar = parse_and_validate_aspect_ratio(aspect_ratio)

    input_parts: list[dict[str, Any]] = []

    def _ref(path: str, kind: str, default_mime: str, do_strip: bool = False) -> dict[str, Any]:
        if dry_run:
            return {"type": kind, "uri": f"[DRY_RUN_UPLOAD:{path}]", "mime_type": detect_mime_type(path)}
        uri, mime = resolve_asset(path, default_mime, client=client, strip_audio=do_strip, auto_prep=auto_prep)
        return {"type": kind, "uri": uri, "mime_type": mime}

    first_part = None
    if first_frame:
        first_part = _ref(first_frame, "image", "image/png")
        input_parts.append(first_part)

    if last_frame:
        if last_frame == first_frame and first_part is not None:
            input_parts.append(dict(first_part))
        else:
            input_parts.append(_ref(last_frame, "image", "image/png"))

    for img in ref_images:
        input_parts.append(_ref(img, "image", "image/png"))

    if extend_video:
        input_parts.append(_ref(extend_video, "video", "video/mp4", do_strip=strip_audio))

    for vp in _as_list(video_path):
        input_parts.append(_ref(vp, "video", "video/mp4", do_strip=strip_audio))

    for rv in ref_videos:
        input_parts.append(_ref(rv, "video", "video/mp4", do_strip=strip_audio))

    prompt_text = (prompt or "").strip()
    lower = prompt_text.lower()
    if extending:
        if not any(tok in lower for tok in ("extend", "continue", "continuation", "keep going", "延長", "続き")):
            prompt_text = f"Extend this video. {prompt_text}".strip()
    elif first_frame and last_frame:
        if "starting frame" not in lower and "first frame" not in lower:
            if first_frame == last_frame:
                first_ref = "the first image" if ref_images else "this image"
                prompt_text = _append_role_hint(
                    prompt_text,
                    f"Use {first_ref} as both the starting frame and the final frame.",
                )
            else:
                prompt_text = _append_role_hint(
                    prompt_text,
                    "Use the first image as the starting frame and the second image as the final frame.",
                )
    elif first_frame:
        if "starting frame" not in lower and "first frame" not in lower:
            first_ref = "the first image" if ref_images else "this image"
            prompt_text = _append_role_hint(prompt_text, f"Use {first_ref} as the starting frame.")

    input_parts.append({"type": "text", "text": prompt_text})

    response_format: dict[str, Any] = {
        "type": "video",
        "delivery": "uri",
    }
    if task != "extend":
        response_format["aspect_ratio"] = norm_ar
    if norm_dur:
        response_format["duration"] = norm_dur
    if norm_res:
        response_format["resolution"] = norm_res

    create_kwargs: dict[str, Any] = {
        "model": model,
        "input": input_parts,
        "response_format": response_format,
    }
    if task and not previous_interaction_id:
        create_kwargs["generation_config"] = {"video_config": {"task": task}}
    if previous_interaction_id:
        create_kwargs["previous_interaction_id"] = previous_interaction_id

    return create_kwargs


def execute_video_interaction(
    create_kwargs: dict[str, Any],
    output_path: str | Path,
    timeout_sec: int = 600,
    client: Any = None,
    has_video_input: bool = False,
) -> dict[str, Any]:
    """Executes interactions.create for gemini-omni-1.2-flash and saves the output MP4."""
    _, _, errors = _import_genai()
    if client is None:
        client = build_client(timeout_sec=timeout_sec)

    dst = Path(output_path)
    dst.parent.mkdir(parents=True, exist_ok=True)

    rf = create_kwargs.get("response_format", {})
    print(
        f"[Gemini Omni] Generating video -> {dst.name} "
        f"(model={create_kwargs['model']}, ar={rf.get('aspect_ratio', 'inherited')}, "
        f"res={rf.get('resolution', '720p')}, dur={rf.get('duration', 'default')})"
    )

    t0 = time.time()
    try:
        interaction = client.interactions.create(**create_kwargs)
    except errors.APIError as exc:
        raise RuntimeError(f"Gemini API error: {sanitize_error(exc)}") from exc
    except Exception as exc:
        raise RuntimeError(f"Video generation error: {sanitize_error(exc)}") from exc

    elapsed = round(time.time() - t0, 2)
    interaction_id = getattr(interaction, "id", None)
    output_video = getattr(interaction, "output_video", None)

    if output_video is None:
        msg = "No video content found in Gemini Omni response."
        if has_video_input:
            msg += " (Note: Video upload edits/extensions/references are restricted in EEA/UK/Switzerland/some US states.)"
        raise RuntimeError(msg)

    video_uri = getattr(output_video, "uri", None)
    video_b64 = getattr(output_video, "data", None)

    if video_uri:
        print(f"[Download] Saving via Files API ({strip_query_params(video_uri)}) -> {dst}")
        try:
            video_bytes = client.files.download(file=video_uri)
        except Exception as exc:
            raise RuntimeError(f"Failed downloading generated video: {sanitize_error(exc)}") from exc
        dst.write_bytes(video_bytes)
    elif video_b64:
        print(f"[Download] Decoding inline base64 video -> {dst}")
        dst.write_bytes(base64.b64decode(video_b64))
    else:
        raise RuntimeError("Response output_video contained neither uri nor data.")

    meta = probe_media(dst)
    return {
        "status": "SUCCESS",
        "interaction_id": interaction_id,
        "output_path": str(dst),
        "elapsed_sec": elapsed,
        "video_uri": strip_query_params(video_uri) if video_uri else None,
        "media_info": meta,
    }


def _extract_keyframe_media(interaction: Any) -> list[dict[str, str]]:
    """Extracts one or more image/SVG outputs from a Nano Banana Interactions API response."""
    items: list[dict[str, str]] = []
    for step in getattr(interaction, "steps", None) or []:
        stype = getattr(step, "type", None) if not isinstance(step, dict) else step.get("type")
        if stype not in ("model_output", None):
            continue
        content = getattr(step, "content", None) if not isinstance(step, dict) else step.get("content")
        for part in content or []:
            ptype = getattr(part, "type", None) if not isinstance(part, dict) else part.get("type")
            pdata = getattr(part, "data", None) if not isinstance(part, dict) else part.get("data")
            pmime = getattr(part, "mime_type", None) if not isinstance(part, dict) else part.get("mime_type")
            if ptype == "image" and pdata:
                items.append({"mime_type": str(pmime or "image/png"), "data": str(pdata)})
    if not items:
        img = getattr(interaction, "output_image", None)
        if img and getattr(img, "data", None):
            items.append(
                {
                    "mime_type": str(getattr(img, "mime_type", None) or "image/png"),
                    "data": str(img.data),
                }
            )
    return items


def _decode_keyframe_bytes(data_str: str, mime_type: str) -> bytes:
    stripped = data_str.lstrip()
    if "svg" in mime_type.lower() and (stripped.startswith("<svg") or stripped.startswith("<?xml")):
        return data_str.encode("utf-8")
    return base64.b64decode(data_str)


def generate_keyframe_image(
    prompt: str,
    output_path: str | Path,
    model: str = DEFAULT_IMAGE_MODEL,
    reference_images: list[str] | None = None,
    base_image: str | None = None,
    mask_image: str | None = None,
    aspect_ratio: str = "16:9",
    image_size: str | None = None,
    transparent: bool = False,
    background: str | None = None,
    svg_layers: bool = False,
    upscale: bool = False,
    decompose_layers: int | None = None,
    hex_colors: list[str] | None = None,
    font: str | None = None,
    previous_interaction_id: str | None = None,
    raw_prompt: bool = False,
    timeout_sec: int = 180,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Generates or edits a keyframe / reference asset using Nano Banana 3 full capabilities + GPT-Image 2.6+ density."""
    dst = Path(output_path)
    if background is not None and background not in ("auto", "opaque", "transparent"):
        raise ValueError(f"Invalid background '{background}'. Choose from: auto, opaque, transparent.")
    if transparent and background and background != "transparent":
        raise ValueError("Cannot combine --transparent with --background other than 'transparent'.")
    eff_bg = "transparent" if transparent else background

    if svg_layers and upscale:
        raise ValueError("--svg-layers and --upscale are mutually exclusive.")
    if svg_layers and decompose_layers is not None:
        raise ValueError("--svg-layers and --decompose-layers are mutually exclusive.")
    if upscale and decompose_layers is not None:
        raise ValueError("--upscale and --decompose-layers are mutually exclusive.")
    if svg_layers and previous_interaction_id:
        raise ValueError("--svg-layers supports single-turn requests only.")
    if decompose_layers is not None and previous_interaction_id:
        raise ValueError("--decompose-layers supports single-turn requests only.")
    if decompose_layers is not None and not (3 <= decompose_layers <= 6):
        raise ValueError(f"--decompose-layers must be between 3 and 6 (got {decompose_layers}).")
    if mask_image and not base_image:
        raise ValueError("--mask requires --base-image.")

    refs = _as_list(reference_images)
    total_imgs = len(refs) + (1 if base_image else 0) + (1 if mask_image else 0)
    if total_imgs > MAX_KEYFRAME_REFERENCE_IMAGES:
        raise ValueError(
            f"Up to {MAX_KEYFRAME_REFERENCE_IMAGES} reference images are supported for Nano Banana 3 (got {total_imgs})."
        )
    if upscale and total_imgs == 0:
        raise ValueError("--upscale requires at least one input image via -i / --base-image.")

    eff_size = image_size
    if eff_size is None and (upscale or svg_layers or decompose_layers is not None):
        eff_size = "2K"
    if upscale and eff_size not in ("2K", "4K", "8K"):
        raise ValueError(f"--upscale requires --image-size in 2K, 4K, 8K (got '{eff_size}').")
    if decompose_layers is not None and eff_bg is None:
        eff_bg = "transparent"
    if svg_layers or upscale or decompose_layers is not None:
        timeout_sec = max(int(timeout_sec), 300)

    resolved_model = resolve_latest_image_model(model, dry_run=dry_run)
    base_prompt = (prompt or "").strip()
    if upscale and not base_prompt:
        base_prompt = f"Upscale this keyframe image to {eff_size} preserving exact composition and aspect ratio."
    if not base_prompt:
        raise ValueError("Prompt text is required (unless using --upscale).")

    directives: list[str] = []
    if not raw_prompt and not upscale:
        directives.append(KEYFRAME_DENSE_DIRECTIVE)
    if mask_image:
        directives.append(
            "[Bounded Hard-Mask Edit Rule]: Modify ONLY the masked region; preserve all unmasked pixels identically."
        )
    if decompose_layers is not None:
        directives.append(
            f"[Raster Layer Decomposition Rule]: Split this frame into exactly {decompose_layers} registered, "
            "full-canvas RGBA PNG layers (inpainted background, subject, graphic/text overlays)."
        )
    if eff_bg == "transparent":
        directives.append(
            "[Alpha Cutout Rule]: Isolate subject on a true transparent background with crisp silhouette edges and zero halo."
        )
    norm_hex: list[str] = []
    for raw_h in hex_colors or []:
        for tok in str(raw_h).split(","):
            s = tok.strip()
            if not s:
                continue
            if not s.startswith("#"):
                s = f"#{s}"
            if not re.fullmatch(r"#[0-9A-Fa-f]{6}", s):
                raise ValueError(f"Invalid HEX color '{tok}'. Expected #RRGGBB.")
            norm_hex.append(s.upper())
    if norm_hex:
        directives.append(f"[Brand Color Fidelity Rule]: Strictly apply the exact HEX palette: {', '.join(norm_hex)}.")
    if font and font.strip():
        directives.append(f"[Typography Font Rule]: Render typography faithfully matching '{font.strip()}'.")

    full_prompt = base_prompt if not directives else (f"{base_prompt}\n\n" + "\n".join(directives) if base_prompt else "\n".join(directives))

    def _encode_img(path_str: str, ref_type: str | None = None) -> dict[str, Any]:
        p = Path(path_str)
        if not dry_run and not p.exists():
            raise FileNotFoundError(f"Reference image not found: {p}")
        part: dict[str, Any] = {
            "type": "image",
            "data": f"[DRY_RUN_BASE64:{p}]" if dry_run else base64.b64encode(p.read_bytes()).decode("ascii"),
            "mime_type": detect_mime_type(p),
        }
        if ref_type:
            part["annotations"] = [{"type": "image_metadata", "reference_type": ref_type}]
        return part

    input_parts: list[dict[str, Any]] = []
    if base_image:
        input_parts.append(_encode_img(base_image, ref_type="base_image"))
    if mask_image:
        input_parts.append(_encode_img(mask_image, ref_type="mask"))
    for ref in refs:
        input_parts.append(_encode_img(ref))
    input_parts.append({"type": "text", "text": full_prompt})

    response_format: dict[str, Any] = {"type": "image"}
    if aspect_ratio and not upscale:
        response_format["aspect_ratio"] = aspect_ratio
    if eff_size:
        response_format["image_size"] = eff_size
    if eff_bg:
        response_format["background"] = eff_bg
    if eff_bg == "transparent" and not svg_layers:
        response_format["mime_type"] = "image/png"

    generation_config: dict[str, Any] = {"thinking_level": "high"}
    if svg_layers:
        generation_config["image_config"] = {"task": "svg_layering"}
    elif upscale:
        generation_config["image_config"] = {"task": "upscale"}

    create_kwargs: dict[str, Any] = {
        "model": resolved_model,
        "input": input_parts,
        "generation_config": generation_config,
        "response_format": response_format,
    }
    if svg_layers or decompose_layers is not None or mask_image:
        create_kwargs["response_modalities"] = ["text", "image"]
    if previous_interaction_id:
        create_kwargs["previous_interaction_id"] = previous_interaction_id

    if dry_run:
        return {
            "status": "DRY_RUN",
            "model": resolved_model,
            "output_path": str(dst),
            "input_parts_count": len(input_parts),
            "timeout_sec": timeout_sec,
            "prompt": full_prompt,
            "generation_config": generation_config,
            "response_format": response_format,
            "request": create_kwargs,
        }

    client = build_client(timeout_sec=timeout_sec)
    _, _, errors = _import_genai()
    dst.parent.mkdir(parents=True, exist_ok=True)
    print(f"[Keyframe] Generating image ({resolved_model}, ar={aspect_ratio}, size={eff_size or 'default'}) -> {dst.name}")
    try:
        interaction = client.interactions.create(**create_kwargs)
    except errors.APIError as exc:
        raise RuntimeError(f"Keyframe generation API error: {sanitize_error(exc)}") from exc

    media_items = _extract_keyframe_media(interaction)
    if not media_items:
        raise RuntimeError("No image returned by keyframe model.")

    saved_files: list[dict[str, Any]] = []
    svg_items = [im for im in media_items if "svg" in im["mime_type"].lower()]
    raster_items = [im for im in media_items if "svg" not in im["mime_type"].lower()]

    if svg_items:
        svg_dst = dst.with_suffix(".svg")
        svg_bytes = _decode_keyframe_bytes(svg_items[0]["data"], svg_items[0]["mime_type"])
        svg_dst.write_bytes(svg_bytes)
        saved_files.append({"path": str(svg_dst), "mime_type": svg_items[0]["mime_type"], "size_bytes": len(svg_bytes)})

    for r_idx, rim in enumerate(raster_items):
        mime_l = rim["mime_type"].lower()
        ext = ".jpg" if ("jpeg" in mime_l or "jpg" in mime_l) else (".webp" if "webp" in mime_l else ".png")
        if len(raster_items) == 1:
            r_dst = dst.with_suffix(ext) if (svg_items and dst.suffix.lower() == ".svg") else dst
        else:
            r_dst = dst.with_name(f"{dst.stem}_layer{r_idx + 1}{ext}")
        raw_bytes = _decode_keyframe_bytes(rim["data"], rim["mime_type"])
        r_dst.write_bytes(raw_bytes)
        saved_files.append({"path": str(r_dst), "mime_type": rim["mime_type"], "size_bytes": len(raw_bytes)})

    primary_path = Path(saved_files[0]["path"])
    return {
        "status": "SUCCESS",
        "interaction_id": getattr(interaction, "id", None),
        "model": resolved_model,
        "output_path": str(primary_path),
        "saved_files": saved_files,
        "response_format": response_format,
        "size_bytes": primary_path.stat().st_size,
    }


def generate_tts_audio(
    text: str,
    output_path: str | Path,
    voice: str = "Kore",
    style: str = "clear, natural, and engaging narration",
    model: str = DEFAULT_TTS_MODEL,
    timeout_sec: int = 180,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Generates narration WAV using Gemini 3.8 Flash TTS (v1beta Interactions API)."""
    dst = Path(output_path)
    payload = {
        "model": model,
        "input": [
            {
                "type": "user_input",
                "content": [
                    {
                        "type": "text",
                        "text": text,
                        "annotations": [
                            {
                                "type": "speech_metadata",
                                "style": style,
                            }
                        ],
                    }
                ],
            }
        ],
        "response_format": {"type": "audio"},
        "generation_config": {
            "speech_config": [{"voice": voice}],
        },
    }
    if dry_run:
        return {"status": "DRY_RUN", "output_path": str(dst), "payload": payload}

    client = build_client(timeout_sec=timeout_sec, api_version="v1beta")
    _, _, errors = _import_genai()
    dst.parent.mkdir(parents=True, exist_ok=True)
    print(f"[TTS] Generating narration ({model}, voice={voice}) -> {dst.name}")
    try:
        interaction = client.interactions.create(**payload)
    except errors.APIError as exc:
        raise RuntimeError(f"TTS API error: {sanitize_error(exc)}") from exc

    audio = getattr(interaction, "output_audio", None)
    if not audio or not getattr(audio, "data", None):
        raise RuntimeError("No audio content returned by Gemini TTS.")

    dst.write_bytes(base64.b64decode(audio.data))
    return {
        "status": "SUCCESS",
        "interaction_id": getattr(interaction, "id", None),
        "model": model,
        "voice": voice,
        "output_path": str(dst),
        "media_info": probe_media(dst, measure_loudness=True),
    }


def build_bgm_request_payload(
    prompt: str,
    model: str = DEFAULT_BGM_MODEL,
    reference_audio: list[str] | str | None = None,
    previous_interaction_id: str | None = None,
    audio_format: str = "mp3",
    client: Any = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Builds Interactions API payload for Lyria 4 music generation and multi-turn stem/song editing."""
    prompt_text = (prompt or "").strip()
    if not prompt_text:
        raise ValueError("BGM prompt must not be empty.")

    fmt = (audio_format or "mp3").lower().strip()
    if fmt not in ("mp3", "wav"):
        raise ValueError(f"Unsupported BGM audio format '{fmt}'. Choose 'mp3' or 'wav'.")

    ref_audios = _as_list(reference_audio)
    if ref_audios:
        input_parts: list[dict[str, Any]] = []
        for ap in ref_audios:
            if dry_run:
                input_parts.append(
                    {
                        "type": "audio",
                        "uri": f"[DRY_RUN_UPLOAD:{ap}]",
                        "mime_type": detect_mime_type(ap),
                    }
                )
            else:
                uri, mime = resolve_asset(ap, "audio/mpeg", client=client)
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


def generate_bgm_audio(
    prompt: str,
    output_path: str | Path,
    model: str = DEFAULT_BGM_MODEL,
    reference_audio: list[str] | str | None = None,
    previous_interaction_id: str | None = None,
    audio_format: str | None = None,
    timeout_sec: int = 300,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Generates or iteratively edits original BGM using Lyria 4 (v1beta Interactions API)."""
    dst = Path(output_path)
    resolved_fmt = (audio_format or ("wav" if dst.suffix.lower() == ".wav" else "mp3")).lower().strip()
    if dry_run:
        payload = build_bgm_request_payload(
            prompt=prompt,
            model=model,
            reference_audio=reference_audio,
            previous_interaction_id=previous_interaction_id,
            audio_format=resolved_fmt,
            dry_run=True,
        )
        return {
            "status": "DRY_RUN",
            "model": model,
            "prompt": prompt,
            "audio_format": resolved_fmt,
            "output_path": str(dst),
            "api_version": "v1beta",
            "timeout_sec": timeout_sec,
            "request": payload,
        }

    client = build_client(timeout_sec=timeout_sec, api_version="v1beta")
    payload = build_bgm_request_payload(
        prompt=prompt,
        model=model,
        reference_audio=reference_audio,
        previous_interaction_id=previous_interaction_id,
        audio_format=resolved_fmt,
        client=client,
        dry_run=False,
    )
    _, _, errors = _import_genai()
    dst.parent.mkdir(parents=True, exist_ok=True)
    print(f"[BGM] Generating music ({model}, format={resolved_fmt}) -> {dst.name}")
    try:
        interaction = client.interactions.create(**payload)
    except errors.APIError as exc:
        raise RuntimeError(f"Lyria BGM API error: {sanitize_error(exc)}") from exc

    audio_bytes = None
    audio_mime = "audio/wav" if resolved_fmt == "wav" else "audio/mpeg"
    lyrics_parts: list[str] = []

    def _extract_audio_payload(obj: Any) -> None:
        nonlocal audio_bytes, audio_mime
        if obj is None or audio_bytes is not None:
            return
        m_val = getattr(obj, "mime_type", None)
        if m_val:
            audio_mime = str(m_val)
        d_val = getattr(obj, "data", None)
        u_val = getattr(obj, "uri", None)
        if d_val:
            audio_bytes = bytes(d_val) if isinstance(d_val, (bytes, bytearray)) else base64.b64decode(d_val)
        elif u_val:
            try:
                dl = client.files.download(file=str(u_val))
                if isinstance(dl, (bytes, bytearray)) and len(dl) > 0:
                    audio_bytes = bytes(dl)
            except Exception:
                import urllib.request

                key = get_api_key()
                if key:
                    dl_u = str(u_val)
                    if "alt=media" not in dl_u:
                        dl_u = f"{dl_u}&alt=media" if "?" in dl_u else f"{dl_u}?alt=media"
                    req = urllib.request.Request(dl_u, headers={"x-goog-api-key": key})
                    with urllib.request.urlopen(req, timeout=180) as resp:
                        audio_bytes = resp.read()

    _extract_audio_payload(getattr(interaction, "output_audio", None))

    out_text = getattr(interaction, "output_text", None)
    if out_text:
        lyrics_parts.append(str(out_text))

    for step in getattr(interaction, "steps", None) or []:
        if getattr(step, "type", None) == "model_output":
            for block in getattr(step, "content", None) or []:
                btype = getattr(block, "type", None)
                if btype == "audio" and audio_bytes is None:
                    _extract_audio_payload(block)
                elif btype == "text" and getattr(block, "text", None) and not out_text:
                    lyrics_parts.append(str(block.text))

    if not audio_bytes:
        raise RuntimeError(f"No audio content returned by {model}.")

    dst.write_bytes(audio_bytes)
    return {
        "status": "SUCCESS",
        "interaction_id": getattr(interaction, "id", None),
        "model": model,
        "mime_type": audio_mime,
        "output_path": str(dst),
        "lyrics": "\n".join(lyrics_parts) if lyrics_parts else None,
        "media_info": probe_media(dst, measure_loudness=True),
    }


def plan_storyboard(
    theme: str,
    scenes: int = 3,
    scene_duration: int = 10,
    aspect_ratio: str = "16:9",
    resolution: str = "1080p",
    style_note: str = "",
    with_narration: bool = False,
    with_bgm: bool = False,
    model: str = DEFAULT_PLAN_MODEL,
    timeout_sec: int = 180,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Uses Gemini 4 Neon/Hydrogen to architect a production-ready JSON storyboard."""
    schema = {
        "type": "object",
        "properties": {
            "title": {"type": "string"},
            "concept_ja": {"type": "string"},
            "aspect_ratio": {"type": "string"},
            "resolution": {"type": "string"},
            "transition": {"type": "string"},
            "transition_duration": {"type": "number"},
            "bgm_prompt": {"type": "string"},
            "narration_script_ja": {"type": "string"},
            "narration_voice": {"type": "string"},
            "narration_style": {"type": "string"},
            "scenes": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "scene_id": {"type": "integer"},
                        "title_ja": {"type": "string"},
                        "duration": {"type": "integer"},
                        "prompt": {"type": "string"},
                        "keyframe_prompt": {"type": "string"},
                        "camera_motion": {"type": "string"},
                        "audio_cue": {"type": "string"},
                    },
                    "required": ["scene_id", "title_ja", "duration", "prompt", "keyframe_prompt"],
                },
            },
        },
        "required": ["title", "concept_ja", "aspect_ratio", "resolution", "scenes"],
    }

    instruction = (
        f"Create a cohesive {scenes}-scene cinematic video storyboard JSON for Gemini Omni 1.2 Flash.\n"
        f"- Theme / Brief: {theme}\n"
        f"- Target scenes: {scenes}, each {scene_duration} seconds (integer between 3 and 15)\n"
        f"- Aspect ratio: {aspect_ratio}, Resolution: {resolution}\n"
        f"- Style note: {style_note or 'Photorealistic, natural lighting, broadcast/commercial quality'}\n"
        f"- Include narration_script_ja: {'yes (natural Japanese sized for total duration)' if with_narration else 'empty string'}\n"
        f"- Include bgm_prompt: {'yes (English instrumental prompt for Lyria 3.5)' if with_bgm else 'empty string'}\n"
        "Rules:\n"
        "1. Write each scene's `prompt` and `keyframe_prompt` in vivid, specific English (subject, action, lens, camera motion, lighting, color palette, ambient audio).\n"
        "2. Keep visual continuity (consistent color palette, time of day, character clothing/appearance) across all scenes.\n"
        "3. Specify `transition` as 'fade' or 'none' and `transition_duration` as 0.4 or 0.\n"
        "4. Return ONLY valid JSON matching the schema."
    )

    if dry_run:
        return {
            "status": "DRY_RUN",
            "model": model,
            "instruction": instruction,
            "schema": schema,
        }

    client = build_client(timeout_sec=timeout_sec)
    _, _, errors = _import_genai()
    print(f"[Plan] Designing {scenes}-scene storyboard with {model}...")
    try:
        interaction = client.interactions.create(
            model=model,
            input=instruction,
            response_format={
                "type": "text",
                "mime_type": "application/json",
                "schema": schema,
            },
        )
    except errors.APIError as exc:
        raise RuntimeError(f"Storyboard planning API error: {sanitize_error(exc)}") from exc

    raw = (getattr(interaction, "output_text", None) or "").strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)
    try:
        board = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"Failed to parse storyboard JSON: {exc}\nRaw: {raw[:400]}") from exc

    board.setdefault("aspect_ratio", aspect_ratio)
    board.setdefault("resolution", resolution)
    board.setdefault("transition", "fade")
    board.setdefault("transition_duration", 0.4)
    board["planner_interaction_id"] = getattr(interaction, "id", None)
    return board


# ---------------------------------------------------------------------------
# Subcommand Handlers
# ---------------------------------------------------------------------------


def _resolve_output_and_manifest(
    args: argparse.Namespace,
    default_filename: str,
) -> tuple[Path, Path | None]:
    manifest_path: Path | None = None
    if getattr(args, "project", None):
        dirs = resolve_project_dirs(
            args.project,
            genre=getattr(args, "genre", "davinci"),
            create_dir=not getattr(args, "dry_run", False),
        )
        manifest_path = dirs["manifest_path"]
        out = Path(args.output) if getattr(args, "output", None) else dirs["draft_dir"] / default_filename
        if not out.is_absolute() and getattr(args, "output", None):
            out = dirs["draft_dir"] / out
        return out, manifest_path
    out = Path(args.output) if getattr(args, "output", None) else Path(default_filename)
    return out, None


def build_usage_guide(topic: str = "all") -> str:
    """Builds a Japanese usage guide (chat templates, CLI recipes, presets, tips)."""
    presets = load_presets()
    preset_lines = []
    for name, info in presets.items():
        desc = (info.get("description") or "").strip()
        if desc:
            preset_lines.append(f"- `{name}`: {desc}")
        else:
            ar = info.get("aspect_ratio", "-")
            res = info.get("resolution", "-")
            dur = info.get("duration", "-")
            preset_lines.append(f"- `{name}`: {ar} / {res} / {dur}秒")
    presets_md = "\n".join(preset_lines) if preset_lines else "- （プリセット未定義）"

    sections: dict[str, str] = {
        "chat": (
            "## 1. チャットからの頼み方（コマンド不要・コピペOK）\n"
            "コマンドを覚えなくても、チャットに `/gemini-video` と希望を書くだけで自動実行できます。\n\n"
            "- **テキストから1本サクッと作る**:\n"
            "  `/gemini-video 「朝日の南アルプスと天竜川」をテーマに16:9・1080p・10秒のPR動画を作って`\n"
            "- **スマホ縦型（Shorts/Reels）を作る**:\n"
            "  `/gemini-video 縦型9:16でカフェのコーヒーが注がれるシズル感ある5秒動画を作って`\n"
            "- **手元の写真・イラストを動かす**:\n"
            "  `/gemini-video この画像（パス指定）を開始フレームにして、ゆっくりカメラが寄る10秒動画を作って`\n"
            "- **企画から30秒CM（複数カット＋ナレーション＋BGM）を一気通貫で作る**:\n"
            "  `/gemini-video 「飯田市の四季」で30秒CMを企画（絵コンテ）からナレーション・BGM付きで作って`\n"
            "- **既存動画を編集・延長する**:\n"
            "  `/gemini-video この動画（パス指定）を水彩アニメ調に変換して、音声も新しく作り直して`\n"
        ),
        "cli": (
            "## 2. ターミナル（CLI）基本コマンド早見表\n"
            "まず共通変数を用意すると短く実行できます：\n"
            "```powershell\n"
            '$GV = ".agents/skills/gemini-video/scripts/gemini_video.py"\n'
            "```\n\n"
            "- **環境チェック（最初に1回）**:\n"
            "  `python $GV doctor`\n"
            "- **課金前テスト（API送信せず設定だけ確認）**:\n"
            "  `python $GV generate \"A sunrise over mountains\" --preset draft_fast_720p --dry-run`\n"
            "- **単発動画生成＋QA監査ボード自動作成**:\n"
            "  `python $GV generate \"Cinematic aerial sunrise over South Alps\" --preset youtube_16_9_hd --project 2026-12-02_demo --audit`\n"
            "- **画像1枚から動画化（First Frame）**:\n"
            "  `python $GV generate \"Gentle wind blowing through trees\" --first-frame start.png --duration 10 -o out.mp4`\n"
            "- **2枚の画像をつなぐ遷移動画（First + Last Frame / 最大10秒）**:\n"
            "  `python $GV generate \"Smooth transition from dawn to sunset\" --first-frame a.png --last-frame b.png --duration 10 -o trans.mp4`\n"
            "- **キャラ・商品写真で一貫性を保つ（参照画像 最大6枚）**:\n"
            "  `python $GV generate \"The character walks through a sunlit street\" -i char.png --duration 10 -o r2v.mp4`\n"
        ),
        "storyboard": (
            "## 3. 企画〜30秒CM一気通貫（絵コンテ自動実行）\n"
            "```powershell\n"
            "# Step 1: 日本語テーマから絵コンテJSON（英語プロンプト・ナレーション・BGM案）を自動設計\n"
            'python $GV plan "南信州飯田市の魅力を伝える30秒PR動画" --preset cm_30s_storyboard --with-narration --with-bgm --project 2026-12-02_iida_pr\n\n'
            "# Step 2: キーフレーム＋各シーン動画＋TTS＋BGM＋FFmpeg結合MA＋監査ボードを一括生成\n"
            "python $GV storyboard-run 02_Creative_Dept/aftereffects/drafts/2026-12-02_iida_pr/storyboard.json --project 2026-12-02_iida_pr --genre aftereffects --generate-keyframes --with-narration --with-bgm\n"
            "```\n"
        ),
        "edit": (
            "## 4. 動画の延長・会話型編集・前処理・並列バッチ\n"
            "- **動画を延長する（1回3〜10秒、累積最大30秒）**:\n"
            "  `python $GV extend \"Camera rises above the forest\" --source clip.mp4 --duration 8 -o ext.mp4`\n"
            "  ※直前の生成結果（`manifest.json` 記載の `interaction_id`）を `--previous-interaction-id \"v1_...\"` で指定すれば再アップロード不要。\n"
            "- **既存動画を会話で編集する（音声ごと作り直す場合は `--strip-audio`）**:\n"
            "  `python $GV edit \"Transform into Japanese watercolor anime style\" --source input.mp4 --strip-audio -o anime.mp4`\n"
            "- **25MB超の長い実写動画を前処理（10秒/720p/24fps最適化）**:\n"
            "  `python $GV prep raw_4k.mp4 --start 00:05 --duration 10 -o prepped.mp4`\n"
            "- **複数ジョブを並列生成**:\n"
            "  `python $GV batch jobs.json --concurrency 3`\n"
        ),
        "audio": (
            "## 5. 単体素材（キーフレーム画像・ナレーション・BGM）＆結合MA・QA監査\n"
            "- **キーフレーム画像生成（最新 Nano Banana 動的解決 ＋ 緻密性基準）**:\n"
            "  `python $GV keyframe \"Studio product shot of green tea\" --aspect-ratio 16:9 --image-size 2K -o start.png`\n"
            "- **ナレーション音声生成（Gemini 3.8 TTS）**:\n"
            "  `python $GV tts \"ようこそ、南信州飯田市へ。\" --voice Kore --style \"warm clear Japanese announcer\" -o narration.wav`\n"
            "- **オリジナルBGM生成・編集（Lyria 4 / 48kHzステレオ・最大5分）**:\n"
            "  `python $GV bgm \"Uplifting acoustic guitar and soft piano corporate BGM, instrumental\" -o bgm.mp3`\n"
            "  ※音声参照: `-a ref.wav` ／ マルチターン曲・ステム編集: `--previous-interaction-id \"v1_...\"`\n"
            "- **複数動画の結合＋ナレーション自動ダッキング＋ラウドネス正規化**:\n"
            "  `python $GV compose scene1.mp4 scene2.mp4 --transition fade --narration narration.wav --bgm bgm.mp3 --target-lufs -14 -o master.mp4 --audit`\n"
            "- **QA監査（6枚コンタクトシート生成＋数値チェック）**:\n"
            "  `python $GV audit master.mp4`\n"
        ),
        "presets": (
            "## 6. プリセット一覧 & 失敗しないコツ\n"
            f"{presets_md}\n\n"
            "### 押さえておくべき制約・コツ\n"
            "- **尺の上限**: 通常生成は `3〜15秒`、2フレーム遷移（`--first-frame`＋`--last-frame`）と延長（`extend`）は `3〜10秒`。\n"
            "- **まずは軽量テスト**: 構図確認は `--preset draft_fast_720p`（5秒/720p）または `--dry-run` が高速・低コスト。\n"
            "- **大容量動画の編集**: 25MB超の動画を編集・延長に渡すときは `--auto-prep` を付けると自動で720p/24fpsへ最適化されます。\n"
            "- **出力と納品**: `--project <案件名>` を付けると `02_Creative_Dept/<genre>/drafts/<案件名>/` に動画・`manifest.json`・`audit_board.png` が整理され、QA合格後に `04_Delivery_Dept` へそのまま納品できます。\n"
        ),
        "flow": (
            "## 7. Google Flow × Gemini API × Python「3層ハイブリッド」制作（Win/Mac共通）\n"
            "Google AI サブスク枠の **Google Flow (`flow.google.com`)** と **Gemini API（企画・参照画像・TTS・BGM）**、**FFmpeg自動編集** を融合します。\n\n"
            "1. **事前ヘルスチェック（Chrome リモートデバッグ＆Downloads確認）**:\n"
            "   `python $GV flow-doctor`\n"
            "2. **Layer 1: 企画＆API素材生成 ＋ browserサブエージェント指示書出力**:\n"
            "   `python $GV plan \"地域PR 30秒CM\" --preset cm_30s_storyboard --with-narration --with-bgm --project 2026-12-06_flow_demo`\n"
            "   `python $GV flow-prep 02_Creative_Dept/aftereffects/drafts/2026-12-06_flow_demo/storyboard.json --project 2026-12-06_flow_demo --genre aftereffects --generate-keyframes --with-narration --with-bgm`\n"
            "   ➔ `drafts/<案件>/flow_agent_brief.md` が生成されます。\n"
            "3. **Layer 2: AGY `browser` サブエージェントで Google Flow 生成＆ダウンロード**:\n"
            "   `flow_agent_brief.md` の手順に従い Flow UI で各カットの MP4 を生成・ダウンロードします。\n"
            "4. **Layer 3: 自動回収・規格化・ナレーション/BGM合成・QA監査ボード一発出力**:\n"
            "   `python $GV flow-ingest 02_Creative_Dept/aftereffects/drafts/2026-12-06_flow_demo/storyboard.json --project 2026-12-06_flow_demo --genre aftereffects --from-downloads --compose --audit`\n"
            "   ※シーンごとに `\"engine\": \"flow\"`（ヒーローカット）と `\"engine\": \"api\"`（高速補助カット）を混在させることも可能です。\n"
        ),
        "obsidian": (
            "## 8. Obsidian × Google Flow 完全連携（企画・壁打ち ➔ 動画制作 ➔ 進捗自動還流）\n"
            "企画書・シナリオ案・コンテ原案を **Obsidian Vault (`Video_Studio/Projects/<案件>/`)** で AGY と壁打ちし、確定後に `storyboard.json` へ自動コンパイルして Google Flow へ橋渡しします。\n\n"
            "1. **Obsidian で新規案件を立ち上げ（ハブ・企画書・シナリオ・コンテ原案・Canvas 一括生成）**:\n"
            "   `python $GV obsidian-init 2026-12-06_brand_pr --title \"ブランドPR動画\" --client \"自社\" --genre davinci --engine hybrid`\n"
            "   ※既存の `storyboard.json`（`plan` の結果）を Obsidian へ逆流して壁打ちする場合は `obsidian-export <storyboard.json>` を使用。\n"
            "2. **AGY と壁打ち（`obsidian` MCP で `01_企画書.md` ➔ `02_シナリオ案.md` ➔ `03_コンテ原案.md` を編集）**:\n"
            "   Obsidian 側が壁打ちの単一正本（SSOT）になります。\n"
            "3. **コンテ確定 ➔ `storyboard.json` へ自動コンパイル**:\n"
            "   `python $GV obsidian-compile 2026-12-06_brand_pr`\n"
            "   ➔ `02_Creative_Dept/<genre>/drafts/<案件>/storyboard.json` を生成し、ハブを `storyboard_ready` へ更新。\n"
            "4. **Google Flow 制作 ＆ 自動還流**:\n"
            "   `flow-prep` / `flow-ingest --compose --audit` を実行すると、進捗表と `audit_board.png` が自動で Obsidian ハブへ書き戻されます。\n"
            "5. **最終納品ステータス反映**:\n"
            "   `python $GV obsidian-sync <storyboard.json> --status delivered --delivery-path 04_Delivery_Dept/outputs/<genre>/<案件>/`\n"
        ),
    }

    if topic == "all":
        header = "# 🎬 Gemini API 動画制作スイート（/gemini-video）使い方ガイド\n\n"
        return header + "\n".join(sections.values())

    if topic not in sections:
        raise ValueError(f"Unknown guide topic '{topic}'. Choose from: all, {', '.join(sections.keys())}")
    return f"# 🎬 /gemini-video 使い方ガイド（{topic}）\n\n" + sections[topic]


def cmd_guide(args: argparse.Namespace) -> int:
    text = build_usage_guide(topic=args.topic)
    if args.save:
        out = Path(args.save)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text.rstrip() + "\n", encoding="utf-8")
        print(f"[Guide] Saved usage guide -> {out}")
    else:
        print(text)
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    managed_py = find_managed_venv_python()
    flow_diag = diagnose_flow_browser()
    report: dict[str, Any] = {
        "platform": get_platform_id(),
        "python_version": sys.version.split()[0],
        "python_executable": sys.executable,
        "managed_venv_python": str(managed_py) if managed_py else None,
        "gemini_api_key_set": bool(get_api_key()),
        "repo_root": str(find_repo_root() or ""),
        "downloads_dir": str(resolve_downloads_dir()),
        "presets_loaded": list(load_presets().keys()),
    }
    try:
        genai, _, _ = _import_genai()
        ver = getattr(genai, "__version__", "unknown")
        report["google_genai_version"] = ver
        report["google_genai_recommended_min"] = MIN_GENAI_VERSION_STR
        report["google_genai_up_to_date"] = _is_genai_version_current(ver)
    except Exception as exc:
        report["google_genai_version"] = f"MISSING ({exc})"
        report["google_genai_recommended_min"] = MIN_GENAI_VERSION_STR
        report["google_genai_up_to_date"] = False
    report["latest_banana_model"] = resolve_latest_image_model(dry_run=not bool(get_api_key()))

    for b in ("ffmpeg", "ffprobe"):
        try:
            from media_ops import require_binary

            report[b] = require_binary(b)
        except Exception as exc:
            if b == "ffprobe" and not str(report.get("ffmpeg", "MISSING")).startswith("MISSING"):
                report[b] = f"FALLBACK_VIA_FFMPEG ({report['ffmpeg']})"
            else:
                report[b] = f"MISSING ({exc})"

    root = find_repo_root()
    report["verify_media_py"] = bool(root and (root / "07_QA_Dept" / "scripts" / "verify_media.py").exists())
    report["verify_org_py"] = bool(root and (root / "07_QA_Dept" / "scripts" / "verify_org.py").exists())
    obs_vault = resolve_obsidian_vault()
    report["obsidian_vault"] = str(obs_vault) if obs_vault else None
    report["obsidian_video_studio_ready"] = bool(
        obs_vault
        and (obs_vault / "Video_Studio" / "00_Video_Studio_Dashboard.md").is_file()
        and (obs_vault / "Video_Studio" / "Video_Projects.base").is_file()
    )
    report["flow_browser"] = flow_diag

    ok = (
        report["gemini_api_key_set"]
        and not str(report["google_genai_version"]).startswith("MISSING")
        and not str(report["ffmpeg"]).startswith("MISSING")
        and not str(report["ffprobe"]).startswith("MISSING")
    )
    report["ready"] = ok
    report["flow_hybrid_ready"] = bool(ok and flow_diag.get("ready"))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def _apply_preset(args: argparse.Namespace) -> None:
    preset_name = getattr(args, "preset", None)
    if not preset_name:
        return
    presets = load_presets()
    if preset_name not in presets:
        raise ValueError(f"Unknown preset '{preset_name}'. Available: {', '.join(sorted(presets))}")
    p = presets[preset_name]
    if getattr(args, "aspect_ratio", None) is None and "aspect_ratio" in p:
        args.aspect_ratio = p["aspect_ratio"]
    if getattr(args, "resolution", None) is None and "resolution" in p:
        args.resolution = p["resolution"]
    if getattr(args, "duration", None) is None and "duration" in p:
        args.duration = p["duration"]
    if getattr(args, "timeout", None) is None and "timeout" in p:
        args.timeout = p["timeout"]
    if hasattr(args, "scenes") and getattr(args, "scenes", None) is None and "scenes" in p:
        args.scenes = int(p["scenes"])
    if hasattr(args, "target_lufs") and getattr(args, "target_lufs", None) is None and "target_lufs" in p:
        args.target_lufs = float(p["target_lufs"])
    if hasattr(args, "genre") and getattr(args, "genre", None) is None and "genre" in p:
        args.genre = p["genre"]


def cmd_generate(args: argparse.Namespace) -> int:
    _apply_preset(args)
    aspect_ratio = args.aspect_ratio or "16:9"
    resolution = args.resolution or "720p"
    duration = args.duration
    timeout_sec = args.timeout or (900 if str(resolution).lower() == "4k" else 600)
    args.genre = args.genre or "davinci"

    slug = safe_slug(args.prompt, max_len=36)
    out_path, manifest_path = _resolve_output_and_manifest(args, f"video_{slug}.mp4")

    client = None if args.dry_run else build_client(timeout_sec=timeout_sec)
    kwargs = build_video_request_payload(
        prompt=args.prompt,
        model=args.model,
        aspect_ratio=aspect_ratio,
        duration=duration,
        resolution=resolution,
        first_frame=args.first_frame,
        last_frame=args.last_frame,
        images=args.image,
        video_path=args.video,
        extend_video=args.extend,
        video_references=args.video_reference,
        task=args.task,
        previous_interaction_id=args.previous_interaction_id,
        client=client,
        strip_audio=args.strip_audio,
        auto_prep=args.auto_prep,
        dry_run=args.dry_run,
        is_extend=bool(getattr(args, "is_extend", False)),
    )

    if args.dry_run:
        print(json.dumps({"status": "DRY_RUN", "output_path": str(out_path), "request": kwargs}, ensure_ascii=False, indent=2))
        return 0

    res = execute_video_interaction(
        kwargs,
        output_path=out_path,
        timeout_sec=timeout_sec,
        client=client,
        has_video_input=bool(args.video or args.extend or args.video_reference),
    )

    if args.audit:
        board_path = out_path.with_name(f"{out_path.stem}_audit_board.png")
        create_audit_board(out_path, board_path)
        res["audit_board"] = str(board_path)
        res["qa_verify"] = run_qa_verify_media(out_path, loudness=True)

    if manifest_path:
        append_manifest_record(
            manifest_path,
            {
                "action": "generate",
                "model": args.model,
                "prompt": args.prompt,
                "interaction_id": res.get("interaction_id"),
                "output_path": str(out_path),
                "aspect_ratio": aspect_ratio,
                "resolution": resolution,
                "duration": duration,
                "audit_board": res.get("audit_board"),
            },
        )
        res["manifest_path"] = str(manifest_path)

    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_extend(args: argparse.Namespace) -> int:
    if not args.source and not args.previous_interaction_id:
        raise ValueError("Provide either --source <video.mp4> or --previous-interaction-id <id>.")
    args.video = None
    args.extend = args.source
    args.first_frame = None
    args.last_frame = None
    args.video_reference = None
    args.task = None if args.image else "extend"
    args.is_extend = True
    args.aspect_ratio = args.aspect_ratio or "16:9"
    args.preset = None
    return cmd_generate(args)


def cmd_edit(args: argparse.Namespace) -> int:
    if not args.source and not args.previous_interaction_id:
        raise ValueError("Provide either --source <video.mp4> or --previous-interaction-id <id>.")
    args.video = [args.source] if args.source else None
    args.extend = None
    args.first_frame = None
    args.last_frame = None
    args.video_reference = None
    args.task = None
    args.preset = None
    return cmd_generate(args)


def cmd_keyframe(args: argparse.Namespace) -> int:
    args.genre = args.genre or "davinci"
    slug = safe_slug(args.prompt or "keyframe", max_len=36)
    default_ext = ".svg" if args.svg_layers else ".png"
    out_path, manifest_path = _resolve_output_and_manifest(args, f"keyframe_{slug}{default_ext}")
    res = generate_keyframe_image(
        prompt=args.prompt,
        output_path=out_path,
        model=args.model,
        reference_images=args.image,
        base_image=args.base_image,
        mask_image=args.mask,
        aspect_ratio=args.aspect_ratio,
        image_size=args.image_size,
        transparent=args.transparent,
        background=args.background,
        svg_layers=args.svg_layers,
        upscale=args.upscale,
        decompose_layers=args.decompose_layers,
        hex_colors=args.hex_color,
        font=args.font,
        previous_interaction_id=args.previous_interaction_id,
        raw_prompt=args.raw,
        timeout_sec=args.timeout,
        dry_run=args.dry_run,
    )
    if manifest_path and not args.dry_run:
        append_manifest_record(manifest_path, {"action": "keyframe", **res})
        res["manifest_path"] = str(manifest_path)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_tts(args: argparse.Namespace) -> int:
    args.genre = args.genre or "davinci"
    text = Path(args.text_file).read_text(encoding="utf-8").strip() if args.text_file else args.text
    if not text:
        raise ValueError("Provide narration text via positional argument or --text-file.")
    out_path, manifest_path = _resolve_output_and_manifest(args, "narration.wav")
    res = generate_tts_audio(
        text=text,
        output_path=out_path,
        voice=args.voice,
        style=args.style,
        model=args.model,
        timeout_sec=args.timeout,
        dry_run=args.dry_run,
    )
    if manifest_path and not args.dry_run:
        append_manifest_record(manifest_path, {"action": "tts", **res})
        res["manifest_path"] = str(manifest_path)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_bgm(args: argparse.Namespace) -> int:
    args.genre = args.genre or "davinci"
    fmt = (args.format or ("wav" if args.output and str(args.output).lower().endswith(".wav") else "mp3")).lower()
    default_name = "bgm.wav" if fmt == "wav" else "bgm.mp3"
    out_path, manifest_path = _resolve_output_and_manifest(args, default_name)
    res = generate_bgm_audio(
        prompt=args.prompt,
        output_path=out_path,
        model=args.model,
        reference_audio=args.reference_audio,
        previous_interaction_id=args.previous_interaction_id,
        audio_format=fmt,
        timeout_sec=args.timeout,
        dry_run=args.dry_run,
    )
    if manifest_path and not args.dry_run:
        append_manifest_record(manifest_path, {"action": "bgm", **res})
        res["manifest_path"] = str(manifest_path)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_plan(args: argparse.Namespace) -> int:
    _apply_preset(args)
    args.genre = args.genre or "davinci"
    board = plan_storyboard(
        theme=args.theme,
        scenes=args.scenes or 3,
        scene_duration=args.duration or 10,
        aspect_ratio=args.aspect_ratio or "16:9",
        resolution=args.resolution or "1080p",
        style_note=args.style,
        with_narration=args.with_narration,
        with_bgm=args.with_bgm,
        model=args.model,
        timeout_sec=args.timeout or 180,
        dry_run=args.dry_run,
    )
    if args.dry_run:
        print(json.dumps(board, ensure_ascii=False, indent=2))
        return 0

    out_path, manifest_path = _resolve_output_and_manifest(args, "storyboard.json")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(board, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    if manifest_path:
        append_manifest_record(
            manifest_path,
            {"action": "plan", "theme": args.theme, "storyboard_path": str(out_path)},
        )
    print(f"[Plan] Saved storyboard -> {out_path}")
    print(json.dumps(board, ensure_ascii=False, indent=2))
    return 0


def cmd_prep(args: argparse.Namespace) -> int:
    src = Path(args.input)
    out = Path(args.output) if args.output else src.with_name(f"{src.stem}_prepped.mp4")
    max_w, max_h = 1280, 720
    if args.resolution:
        m = re.match(r"^(\d+)x(\d+)$", args.resolution.lower())
        if not m:
            raise ValueError("--resolution for prep must be WIDTHxHEIGHT (e.g., 1280x720 or 1920x1080).")
        max_w, max_h = int(m.group(1)), int(m.group(2))
    meta = prep_video(
        input_path=src,
        output_path=out,
        start=args.start,
        duration=args.duration,
        max_width=max_w,
        max_height=max_h,
        fps=args.fps,
        strip_audio=args.strip_audio,
    )
    print(json.dumps({"status": "SUCCESS", "output_path": str(out), "media_info": meta}, ensure_ascii=False, indent=2))
    return 0


def cmd_compose(args: argparse.Namespace) -> int:
    args.genre = args.genre or "davinci"
    out_path, manifest_path = _resolve_output_and_manifest(args, "composed_master.mp4")
    width, height = None, None
    if args.resolution:
        m = re.match(r"^(\d+)x(\d+)$", args.resolution.lower())
        if not m:
            raise ValueError("--resolution for compose must be WIDTHxHEIGHT (e.g., 1920x1080).")
        width, height = int(m.group(1)), int(m.group(2))

    meta = compose_videos(
        clips=args.clips,
        output_path=out_path,
        transition=args.transition,
        transition_duration=args.transition_duration,
        width=width,
        height=height,
        fps=args.fps,
        narration_path=args.narration,
        bgm_path=args.bgm,
        keep_original_audio=not args.mute_original,
        original_volume=args.original_volume,
        bgm_volume=args.bgm_volume,
        narration_volume=args.narration_volume,
        target_lufs=None if args.no_loudnorm else args.target_lufs,
    )
    res: dict[str, Any] = {"status": "SUCCESS", "output_path": str(out_path), "media_info": meta}
    if args.audit:
        board_path = out_path.with_name(f"{out_path.stem}_audit_board.png")
        create_audit_board(out_path, board_path)
        res["audit_board"] = str(board_path)
        res["qa_verify"] = run_qa_verify_media(out_path, loudness=True)
    if manifest_path:
        append_manifest_record(manifest_path, {"action": "compose", "clips": args.clips, "output_path": str(out_path)})
        res["manifest_path"] = str(manifest_path)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_audit(args: argparse.Namespace) -> int:
    src = Path(args.input)
    if not src.exists():
        raise FileNotFoundError(f"Video not found: {src}")
    board_path = Path(args.board) if args.board else src.with_name(f"{src.stem}_audit_board.png")
    create_audit_board(src, board_path, cols=args.cols, rows=args.rows, tile_width=args.tile_width)
    media_info = probe_media(src, measure_loudness=True)
    qa_verify = run_qa_verify_media(src, loudness=True)
    print(
        json.dumps(
            {
                "status": "SUCCESS",
                "input": str(src),
                "audit_board": str(board_path),
                "media_info": media_info,
                "qa_verify": qa_verify,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


def cmd_batch(args: argparse.Namespace) -> int:
    jobs_path = Path(args.jobs_file)
    jobs = json.loads(jobs_path.read_text(encoding="utf-8"))
    if not isinstance(jobs, list):
        raise ValueError("Batch jobs JSON must be a list of job objects.")

    def _run_one(idx: int, job: dict[str, Any]) -> dict[str, Any]:
        prompt = job.get("prompt", "")
        if not prompt:
            return {"index": idx, "status": "SKIPPED", "error": "Empty prompt"}
        timeout_sec = int(job.get("timeout", 600))
        out = Path(job.get("output") or f"batch_{idx:02d}_{safe_slug(prompt, 24)}.mp4")
        try:
            client = None if args.dry_run else build_client(timeout_sec=timeout_sec)
            kwargs = build_video_request_payload(
                prompt=prompt,
                model=job.get("model", DEFAULT_VIDEO_MODEL),
                aspect_ratio=job.get("aspect_ratio", "16:9"),
                duration=job.get("duration"),
                resolution=job.get("resolution", "720p"),
                first_frame=job.get("first_frame"),
                last_frame=job.get("last_frame"),
                images=job.get("image") or job.get("images"),
                video_path=job.get("video"),
                extend_video=job.get("extend"),
                video_references=job.get("video_reference"),
                task=job.get("task"),
                previous_interaction_id=job.get("previous_interaction_id"),
                client=client,
                strip_audio=bool(job.get("strip_audio", False)),
                auto_prep=bool(job.get("auto_prep", False)),
                dry_run=args.dry_run,
            )
            if args.dry_run:
                return {"index": idx, "status": "DRY_RUN", "output_path": str(out), "request": kwargs}
            res = execute_video_interaction(
                kwargs,
                output_path=out,
                timeout_sec=timeout_sec,
                client=client,
                has_video_input=bool(job.get("video") or job.get("extend") or job.get("video_reference")),
            )
            res["index"] = idx
            return res
        except Exception as exc:
            return {"index": idx, "status": "FAILED", "output_path": str(out), "error": sanitize_error(exc)}

    results: list[dict[str, Any]] = []
    workers = max(1, min(int(args.concurrency), len(jobs)))
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_run_one, i, j) for i, j in enumerate(jobs, start=1)]
        for fut in as_completed(futs):
            results.append(fut.result())

    results.sort(key=lambda r: r.get("index", 0))
    failed = sum(1 for r in results if r.get("status") == "FAILED")
    print(json.dumps({"total": len(results), "failed": failed, "results": results}, ensure_ascii=False, indent=2))
    return 0 if failed == 0 else 1


def _resolve_hybrid_work_dir(
    target_path: Path,
    board: dict[str, Any] | None,
    project: str | None,
    genre: str,
    output_dir: str | None = None,
    create_dir: bool = True,
) -> tuple[Path, Path, Path | None]:
    """Resolves (work_dir, session_path, manifest_path) for Flow hybrid commands."""
    if target_path.name == "flow_session.json" and target_path.exists():
        sess = load_flow_session(target_path)
        wdir = Path(sess["draft_dir"])
        mpath = wdir / "manifest.json"
        return wdir, target_path.resolve(), mpath

    if output_dir:
        wdir = Path(output_dir).expanduser().resolve()
        if create_dir:
            wdir.mkdir(parents=True, exist_ok=True)
        return wdir, wdir / "flow_session.json", wdir / "manifest.json"

    if not project and (target_path.parent / "flow_session.json").exists():
        wdir = target_path.parent.resolve()
        return wdir, wdir / "flow_session.json", wdir / "manifest.json"

    title_fallback = (board or {}).get("title") or target_path.stem
    proj_name = project or safe_slug(str(title_fallback), max_len=60)
    dirs = resolve_project_dirs(proj_name, genre=genre, create_dir=create_dir)
    wdir = dirs["draft_dir"]
    return wdir, wdir / "flow_session.json", dirs["manifest_path"]


def cmd_flow_doctor(args: argparse.Namespace) -> int:
    diag = diagnose_flow_browser(
        port_file=args.port_file,
        check_socket=not args.no_socket_check,
    )
    dl_dir = resolve_downloads_dir(args.downloads_dir)
    diag["downloads_dir"] = str(dl_dir)
    diag["downloads_dir_exists"] = dl_dir.exists()
    print(json.dumps(diag, ensure_ascii=False, indent=2))
    if args.strict and not diag.get("ready"):
        return 1
    return 0


def cmd_flow_prep(args: argparse.Namespace) -> int:
    sb_path = Path(args.storyboard).expanduser().resolve()
    if not sb_path.exists():
        raise FileNotFoundError(f"Storyboard JSON not found: {sb_path}")
    board = json.loads(sb_path.read_text(encoding="utf-8"))
    scenes = board.get("scenes") or []
    if not scenes:
        raise ValueError("Storyboard JSON has no 'scenes' entries.")

    args.genre = args.genre or "davinci"
    project_name = args.project or safe_slug(board.get("title", sb_path.stem), max_len=60)
    work_dir, _, manifest_path = _resolve_hybrid_work_dir(
        sb_path,
        board,
        args.project,
        args.genre,
        output_dir=args.work_dir,
        create_dir=not args.dry_run,
    )

    ar = board.get("aspect_ratio", "16:9")
    res_str = board.get("resolution", "1080p")
    timeout_sec = 900 if str(res_str).lower() == "4k" else 600

    keyframes_res: list[dict[str, Any]] = []
    scene_keyframes: dict[int, Path] = {}
    if args.generate_keyframes:
        prev_kf: list[str] = list(args.reference_image or [])
        for idx, sc in enumerate(scenes, start=1):
            kf_out = work_dir / f"scene_{idx:02d}_keyframe.png"
            if kf_out.exists() and not args.force and not args.dry_run:
                keyframes_res.append({"scene_id": idx, "status": "EXISTING", "output_path": str(kf_out)})
                scene_keyframes[idx] = kf_out
                prev_kf.append(str(kf_out))
                continue
            kf_prompt = sc.get("keyframe_prompt") or sc.get("prompt")
            kf_r = generate_keyframe_image(
                prompt=kf_prompt,
                output_path=kf_out,
                model=args.image_model,
                reference_images=prev_kf[:MAX_KEYFRAME_REFERENCE_IMAGES] if prev_kf else None,
                aspect_ratio=ar,
                dry_run=args.dry_run,
            )
            keyframes_res.append(kf_r)
            scene_keyframes[idx] = kf_out
            if not args.dry_run:
                prev_kf.append(str(kf_out))

    api_clips_res: list[dict[str, Any]] = []
    if args.run_api_scenes:
        for idx, sc in enumerate(scenes, start=1):
            if resolve_scene_engine(sc, default_engine=args.engine) != "api":
                continue
            clip_out = work_dir / f"scene_{idx:02d}.mp4"
            if clip_out.exists() and not args.force and not args.dry_run:
                api_clips_res.append({"scene_id": idx, "status": "EXISTING", "output_path": str(clip_out)})
                continue
            raw_ff = sc.get("first_frame")
            resolved_ff = resolve_scene_asset_path(raw_ff, work_dir, sb_path) if raw_ff else None
            first_frame = str(scene_keyframes[idx]) if idx in scene_keyframes else (str(resolved_ff) if resolved_ff else raw_ff)
            raw_lf = sc.get("last_frame")
            resolved_lf = resolve_scene_asset_path(raw_lf, work_dir, sb_path) if raw_lf else None
            last_frame = str(resolved_lf) if resolved_lf else raw_lf
            client = None if args.dry_run else build_client(timeout_sec=timeout_sec)
            kwargs = build_video_request_payload(
                prompt=sc["prompt"],
                model=args.video_model,
                aspect_ratio=ar,
                duration=sc.get("duration", 10),
                resolution=res_str,
                first_frame=first_frame,
                last_frame=last_frame,
                images=args.reference_image,
                client=client,
                dry_run=args.dry_run,
            )
            if args.dry_run:
                api_clips_res.append({"scene_id": idx, "status": "DRY_RUN", "output_path": str(clip_out), "request": kwargs})
            else:
                r = execute_video_interaction(kwargs, output_path=clip_out, timeout_sec=timeout_sec, client=client)
                r["scene_id"] = idx
                api_clips_res.append(r)

    narr_res: dict[str, Any] | None = None
    narr_script = (board.get("narration_script_ja") or "").strip()
    if args.with_narration and narr_script:
        narr_path = work_dir / "narration.wav"
        if narr_path.exists() and not args.force and not args.dry_run:
            narr_res = {"status": "EXISTING", "output_path": str(narr_path)}
        else:
            narr_res = generate_tts_audio(
                text=narr_script,
                output_path=narr_path,
                voice=board.get("narration_voice") or "Kore",
                style=board.get("narration_style") or "clear, warm, professional Japanese narration",
                dry_run=args.dry_run,
            )

    bgm_res: dict[str, Any] | None = None
    bgm_prompt = (board.get("bgm_prompt") or "").strip()
    if args.with_bgm and bgm_prompt:
        bgm_path = work_dir / "bgm.mp3"
        if bgm_path.exists() and not args.force and not args.dry_run:
            bgm_res = {"status": "EXISTING", "output_path": str(bgm_path)}
        else:
            bgm_res = generate_bgm_audio(
                prompt=bgm_prompt,
                output_path=bgm_path,
                dry_run=args.dry_run,
            )

    dl_override = Path(args.downloads_dir).expanduser().resolve() if args.downloads_dir else None
    prep_info = init_or_update_flow_session(
        board=board,
        storyboard_path=sb_path,
        work_dir=work_dir,
        project_name=project_name,
        genre=args.genre,
        default_engine=args.engine,
        downloads_dir=dl_override,
        keyframe_paths=scene_keyframes,
        reset_baseline=args.reset_baseline,
        dry_run=args.dry_run,
    )
    sess = prep_info["session"]
    flow_pending = [s["scene_id"] for s in sess["scenes"] if s["engine"] == "flow" and s["status"] != "ingested"]

    out_payload: dict[str, Any] = {
        "status": "DRY_RUN" if args.dry_run else "FLOW_SESSION_PREPARED",
        "platform": sess["platform"],
        "project": project_name,
        "draft_dir": str(work_dir),
        "session_path": sess["session_path"],
        "brief_path": sess["brief_path"],
        "inbox_dir": sess["inbox_dir"],
        "downloads_dir": sess["downloads_dir"],
        "pending_flow_scene_ids": flow_pending,
        "keyframes": keyframes_res,
        "api_clips": api_clips_res,
        "narration": narr_res,
        "bgm": bgm_res,
    }
    if manifest_path and not args.dry_run:
        append_manifest_record(
            manifest_path,
            {
                "action": "flow-prep",
                "storyboard": str(sb_path),
                "session_path": sess["session_path"],
                "brief_path": sess["brief_path"],
                "pending_flow_scene_ids": flow_pending,
            },
        )
        out_payload["manifest_path"] = str(manifest_path)

    if not args.dry_run and not getattr(args, "no_obsidian_sync", False) and board.get("obsidian_source"):
        try:
            out_payload["obsidian_sync"] = sync_production_to_obsidian(
                board=board,
                session=sess,
                status="in_production",
                draft_dir=work_dir,
                storyboard_path=sb_path,
            )
        except Exception as exc:
            out_payload["obsidian_sync"] = {"status": "WARN", "error": sanitize_error(exc)}

    print(json.dumps(out_payload, ensure_ascii=False, indent=2))
    return 0


def cmd_flow_ingest(args: argparse.Namespace) -> int:
    target = Path(args.target).expanduser().resolve()
    if not target.exists():
        raise FileNotFoundError(f"Target storyboard or flow_session.json not found: {target}")

    args.genre = args.genre or "davinci"
    board: dict[str, Any] = {}
    if target.name != "flow_session.json":
        board = json.loads(target.read_text(encoding="utf-8"))

    work_dir, session_path, manifest_path = _resolve_hybrid_work_dir(
        target,
        board,
        args.project,
        args.genre,
        output_dir=args.work_dir,
        create_dir=True,
    )
    if not session_path.exists() and board:
        proj_name = args.project or safe_slug(board.get("title", target.stem), max_len=60)
        init_or_update_flow_session(
            board=board,
            storyboard_path=target,
            work_dir=work_dir,
            project_name=proj_name,
            genre=args.genre,
            default_engine="hybrid",
            downloads_dir=Path(args.downloads_dir).expanduser().resolve() if args.downloads_dir else None,
        )

    ingest_res = ingest_flow_clips(
        session_path=session_path,
        explicit_clips=args.clips,
        inbox_dir=args.inbox_dir,
        from_downloads=args.from_downloads,
        downloads_dir=args.downloads_dir,
        wait_downloads_sec=args.wait_downloads,
        ignore_temp_downloads=args.ignore_temp_downloads,
        normalize=not args.no_normalize,
        trim_to_duration=args.trim_to_duration,
        fps=args.fps,
        strip_audio=args.strip_audio,
        move_source=args.move,
        force_reingest=args.force,
    )

    session = load_flow_session(session_path)
    if not board and session.get("storyboard_path") and Path(session["storyboard_path"]).exists():
        board = json.loads(Path(session["storyboard_path"]).read_text(encoding="utf-8"))

    if args.compose:
        if not ingest_res["ready_to_compose"]:
            if ingest_res.get("status") != "PENDING_DOWNLOADS":
                ingest_res["status"] = "INCOMPLETE_SCENES"
            print(json.dumps(ingest_res, ensure_ascii=False, indent=2))
            return 1

        clip_files = [s["target_clip_path"] for s in session["scenes"]]
        narr_cand = Path(args.narration) if args.narration else (work_dir / "narration.wav")
        bgm_cand = Path(args.bgm) if args.bgm else (work_dir / "bgm.mp3")
        narr_use = narr_cand if narr_cand.exists() else None
        bgm_use = bgm_cand if bgm_cand.exists() else None

        proj_slug = safe_slug(session.get("project") or "flow_hybrid", 50)
        master_out = Path(args.output).expanduser().resolve() if args.output else (work_dir / f"{proj_slug}_master.mp4")
        comp_meta = compose_videos(
            clips=clip_files,
            output_path=master_out,
            transition=board.get("transition", "fade"),
            transition_duration=float(board.get("transition_duration", 0.4)),
            fps=args.fps,
            narration_path=narr_use,
            bgm_path=bgm_use,
            keep_original_audio=not args.mute_original,
            target_lufs=None if args.no_loudnorm else args.target_lufs,
        )
        ingest_res["status"] = "COMPOSED"
        ingest_res["master_video"] = str(master_out)
        ingest_res["master_media_info"] = comp_meta

        if args.audit:
            board_img = master_out.with_name(f"{master_out.stem}_audit_board.png")
            create_audit_board(master_out, board_img, cols=3, rows=2)
            ingest_res["audit_board"] = str(board_img)
            ingest_res["qa_verify"] = run_qa_verify_media(master_out, loudness=True)

    if manifest_path:
        append_manifest_record(
            manifest_path,
            {
                "action": "flow-ingest",
                "ingested_count": ingest_res["ingested_count"],
                "ready_to_compose": ingest_res["ready_to_compose"],
                "master_video": ingest_res.get("master_video"),
                "audit_board": ingest_res.get("audit_board"),
            },
        )
        ingest_res["manifest_path"] = str(manifest_path)

    if not getattr(args, "no_obsidian_sync", False) and board.get("obsidian_source"):
        try:
            sync_st = "qa_review" if ingest_res.get("master_video") else "in_production"
            ingest_res["obsidian_sync"] = sync_production_to_obsidian(
                board=board,
                session=session,
                status=sync_st,
                draft_dir=work_dir,
                storyboard_path=session.get("storyboard_path") or str(target),
                master_video=ingest_res.get("master_video"),
                audit_board=ingest_res.get("audit_board"),
            )
        except Exception as exc:
            ingest_res["obsidian_sync"] = {"status": "WARN", "error": sanitize_error(exc)}

    print(json.dumps(ingest_res, ensure_ascii=False, indent=2))
    return 0


def cmd_flow_status(args: argparse.Namespace) -> int:
    target = Path(args.target).expanduser().resolve()
    if not target.exists():
        raise FileNotFoundError(f"Target storyboard or flow_session.json not found: {target}")
    board = json.loads(target.read_text(encoding="utf-8")) if target.name != "flow_session.json" else {}
    _, session_path, _ = _resolve_hybrid_work_dir(
        target,
        board,
        args.project,
        args.genre or "davinci",
        output_dir=args.work_dir,
        create_dir=False,
    )
    status = summarize_flow_status(session_path)
    print(json.dumps(status, ensure_ascii=False, indent=2))
    return 0


def cmd_obsidian_init(args: argparse.Namespace) -> int:
    vault = Path(args.vault).expanduser().resolve() if args.vault else None
    if args.setup_only:
        resolved = resolve_obsidian_vault(vault)
        if not resolved or not resolved.exists():
            raise FileNotFoundError("Obsidian Vault not found. Pass --vault <path>.")
        res = ensure_video_studio_workspace(resolved, overwrite=args.force)
        res["status"] = "VIDEO_STUDIO_READY"
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0

    if not args.project:
        raise ValueError("Provide a project name (or pass --setup-only to initialize Video_Studio workspace).")

    res = init_obsidian_project(
        project_name=args.project,
        title=args.title,
        client=args.client or "",
        concept_ja=args.concept or "",
        genre=args.genre or "davinci",
        engine=args.engine or "hybrid",
        aspect_ratio=args.aspect_ratio or "16:9",
        resolution=args.resolution or "1080p",
        scenes=args.scenes or 3,
        vault_path=vault,
        overwrite=args.force,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_obsidian_export(args: argparse.Namespace) -> int:
    sb_path = Path(args.storyboard).expanduser().resolve()
    if not sb_path.exists():
        raise FileNotFoundError(f"Storyboard JSON not found: {sb_path}")
    board = json.loads(sb_path.read_text(encoding="utf-8"))
    project_name = args.project or safe_slug(board.get("title", sb_path.stem), max_len=60)
    vault = Path(args.vault).expanduser().resolve() if args.vault else None
    res = init_obsidian_project(
        project_name=project_name,
        title=args.title or board.get("title") or project_name,
        client=args.client or "",
        concept_ja=board.get("concept_ja") or "",
        genre=args.genre or "davinci",
        engine=args.engine or "hybrid",
        aspect_ratio=board.get("aspect_ratio", "16:9"),
        resolution=board.get("resolution", "1080p"),
        vault_path=vault,
        board=board,
        overwrite=args.force,
    )
    res["source_storyboard"] = str(sb_path)
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_obsidian_compile(args: argparse.Namespace) -> int:
    vault = Path(args.vault).expanduser().resolve() if args.vault else None
    res = compile_obsidian_to_storyboard(
        target=args.target,
        vault_path=vault,
        project_override=args.project,
        genre_override=args.genre,
        output_path=args.output,
        dry_run=bool(args.dry_run or args.validate_only),
    )
    if args.validate_only:
        res["status"] = "VALID"
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_obsidian_sync(args: argparse.Namespace) -> int:
    target = Path(args.target).expanduser().resolve()
    if not target.exists():
        raise FileNotFoundError(f"Target storyboard.json or flow_session.json not found: {target}")

    board: dict[str, Any] = {}
    session: dict[str, Any] | None = None
    work_dir: Path = target.parent
    sb_path: Path = target

    if target.name == "flow_session.json":
        session = load_flow_session(target)
        work_dir = Path(session.get("draft_dir") or target.parent)
        if session.get("storyboard_path") and Path(session["storyboard_path"]).is_file():
            sb_path = Path(session["storyboard_path"])
            board = json.loads(sb_path.read_text(encoding="utf-8"))
    else:
        board = json.loads(target.read_text(encoding="utf-8"))
        sess_cand = target.parent / "flow_session.json"
        if sess_cand.is_file():
            session = load_flow_session(sess_cand)

    vault = Path(args.vault).expanduser().resolve() if args.vault else None
    res = sync_production_to_obsidian(
        board=board,
        session=session,
        status=args.status,
        draft_dir=work_dir,
        storyboard_path=sb_path,
        master_video=args.master_video,
        audit_board=args.audit_board,
        delivery_path=args.delivery_path,
        notes=args.notes,
        vault_path=vault,
        obsidian_project=args.obsidian_project,
        copy_audit_board=not args.no_copy_audit,
    )
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0


def cmd_storyboard_run(args: argparse.Namespace) -> int:
    sb_path = Path(args.storyboard)
    board = json.loads(sb_path.read_text(encoding="utf-8"))
    scenes = board.get("scenes") or []
    if not scenes:
        raise ValueError("Storyboard JSON has no 'scenes' entries.")

    engine_mode = getattr(args, "engine", "api") or "api"
    args.genre = args.genre or "davinci"
    project_name = args.project or safe_slug(board.get("title", sb_path.stem), max_len=60)
    dirs = resolve_project_dirs(project_name, genre=args.genre, create_dir=not args.dry_run)
    work_dir = dirs["draft_dir"]
    manifest_path = dirs["manifest_path"]

    ar = board.get("aspect_ratio", "16:9")
    res_str = board.get("resolution", "1080p")
    timeout_sec = 900 if str(res_str).lower() == "4k" else 600

    summary: dict[str, Any] = {
        "status": "DRY_RUN" if args.dry_run else "SUCCESS",
        "engine": engine_mode,
        "project": project_name,
        "draft_dir": str(work_dir),
        "delivery_dir": str(dirs["delivery_dir"]),
        "keyframes": [],
        "clips": [],
    }

    # 1. Optional Keyframes
    scene_keyframes: dict[int, Path] = {}
    if args.generate_keyframes:
        prev_kf: list[str] = list(args.reference_image or [])
        for idx, sc in enumerate(scenes, start=1):
            kf_prompt = sc.get("keyframe_prompt") or sc.get("prompt")
            kf_out = work_dir / f"scene_{idx:02d}_keyframe.png"
            if engine_mode in ("flow", "hybrid") and kf_out.exists() and not args.dry_run:
                summary["keyframes"].append({"scene_id": idx, "status": "EXISTING", "output_path": str(kf_out)})
                scene_keyframes[idx] = kf_out
                prev_kf.append(str(kf_out))
                continue
            kf_res = generate_keyframe_image(
                prompt=kf_prompt,
                output_path=kf_out,
                model=args.image_model,
                reference_images=prev_kf[:MAX_KEYFRAME_REFERENCE_IMAGES] if prev_kf else None,
                aspect_ratio=ar,
                dry_run=args.dry_run,
            )
            summary["keyframes"].append(kf_res)
            scene_keyframes[idx] = kf_out
            if not args.dry_run:
                prev_kf.append(str(kf_out))

    # 2. Scene video generation (API vs Flow hybrid routing)
    def _gen_scene(idx: int, sc: dict[str, Any]) -> dict[str, Any]:
        clip_out = work_dir / f"scene_{idx:02d}.mp4"
        sc_engine = "api" if engine_mode == "api" else resolve_scene_engine(sc, default_engine=engine_mode)
        if sc_engine == "flow":
            if clip_out.exists() and not args.dry_run:
                return {"scene_id": idx, "engine": "flow", "status": "INGESTED", "output_path": str(clip_out)}
            return {"scene_id": idx, "engine": "flow", "status": "PENDING_FLOW", "output_path": str(clip_out)}

        if engine_mode in ("flow", "hybrid") and clip_out.exists() and not args.dry_run:
            return {"scene_id": idx, "engine": "api", "status": "EXISTING", "output_path": str(clip_out)}

        raw_ff = sc.get("first_frame")
        resolved_ff = resolve_scene_asset_path(raw_ff, work_dir, sb_path.resolve()) if raw_ff else None
        first_frame = str(scene_keyframes[idx]) if idx in scene_keyframes else (str(resolved_ff) if resolved_ff else raw_ff)
        raw_lf = sc.get("last_frame")
        resolved_lf = resolve_scene_asset_path(raw_lf, work_dir, sb_path.resolve()) if raw_lf else None
        last_frame = str(resolved_lf) if resolved_lf else raw_lf
        client = None if args.dry_run else build_client(timeout_sec=timeout_sec)
        kwargs = build_video_request_payload(
            prompt=sc["prompt"],
            model=args.video_model,
            aspect_ratio=ar,
            duration=sc.get("duration", 10),
            resolution=res_str,
            first_frame=first_frame,
            last_frame=last_frame,
            images=args.reference_image,
            client=client,
            dry_run=args.dry_run,
        )
        if args.dry_run:
            return {"scene_id": idx, "engine": "api", "status": "DRY_RUN", "output_path": str(clip_out), "request": kwargs}
        r = execute_video_interaction(kwargs, output_path=clip_out, timeout_sec=timeout_sec, client=client)
        r["scene_id"] = idx
        r["engine"] = "api"
        return r

    workers = max(1, min(int(args.concurrency), len(scenes)))
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(_gen_scene, i, sc) for i, sc in enumerate(scenes, start=1)]
        for fut in as_completed(futs):
            summary["clips"].append(fut.result())
    summary["clips"].sort(key=lambda c: c.get("scene_id", 0))

    # 3. Optional Narration TTS
    narr_path: Path | None = None
    narr_script = (board.get("narration_script_ja") or "").strip()
    if args.with_narration and narr_script:
        narr_path = work_dir / "narration.wav"
        if engine_mode in ("flow", "hybrid") and narr_path.exists() and not args.dry_run:
            summary["narration"] = {"status": "EXISTING", "output_path": str(narr_path)}
        else:
            summary["narration"] = generate_tts_audio(
                text=narr_script,
                output_path=narr_path,
                voice=board.get("narration_voice") or "Kore",
                style=board.get("narration_style") or "clear, warm, professional Japanese narration",
                dry_run=args.dry_run,
            )

    # 4. Optional BGM
    bgm_path: Path | None = None
    bgm_prompt = (board.get("bgm_prompt") or "").strip()
    if args.with_bgm and bgm_prompt:
        bgm_path = work_dir / "bgm.mp3"
        if engine_mode in ("flow", "hybrid") and bgm_path.exists() and not args.dry_run:
            summary["bgm"] = {"status": "EXISTING", "output_path": str(bgm_path)}
        else:
            summary["bgm"] = generate_bgm_audio(
                prompt=bgm_prompt,
                output_path=bgm_path,
                dry_run=args.dry_run,
            )

    # 4.5 Flow Hybrid session checkpoint
    sess: dict[str, Any] | None = None
    if engine_mode in ("flow", "hybrid"):
        prep_info = init_or_update_flow_session(
            board=board,
            storyboard_path=sb_path.resolve(),
            work_dir=work_dir,
            project_name=project_name,
            genre=args.genre,
            default_engine=engine_mode,
            keyframe_paths=scene_keyframes,
            dry_run=args.dry_run,
        )
        sess = prep_info["session"]
        summary["flow_session_path"] = sess["session_path"]
        summary["flow_brief_path"] = sess["brief_path"]
        pending_flow = [c["scene_id"] for c in summary["clips"] if c.get("status") == "PENDING_FLOW"]
        if pending_flow and not args.dry_run:
            summary["status"] = "WAITING_FOR_FLOW_CLIPS"
            summary["pending_flow_scene_ids"] = pending_flow
            append_manifest_record(
                manifest_path,
                {
                    "action": "storyboard-run-hybrid-prep",
                    "storyboard": str(sb_path),
                    "brief_path": sess["brief_path"],
                    "pending_flow_scene_ids": pending_flow,
                },
            )
            summary["manifest_path"] = str(manifest_path)
            if not getattr(args, "no_obsidian_sync", False) and board.get("obsidian_source"):
                try:
                    summary["obsidian_sync"] = sync_production_to_obsidian(
                        board=board,
                        session=sess,
                        status="in_production",
                        draft_dir=work_dir,
                        storyboard_path=sb_path.resolve(),
                    )
                except Exception as exc:
                    summary["obsidian_sync"] = {"status": "WARN", "error": sanitize_error(exc)}
            print(json.dumps(summary, ensure_ascii=False, indent=2))
            return 0

    # 5. Compose & Audit
    master_out = Path(args.output) if args.output else work_dir / f"{safe_slug(project_name, 50)}_master.mp4"
    if not args.dry_run:
        clip_files = [c["output_path"] for c in summary["clips"]]
        comp_meta = compose_videos(
            clips=clip_files,
            output_path=master_out,
            transition=board.get("transition", "fade"),
            transition_duration=float(board.get("transition_duration", 0.4)),
            narration_path=narr_path,
            bgm_path=bgm_path,
            target_lufs=args.target_lufs,
        )
        board_img = work_dir / "audit_board.png"
        create_audit_board(master_out, board_img, cols=3, rows=2)
        summary["master_video"] = str(master_out)
        summary["master_media_info"] = comp_meta
        summary["audit_board"] = str(board_img)
        summary["qa_verify"] = run_qa_verify_media(master_out, loudness=True)
        append_manifest_record(
            manifest_path,
            {
                "action": "storyboard-run",
                "storyboard": str(sb_path),
                "master_video": str(master_out),
                "audit_board": str(board_img),
                "scene_interactions": [c.get("interaction_id") for c in summary["clips"]],
            },
        )
        summary["manifest_path"] = str(manifest_path)
        if not getattr(args, "no_obsidian_sync", False) and board.get("obsidian_source"):
            try:
                summary["obsidian_sync"] = sync_production_to_obsidian(
                    board=board,
                    session=sess,
                    status="qa_review",
                    draft_dir=work_dir,
                    storyboard_path=sb_path.resolve(),
                    master_video=master_out,
                    audit_board=board_img,
                )
            except Exception as exc:
                summary["obsidian_sync"] = {"status": "WARN", "error": sanitize_error(exc)}
    else:
        summary["planned_master_video"] = str(master_out)

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0


# ---------------------------------------------------------------------------
# Argument Parser
# ---------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gemini_video.py",
        description="Gemini API Complete Video Production CLI (Omni 1.2 Flash + Latest Nano Banana + 3.8 TTS + Lyria 3.5 + FFmpeg)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # guide
    p_gd = sub.add_parser("guide", help="Print Japanese usage guide, chat templates, CLI recipes, and presets")
    p_gd.add_argument(
        "topic",
        nargs="?",
        default="all",
        choices=["all", "chat", "cli", "storyboard", "edit", "audio", "presets", "flow", "obsidian"],
        help="Optional topic filter (default: all)",
    )
    p_gd.add_argument("--save", "-o", default=None, help="Optional Markdown file path to save the guide")
    p_gd.set_defaults(func=cmd_guide)

    # doctor
    p_doc = sub.add_parser("doctor", help="Check SDK, API key, FFmpeg, QA scripts, and presets")
    p_doc.set_defaults(func=cmd_doctor)

    # plan
    p_plan = sub.add_parser("plan", help="Generate structured storyboard JSON from a brief")
    p_plan.add_argument("theme", help="Video theme / brief (Japanese or English)")
    p_plan.add_argument("--scenes", type=int, default=None, help="Number of scenes (default: preset or 3)")
    p_plan.add_argument("--duration", type=int, default=None, help="Duration per scene in seconds (3-15)")
    p_plan.add_argument("--aspect-ratio", choices=["16:9", "9:16"], default=None)
    p_plan.add_argument("--resolution", choices=["360p", "720p", "1080p", "4k"], default=None)
    p_plan.add_argument("--style", default="", help="Visual style guidance")
    p_plan.add_argument("--with-narration", action="store_true", help="Include Japanese narration script")
    p_plan.add_argument("--with-bgm", action="store_true", help="Include Lyria 3.5 BGM prompt")
    p_plan.add_argument("--preset", default=None, help="Preset name from references/presets.json")
    p_plan.add_argument("--model", default=DEFAULT_PLAN_MODEL)
    p_plan.add_argument("--project", default=None, help="Project subfolder name under 02_Creative_Dept/<genre>/drafts/")
    p_plan.add_argument("--genre", choices=list(VALID_VIDEO_GENRES), default=None)
    p_plan.add_argument("--output", "-o", default=None, help="Output storyboard.json path")
    p_plan.add_argument("--timeout", type=int, default=180)
    p_plan.add_argument("--dry-run", action="store_true")
    p_plan.set_defaults(func=cmd_plan)

    # keyframe
    p_kf = sub.add_parser("keyframe", help="Generate or edit a keyframe/asset with Nano Banana 3 full capabilities")
    p_kf.add_argument("prompt", nargs="?", default="", help="Image prompt (optional with --upscale)")
    p_kf.add_argument("--image", "-i", action="append", help="Optional reference image(s) (up to 14 total inputs)")
    p_kf.add_argument("--base-image", default=None, help="Base image path for bounded hard-mask edit (Nano Banana 3)")
    p_kf.add_argument("--mask", default=None, help="Binary PNG mask path for hard-mask edit (requires --base-image)")
    p_kf.add_argument("--aspect-ratio", default="16:9")
    p_kf.add_argument("--image-size", choices=["512", "1K", "2K", "4K", "8K"], default=None)
    p_kf.add_argument("--transparent", action="store_true", help="Native RGBA transparent PNG (Nano Banana 3)")
    p_kf.add_argument("--background", choices=["auto", "opaque", "transparent"], default=None)
    p_kf.add_argument("--svg-layers", action="store_true", help="Editable layered SVG + PNG preview (Nano Banana 3)")
    p_kf.add_argument("--upscale", action="store_true", help="Direct upscaling to 2K/4K/8K (Nano Banana 3)")
    p_kf.add_argument("--decompose-layers", type=int, default=None, metavar="N", help="Split into 3-6 RGBA PNG layers (Nano Banana 3)")
    p_kf.add_argument("--hex-color", action="append", default=[], help="Exact brand HEX color(s) e.g. #0F4C81")
    p_kf.add_argument("--font", default=None, help="Target font family / typographic style")
    p_kf.add_argument("--previous-interaction-id", default=None, help="Continue multi-turn keyframe edit")
    p_kf.add_argument("--raw", action="store_true", help="Disable default GPT-Image 2.6+ density directive")
    p_kf.add_argument("--model", default=DEFAULT_IMAGE_MODEL)
    p_kf.add_argument("--project", default=None)
    p_kf.add_argument("--genre", choices=list(VALID_VIDEO_GENRES), default="davinci")
    p_kf.add_argument("--output", "-o", default=None)
    p_kf.add_argument("--timeout", type=int, default=180)
    p_kf.add_argument("--dry-run", action="store_true")
    p_kf.set_defaults(func=cmd_keyframe)

    # generate
    p_gen = sub.add_parser("generate", help="Generate video with Gemini Omni 1.2 Flash")
    p_gen.add_argument("prompt", help="Video generation prompt")
    p_gen.add_argument("--preset", default=None, help="Preset name from references/presets.json")
    p_gen.add_argument("--aspect-ratio", choices=["16:9", "9:16"], default=None)
    p_gen.add_argument("--resolution", choices=["360p", "720p", "1080p", "4k"], default=None)
    p_gen.add_argument("--duration", default=None, help="Duration in seconds (3-15; 3-10 for transitions/extend)")
    p_gen.add_argument("--first-frame", default=None, help="Starting frame image path or File URI")
    p_gen.add_argument("--last-frame", default=None, help="Ending frame image path or File URI (requires --first-frame)")
    p_gen.add_argument("--image", "-i", action="append", help="Reference image path(s) (up to 6)")
    p_gen.add_argument("--video-reference", "-vr", action="append", help="Reference video path(s) for R2V")
    p_gen.add_argument("--video", "-v", action="append", help="Source video(s) for editing")
    p_gen.add_argument("--extend", default=None, help="Source video to extend")
    p_gen.add_argument(
        "--task",
        choices=["text_to_video", "image_to_video", "reference_to_video", "edit", "extend"],
        default=None,
    )
    p_gen.add_argument("--previous-interaction-id", default=None, help="Chain from a prior interaction ID")
    p_gen.add_argument("--strip-audio", "-a", action="store_true", help="Strip source audio for full regeneration")
    p_gen.add_argument("--auto-prep", action="store_true", help="Automatically downscale/trim >25MB source videos")
    p_gen.add_argument("--model", default=DEFAULT_VIDEO_MODEL)
    p_gen.add_argument("--project", default=None, help="Project subfolder name under 02_Creative_Dept/<genre>/drafts/")
    p_gen.add_argument("--genre", choices=list(VALID_VIDEO_GENRES), default=None)
    p_gen.add_argument("--output", "-o", default=None, help="Output MP4 path")
    p_gen.add_argument("--audit", action="store_true", help="Generate audit_board.png and run verify_media.py")
    p_gen.add_argument("--timeout", type=int, default=None)
    p_gen.add_argument("--dry-run", action="store_true")
    p_gen.set_defaults(func=cmd_generate)

    # extend
    p_ext = sub.add_parser("extend", help="Extend an existing video or previous interaction (3-10s/turn, max 30s)")
    p_ext.add_argument("prompt", help="Continuation prompt")
    p_ext.add_argument("--source", "-s", default=None, help="Local video path or File URI to extend")
    p_ext.add_argument("--previous-interaction-id", default=None)
    p_ext.add_argument("--image", "-i", action="append", help="Optional reference image(s)")
    p_ext.add_argument("--duration", default="10", help="Extension duration (3-10s)")
    p_ext.add_argument("--resolution", choices=["360p", "720p", "1080p", "4k"], default=None)
    p_ext.add_argument("--aspect-ratio", choices=["16:9", "9:16"], default="16:9")
    p_ext.add_argument("--strip-audio", "-a", action="store_true")
    p_ext.add_argument("--auto-prep", action="store_true")
    p_ext.add_argument("--model", default=DEFAULT_VIDEO_MODEL)
    p_ext.add_argument("--project", default=None)
    p_ext.add_argument("--genre", choices=list(VALID_VIDEO_GENRES), default="davinci")
    p_ext.add_argument("--output", "-o", default=None)
    p_ext.add_argument("--audit", action="store_true")
    p_ext.add_argument("--timeout", type=int, default=600)
    p_ext.add_argument("--dry-run", action="store_true")
    p_ext.set_defaults(func=cmd_extend)

    # edit
    p_ed = sub.add_parser("edit", help="Edit an existing video or previous interaction")
    p_ed.add_argument("prompt", help="Editing instruction prompt")
    p_ed.add_argument("--source", "-s", default=None, help="Local video path or File URI to edit")
    p_ed.add_argument("--previous-interaction-id", default=None)
    p_ed.add_argument("--image", "-i", action="append", help="Optional reference image(s)")
    p_ed.add_argument("--duration", default=None)
    p_ed.add_argument("--resolution", choices=["360p", "720p", "1080p", "4k"], default=None)
    p_ed.add_argument("--aspect-ratio", choices=["16:9", "9:16"], default="16:9")
    p_ed.add_argument("--strip-audio", "-a", action="store_true", help="Strip audio to regenerate soundtrack from scratch")
    p_ed.add_argument("--auto-prep", action="store_true")
    p_ed.add_argument("--model", default=DEFAULT_VIDEO_MODEL)
    p_ed.add_argument("--project", default=None)
    p_ed.add_argument("--genre", choices=list(VALID_VIDEO_GENRES), default="davinci")
    p_ed.add_argument("--output", "-o", default=None)
    p_ed.add_argument("--audit", action="store_true")
    p_ed.add_argument("--timeout", type=int, default=600)
    p_ed.add_argument("--dry-run", action="store_true")
    p_ed.set_defaults(func=cmd_edit)

    # tts
    p_tts = sub.add_parser("tts", help="Generate narration WAV via Gemini 3.8 Flash TTS")
    p_tts.add_argument("text", nargs="?", default="", help="Narration text")
    p_tts.add_argument("--text-file", default=None, help="Read narration text from UTF-8 file")
    p_tts.add_argument("--voice", default="Kore", help="Voice name (e.g., Kore, Leda, Puck, Charon)")
    p_tts.add_argument("--style", default="clear, natural, and engaging narration")
    p_tts.add_argument("--model", default=DEFAULT_TTS_MODEL)
    p_tts.add_argument("--project", default=None)
    p_tts.add_argument("--genre", choices=list(VALID_VIDEO_GENRES), default="davinci")
    p_tts.add_argument("--output", "-o", default=None)
    p_tts.add_argument("--timeout", type=int, default=180)
    p_tts.add_argument("--dry-run", action="store_true")
    p_tts.set_defaults(func=cmd_tts)

    # bgm
    p_bgm = sub.add_parser("bgm", help="Generate or iteratively edit original BGM (48kHz stereo, 45s-5m) via Lyria 4")
    p_bgm.add_argument("prompt", help="Music prompt or edit instruction")
    p_bgm.add_argument("--model", default=DEFAULT_BGM_MODEL)
    p_bgm.add_argument(
        "--format",
        choices=["mp3", "wav"],
        default=None,
        help="Output audio format: mp3 (default) or uncompressed 48kHz wav",
    )
    p_bgm.add_argument(
        "--reference-audio",
        "-a",
        action="append",
        default=[],
        help="Optional instrumental audio reference path or Files API URI (WAV/MP3, 3s-5m)",
    )
    p_bgm.add_argument(
        "--previous-interaction-id",
        "-p",
        default=None,
        help="Previous interaction ID for multi-turn track/stem editing or extension",
    )
    p_bgm.add_argument("--project", default=None)
    p_bgm.add_argument("--genre", choices=list(VALID_VIDEO_GENRES), default="davinci")
    p_bgm.add_argument("--output", "-o", default=None)
    p_bgm.add_argument("--timeout", type=int, default=300)
    p_bgm.add_argument("--dry-run", action="store_true")
    p_bgm.set_defaults(func=cmd_bgm)

    # prep
    p_prep = sub.add_parser("prep", help="Pre-process local source video with FFmpeg (trim/scale/fps/strip-audio)")
    p_prep.add_argument("input", help="Input video file")
    p_prep.add_argument("--output", "-o", default=None)
    p_prep.add_argument("--start", default="0", help="Start timecode (0, 00:03, or 'last')")
    p_prep.add_argument("--duration", type=float, default=10.0, help="Trim duration in seconds")
    p_prep.add_argument("--resolution", default="1280x720", help="Max bounding box WIDTHxHEIGHT")
    p_prep.add_argument("--fps", type=int, default=24)
    p_prep.add_argument("--strip-audio", "-a", action="store_true")
    p_prep.set_defaults(func=cmd_prep)

    # compose
    p_cmp = sub.add_parser("compose", help="Concatenate clips + mix narration/BGM with ducking + loudnorm")
    p_cmp.add_argument("clips", nargs="+", help="Input MP4 clip paths in playback order")
    p_cmp.add_argument("--output", "-o", default=None)
    p_cmp.add_argument("--transition", default="fade", help="FFmpeg xfade transition or 'none'")
    p_cmp.add_argument("--transition-duration", type=float, default=0.5)
    p_cmp.add_argument("--resolution", default=None, help="Output WIDTHxHEIGHT (defaults to first clip)")
    p_cmp.add_argument("--fps", type=int, default=24)
    p_cmp.add_argument("--narration", default=None, help="Narration audio file (WAV/MP3)")
    p_cmp.add_argument("--bgm", default=None, help="BGM audio file (MP3/WAV)")
    p_cmp.add_argument("--mute-original", action="store_true", help="Drop original clip audio")
    p_cmp.add_argument("--original-volume", type=float, default=0.55)
    p_cmp.add_argument("--bgm-volume", type=float, default=0.25)
    p_cmp.add_argument("--narration-volume", type=float, default=1.0)
    p_cmp.add_argument("--target-lufs", type=float, default=-14.0)
    p_cmp.add_argument("--no-loudnorm", action="store_true")
    p_cmp.add_argument("--project", default=None)
    p_cmp.add_argument("--genre", choices=list(VALID_VIDEO_GENRES), default="davinci")
    p_cmp.add_argument("--audit", action="store_true")
    p_cmp.set_defaults(func=cmd_compose)

    # storyboard-run
    p_sbr = sub.add_parser("storyboard-run", help="Run full multi-scene pipeline from storyboard.json")
    p_sbr.add_argument("storyboard", help="Path to storyboard.json")
    p_sbr.add_argument("--project", default=None)
    p_sbr.add_argument("--genre", choices=list(VALID_VIDEO_GENRES), default="davinci")
    p_sbr.add_argument("--output", "-o", default=None)
    p_sbr.add_argument("--generate-keyframes", action="store_true", help="Generate first-frame keyframes per scene")
    p_sbr.add_argument("--reference-image", "-i", action="append", help="Global character/style reference image(s)")
    p_sbr.add_argument("--with-narration", action="store_true", help="Generate & mix narration TTS from storyboard")
    p_sbr.add_argument("--with-bgm", action="store_true", help="Generate & mix Lyria BGM from storyboard")
    p_sbr.add_argument(
        "--engine",
        choices=["api", "flow", "hybrid"],
        default="api",
        help="Scene video engine: 'api' (Gemini Omni), 'flow' (Google Flow UI), or 'hybrid' (scene-level mix)",
    )
    p_sbr.add_argument("--video-model", default=DEFAULT_VIDEO_MODEL)
    p_sbr.add_argument("--image-model", default=DEFAULT_IMAGE_MODEL)
    p_sbr.add_argument("--concurrency", type=int, default=2)
    p_sbr.add_argument("--target-lufs", type=float, default=-14.0)
    p_sbr.add_argument("--no-obsidian-sync", action="store_true", help="Skip automatic status write-back to linked Obsidian Hub")
    p_sbr.add_argument("--dry-run", action="store_true")
    p_sbr.set_defaults(func=cmd_storyboard_run)

    # flow-doctor
    p_fdoc = sub.add_parser("flow-doctor", help="Diagnose Google Flow browser CDP connection & Downloads folder (Win/Mac)")
    p_fdoc.add_argument("--port-file", default=None, help="Optional custom DevToolsActivePort path")
    p_fdoc.add_argument("--downloads-dir", default=None, help="Optional custom Downloads directory")
    p_fdoc.add_argument("--no-socket-check", action="store_true", help="Skip live TCP port check")
    p_fdoc.add_argument("--strict", action="store_true", help="Exit with code 1 if browser CDP is not ready")
    p_fdoc.set_defaults(func=cmd_flow_doctor)

    # flow-prep
    p_fprep = sub.add_parser("flow-prep", help="Layer 1 -> Layer 2: generate API assets + write Google Flow browser brief")
    p_fprep.add_argument("storyboard", help="Path to storyboard.json")
    p_fprep.add_argument("--project", default=None)
    p_fprep.add_argument("--genre", choices=list(VALID_VIDEO_GENRES), default="davinci")
    p_fprep.add_argument("--work-dir", default=None, help="Explicit working directory override")
    p_fprep.add_argument("--downloads-dir", default=None, help="Explicit browser Downloads directory override")
    p_fprep.add_argument("--engine", choices=["flow", "hybrid"], default="hybrid")
    p_fprep.add_argument("--generate-keyframes", action="store_true", help="Generate Nano Banana keyframes via API")
    p_fprep.add_argument("--run-api-scenes", action="store_true", help="Pre-generate scenes marked engine='api'")
    p_fprep.add_argument("--reference-image", "-i", action="append", help="Global character/style reference image(s)")
    p_fprep.add_argument("--with-narration", action="store_true", help="Generate Gemini 3.8 TTS narration via API")
    p_fprep.add_argument("--with-bgm", action="store_true", help="Generate Lyria 4 BGM via API")
    p_fprep.add_argument("--video-model", default=DEFAULT_VIDEO_MODEL)
    p_fprep.add_argument("--image-model", default=DEFAULT_IMAGE_MODEL)
    p_fprep.add_argument("--reset-baseline", action="store_true", help="Re-snapshot Downloads folder baseline timestamp")
    p_fprep.add_argument("--force", action="store_true", help="Regenerate existing keyframes/audio/API clips")
    p_fprep.add_argument("--no-obsidian-sync", action="store_true", help="Skip automatic status write-back to linked Obsidian Hub")
    p_fprep.add_argument("--dry-run", action="store_true")
    p_fprep.set_defaults(func=cmd_flow_prep)

    # flow-ingest
    p_fing = sub.add_parser("flow-ingest", help="Layer 2 -> Layer 3: ingest Google Flow MP4s + normalize + optional compose/audit")
    p_fing.add_argument("target", help="Path to storyboard.json or flow_session.json")
    p_fing.add_argument("--project", default=None)
    p_fing.add_argument("--genre", choices=list(VALID_VIDEO_GENRES), default="davinci")
    p_fing.add_argument("--work-dir", default=None, help="Explicit working directory override")
    p_fing.add_argument("--clips", nargs="+", default=None, help="Explicit MP4 files to ingest in scene order")
    p_fing.add_argument("--inbox-dir", default=None, help="Custom inbox directory to scan")
    p_fing.add_argument("--from-downloads", action="store_true", help="Auto-collect new MP4s downloaded since flow-prep")
    p_fing.add_argument("--downloads-dir", default=None, help="Custom browser Downloads directory")
    p_fing.add_argument("--wait-downloads", type=float, default=5.0, help="Seconds to wait if .crdownload/.part files exist")
    p_fing.add_argument("--ignore-temp-downloads", action="store_true", help="Allow compose even if unrelated .crdownload files exist")
    p_fing.add_argument("--no-normalize", action="store_true", help="Copy raw MP4 directly without FFmpeg fps/scale normalization")
    p_fing.add_argument("--trim-to-duration", action="store_true", help="Trim ingested Flow clips to exact storyboard duration")
    p_fing.add_argument("--fps", type=int, default=24)
    p_fing.add_argument("--strip-audio", "-a", action="store_true", help="Strip Flow clip audio during normalization")
    p_fing.add_argument("--move", action="store_true", help="Move source files instead of copying")
    p_fing.add_argument("--force", action="store_true", help="Re-ingest even if scene clips already exist")
    p_fing.add_argument("--compose", action="store_true", help="Run final master composition once all scenes are ready")
    p_fing.add_argument("--output", "-o", default=None, help="Master MP4 output path when --compose is set")
    p_fing.add_argument("--narration", default=None, help="Explicit narration audio file override")
    p_fing.add_argument("--bgm", default=None, help="Explicit BGM audio file override")
    p_fing.add_argument("--mute-original", action="store_true", help="Mute clip ambient audio during compose")
    p_fing.add_argument("--target-lufs", type=float, default=-14.0)
    p_fing.add_argument("--no-loudnorm", action="store_true")
    p_fing.add_argument("--audit", action="store_true", help="Generate audit_board.png + run verify_media.py after compose")
    p_fing.add_argument("--no-obsidian-sync", action="store_true", help="Skip automatic status write-back to linked Obsidian Hub")
    p_fing.set_defaults(func=cmd_flow_ingest)

    # flow-status
    p_fstat = sub.add_parser("flow-status", help="Inspect current 3-layer hybrid scene readiness")
    p_fstat.add_argument("target", help="Path to storyboard.json or flow_session.json")
    p_fstat.add_argument("--project", default=None)
    p_fstat.add_argument("--genre", choices=list(VALID_VIDEO_GENRES), default="davinci")
    p_fstat.add_argument("--work-dir", default=None)
    p_fstat.set_defaults(func=cmd_flow_status)

    # obsidian-init
    p_oin = sub.add_parser("obsidian-init", help="Scaffold Video_Studio workspace & a new Obsidian brainstorming project")
    p_oin.add_argument("project", nargs="?", default=None, help="Project folder slug (e.g., 2026-12-06_brand_pr)")
    p_oin.add_argument("--title", default=None, help="Display title for notes")
    p_oin.add_argument("--client", default="", help="Client name")
    p_oin.add_argument("--concept", default="", help="One-line concept summary (Japanese)")
    p_oin.add_argument("--genre", choices=list(VALID_VIDEO_GENRES), default="davinci")
    p_oin.add_argument("--engine", choices=["flow", "api", "hybrid"], default="hybrid")
    p_oin.add_argument("--aspect-ratio", choices=["16:9", "9:16"], default="16:9")
    p_oin.add_argument("--resolution", choices=["360p", "720p", "1080p", "4k"], default="1080p")
    p_oin.add_argument("--scenes", type=int, default=3, help="Initial placeholder scene count")
    p_oin.add_argument("--vault", default=None, help="Override Obsidian Vault root path")
    p_oin.add_argument("--setup-only", action="store_true", help="Only initialize Video_Studio Dashboard/Base/Templates")
    p_oin.add_argument("--force", action="store_true", help="Overwrite existing notes")
    p_oin.set_defaults(func=cmd_obsidian_init)

    # obsidian-export
    p_oex = sub.add_parser("obsidian-export", help="Export an existing storyboard.json into Obsidian brainstorming notes")
    p_oex.add_argument("storyboard", help="Path to storyboard.json")
    p_oex.add_argument("--project", default=None, help="Obsidian project slug override")
    p_oex.add_argument("--title", default=None, help="Display title override")
    p_oex.add_argument("--client", default="", help="Client name")
    p_oex.add_argument("--genre", choices=list(VALID_VIDEO_GENRES), default="davinci")
    p_oex.add_argument("--engine", choices=["flow", "api", "hybrid"], default="hybrid")
    p_oex.add_argument("--vault", default=None, help="Override Obsidian Vault root path")
    p_oex.add_argument("--force", action="store_true", help="Overwrite existing notes")
    p_oex.set_defaults(func=cmd_obsidian_export)

    # obsidian-compile
    p_ocmp = sub.add_parser("obsidian-compile", help="Compile Obsidian project notes into storyboard.json for Google Flow / API")
    p_ocmp.add_argument("target", help="Obsidian project slug, folder path, or 03_コンテ原案.md path")
    p_ocmp.add_argument("--project", default=None, help="Target production project slug override")
    p_ocmp.add_argument("--genre", choices=list(VALID_VIDEO_GENRES), default=None, help="Target genre override")
    p_ocmp.add_argument("--output", "-o", default=None, help="Explicit output storyboard.json path")
    p_ocmp.add_argument("--vault", default=None, help="Override Obsidian Vault root path")
    p_ocmp.add_argument("--validate-only", action="store_true", help="Validate Obsidian notes without writing files")
    p_ocmp.add_argument("--dry-run", action="store_true", help="Preview compiled storyboard.json without writing files")
    p_ocmp.set_defaults(func=cmd_obsidian_compile)

    # obsidian-sync
    p_osyn = sub.add_parser("obsidian-sync", help="Write production status, audit board, and delivery link back to Obsidian Hub")
    p_osyn.add_argument("target", help="Path to storyboard.json or flow_session.json")
    p_osyn.add_argument("--obsidian-project", default=None, help="Explicit Obsidian project slug/path override")
    p_osyn.add_argument("--status", choices=list(OBSIDIAN_VALID_STATUSES), default=None)
    p_osyn.add_argument("--master-video", default=None, help="Master MP4 path")
    p_osyn.add_argument("--audit-board", default=None, help="Audit board PNG path (copied to Vault _assets/ and embedded)")
    p_osyn.add_argument("--delivery-path", default=None, help="Final 04_Delivery_Dept output path")
    p_osyn.add_argument("--notes", default=None, help="Optional status note")
    p_osyn.add_argument("--vault", default=None, help="Override Obsidian Vault root path")
    p_osyn.add_argument("--no-copy-audit", action="store_true", help="Do not copy audit_board.png into Obsidian Vault")
    p_osyn.set_defaults(func=cmd_obsidian_sync)

    # audit
    p_aud = sub.add_parser("audit", help="Run 07_QA_Dept verify_media.py + create visual contact sheet")
    p_aud.add_argument("input", help="Target video file")
    p_aud.add_argument("--board", default=None, help="Output PNG path for audit board")
    p_aud.add_argument("--cols", type=int, default=3)
    p_aud.add_argument("--rows", type=int, default=2)
    p_aud.add_argument("--tile-width", type=int, default=480)
    p_aud.set_defaults(func=cmd_audit)

    # batch
    p_bat = sub.add_parser("batch", help="Run parallel video generation from a JSON jobs list")
    p_bat.add_argument("jobs_file", help="Path to JSON array of job configs")
    p_bat.add_argument("--concurrency", type=int, default=3)
    p_bat.add_argument("--dry-run", action="store_true")
    p_bat.set_defaults(func=cmd_batch)

    return parser


def main(argv: list[str] | None = None) -> int:
    reexec_rc = _maybe_reexec_in_managed_venv(argv)
    if reexec_rc is not None:
        return reexec_rc

    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except Exception as exc:
        print(f"Error: {sanitize_error(exc)}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
