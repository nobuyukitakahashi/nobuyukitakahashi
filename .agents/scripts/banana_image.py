#!/usr/bin/env python3
"""
Master Image & Illustration Generation CLI (banana_image.py)
============================================================
Zero-dependency cross-platform CLI (Windows / macOS / Linux) enforcing:
1. Dynamic latest Nano Banana model resolution via Gemini API (`v1beta/models`)
   with 24h local cache and automatic 503 fallback (excludes deprecated 2.5 models).
2. Default GPT-Image 2.6+ Intricate Illustration Density profile (`gpt26-dense`
   + `thinking_level="high"`), prioritizing drawing detail density over raw pixel bloat.
3. Full Gemini Nano Banana 3 (`gemini-nano-banana-3`) production workflow support:
   - Native RGBA transparency / background control (`--transparent` / `--background auto|opaque|transparent`)
   - Editable layered SVG output (`--svg-layers`, single-turn, >=300s timeout)
   - Raster layer decomposition (`--decompose-layers 3..6`) & multi-layer auto-saving
   - Direct asset upscaling (`--upscale`, 2K / 4K / 8K)
   - Hard mask-based localized editing (`--base-image` + `--mask` via `image_metadata` annotations)
   - Visual perception maps (`--perception-map depth|normal|segmentation`)
   - Precision HEX color (`--hex-color`) & typography (`--font`) directives + up to 14 reference images
   - Text-free base illustration mode (`--no-embedded-text`) for crisp vector/HTML post-compositing
4. Optional OpenAI `gpt-image-2.6` engine support when `OPENAI_API_KEY` is configured.
"""
from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(line_buffering=True)

GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta"
GEMINI_API_REVISION = "2026-05-20"
OPENAI_IMAGES_URL = "https://api.openai.com/v1/images/generations"

CACHE_TTL_SECONDS = 86400
FALLBACK_BANANA_CHAIN = [
    "gemini-nano-banana-3",
    "gemini-nano-banana-2.1",
    "gemini-3-pro-image",
]
DEPRECATED_IMAGE_MODELS = {
    "gemini-2.5-flash-image",
    "gemini-2.0-flash-exp-image-generation",
    "gemini-3.1-flash-image",
    "gemini-3.1-flash-image-preview",
}

STYLE_PROFILES: dict[str, str] = {
    "gpt26-dense": (
        "[Master Visual Quality Standard — GPT-Image 2.6+ Detail Density]: "
        "Prioritize intricate drawing density and structural craftsmanship over coarse Composition. "
        "Render crisp, deliberate linework and micro-edge precision; rich material micro-textures; "
        "nuanced multi-layered lighting and subtle tonal gradations; and coherent perspective, proportions, "
        "and spatial depth across foreground, midground, and background sub-details. "
        "Avoid flat generic AI plastic shading, muddy colors, simplified empty backgrounds, or deformed fine motifs."
    ),
    "clean-vector": (
        "[Master Visual Quality Standard — High-Precision Vector & Editorial Diagram]: "
        "Render ultra-crisp geometric edges, balanced visual hierarchy, structured grid alignment, "
        "distinct color separation, and refined iconographic micro-details with zero noisy artifacts."
    ),
    "photoreal-dense": (
        "[Master Visual Quality Standard — High-Density Optical Realism]: "
        "Render authentic physical surface micro-detail, natural optical depth-of-field, accurate contact shadows, "
        "and true-to-life lighting physics without oversaturated synthetic sheen."
    ),
    "none": "",
}

VALID_ASPECT_RATIOS = {
    "1:1", "3:4", "4:3", "9:16", "16:9", "2:3", "3:2", "4:5", "5:4", "21:9",
    "1:4", "4:1", "1:8", "8:1",
}
VALID_IMAGE_SIZES = {"512", "1K", "2K", "4K", "8K"}
VALID_UPSCALE_SIZES = {"2K", "4K", "8K"}
VALID_BACKGROUNDS = {"auto", "opaque", "transparent"}
VALID_PERCEPTION_MAPS = {"depth", "normal", "segmentation"}
VALID_THINKING_LEVELS = {"minimal", "low", "medium", "high"}
MAX_REFERENCE_IMAGES = 14
LONG_TASK_MIN_TIMEOUT_SEC = 300

PERCEPTION_MAP_DIRECTIVES: dict[str, str] = {
    "depth": (
        "[Visual Perception Task — Pixel-Aligned Depth Map]: "
        "Output a clean, pixel-aligned grayscale/RGB depth map of the input scene where closer surfaces "
        "are brighter and farther surfaces smoothly recede to darker values. Preserve exact geometry and alignment; "
        "do not add artistic textures, text, borders, or stylization."
    ),
    "normal": (
        "[Visual Perception Task — Camera-Space 3D Surface Normal Map]: "
        "Output an accurate, pixel-aligned camera-space 3D surface normal RGB map (standard tangent/camera normal encoding) "
        "matching the exact geometry and perspective of the input scene. Do not add text, labels, or artistic stylization."
    ),
    "segmentation": (
        "[Visual Perception Task — Instance Segmentation Map]: "
        "Output a crisp, pixel-aligned instance segmentation RGB map assigning a distinct flat solid color to each "
        "individual object instance with razor-sharp boundaries and zero anti-aliased artistic shading or text labels."
    ),
}


def get_default_cache_path() -> Path:
    return Path.home() / ".gemini" / "cache" / "banana_model_cache.json"


def sanitize_text(msg: str) -> str:
    """Redacts accidental API key substrings from error strings."""
    out = re.sub(r"(key=)[^&\s\"']+", r"\1[REDACTED]", str(msg))
    for env_name in ("GEMINI_API_KEY", "OPENAI_API_KEY"):
        val = os.environ.get(env_name, "")
        if val and len(val) >= 8 and val in out:
            out = out.replace(val, "[REDACTED]")
    return out


def detect_mime_type(path: Path) -> str:
    ext = path.suffix.lower()
    mapping = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".svg": "image/svg+xml",
    }
    if ext in mapping:
        return mapping[ext]
    guessed, _ = mimetypes.guess_type(str(path))
    return guessed or "image/png"


def _parse_banana_version_rank(model_id: str) -> tuple[int, ...] | None:
    """
    Parses `gemini-nano-banana-<ver>[-preview]` into a comparable rank tuple
    so newer GA releases automatically rank higher than older or preview ones.
    """
    clean = model_id.strip().lower()
    if clean.startswith("models/"):
        clean = clean[len("models/"):]
    if clean in DEPRECATED_IMAGE_MODELS:
        return None
    m = re.match(r"^gemini-nano-banana-(\d+)(?:\.(\d+))?(?:\.(\d+))?(?:-(.+))?$", clean)
    if not m:
        return None
    major = int(m.group(1))
    minor = int(m.group(2) or 0)
    patch = int(m.group(3) or 0)
    suffix = m.group(4) or ""
    is_ga = 1 if not suffix else (0 if "preview" in suffix or "exp" in suffix else 0)
    return (major, minor, patch, is_ga)


def _supports_banana_v3_features(model_id: str) -> bool:
    """Returns True for Gemini Nano Banana v3.0+ (including future 3.x / 4.x releases)."""
    rank = _parse_banana_version_rank(model_id)
    return bool(rank is not None and rank[0] >= 3)


def _prepare_model_request_body(base_body: dict[str, Any], cand_model: str) -> dict[str, Any]:
    """Builds a model-specific request copy, preserving v3+ features on Nano Banana >=3 and stripping them on older fallbacks."""
    req_body = dict(base_body)
    req_body["model"] = cand_model
    if not _supports_banana_v3_features(cand_model):
        rf = dict(req_body.get("response_format") or {})
        rf.pop("background", None)
        if rf.get("image_size") == "8K":
            rf["image_size"] = "4K"
        req_body["response_format"] = rf
        gc = dict(req_body.get("generation_config") or {})
        img_cfg = gc.get("image_config")
        if isinstance(img_cfg, dict) and img_cfg.get("task") in ("svg_layering", "upscale"):
            gc.pop("image_config", None)
        req_body.pop("response_modalities", None)
        if gc:
            req_body["generation_config"] = gc
        else:
            req_body.pop("generation_config", None)
        cleaned_inputs: list[dict[str, Any]] = []
        for part in req_body.get("input") or []:
            if isinstance(part, dict) and "annotations" in part:
                p_copy = dict(part)
                p_copy.pop("annotations", None)
                cleaned_inputs.append(p_copy)
            else:
                cleaned_inputs.append(part)
        if cleaned_inputs:
            req_body["input"] = cleaned_inputs
    return req_body


def fetch_available_banana_models(api_key: str, timeout_sec: int = 12) -> list[str]:
    """Queries Gemini API `v1beta/models` and returns ranked `gemini-nano-banana-*` IDs (newest first)."""
    req = urllib.request.Request(
        f"{GEMINI_API_BASE}/models?pageSize=200",
        headers={
            "x-goog-api-key": api_key,
            "Accept": "application/json",
        },
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
        payload = json.loads(resp.read().decode("utf-8"))

    ranked: list[tuple[tuple[int, ...], str]] = []
    for item in payload.get("models") or []:
        if not isinstance(item, dict):
            continue
        raw_name = str(item.get("name") or "")
        short_id = raw_name[len("models/"):] if raw_name.startswith("models/") else raw_name
        rank = _parse_banana_version_rank(short_id)
        if rank is not None:
            ranked.append((rank, short_id))

    ranked.sort(key=lambda x: x[0], reverse=True)
    seen: list[str] = []
    for _, mid in ranked:
        if mid not in seen:
            seen.append(mid)
    return seen


def resolve_latest_banana_model(
    api_key: str | None = None,
    refresh: bool = False,
    cache_path: Path | None = None,
    offline_only: bool = False,
) -> dict[str, Any]:
    """
    Resolves the newest `gemini-nano-banana-*` model ID.
    Uses 24h disk cache when valid, refreshes from live API when needed, and
    falls back cleanly to `FALLBACK_BANANA_CHAIN[0]` when offline.
    """
    key = (api_key if api_key is not None else os.environ.get("GEMINI_API_KEY", "")).strip()
    cpath = cache_path or get_default_cache_path()
    now = time.time()

    if not refresh and cpath.is_file():
        try:
            cached = json.loads(cpath.read_text(encoding="utf-8"))
            ts = float(cached.get("timestamp") or 0)
            primary = str(cached.get("primary_model") or "").strip()
            models = [str(x) for x in (cached.get("models") or []) if str(x).strip()]
            if primary and (offline_only or (now - ts) < CACHE_TTL_SECONDS):
                chain = models + [m for m in FALLBACK_BANANA_CHAIN if m not in models]
                return {
                    "primary_model": primary,
                    "fallback_chain": chain,
                    "source": "cache",
                    "cache_age_sec": round(max(0.0, now - ts), 1),
                }
        except Exception:
            pass

    if not offline_only and key:
        try:
            live_models = fetch_available_banana_models(key)
            if live_models:
                primary = live_models[0]
                chain = live_models + [m for m in FALLBACK_BANANA_CHAIN if m not in live_models]
                try:
                    cpath.parent.mkdir(parents=True, exist_ok=True)
                    cpath.write_text(
                        json.dumps(
                            {
                                "timestamp": now,
                                "primary_model": primary,
                                "models": live_models,
                            },
                            ensure_ascii=False,
                            indent=2,
                        )
                        + "\n",
                        encoding="utf-8",
                    )
                except OSError:
                    pass
                return {
                    "primary_model": primary,
                    "fallback_chain": chain,
                    "source": "live_api",
                    "discovered_banana_models": live_models,
                }
        except Exception as exc:
            return {
                "primary_model": FALLBACK_BANANA_CHAIN[0],
                "fallback_chain": list(FALLBACK_BANANA_CHAIN),
                "source": "fallback_after_error",
                "warning": sanitize_text(str(exc)),
            }

    return {
        "primary_model": FALLBACK_BANANA_CHAIN[0],
        "fallback_chain": list(FALLBACK_BANANA_CHAIN),
        "source": "static_fallback",
    }


def _normalize_hex_colors(hex_colors: list[str] | None) -> list[str]:
    normalized: list[str] = []
    for raw in hex_colors or []:
        for tok in str(raw).split(","):
            s = tok.strip()
            if not s:
                continue
            if not s.startswith("#"):
                s = f"#{s}"
            if not re.fullmatch(r"#[0-9A-Fa-f]{6}", s):
                raise ValueError(f"Invalid HEX color '{tok}'. Expected 6-digit hex like #1A2B3C.")
            normalized.append(s.upper())
    return normalized


def build_enhanced_prompt(
    prompt: str,
    style_profile: str = "gpt26-dense",
    no_embedded_text: bool = False,
    transparent: bool = False,
    background: str | None = None,
    hex_colors: list[str] | None = None,
    font: str | None = None,
    decompose_layers: int | None = None,
    perception_map: str | None = None,
    upscale: bool = False,
    has_mask: bool = False,
) -> str:
    """Applies the default GPT-Image 2.6+ detail density & Nano Banana 3 precision directives."""
    base = (prompt or "").strip()
    directives: list[str] = []

    if perception_map:
        if perception_map not in PERCEPTION_MAP_DIRECTIVES:
            raise ValueError(
                f"Invalid perception_map '{perception_map}'. Choose from: {', '.join(sorted(PERCEPTION_MAP_DIRECTIVES))}."
            )
        directives.append(PERCEPTION_MAP_DIRECTIVES[perception_map])
    elif not upscale:
        profile_text = STYLE_PROFILES.get(style_profile, "")
        if profile_text:
            directives.append(profile_text)

    if has_mask:
        directives.append(
            "[Bounded Hard-Mask Edit Rule]: Modify ONLY the region indicated by the mask image; "
            "preserve all unmasked pixels, lighting, framing, and surrounding textures identically."
        )

    if decompose_layers is not None:
        if not (3 <= decompose_layers <= 6):
            raise ValueError(f"--decompose-layers must be between 3 and 6 (got {decompose_layers}).")
        directives.append(
            f"[Raster Layer Decomposition Rule]: Split this scene into exactly {decompose_layers} registered, "
            "full-canvas RGBA PNG layers (e.g., cleanly inpainted background plate with foreground objects removed, "
            "isolated midground/subject layers on transparent backgrounds, and separate graphic/typography overlays). "
            "Ensure all layers share identical canvas dimensions and exact spatial registration."
        )

    eff_bg = background or ("transparent" if transparent else None)
    if eff_bg == "transparent" and not perception_map:
        directives.append(
            "[Alpha Cutout Rule]: Isolate subject cleanly on a true transparent background "
            "with crisp silhouette edges, zero white halo/outline, and zero outer glow."
        )

    norm_hex = _normalize_hex_colors(hex_colors)
    if norm_hex:
        directives.append(
            f"[Brand Color Fidelity Rule]: Strictly apply the exact HEX palette: {', '.join(norm_hex)}."
        )

    if font and font.strip():
        directives.append(
            f"[Typography Font Rule]: Render typography faithfully matching the font family / style '{font.strip()}'."
        )

    if no_embedded_text:
        directives.append(
            "[Typography Separation Rule]: Render zero embedded text, letters, kanji, watermarks, "
            "or pseudo-script inside the artwork; reserve clean composition space for post-composited vector Japanese typography."
        )

    if not directives:
        return base
    if not base:
        return "\n".join(directives)
    return f"{base}\n\n" + "\n".join(directives)


def _extract_media_from_interaction(resp_data: dict[str, Any]) -> tuple[list[dict[str, str]], list[str]]:
    """Extracts generated images (PNG/JPEG/SVG) and text outputs from Interactions API response JSON."""
    images: list[dict[str, str]] = []
    texts: list[str] = []

    for step in resp_data.get("steps") or []:
        if not isinstance(step, dict):
            continue
        if step.get("type") not in ("model_output", None):
            continue
        for part in step.get("content") or []:
            if not isinstance(part, dict):
                continue
            ptype = part.get("type")
            if ptype == "image" and part.get("data"):
                images.append(
                    {
                        "mime_type": str(part.get("mime_type") or "image/png"),
                        "data": str(part["data"]),
                    }
                )
            elif ptype == "text" and part.get("text"):
                texts.append(str(part["text"]))

    # Fallback support if response carries top-level output_image or generateContent candidates
    if not images and isinstance(resp_data.get("output_image"), dict):
        oi = resp_data["output_image"]
        if oi.get("data"):
            images.append(
                {
                    "mime_type": str(oi.get("mime_type") or "image/png"),
                    "data": str(oi["data"]),
                }
            )
    if not images:
        for cand in resp_data.get("candidates") or []:
            content = (cand or {}).get("content") or {}
            for part in content.get("parts") or []:
                inline = (part or {}).get("inlineData") or (part or {}).get("inline_data")
                if isinstance(inline, dict) and inline.get("data"):
                    images.append(
                        {
                            "mime_type": str(inline.get("mimeType") or inline.get("mime_type") or "image/png"),
                            "data": str(inline["data"]),
                        }
                    )
                elif isinstance(part, dict) and part.get("text"):
                    texts.append(str(part["text"]))

    return images, texts


def _ext_for_mime(mime_type: str, default_ext: str = ".png") -> str:
    m = mime_type.lower().strip()
    if "svg" in m:
        return ".svg"
    if "jpeg" in m or "jpg" in m:
        return ".jpg"
    if "webp" in m:
        return ".webp"
    if "png" in m:
        return ".png"
    return default_ext


def _create_audit_preview_if_needed(img_path: Path, size_bytes: int) -> str | None:
    """When an output image exceeds org_guard's 1.5 MiB read_file cap, writes a <1.5 MiB JPEG preview in OS temp."""
    if size_bytes <= 1_572_864:
        return None
    preview_dir = Path(tempfile.gettempdir()) / "banana_audit_previews"
    try:
        preview_dir.mkdir(parents=True, exist_ok=True)
        preview_jpg = preview_dir / f"{img_path.stem}_{int(time.time())}_audit.jpg"
        ffmpeg_bin = shutil.which("ffmpeg")
        if ffmpeg_bin:
            proc = subprocess.run(
                [
                    ffmpeg_bin,
                    "-y",
                    "-i",
                    str(img_path),
                    "-vf",
                    "scale='min(1440,iw)':-2",
                    "-q:v",
                    "3",
                    str(preview_jpg),
                ],
                capture_output=True,
                timeout=20,
            )
            if proc.returncode == 0 and preview_jpg.is_file() and preview_jpg.stat().st_size <= 1_572_864:
                return str(preview_jpg)
        elif sys.platform == "darwin" and shutil.which("sips"):
            proc = subprocess.run(
                [
                    "sips",
                    "-Z",
                    "1440",
                    "-s",
                    "format",
                    "jpeg",
                    "-s",
                    "formatOptions",
                    "82",
                    str(img_path),
                    "--out",
                    str(preview_jpg),
                ],
                capture_output=True,
                timeout=20,
            )
            if proc.returncode == 0 and preview_jpg.is_file() and preview_jpg.stat().st_size <= 1_572_864:
                return str(preview_jpg)
    except Exception:
        return None
    return None


def _decode_media_bytes(data_str: str, mime_type: str) -> bytes:
    """Decodes base64 media payloads, with raw XML fallback for inline SVG strings."""
    stripped = data_str.lstrip()
    if "svg" in mime_type.lower() and (stripped.startswith("<svg") or stripped.startswith("<?xml")):
        return data_str.encode("utf-8")
    return base64.b64decode(data_str)


def generate_with_banana(
    prompt: str,
    output_path: Path,
    model: str = "auto",
    reference_images: list[str] | None = None,
    base_image: str | None = None,
    mask_image: str | None = None,
    aspect_ratio: str | None = "1:1",
    image_size: str | None = None,
    style_profile: str = "gpt26-dense",
    thinking_level: str = "high",
    transparent: bool = False,
    background: str | None = None,
    svg_layers: bool = False,
    upscale: bool = False,
    decompose_layers: int | None = None,
    perception_map: str | None = None,
    hex_colors: list[str] | None = None,
    font: str | None = None,
    no_embedded_text: bool = False,
    google_search: bool = False,
    previous_interaction_id: str | None = None,
    allow_fallback: bool = True,
    timeout_sec: int = 240,
    dry_run: bool = False,
) -> dict[str, Any]:
    # Validate mutually exclusive / Nano Banana 3 task constraints before any API call
    if background is not None and background not in VALID_BACKGROUNDS:
        raise ValueError(f"Invalid background '{background}'. Choose from: auto, opaque, transparent.")
    if transparent and background and background != "transparent":
        raise ValueError("Cannot combine --transparent with --background other than 'transparent'.")
    eff_background = "transparent" if transparent else background

    if svg_layers and upscale:
        raise ValueError("--svg-layers and --upscale are mutually exclusive.")
    if svg_layers and decompose_layers is not None:
        raise ValueError("--svg-layers and --decompose-layers are mutually exclusive.")
    if upscale and decompose_layers is not None:
        raise ValueError("--upscale and --decompose-layers are mutually exclusive.")
    if perception_map and (svg_layers or upscale or decompose_layers is not None):
        raise ValueError("--perception-map cannot be combined with --svg-layers, --upscale, or --decompose-layers.")
    if svg_layers and previous_interaction_id:
        raise ValueError("--svg-layers supports single-turn requests only (cannot combine with --previous-interaction-id).")
    if svg_layers and google_search:
        raise ValueError("--svg-layers cannot be combined with --google-search.")
    if decompose_layers is not None and previous_interaction_id:
        raise ValueError("--decompose-layers supports single-turn requests only (cannot combine with --previous-interaction-id).")
    if mask_image and not base_image:
        raise ValueError("--mask requires --base-image for hard mask-based editing.")

    refs = list(reference_images or [])
    total_input_images = len(refs) + (1 if base_image else 0) + (1 if mask_image else 0)
    if total_input_images > MAX_REFERENCE_IMAGES:
        raise ValueError(
            f"Up to {MAX_REFERENCE_IMAGES} total input images are supported (got {total_input_images})."
        )
    if upscale and total_input_images == 0:
        raise ValueError("--upscale requires at least one source image via --input (-i) or --base-image.")
    if perception_map and total_input_images == 0:
        raise ValueError("--perception-map requires at least one source image via --input (-i) or --base-image.")

    eff_image_size = image_size
    if eff_image_size is None:
        if upscale or svg_layers or decompose_layers is not None:
            eff_image_size = "2K"
        else:
            eff_image_size = "1K"
    if eff_image_size not in VALID_IMAGE_SIZES:
        raise ValueError(f"Invalid image_size '{eff_image_size}'. Supported: {sorted(VALID_IMAGE_SIZES)}.")
    if upscale and eff_image_size not in VALID_UPSCALE_SIZES:
        raise ValueError(f"--upscale requires --image-size in {sorted(VALID_UPSCALE_SIZES)} (got '{eff_image_size}').")

    if decompose_layers is not None and eff_background is None:
        eff_background = "transparent"

    if svg_layers or upscale or decompose_layers is not None:
        timeout_sec = max(int(timeout_sec), LONG_TASK_MIN_TIMEOUT_SEC)

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    resolution_info = resolve_latest_banana_model(
        api_key=api_key,
        offline_only=dry_run or not bool(api_key),
    )

    if model and model.lower() != "auto":
        chosen_model = model[len("models/"):] if model.startswith("models/") else model
        if chosen_model in DEPRECATED_IMAGE_MODELS:
            chosen_model = resolution_info["primary_model"]
        candidate_chain = [chosen_model] + [
            m for m in resolution_info["fallback_chain"] if m != chosen_model
        ]
    else:
        chosen_model = resolution_info["primary_model"]
        candidate_chain = list(resolution_info["fallback_chain"])

    if not allow_fallback:
        candidate_chain = [chosen_model]

    effective_prompt_in = (prompt or "").strip()
    if upscale and not effective_prompt_in:
        effective_prompt_in = (
            f"Upscale this image to {eff_image_size} while strictly preserving composition, "
            "aspect ratio, color fidelity, and fine details."
        )
    if not effective_prompt_in and not perception_map:
        raise ValueError("Prompt text is required (unless using --upscale or --perception-map).")

    effective_style_profile = "none" if (upscale or perception_map) else style_profile
    final_prompt = build_enhanced_prompt(
        prompt=effective_prompt_in,
        style_profile=effective_style_profile,
        no_embedded_text=no_embedded_text,
        transparent=(eff_background == "transparent"),
        background=eff_background,
        hex_colors=hex_colors,
        font=font,
        decompose_layers=decompose_layers,
        perception_map=perception_map,
        upscale=upscale,
        has_mask=bool(mask_image),
    )

    def _encode_image_part(path_str: str, reference_type: str | None = None) -> dict[str, Any]:
        rp = Path(path_str)
        if not dry_run and not rp.is_file():
            raise FileNotFoundError(f"Input image not found: {rp}")
        mime = detect_mime_type(rp)
        part: dict[str, Any] = {
            "type": "image",
            "mime_type": mime,
            "data": f"[DRY_RUN_BASE64:{rp}]" if dry_run else base64.b64encode(rp.read_bytes()).decode("ascii"),
        }
        if reference_type:
            part["annotations"] = [{"type": "image_metadata", "reference_type": reference_type}]
        return part

    input_parts: list[dict[str, Any]] = []
    if base_image:
        input_parts.append(_encode_image_part(base_image, reference_type="base_image"))
    if mask_image:
        input_parts.append(_encode_image_part(mask_image, reference_type="mask"))
    for r in refs:
        input_parts.append(_encode_image_part(r))

    input_parts.append({"type": "text", "text": final_prompt})

    response_format: dict[str, Any] = {"type": "image"}
    if aspect_ratio and not upscale:
        response_format["aspect_ratio"] = aspect_ratio
    if eff_image_size:
        response_format["image_size"] = eff_image_size
    if eff_background:
        response_format["background"] = eff_background
    if not svg_layers:
        if eff_background == "transparent":
            response_format["mime_type"] = "image/png"
        else:
            ext_lower = output_path.suffix.lower()
            if ext_lower in (".jpg", ".jpeg"):
                response_format["mime_type"] = "image/jpeg"
            else:
                response_format["mime_type"] = "image/png"

    generation_config: dict[str, Any] = {}
    if thinking_level:
        generation_config["thinking_level"] = thinking_level
    if svg_layers:
        generation_config["image_config"] = {"task": "svg_layering"}
    elif upscale:
        generation_config["image_config"] = {"task": "upscale"}

    body: dict[str, Any] = {
        "model": chosen_model,
        "input": input_parts,
        "response_format": response_format,
    }
    if generation_config:
        body["generation_config"] = generation_config
    if svg_layers or decompose_layers is not None or mask_image:
        body["response_modalities"] = ["text", "image"]
    if google_search:
        body["tools"] = [{"type": "google_search"}]
    if previous_interaction_id:
        body["previous_interaction_id"] = previous_interaction_id

    if dry_run:
        return {
            "status": "DRY_RUN",
            "engine": "banana",
            "resolved_model": chosen_model,
            "resolution_source": resolution_info.get("source"),
            "fallback_chain": candidate_chain,
            "style_profile": effective_style_profile,
            "timeout_sec": timeout_sec,
            "output_path": str(output_path),
            "request": _prepare_model_request_body(body, chosen_model),
        }

    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is not set in environment variables.")

    last_error = ""
    used_model = chosen_model
    resp_json: dict[str, Any] | None = None

    for idx, cand_model in enumerate(candidate_chain):
        used_model = cand_model
        req_body = _prepare_model_request_body(body, cand_model)

        req = urllib.request.Request(
            f"{GEMINI_API_BASE}/interactions",
            data=json.dumps(req_body).encode("utf-8"),
            headers={
                "x-goog-api-key": api_key,
                "Content-Type": "application/json",
                "Api-Revision": GEMINI_API_REVISION,
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
                resp_json = json.loads(resp.read().decode("utf-8"))
            break
        except urllib.error.HTTPError as he:
            err_body = ""
            try:
                err_body = he.read().decode("utf-8", errors="replace")[:400]
            except Exception:
                pass
            last_error = f"HTTP {he.code} on {cand_model}: {sanitize_text(err_body)}"
            if he.code in (429, 500, 502, 503, 504) and idx + 1 < len(candidate_chain):
                continue
            raise RuntimeError(last_error) from he
        except Exception as exc:
            last_error = f"Request failed on {cand_model}: {sanitize_text(str(exc))}"
            if idx + 1 < len(candidate_chain):
                continue
            raise RuntimeError(last_error) from exc

    if not resp_json:
        raise RuntimeError(last_error or "Empty response from Gemini Interactions API.")

    images, texts = _extract_media_from_interaction(resp_json)
    if not images:
        raise RuntimeError(
            f"No image returned by {used_model} (status={resp_json.get('status')}, text={' '.join(texts)[:200]})."
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    saved_files: list[dict[str, Any]] = []

    svg_items = [im for im in images if "svg" in im["mime_type"].lower()]
    raster_items = [im for im in images if "svg" not in im["mime_type"].lower()]

    if svg_items:
        svg_dst = output_path.with_suffix(".svg")
        svg_bytes = _decode_media_bytes(svg_items[0]["data"], svg_items[0]["mime_type"])
        svg_dst.write_bytes(svg_bytes)
        saved_files.append(
            {"path": str(svg_dst), "mime_type": svg_items[0]["mime_type"], "size_bytes": len(svg_bytes)}
        )

    for r_idx, rim in enumerate(raster_items):
        ext = _ext_for_mime(rim["mime_type"], default_ext=output_path.suffix or ".png")
        if len(raster_items) == 1 and not (svg_items and output_path.suffix.lower() == ".svg"):
            dst = output_path.with_suffix(ext) if output_path.suffix else output_path.with_suffix(ext)
        elif len(raster_items) == 1:
            dst = output_path.with_suffix(ext)
        else:
            dst = output_path.with_name(f"{output_path.stem}_layer{r_idx + 1}{ext}")
        raw_bytes = _decode_media_bytes(rim["data"], rim["mime_type"])
        dst.write_bytes(raw_bytes)
        audit_preview = _create_audit_preview_if_needed(dst, len(raw_bytes))
        entry: dict[str, Any] = {
            "path": str(dst),
            "mime_type": rim["mime_type"],
            "size_bytes": len(raw_bytes),
            "exceeds_read_file_1_5mib_guard": len(raw_bytes) > 1_572_864,
        }
        if audit_preview:
            entry["audit_preview_path"] = audit_preview
        saved_files.append(entry)

    return {
        "status": "SUCCESS",
        "engine": "banana",
        "model": used_model,
        "resolution_source": resolution_info.get("source"),
        "interaction_id": resp_json.get("id"),
        "style_profile": effective_style_profile,
        "thinking_level": thinking_level,
        "saved_files": saved_files,
        "primary_output": saved_files[0]["path"],
    }


def generate_with_openai(
    prompt: str,
    output_path: Path,
    openai_model: str = "gpt-image-2.6",
    style_profile: str = "gpt26-dense",
    transparent: bool = False,
    no_embedded_text: bool = False,
    size: str = "1024x1024",
    timeout_sec: int = 240,
    dry_run: bool = False,
) -> dict[str, Any]:
    api_key = os.environ.get("OPENAI_API_KEY", "").strip()
    final_prompt = build_enhanced_prompt(
        prompt=prompt,
        style_profile=style_profile,
        no_embedded_text=no_embedded_text,
        transparent=transparent,
    )
    body: dict[str, Any] = {
        "model": openai_model,
        "prompt": final_prompt,
        "size": size,
        "quality": "high",
    }
    if transparent:
        body["background"] = "transparent"
        body["output_format"] = "png"

    if dry_run:
        return {
            "status": "DRY_RUN",
            "engine": "openai",
            "resolved_model": openai_model,
            "style_profile": style_profile,
            "output_path": str(output_path),
            "request": body,
        }

    if not api_key:
        raise RuntimeError(
            "OPENAI_API_KEY is not configured. Set OPENAI_API_KEY or use default `--engine banana` (latest Nano Banana with GPT-Image 2.6+ density profile)."
        )

    req = urllib.request.Request(
        OPENAI_IMAGES_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
        resp_json = json.loads(resp.read().decode("utf-8"))

    data_list = resp_json.get("data") or []
    if not data_list or not data_list[0].get("b64_json"):
        raise RuntimeError(f"Unexpected OpenAI Images response: {sanitize_text(json.dumps(resp_json)[:240])}")

    raw_bytes = base64.b64decode(data_list[0]["b64_json"])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_bytes(raw_bytes)
    return {
        "status": "SUCCESS",
        "engine": "openai",
        "model": openai_model,
        "style_profile": style_profile,
        "saved_files": [{"path": str(output_path), "mime_type": "image/png", "size_bytes": len(raw_bytes)}],
        "primary_output": str(output_path),
    }


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="banana_image.py",
        description="Master Image Generator: dynamic latest Nano Banana + GPT-Image 2.6+ detail density standard.",
    )
    sub = p.add_subparsers(dest="command", required=True)

    p_doc = sub.add_parser("doctor", help="Inspect API keys and dynamically resolved latest Nano Banana model")
    p_doc.add_argument("--refresh", action="store_true", help="Force live API refresh of model cache")

    p_res = sub.add_parser("resolve", help="Print the latest available Nano Banana model ID")
    p_res.add_argument("--refresh", action="store_true", help="Force live API refresh of model cache")
    p_res.add_argument("--json", action="store_true", help="Print full JSON metadata")

    p_gen = sub.add_parser("generate", help="Generate or edit an image with Nano Banana 3 + GPT-Image 2.6+ detail density defaults")
    p_gen.add_argument("prompt", nargs="?", default="", help="Image or illustration prompt (optional for --upscale / --perception-map)")
    p_gen.add_argument("-o", "--output", required=True, help="Output file path (e.g., draft.png or poster.svg)")
    p_gen.add_argument("-m", "--model", default="auto", help="Model ID ('auto' resolves latest gemini-nano-banana-*)")
    p_gen.add_argument("--engine", choices=["auto", "banana", "openai"], default="auto")
    p_gen.add_argument("--openai-model", default="gpt-image-2.6", help="OpenAI image model when --engine openai")
    p_gen.add_argument("-i", "--input", action="append", default=[], help="Reference image path (repeatable, up to 14 total inputs)")
    p_gen.add_argument("--base-image", default=None, help="Base image path for bounded hard-mask editing (Nano Banana 3)")
    p_gen.add_argument("--mask", default=None, help="Binary PNG mask path for bounded hard-mask editing (requires --base-image)")
    p_gen.add_argument("--aspect-ratio", choices=sorted(VALID_ASPECT_RATIOS), default="1:1")
    p_gen.add_argument(
        "--image-size",
        choices=["512", "1K", "2K", "4K", "8K"],
        default=None,
        help="Output resolution (default: 1K; 2K for --upscale/--svg-layers/--decompose-layers)",
    )
    p_gen.add_argument(
        "--style-profile",
        choices=list(STYLE_PROFILES.keys()),
        default="gpt26-dense",
        help="Default: gpt26-dense (intricate illustration density benchmarked to GPT-Image 2.6+)",
    )
    p_gen.add_argument("--raw", action="store_true", help="Disable default style profile enhancement (alias for --style-profile none)")
    p_gen.add_argument("--thinking-level", choices=["minimal", "low", "medium", "high"], default="high")
    p_gen.add_argument("--transparent", action="store_true", help="Generate native RGBA transparent PNG (alias for --background transparent)")
    p_gen.add_argument(
        "--background",
        choices=["auto", "opaque", "transparent"],
        default=None,
        help="Explicit background control for Nano Banana 3 (auto | opaque | transparent)",
    )
    p_gen.add_argument("--svg-layers", action="store_true", help="Generate editable layered SVG + PNG preview (Nano Banana 3, single-turn)")
    p_gen.add_argument("--upscale", action="store_true", help="Direct upscaling to 2K/4K/8K preserving composition (Nano Banana 3)")
    p_gen.add_argument(
        "--decompose-layers",
        type=int,
        default=None,
        metavar="N",
        help="Split image into N (3-6) registered full-canvas RGBA PNG layers (Nano Banana 3)",
    )
    p_gen.add_argument(
        "--perception-map",
        choices=["depth", "normal", "segmentation"],
        default=None,
        help="Generate pixel-aligned depth / camera-space 3D normal / instance segmentation RGB map (Nano Banana 3)",
    )
    p_gen.add_argument(
        "--hex-color",
        action="append",
        default=[],
        help="Exact brand HEX color code(s) e.g. #0F4C81 (repeatable or comma-separated)",
    )
    p_gen.add_argument("--font", default=None, help="Target font family / typographic style directive")
    p_gen.add_argument(
        "--no-embedded-text",
        action="store_true",
        help="Forbid in-image text so Japanese copy can be post-composited cleanly via HTML/SVG/Adobe",
    )
    p_gen.add_argument("--google-search", action="store_true", help="Enable Google Search grounding")
    p_gen.add_argument("--previous-interaction-id", default=None, help="Continue multi-turn edit from prior interaction ID")
    p_gen.add_argument("--no-fallback", action="store_true", help="Disable automatic 503 fallback chain")
    p_gen.add_argument("--timeout", type=int, default=240)
    p_gen.add_argument("--dry-run", action="store_true")
    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "resolve":
        info = resolve_latest_banana_model(refresh=args.refresh)
        if args.json:
            print(json.dumps(info, ensure_ascii=False, indent=2))
        else:
            print(info["primary_model"])
        return 0

    if args.command == "doctor":
        has_gemini = bool(os.environ.get("GEMINI_API_KEY", "").strip())
        has_openai = bool(os.environ.get("OPENAI_API_KEY", "").strip())
        info = resolve_latest_banana_model(refresh=args.refresh)
        report = {
            "gemini_api_key_set": has_gemini,
            "openai_api_key_set": has_openai,
            "latest_banana_model": info["primary_model"],
            "resolution_source": info.get("source"),
            "fallback_chain": info["fallback_chain"],
            "default_style_profile": "gpt26-dense",
            "default_thinking_level": "high",
            "default_image_size": "1K",
            "cache_path": str(get_default_cache_path()),
        }
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0 if has_gemini or has_openai else 1

    if args.command == "generate":
        profile = "none" if args.raw else args.style_profile
        out_p = Path(args.output)
        engine = "openai" if args.engine == "openai" else "banana"
        try:
            if engine == "openai":
                res = generate_with_openai(
                    prompt=args.prompt,
                    output_path=out_p,
                    openai_model=args.openai_model,
                    style_profile=profile,
                    transparent=args.transparent,
                    no_embedded_text=args.no_embedded_text,
                    timeout_sec=args.timeout,
                    dry_run=args.dry_run,
                )
            else:
                res = generate_with_banana(
                    prompt=args.prompt,
                    output_path=out_p,
                    model=args.model,
                    reference_images=args.input,
                    base_image=args.base_image,
                    mask_image=args.mask,
                    aspect_ratio=args.aspect_ratio,
                    image_size=args.image_size,
                    style_profile=profile,
                    thinking_level=args.thinking_level,
                    transparent=args.transparent,
                    background=args.background,
                    svg_layers=args.svg_layers,
                    upscale=args.upscale,
                    decompose_layers=args.decompose_layers,
                    perception_map=args.perception_map,
                    hex_colors=args.hex_color,
                    font=args.font,
                    no_embedded_text=args.no_embedded_text,
                    google_search=args.google_search,
                    previous_interaction_id=args.previous_interaction_id,
                    allow_fallback=not args.no_fallback,
                    timeout_sec=args.timeout,
                    dry_run=args.dry_run,
                )
            print(json.dumps(res, ensure_ascii=False, indent=2))
            return 0
        except Exception as exc:
            print(json.dumps({"status": "ERROR", "error": sanitize_text(str(exc))}, ensure_ascii=False), file=sys.stderr)
            return 1

    return 2


if __name__ == "__main__":
    sys.exit(main())
