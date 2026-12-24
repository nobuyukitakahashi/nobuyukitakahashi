#!/usr/bin/env python3
"""
ElevenLabs Audio Production CLI (elevenlabs_cli.py)
===================================================
Zero-dependency cross-platform CLI (Windows / macOS / Linux) for ElevenLabs REST API v1
and hosted remote MCP connectivity verification.

Subcommands:
  - doctor : Check Python, FFmpeg, API key, remote MCP OAuth endpoint, and REST API subscription.
  - voices : List or search available voices.
  - models : List available TTS/STT models.
  - tts    : Text-to-Speech synthesis (POST /v1/text-to-speech/{voice_id}).
  - stt    : Speech-to-Text transcription (POST /v1/speech-to-text) with JSON / TXT / SRT export.
  - sfx    : Sound Effects generation (POST /v1/sound-generation).
"""
from __future__ import annotations

import argparse
import json
import mimetypes
import os
from pathlib import Path
import re
import shutil
import sys
import urllib.error
import urllib.parse
import urllib.request
import uuid
from typing import Any

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8", line_buffering=True)

ELEVENLABS_API_BASE = "https://api.elevenlabs.io/v1"
ELEVENLABS_MCP_URL = "https://api.elevenlabs.io/v1/mcp"
DEFAULT_TTS_MODEL = "eleven_multilingual_v2"
DEFAULT_TTS_FORMAT = "mp3_44100_128"
DEFAULT_STT_MODEL = "scribe_v2"
USER_AGENT = "Antigravity-ElevenLabs-CLI/1.0"


def get_default_secret_path() -> Path:
    return Path.home() / ".gemini" / "secrets" / "elevenlabs.key"


def _parse_dotenv_key(dotenv_path: Path, key_name: str = "ELEVENLABS_API_KEY") -> str:
    if not dotenv_path.is_file():
        return ""
    try:
        for raw_line in dotenv_path.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[len("export "):].strip()
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() != key_name:
                continue
            val = v.strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in ("'", '"'):
                val = val[1:-1]
            return val.strip()
    except OSError:
        return ""
    return ""


def resolve_api_key(explicit_key: str | None = None) -> tuple[str, str]:
    """
    Resolves ELEVENLABS_API_KEY in order:
      1) explicit_key argument
      2) ELEVENLABS_API_KEY environment variable
      3) .env file in CWD or parent directories
      4) ~/.gemini/secrets/elevenlabs.key
    Returns (api_key, source_label).
    """
    if explicit_key and explicit_key.strip():
        return explicit_key.strip(), "arg"

    env_val = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if env_val:
        return env_val, "env:ELEVENLABS_API_KEY"

    cur = Path.cwd().resolve()
    for candidate_dir in (cur, *cur.parents):
        dotenv = candidate_dir / ".env"
        val = _parse_dotenv_key(dotenv)
        if val:
            return val, f"dotenv:{dotenv}"
        if (candidate_dir / ".git").exists():
            break

    secret_file = get_default_secret_path()
    if secret_file.is_file():
        try:
            for line in secret_file.read_text(encoding="utf-8", errors="ignore").splitlines():
                stripped = line.strip()
                if stripped and not stripped.startswith("#"):
                    return stripped, f"file:{secret_file}"
        except OSError:
            pass

    return "", "missing"


def sanitize_text(msg: Any, extra_secrets: list[str] | None = None) -> str:
    """Redacts API key values from logs and error messages."""
    out = str(msg)
    out = re.sub(r"(xi-api-key['\"]?\s*[:=]\s*['\"]?)[^'\"\s,}]+", r"\1[REDACTED]", out, flags=re.IGNORECASE)
    out = re.sub(r"\bsk_[A-Za-z0-9_-]{16,}\b", "[REDACTED]", out)
    candidates: list[str] = []
    env_key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    if env_key:
        candidates.append(env_key)
    if extra_secrets:
        candidates.extend(s for s in extra_secrets if s)
    for secret in candidates:
        if len(secret) >= 8 and secret in out:
            out = out.replace(secret, "[REDACTED]")
    return out


def _http_request(
    method: str,
    url: str,
    headers: dict[str, str] | None = None,
    data: bytes | None = None,
    timeout_sec: int = 120,
    api_key: str = "",
) -> tuple[int, dict[str, str], bytes]:
    req_headers = {"User-Agent": USER_AGENT}
    if headers:
        req_headers.update(headers)
    if api_key:
        req_headers["xi-api-key"] = api_key

    req = urllib.request.Request(url, data=data, headers=req_headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            return resp.status, dict(resp.headers.items()), resp.read()
    except urllib.error.HTTPError as exc:
        err_body = exc.read().decode("utf-8", errors="replace")
        safe_body = sanitize_text(err_body, [api_key])
        raise RuntimeError(f"HTTP {exc.code} {exc.reason}: {safe_body}") from None
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Network error: {sanitize_text(exc.reason, [api_key])}") from None


def encode_multipart_formdata(
    fields: list[tuple[str, str]],
    files: list[tuple[str, str, bytes, str]],
) -> tuple[bytes, str]:
    """Builds a RFC 7578 multipart/form-data payload using only stdlib."""
    boundary = f"----AgyElevenLabsBoundary{uuid.uuid4().hex}"
    chunks: list[bytes] = []
    for name, value in fields:
        chunks.append(f"--{boundary}\r\n".encode("utf-8"))
        chunks.append(f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode("utf-8"))
        chunks.append(str(value).encode("utf-8"))
        chunks.append(b"\r\n")
    for field_name, filename, content, content_type in files:
        safe_filename = filename.replace('"', "_")
        chunks.append(f"--{boundary}\r\n".encode("utf-8"))
        chunks.append(
            f'Content-Disposition: form-data; name="{field_name}"; filename="{safe_filename}"\r\n'.encode("utf-8")
        )
        chunks.append(f"Content-Type: {content_type}\r\n\r\n".encode("utf-8"))
        chunks.append(content)
        chunks.append(b"\r\n")
    chunks.append(f"--{boundary}--\r\n".encode("utf-8"))
    return b"".join(chunks), f"multipart/form-data; boundary={boundary}"


def probe_remote_mcp(timeout_sec: int = 12) -> dict[str, Any]:
    """Probes https://api.elevenlabs.io/v1/mcp and its OAuth Protected Resource metadata."""
    payload = json.dumps({
        "jsonrpc": "2.0",
        "id": 1,
        "method": "initialize",
        "params": {
            "protocolVersion": "2025-03-26",
            "capabilities": {},
            "clientInfo": {"name": "agy-elevenlabs-doctor", "version": "1.0"},
        },
    }).encode("utf-8")

    req = urllib.request.Request(
        ELEVENLABS_MCP_URL,
        data=payload,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json, text/event-stream",
            "User-Agent": USER_AGENT,
        },
    )

    result: dict[str, Any] = {
        "url": ELEVENLABS_MCP_URL,
        "reachable": False,
        "status": None,
        "auth_mode": "unknown",
        "oauth_metadata_url": None,
        "oauth_metadata_ok": False,
    }

    try:
        with urllib.request.urlopen(req, timeout=timeout_sec) as resp:
            result["reachable"] = True
            result["status"] = resp.status
            result["auth_mode"] = "open_or_authenticated"
    except urllib.error.HTTPError as exc:
        result["reachable"] = exc.code in (200, 401, 403)
        result["status"] = exc.code
        www_auth = exc.headers.get("WWW-Authenticate") or exc.headers.get("www-authenticate") or ""
        if exc.code == 401 and "Bearer" in www_auth:
            result["auth_mode"] = "oauth_bearer_required"
            m = re.search(r'resource_metadata="([^"]+)"', www_auth)
            if m:
                meta_url = m.group(1)
                result["oauth_metadata_url"] = meta_url
                try:
                    meta_req = urllib.request.Request(meta_url, headers={"User-Agent": USER_AGENT})
                    with urllib.request.urlopen(meta_req, timeout=timeout_sec) as mresp:
                        meta_json = json.loads(mresp.read().decode("utf-8"))
                        result["oauth_metadata_ok"] = mresp.status == 200 and isinstance(meta_json, dict)
                        if isinstance(meta_json, dict) and meta_json.get("authorization_servers"):
                            result["authorization_servers"] = meta_json["authorization_servers"]
                except Exception as meta_exc:
                    result["oauth_metadata_error"] = sanitize_text(meta_exc)
        else:
            result["detail"] = sanitize_text(exc.read().decode("utf-8", errors="replace")[:200])
    except Exception as exc:
        result["error"] = sanitize_text(exc)

    return result


def check_local_mcp_registration() -> dict[str, Any]:
    """Checks whether 'elevenlabs' is registered in global Antigravity mcp_config.json files."""
    paths = [
        Path.home() / ".gemini" / "config" / "mcp_config.json",
        Path.home() / ".gemini" / "antigravity" / "mcp_config.json",
    ]
    report: dict[str, Any] = {}
    for p in paths:
        key = str(p)
        if not p.is_file():
            report[key] = {"exists": False, "registered": False}
            continue
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            srv = (data.get("mcpServers") or {}).get("elevenlabs")
            report[key] = {
                "exists": True,
                "registered": isinstance(srv, dict) and (srv.get("url") == ELEVENLABS_MCP_URL or srv.get("serverUrl") == ELEVENLABS_MCP_URL),
                "url": srv.get("url") or srv.get("serverUrl") if isinstance(srv, dict) else None,
            }
        except Exception as exc:
            report[key] = {"exists": True, "registered": False, "error": str(exc)}
    return report


def fetch_voices(api_key: str, timeout_sec: int = 30) -> list[dict[str, Any]]:
    _, _, body = _http_request(
        "GET",
        f"{ELEVENLABS_API_BASE}/voices",
        headers={"Accept": "application/json"},
        timeout_sec=timeout_sec,
        api_key=api_key,
    )
    payload = json.loads(body.decode("utf-8"))
    return list(payload.get("voices") or [])


def resolve_voice_id(voice_spec: str, api_key: str) -> tuple[str, str]:
    """
    Resolves a voice ID or voice display name.
    Returns (voice_id, matched_name_or_id).
    """
    cleaned = voice_spec.strip()
    if not cleaned:
        raise ValueError("--voice must not be empty.")
    voices = fetch_voices(api_key)
    for v in voices:
        if str(v.get("voice_id", "")) == cleaned:
            return cleaned, str(v.get("name") or cleaned)
    lower = cleaned.lower()
    for v in voices:
        if str(v.get("name", "")).strip().lower() == lower:
            return str(v["voice_id"]), str(v.get("name") or cleaned)
    for v in voices:
        if lower in str(v.get("name", "")).strip().lower():
            return str(v["voice_id"]), str(v.get("name") or cleaned)
    # Allow direct custom/shared voice_id not listed in default /v1/voices
    if re.fullmatch(r"[A-Za-z0-9]{15,32}", cleaned):
        return cleaned, cleaned
    raise RuntimeError(f"Voice '{cleaned}' not found in ElevenLabs account. Run `voices` subcommand to inspect available IDs.")


def _format_srt_timestamp(seconds: float) -> str:
    ms_total = max(0, int(round(seconds * 1000)))
    hours, rem = divmod(ms_total, 3_600_000)
    minutes, rem = divmod(rem, 60_000)
    secs, ms = divmod(rem, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def build_srt_from_stt_response(payload: dict[str, Any], max_words_per_cue: int = 12) -> str:
    """Converts ElevenLabs Scribe STT JSON (with word timestamps) into SRT subtitles."""
    words = [w for w in (payload.get("words") or []) if isinstance(w, dict) and w.get("type", "word") != "spacing"]
    if not words:
        text = str(payload.get("text") or "").strip()
        if not text:
            return ""
        return f"1\n00:00:00,000 --> 00:00:05,000\n{text}\n"

    cues: list[tuple[float, float, str]] = []
    buf_words: list[str] = []
    cue_start: float | None = None
    cue_end: float = 0.0
    current_speaker: str | None = None

    def flush() -> None:
        nonlocal buf_words, cue_start, cue_end, current_speaker
        if not buf_words or cue_start is None:
            return
        joined = " ".join(buf_words).strip()
        if current_speaker:
            joined = f"[{current_speaker}] {joined}"
        cues.append((cue_start, max(cue_end, cue_start + 0.1), joined))
        buf_words = []
        cue_start = None

    for w in words:
        token = str(w.get("text") or "").strip()
        if not token:
            continue
        start = float(w.get("start") or (cue_end if cue_start is not None else 0.0))
        end = float(w.get("end") or start)
        speaker = w.get("speaker_id")

        if buf_words and speaker != current_speaker:
            flush()
        if cue_start is None:
            cue_start = start
            current_speaker = speaker
        buf_words.append(token)
        cue_end = end

        ends_sentence = bool(re.search(r"[。！？.!?]$", token))
        if len(buf_words) >= max_words_per_cue or ends_sentence:
            flush()

    flush()

    lines: list[str] = []
    for idx, (st, en, text) in enumerate(cues, start=1):
        lines.append(f"{idx}\n{_format_srt_timestamp(st)} --> {_format_srt_timestamp(en)}\n{text}\n")
    return "\n".join(lines)


def build_txt_from_stt_response(payload: dict[str, Any]) -> str:
    """Formats STT response as plain text, grouping by speaker_id when diarization is present."""
    words = [w for w in (payload.get("words") or []) if isinstance(w, dict) and w.get("speaker_id")]
    if not words:
        return str(payload.get("text") or "").strip() + "\n"

    segments: list[tuple[str, list[str]]] = []
    for w in payload.get("words") or []:
        if not isinstance(w, dict):
            continue
        token = str(w.get("text") or "")
        speaker = str(w.get("speaker_id") or "")
        if not speaker:
            if segments:
                segments[-1][1].append(token)
            continue
        if not segments or segments[-1][0] != speaker:
            segments.append((speaker, [token]))
        else:
            segments[-1][1].append(token)

    lines = [f"[{spk}] {''.join(toks).strip()}" for spk, toks in segments if "".join(toks).strip()]
    return "\n".join(lines) + "\n"


def cmd_doctor(args: argparse.Namespace) -> int:
    api_key, key_source = resolve_api_key()
    mcp_probe = probe_remote_mcp() if not args.skip_network else {"skipped": True}
    mcp_config = check_local_mcp_registration()

    rest_check: dict[str, Any]
    if args.skip_network:
        rest_check = {"skipped": True}
    elif not api_key:
        rest_check = {"ok": False, "reason": "ELEVENLABS_API_KEY not configured"}
    else:
        try:
            _, _, body = _http_request(
                "GET",
                f"{ELEVENLABS_API_BASE}/user/subscription",
                headers={"Accept": "application/json"},
                timeout_sec=15,
                api_key=api_key,
            )
            sub = json.loads(body.decode("utf-8"))
            rest_check = {
                "ok": True,
                "tier": sub.get("tier"),
                "status": sub.get("status"),
                "character_count": sub.get("character_count"),
                "character_limit": sub.get("character_limit"),
            }
        except Exception as exc:
            rest_check = {"ok": False, "error": sanitize_text(exc, [api_key])}

    report = {
        "python": sys.version.split()[0],
        "ffmpeg": shutil.which("ffmpeg") or None,
        "api_key_set": bool(api_key),
        "api_key_source": key_source,
        "secret_file_default": str(get_default_secret_path()),
        "mcp_config": mcp_config,
        "remote_mcp_probe": mcp_probe,
        "rest_api_check": rest_check,
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def cmd_voices(args: argparse.Namespace) -> int:
    api_key, _ = resolve_api_key()
    if not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY is not set. Set env var or ~/.gemini/secrets/elevenlabs.key.")
    voices = fetch_voices(api_key)
    query = (args.search or "").strip().lower()
    filtered = []
    for v in voices:
        name = str(v.get("name") or "")
        vid = str(v.get("voice_id") or "")
        cat = str(v.get("category") or "")
        labels = v.get("labels") or {}
        haystack = f"{name} {vid} {cat} {json.dumps(labels, ensure_ascii=False)}".lower()
        if query and query not in haystack:
            continue
        filtered.append({
            "voice_id": vid,
            "name": name,
            "category": cat,
            "labels": labels,
        })
    if args.json:
        print(json.dumps(filtered, ensure_ascii=False, indent=2))
    else:
        for item in filtered:
            lbl = ", ".join(f"{k}={v}" for k, v in (item["labels"] or {}).items())
            print(f"{item['voice_id']}  |  {item['name']}  ({item['category']})  {lbl}".rstrip())
        print(f"\nTotal: {len(filtered)} voices")
    return 0


def cmd_models(args: argparse.Namespace) -> int:
    api_key, _ = resolve_api_key()
    if not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY is not set. Set env var or ~/.gemini/secrets/elevenlabs.key.")
    _, _, body = _http_request(
        "GET",
        f"{ELEVENLABS_API_BASE}/models",
        headers={"Accept": "application/json"},
        timeout_sec=30,
        api_key=api_key,
    )
    models = json.loads(body.decode("utf-8"))
    summary = [
        {
            "model_id": m.get("model_id"),
            "name": m.get("name"),
            "can_do_text_to_speech": m.get("can_do_text_to_speech"),
            "languages_count": len(m.get("languages") or []),
        }
        for m in models
        if isinstance(m, dict)
    ]
    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        for m in summary:
            print(f"{m['model_id']}  |  {m['name']}  (TTS={m['can_do_text_to_speech']}, langs={m['languages_count']})")
    return 0


def cmd_tts(args: argparse.Namespace) -> int:
    if args.text_file:
        text = Path(args.text_file).read_text(encoding="utf-8").strip()
    else:
        text = (args.text or "").strip()
    if not text:
        raise ValueError("Text input is empty. Provide --text or --text-file.")

    api_key, _ = resolve_api_key()
    if not args.dry_run and not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY is not set. Set env var or ~/.gemini/secrets/elevenlabs.key.")

    voice_id = args.voice.strip()
    voice_name = voice_id
    if not args.dry_run and api_key and not args.no_voice_lookup:
        voice_id, voice_name = resolve_voice_id(voice_id, api_key)

    payload: dict[str, Any] = {
        "text": text,
        "model_id": args.model,
    }
    if args.language_code:
        payload["language_code"] = args.language_code

    voice_settings: dict[str, Any] = {}
    if args.stability is not None:
        voice_settings["stability"] = args.stability
    if args.similarity_boost is not None:
        voice_settings["similarity_boost"] = args.similarity_boost
    if args.style is not None:
        voice_settings["style"] = args.style
    if args.speed is not None:
        voice_settings["speed"] = args.speed
    if voice_settings:
        payload["voice_settings"] = voice_settings

    qs = urllib.parse.urlencode({"output_format": args.output_format})
    url = f"{ELEVENLABS_API_BASE}/text-to-speech/{urllib.parse.quote(voice_id, safe='')}?{qs}"

    if args.dry_run:
        print(json.dumps({
            "dry_run": True,
            "method": "POST",
            "url": url,
            "voice_resolved": voice_name,
            "character_count": len(text),
            "output_path": str(Path(args.out).resolve()),
            "payload": payload,
        }, ensure_ascii=False, indent=2))
        return 0

    _, _, audio_bytes = _http_request(
        "POST",
        url,
        headers={
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        },
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        timeout_sec=args.timeout,
        api_key=api_key,
    )

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(audio_bytes)
    print(json.dumps({
        "ok": True,
        "voice_id": voice_id,
        "voice_name": voice_name,
        "model_id": args.model,
        "output_format": args.output_format,
        "character_count": len(text),
        "bytes_written": len(audio_bytes),
        "output_path": str(out_path.resolve()),
    }, ensure_ascii=False, indent=2))
    return 0


def cmd_stt(args: argparse.Namespace) -> int:
    in_path = Path(args.file)
    if not in_path.is_file():
        raise FileNotFoundError(f"Input media file not found: {in_path}")

    fields: list[tuple[str, str]] = [
        ("model_id", args.model),
        ("diarize", "true" if args.diarize else "false"),
        ("timestamps_granularity", args.timestamps_granularity),
    ]
    if args.language_code:
        fields.append(("language_code", args.language_code))
    if args.num_speakers is not None:
        fields.append(("num_speakers", str(args.num_speakers)))

    url = f"{ELEVENLABS_API_BASE}/speech-to-text"
    if args.dry_run:
        print(json.dumps({
            "dry_run": True,
            "method": "POST",
            "url": url,
            "input_file": str(in_path.resolve()),
            "file_size_bytes": in_path.stat().st_size,
            "fields": dict(fields),
            "output_path": str(Path(args.out).resolve()) if args.out else None,
        }, ensure_ascii=False, indent=2))
        return 0

    api_key, _ = resolve_api_key()
    if not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY is not set. Set env var or ~/.gemini/secrets/elevenlabs.key.")

    mime_type, _ = mimetypes.guess_type(str(in_path))
    mime_type = mime_type or "application/octet-stream"
    body_bytes, content_type = encode_multipart_formdata(
        fields=fields,
        files=[("file", in_path.name, in_path.read_bytes(), mime_type)],
    )

    _, _, resp_bytes = _http_request(
        "POST",
        url,
        headers={
            "Content-Type": content_type,
            "Accept": "application/json",
        },
        data=body_bytes,
        timeout_sec=args.timeout,
        api_key=api_key,
    )
    payload = json.loads(resp_bytes.decode("utf-8"))

    if args.out:
        out_path = Path(args.out)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        ext = out_path.suffix.lower()
        if ext == ".srt":
            content = build_srt_from_stt_response(payload)
        elif ext == ".txt":
            content = build_txt_from_stt_response(payload)
        else:
            content = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
        out_path.write_text(content, encoding="utf-8")
        print(json.dumps({
            "ok": True,
            "model_id": args.model,
            "language_code": payload.get("language_code"),
            "text_length": len(str(payload.get("text") or "")),
            "output_path": str(out_path.resolve()),
        }, ensure_ascii=False, indent=2))
    else:
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    return 0


def cmd_sfx(args: argparse.Namespace) -> int:
    prompt = (args.prompt or "").strip()
    if not prompt:
        raise ValueError("--prompt must not be empty.")

    payload: dict[str, Any] = {"text": prompt}
    if args.duration is not None:
        payload["duration_seconds"] = args.duration
    if args.prompt_influence is not None:
        payload["prompt_influence"] = args.prompt_influence

    url = f"{ELEVENLABS_API_BASE}/sound-generation"
    if args.dry_run:
        print(json.dumps({
            "dry_run": True,
            "method": "POST",
            "url": url,
            "output_path": str(Path(args.out).resolve()),
            "payload": payload,
        }, ensure_ascii=False, indent=2))
        return 0

    api_key, _ = resolve_api_key()
    if not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY is not set. Set env var or ~/.gemini/secrets/elevenlabs.key.")

    _, _, audio_bytes = _http_request(
        "POST",
        url,
        headers={
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
        },
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        timeout_sec=args.timeout,
        api_key=api_key,
    )
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(audio_bytes)
    print(json.dumps({
        "ok": True,
        "bytes_written": len(audio_bytes),
        "output_path": str(out_path.resolve()),
    }, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="elevenlabs_cli.py",
        description="Zero-dependency ElevenLabs REST API v1 & Remote MCP diagnostics CLI.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_doc = sub.add_parser("doctor", help="Verify environment, API key, local mcp_config, and remote MCP reachability.")
    p_doc.add_argument("--skip-network", action="store_true", help="Skip live HTTP probes.")
    p_doc.set_defaults(func=cmd_doctor)

    p_voices = sub.add_parser("voices", help="List available voices.")
    p_voices.add_argument("--search", default="", help="Filter voices by name, ID, category, or label.")
    p_voices.add_argument("--json", action="store_true", help="Output JSON.")
    p_voices.set_defaults(func=cmd_voices)

    p_models = sub.add_parser("models", help="List available ElevenLabs models.")
    p_models.add_argument("--json", action="store_true", help="Output JSON.")
    p_models.set_defaults(func=cmd_models)

    p_tts = sub.add_parser("tts", help="Synthesize speech via Text-to-Speech.")
    g_text = p_tts.add_mutually_exclusive_group(required=True)
    g_text.add_argument("--text", help="Text string to synthesize.")
    g_text.add_argument("--text-file", help="Path to UTF-8 text file to synthesize.")
    p_tts.add_argument("--voice", required=True, help="Voice ID or display name.")
    p_tts.add_argument("--model", default=DEFAULT_TTS_MODEL, help=f"Model ID (default: {DEFAULT_TTS_MODEL}).")
    p_tts.add_argument("--output-format", default=DEFAULT_TTS_FORMAT, help=f"Output format (default: {DEFAULT_TTS_FORMAT}).")
    p_tts.add_argument("--language-code", default=None, help="ISO 639-1 language code (e.g. ja, en).")
    p_tts.add_argument("--stability", type=float, default=None, help="Voice stability (0.0 - 1.0).")
    p_tts.add_argument("--similarity-boost", type=float, default=None, help="Similarity boost (0.0 - 1.0).")
    p_tts.add_argument("--style", type=float, default=None, help="Style exaggeration (0.0 - 1.0).")
    p_tts.add_argument("--speed", type=float, default=None, help="Speaking speed (e.g. 0.7 - 1.2).")
    p_tts.add_argument("--no-voice-lookup", action="store_true", help="Send --voice directly as voice_id without calling /v1/voices.")
    p_tts.add_argument("--out", required=True, help="Output audio file path (e.g. output.mp3).")
    p_tts.add_argument("--timeout", type=int, default=180, help="HTTP timeout in seconds.")
    p_tts.add_argument("--dry-run", action="store_true", help="Preview request without calling API.")
    p_tts.set_defaults(func=cmd_tts)

    p_stt = sub.add_parser("stt", help="Transcribe audio/video via Scribe Speech-to-Text.")
    p_stt.add_argument("--file", required=True, help="Path to audio or video file.")
    p_stt.add_argument("--model", default=DEFAULT_STT_MODEL, help=f"STT model ID (default: {DEFAULT_STT_MODEL}).")
    p_stt.add_argument("--language-code", default=None, help="Optional language code (e.g. ja, en). Auto-detect if omitted.")
    p_stt.add_argument("--diarize", action="store_true", help="Enable speaker diarization.")
    p_stt.add_argument("--num-speakers", type=int, default=None, help="Optional hint for number of speakers.")
    p_stt.add_argument(
        "--timestamps-granularity",
        choices=["word", "character", "none"],
        default="word",
        help="Timestamp granularity (default: word).",
    )
    p_stt.add_argument("--out", default=None, help="Output path (.json, .txt, or .srt). Prints JSON to stdout if omitted.")
    p_stt.add_argument("--timeout", type=int, default=300, help="HTTP timeout in seconds.")
    p_stt.add_argument("--dry-run", action="store_true", help="Preview request without calling API.")
    p_stt.set_defaults(func=cmd_stt)

    p_sfx = sub.add_parser("sfx", help="Generate Sound Effects from a text prompt.")
    p_sfx.add_argument("--prompt", required=True, help="Sound effect description.")
    p_sfx.add_argument("--duration", type=float, default=None, help="Duration in seconds (0.5 - 22.0).")
    p_sfx.add_argument("--prompt-influence", type=float, default=None, help="Prompt influence (0.0 - 1.0).")
    p_sfx.add_argument("--out", required=True, help="Output audio file path.")
    p_sfx.add_argument("--timeout", type=int, default=180, help="HTTP timeout in seconds.")
    p_sfx.add_argument("--dry-run", action="store_true", help="Preview request without calling API.")
    p_sfx.set_defaults(func=cmd_sfx)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return int(args.func(args))
    except Exception as exc:
        print(f"[ERROR] {sanitize_text(exc)}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
