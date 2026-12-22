#!/usr/bin/env python3
"""
prepare_audio.py - 議事録作成用 音響診断・クリーン音声生成・無音境界自動分割ツール

元音声ファイルを一切変更せず、以下を実行する:
1. ffprobe / ffmpeg(volumedetect) による音響診断（長さ・音量・クリッピング・小音量警告）
2. 聴取用クリーン音声の生成（空調等の低周波ノイズ除去＋遠距離話者の動的音量正規化）
3. 長尺音声の無音区間ベース自動チャンク分割（オーバーラップ付き）と manifest.json 出力

依存: Python 3 標準ライブラリ + ローカル ffmpeg / ffprobe のみ
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

DEFAULT_TRANSCRIBE_MODEL = "gemini-transcribe-1"
MAX_CUSTOM_VOCABULARY_TERMS = 1000
GEMINI_API_BASE = "https://generativelanguage.googleapis.com/v1beta"
INLINE_AUDIO_MAX_BYTES = 18 * 1024 * 1024


FILTER_PROFILES: dict[str, str] = {
    # 通常会議室・室内空調ノイズ・中距離話者向け標準プリセット
    "standard": "highpass=f=85,lowpass=f=7800,afftdn=nf=-25:nt=w,dynaudnorm=f=150:g=15:p=0.9:m=12",
    # 大会議室・ホール・強い残響・マイクから非常に遠い席が混在する広空間向けプリセット
    # 低中域の箱鳴り/残響(280Hz)を抑え、子音明瞭度(2.8kHz)を補助し、近距離圧縮＋遠距離最大18倍正規化を実施
    "large_room": (
        "highpass=f=120,lowpass=f=7000,"
        "equalizer=f=280:t=q:w=1.2:g=-3.5,"
        "equalizer=f=2800:t=q:w=1.2:g=3.0,"
        "afftdn=nf=-22:nt=w,"
        "acompressor=threshold=0.063:ratio=3:attack=15:release=180:makeup=2,"
        "dynaudnorm=f=100:g=11:p=0.9:m=18"
    ),
    # オンライン会議や比較的クリアな録音向け（ノイズ除去を弱め音質維持優先）
    "light": "highpass=f=80,dynaudnorm=f=200:g=11:p=0.9:m=8",
    # フィルタなし（原音そのままを16kHzモノラル化・分割のみ）
    "raw": "",
}


def recommend_profile(volume_info: dict[str, Any]) -> tuple[str, str]:
    """音量診断結果から最適な音響前処理プロファイルと理由を返す。"""
    mean_db = volume_info.get("mean_volume_db")
    max_db = volume_info.get("max_volume_db")
    dynamic_range = (max_db - mean_db) if (mean_db is not None and max_db is not None) else None

    if (mean_db is not None and mean_db < -32.0) or (dynamic_range is not None and dynamic_range > 26.0):
        return (
            "large_room",
            "小音量または近距離・遠距離の音量差が大きいため、大会議室・遠距離向け (large_room) を推奨。",
        )
    if (
        mean_db is not None
        and mean_db >= -22.0
        and dynamic_range is not None
        and dynamic_range <= 16.0
        and max_db is not None
        and max_db < -0.5
    ):
        return (
            "light",
            "音量バランスが均一でクリアな録音のため、音質維持優先 (light) を推奨。",
        )
    return ("standard", "通常の室内会議録音として標準プロファイル (standard) を推奨。")


def format_timestamp(seconds: float) -> str:
    """秒数を [MM:SS] または [HH:MM:SS] 形式へ変換する。"""
    total = max(0, int(round(seconds)))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def check_binaries() -> tuple[str, str]:
    ffmpeg_bin = shutil.which("ffmpeg")
    ffprobe_bin = shutil.which("ffprobe")
    if not ffmpeg_bin or not ffprobe_bin:
        missing = []
        if not ffmpeg_bin:
            missing.append("ffmpeg")
        if not ffprobe_bin:
            missing.append("ffprobe")
        print(
            f"[ERROR] 必要なバイナリが見つかりません: {', '.join(missing)}\n"
            "ffmpeg をインストールして PATH に通してください。",
            file=sys.stderr,
        )
        sys.exit(1)
    return ffmpeg_bin, ffprobe_bin


def run_cmd(cmd: list[str], capture_stderr: bool = True) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE if capture_stderr else None,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if result.returncode != 0:
        raise RuntimeError(
            f"コマンド失敗 (exit={result.returncode}): {' '.join(cmd)}\n"
            f"stderr:\n{(result.stderr or '')[-1500:]}"
        )
    return result


def probe_audio(ffprobe_bin: str, audio_path: Path) -> dict[str, Any]:
    cmd = [
        ffprobe_bin,
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(audio_path),
    ]
    res = run_cmd(cmd)
    data = json.loads(res.stdout)
    fmt = data.get("format", {})
    audio_stream = next(
        (s for s in data.get("streams", []) if s.get("codec_type") == "audio"),
        {},
    )
    duration = float(fmt.get("duration") or audio_stream.get("duration") or 0.0)
    return {
        "duration_sec": round(duration, 2),
        "duration_formatted": format_timestamp(duration),
        "size_bytes": int(fmt.get("size") or audio_path.stat().st_size),
        "format_name": fmt.get("format_name", ""),
        "codec_name": audio_stream.get("codec_name", ""),
        "sample_rate": int(audio_stream.get("sample_rate") or 0),
        "channels": int(audio_stream.get("channels") or 0),
    }


def analyze_volume(ffmpeg_bin: str, audio_path: Path) -> dict[str, Any]:
    cmd = [
        ffmpeg_bin,
        "-hide_banner",
        "-i",
        str(audio_path),
        "-af",
        "volumedetect",
        "-vn",
        "-sn",
        "-dn",
        "-f",
        "null",
        "-",
    ]
    res = run_cmd(cmd)
    mean_match = re.search(r"mean_volume:\s*(-?\d+(?:\.\d+)?)\s*dB", res.stderr)
    max_match = re.search(r"max_volume:\s*(-?\d+(?:\.\d+)?)\s*dB", res.stderr)
    mean_db = float(mean_match.group(1)) if mean_match else None
    max_db = float(max_match.group(1)) if max_match else None

    warnings: list[str] = []
    if mean_db is not None and mean_db < -35.0:
        warnings.append(
            f"平均音量が非常に低い ({mean_db:.1f} dB)。遠距離録音や小声の可能性があるため動的音量正規化が有効です。"
        )
    if max_db is not None and max_db >= -0.5:
        warnings.append(
            f"ピーク音量が飽和付近 ({max_db:.1f} dB)。一部音割れ・歪みがある可能性があります。"
        )
    if mean_db is not None and max_db is not None and (max_db - mean_db) > 26.0:
        warnings.append(
            f"音量差が非常に大きい (差 {max_db - mean_db:.1f} dB)。広い会議スペース等でマイクに近い話者と遠い話者が混在している可能性が高いです（--profile large_room 推奨）。"
        )

    return {
        "mean_volume_db": mean_db,
        "max_volume_db": max_db,
        "warnings": warnings,
    }


def build_clean_audio(
    ffmpeg_bin: str,
    input_path: Path,
    clean_path: Path,
    profile: str,
    bitrate: str,
) -> None:
    af_chain = FILTER_PROFILES[profile]
    cmd = [
        ffmpeg_bin,
        "-hide_banner",
        "-y",
        "-i",
        str(input_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
    ]
    if af_chain:
        cmd.extend(["-af", af_chain])
    cmd.extend(["-c:a", "libmp3lame", "-b:a", bitrate, str(clean_path)])
    run_cmd(cmd)


def detect_silences(
    ffmpeg_bin: str,
    clean_path: Path,
    noise_db: float = -32.0,
    min_silence_sec: float = 0.6,
) -> list[tuple[float, float]]:
    cmd = [
        ffmpeg_bin,
        "-hide_banner",
        "-i",
        str(clean_path),
        "-af",
        f"silencedetect=n={noise_db}dB:d={min_silence_sec}",
        "-f",
        "null",
        "-",
    ]
    res = run_cmd(cmd)
    silences: list[tuple[float, float]] = []
    current_start: float | None = None
    for line in res.stderr.splitlines():
        m_start = re.search(r"silence_start:\s*(\d+(?:\.\d+)?)", line)
        if m_start:
            current_start = float(m_start.group(1))
            continue
        m_end = re.search(r"silence_end:\s*(\d+(?:\.\d+)?)", line)
        if m_end and current_start is not None:
            end_val = float(m_end.group(1))
            silences.append((current_start, end_val))
            current_start = None
    return silences


def compute_split_points(
    duration: float,
    chunk_seconds: int,
    silences: list[tuple[float, float]],
    search_window: float = 60.0,
) -> list[float]:
    """
    目標チャンク長付近の無音区間の中間点を優先して分割ポイント（秒）リストを返す。
    返り値には 0.0 と duration が含まれる。
    """
    if duration <= chunk_seconds + 60:
        return [0.0, duration]

    midpoints = [(s + e) / 2.0 for s, e in silences]
    points = [0.0]
    cursor = 0.0
    while duration - cursor > chunk_seconds + 60:
        target = cursor + chunk_seconds
        candidates = [m for m in midpoints if abs(m - target) <= search_window and m > cursor + 60]
        if candidates:
            best = min(candidates, key=lambda m: abs(m - target))
        else:
            best = target
        points.append(round(best, 2))
        cursor = best
    points.append(round(duration, 2))
    return points


def export_chunks(
    ffmpeg_bin: str,
    clean_path: Path,
    chunks_dir: Path,
    split_points: list[float],
    overlap_seconds: int,
    bitrate: str,
) -> list[dict[str, Any]]:
    chunks_dir.mkdir(parents=True, exist_ok=True)
    chunks_meta: list[dict[str, Any]] = []
    total_chunks = len(split_points) - 1

    for idx in range(total_chunks):
        logical_start = split_points[idx]
        logical_end = split_points[idx + 1]
        actual_start = max(0.0, logical_start - overlap_seconds) if idx > 0 else logical_start
        actual_end = logical_end
        clip_duration = max(0.1, actual_end - actual_start)

        chunk_name = f"chunk_{idx + 1:03d}.mp3"
        chunk_path = chunks_dir / chunk_name
        cmd = [
            ffmpeg_bin,
            "-hide_banner",
            "-y",
            "-ss",
            f"{actual_start:.2f}",
            "-t",
            f"{clip_duration:.2f}",
            "-i",
            str(clean_path),
            "-c:a",
            "libmp3lame",
            "-b:a",
            bitrate,
            str(chunk_path),
        ]
        run_cmd(cmd)

        chunks_meta.append(
            {
                "index": idx + 1,
                "file": str(chunk_path.resolve()),
                "filename": chunk_name,
                "actual_start_sec": round(actual_start, 2),
                "actual_start_timestamp": format_timestamp(actual_start),
                "logical_start_sec": round(logical_start, 2),
                "logical_start_timestamp": format_timestamp(logical_start),
                "end_sec": round(actual_end, 2),
                "end_timestamp": format_timestamp(actual_end),
                "duration_sec": round(clip_duration, 2),
                "overlap_leading_sec": round(logical_start - actual_start, 2),
            }
        )
    return chunks_meta


def sanitize_slug(name: str) -> str:
    slug = re.sub(r'[\\/:*?"<>|\s]+', "_", name).strip("_")
    return slug or "meeting_audio"


def load_glossary_terms(glossary_path: Path, max_terms: int = MAX_CUSTOM_VOCABULARY_TERMS) -> tuple[list[str], bool]:
    """
    UTF-8 の用語辞書ファイル（テキスト/Markdown/CSV/JSON）から固有名詞・専門用語を重複排除して抽出する。
    `gemini-transcribe-1` の `customVocabulary` 上限（最大 1,000 語）に合わせて安全にクランプする。
    """
    raw = glossary_path.read_text(encoding="utf-8").strip()
    if not raw:
        return [], False

    candidates: list[str] = []
    if glossary_path.suffix.lower() == ".json" or raw.startswith(("[", "{")):
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                candidates = [str(x) for x in parsed if x is not None]
            elif isinstance(parsed, dict):
                if isinstance(parsed.get("terms"), list):
                    candidates = [str(x) for x in parsed["terms"] if x is not None]
                else:
                    for k, v in parsed.items():
                        candidates.append(str(k))
                        if isinstance(v, str) and v.strip():
                            candidates.append(v)
        except json.JSONDecodeError:
            candidates = []

    if not candidates:
        for line in raw.splitlines():
            s = line.strip()
            if not s or s.startswith("#"):
                continue
            s = re.sub(r"^[-*+]\s+", "", s)
            for part in re.split(r"[,、\t|]+", s):
                cleaned = part.strip()
                if cleaned:
                    candidates.append(cleaned)

    seen: set[str] = set()
    unique_terms: list[str] = []
    for term in candidates:
        t = re.sub(r"\s+", " ", term).strip()
        if not t or len(t) > 120:
            continue
        key = t.casefold()
        if key not in seen:
            seen.add(key)
            unique_terms.append(t)

    truncated = len(unique_terms) > max_terms
    return unique_terms[:max_terms], truncated


def _parse_offset_seconds(val: Any) -> float | None:
    if val is None:
        return None
    if isinstance(val, (int, float)):
        return round(float(val), 3)
    s = str(val).strip()
    if not s:
        return None
    if s.endswith("s"):
        try:
            return round(float(s[:-1]), 3)
        except ValueError:
            return None
    try:
        return round(float(s), 3)
    except ValueError:
        return None


def build_transcribe_request_payload(
    audio_bytes: bytes,
    mime_type: str = "audio/mpeg",
    glossary_terms: list[str] | None = None,
    diarization: bool = True,
) -> dict[str, Any]:
    """`v1beta/models/gemini-transcribe-1:generateContent` の公式 REST ペイロードを構築する。"""
    audio_cfg: dict[str, Any] = {
        "mode": "VERBATIM",
        "wordTimestamp": True,
        "diarization": bool(diarization),
    }
    if glossary_terms:
        audio_cfg["customVocabulary"] = list(glossary_terms[:MAX_CUSTOM_VOCABULARY_TERMS])

    return {
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "inlineData": {
                            "mimeType": mime_type,
                            "data": base64.b64encode(audio_bytes).decode("ascii"),
                        }
                    },
                    {
                        "text": "Transcribe this meeting audio verbatim with speaker separation and word timestamps."
                    },
                ],
            }
        ],
        "generationConfig": {
            "audioTranscriptionConfig": audio_cfg,
        },
    }


def extract_transcription_result(
    api_resp: dict[str, Any],
    chunk_actual_start_sec: float = 0.0,
) -> dict[str, Any]:
    """
    `generateContent` レスポンスから `audioTranscription`（単語タイムスタンプ・仮話者ラベル）または `text` を抽出する。
    空レスポンス（`GenerateContent empty summary` 相当）の場合は ValueError を送出してリトライ対象にする。
    """
    candidates = api_resp.get("candidates") or []
    if not candidates:
        raise ValueError("Empty candidates in generateContent response")

    text_blocks: list[str] = []
    segments: list[dict[str, Any]] = []
    words_out: list[dict[str, Any]] = []

    for cand in candidates:
        parts = ((cand or {}).get("content") or {}).get("parts") or []
        for part in parts:
            if not isinstance(part, dict):
                continue
            tr = part.get("audioTranscription")
            if isinstance(tr, dict):
                seg_text = str(tr.get("text") or "").strip()
                if seg_text:
                    text_blocks.append(seg_text)
                seg_start = _parse_offset_seconds(tr.get("startOffset"))
                seg_end = _parse_offset_seconds(tr.get("endOffset"))
                abs_start = round(chunk_actual_start_sec + seg_start, 2) if seg_start is not None else round(chunk_actual_start_sec, 2)
                segments.append(
                    {
                        "speaker_hint": tr.get("speakerLabel") or "unknown",
                        "language_code": tr.get("languageCode") or "",
                        "chunk_start_sec": seg_start,
                        "chunk_end_sec": seg_end,
                        "meeting_timestamp": format_timestamp(abs_start),
                        "text": seg_text,
                    }
                )
                for w in tr.get("words") or []:
                    if not isinstance(w, dict):
                        continue
                    w_start = _parse_offset_seconds(w.get("startOffset"))
                    w_end = _parse_offset_seconds(w.get("endOffset"))
                    w_abs = round(chunk_actual_start_sec + (w_start or 0.0), 2)
                    words_out.append(
                        {
                            "word": str(w.get("word") or ""),
                            "chunk_start_sec": w_start,
                            "chunk_end_sec": w_end,
                            "meeting_sec": w_abs,
                            "meeting_timestamp": format_timestamp(w_abs),
                        }
                    )
            elif isinstance(part.get("text"), str) and part["text"].strip():
                text_blocks.append(part["text"].strip())

    combined_text = "\n".join(t for t in text_blocks if t).strip()
    if not combined_text and not words_out:
        raise ValueError("Empty transcription content in generateContent response")

    return {
        "transcript_text": combined_text,
        "segments": segments,
        "words_count": len(words_out),
        "words": words_out,
    }


def transcribe_chunk_with_retry(
    chunk_path: Path,
    *,
    api_key: str,
    model: str = DEFAULT_TRANSCRIBE_MODEL,
    glossary_terms: list[str] | None = None,
    chunk_actual_start_sec: float = 0.0,
    chunk_duration_sec: float = 0.0,
    max_retries: int = 3,
    base_backoff_sec: float = 1.5,
    timeout_sec: float = 180.0,
    opener: Any = None,
) -> dict[str, Any]:
    """
    指数バックオフ（HTTP 429/5xx および空レスポンス対策）付きで `gemini-transcribe-1` を呼び出す。
    15分（900秒）未満のチャンクでは自動的に `diarization=True` を有効化する。
    """
    audio_bytes = chunk_path.read_bytes()
    if len(audio_bytes) > INLINE_AUDIO_MAX_BYTES:
        raise RuntimeError(
            f"チャンクサイズがインライン上限 ({INLINE_AUDIO_MAX_BYTES} B) を超えています: {chunk_path.name} ({len(audio_bytes)} B)。"
            " --chunk-seconds または --bitrate を下げてください。"
        )
    diarization = chunk_duration_sec <= 0 or chunk_duration_sec < 900.0
    payload = build_transcribe_request_payload(
        audio_bytes,
        mime_type="audio/mpeg",
        glossary_terms=glossary_terms,
        diarization=diarization,
    )
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    url = f"{GEMINI_API_BASE}/models/{model}:generateContent"
    urlopen_fn = opener or urllib.request.urlopen

    last_err: Exception | None = None
    for attempt in range(max_retries):
        req = urllib.request.Request(
            url,
            data=body,
            method="POST",
            headers={
                "Content-Type": "application/json; charset=utf-8",
                "x-goog-api-key": api_key,
            },
        )
        try:
            with urlopen_fn(req, timeout=timeout_sec) as resp:
                raw = resp.read().decode("utf-8")
            api_resp = json.loads(raw)
            parsed = extract_transcription_result(api_resp, chunk_actual_start_sec=chunk_actual_start_sec)
            parsed["attempts"] = attempt + 1
            parsed["diarization_requested"] = diarization
            return parsed
        except urllib.error.HTTPError as exc:
            err_body = exc.read().decode("utf-8", errors="replace")[:400]
            last_err = RuntimeError(f"HTTP {exc.code} from {model}: {err_body}")
            if exc.code not in (408, 429, 500, 502, 503, 504) or attempt + 1 >= max_retries:
                break
        except (urllib.error.URLError, TimeoutError, ValueError, json.JSONDecodeError) as exc:
            last_err = exc
            if attempt + 1 >= max_retries:
                break
        time.sleep(base_backoff_sec * (2 ** attempt))

    raise RuntimeError(f"{model} transcription failed after {max_retries} attempt(s): {last_err}")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="会議音声の診断・聴取用クリーン化・無音境界自動分割ツール"
    )
    parser.add_argument("audio_path", help="入力音声または動画ファイルのパス")
    parser.add_argument(
        "--out-dir",
        default="",
        help="作業ファイルの出力ディレクトリ（未指定時は work/<ファイル名>）",
    )
    parser.add_argument(
        "--profile",
        choices=["auto", *FILTER_PROFILES.keys()],
        default="auto",
        help="音響前処理プロファイル: auto(音量診断で自動選択), standard(通常会議室), large_room(大会議室/反響/遠距離), light(クリア録音), raw(無加工)",
    )
    parser.add_argument(
        "--chunk-seconds",
        type=int,
        default=None,
        help="分割目標長（秒）。未指定時は large_room=480秒(8分)、その他=600秒(10分)",
    )
    parser.add_argument(
        "--overlap-seconds",
        type=int,
        default=15,
        help="2チャンク目以降の先頭オーバーラップ秒数。デフォルト15秒",
    )
    parser.add_argument(
        "--bitrate",
        default="64k",
        help="出力MP3ビットレート（デフォルト: 64k、16kHzモノラル音声に最適）",
    )
    parser.add_argument(
        "--transcribe",
        action="store_true",
        help=f"{DEFAULT_TRANSCRIBE_MODEL} でチャンク別の単語タイムスタンプ・仮話者アンカーJSONを補助生成する（話者確定の正本は実音声聴取）",
    )
    parser.add_argument(
        "--transcribe-model",
        default=DEFAULT_TRANSCRIBE_MODEL,
        help=f"文字起こしアンカー生成モデルID（デフォルト: {DEFAULT_TRANSCRIBE_MODEL}）",
    )
    parser.add_argument(
        "--glossary",
        default="",
        help=f"カスタム専門用語・固有名詞バイアシング辞書ファイル（UTF-8 txt/md/csv/json、最大 {MAX_CUSTOM_VOCABULARY_TERMS} 語）",
    )
    parser.add_argument(
        "--transcribe-dry-run",
        action="store_true",
        help="API通信を行わず、辞書抽出（<=1,000語）とリクエスト構造検証のみのドライランアンカーを出力する",
    )
    args = parser.parse_args()

    input_path = Path(args.audio_path).resolve()
    if not input_path.exists():
        print(f"[ERROR] 入力ファイルが見つかりません: {input_path}", file=sys.stderr)
        sys.exit(1)
    if args.chunk_seconds is not None and args.chunk_seconds <= 0:
        print("[ERROR] --chunk-seconds は1以上の整数を指定してください。", file=sys.stderr)
        sys.exit(1)
    if args.overlap_seconds < 0:
        print("[ERROR] --overlap-seconds は0以上を指定してください。", file=sys.stderr)
        sys.exit(1)

    glossary_terms: list[str] = []
    glossary_truncated = False
    glossary_source = ""
    if args.glossary:
        g_path = Path(args.glossary).resolve()
        if not g_path.is_file():
            print(f"[ERROR] --glossary ファイルが見つかりません: {g_path}", file=sys.stderr)
            sys.exit(1)
        glossary_source = str(g_path)
        glossary_terms, glossary_truncated = load_glossary_terms(g_path)
        if glossary_truncated:
            print(
                f"[WARN] --glossary の語数が上限を超えたため先頭 {MAX_CUSTOM_VOCABULARY_TERMS} 語にクランプしました。",
                file=sys.stderr,
            )

    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if args.transcribe and not args.transcribe_dry_run and not api_key:
        print(
            "[ERROR] --transcribe には環境変数 GEMINI_API_KEY が必要です（オフライン検証は --transcribe-dry-run を使用）。",
            file=sys.stderr,
        )
        sys.exit(1)

    ffmpeg_bin, ffprobe_bin = check_binaries()

    out_dir = (
        Path(args.out_dir).resolve()
        if args.out_dir
        else (Path.cwd() / "work" / sanitize_slug(input_path.stem)).resolve()
    )
    out_dir.mkdir(parents=True, exist_ok=True)

    clean_path = (out_dir / "clean_full.mp3").resolve()
    if clean_path == input_path:
        print(
            "[ERROR] 出力先が入力ファイルと同一です。別の --out-dir を指定してください。",
            file=sys.stderr,
        )
        sys.exit(1)

    print(f"[1/4] 音響メタデータ・音量診断中: {input_path.name}")
    probe_info = probe_audio(ffprobe_bin, input_path)
    volume_info = analyze_volume(ffmpeg_bin, input_path)
    rec_profile, rec_reason = recommend_profile(volume_info)
    applied_profile = rec_profile if args.profile == "auto" else args.profile
    chunk_seconds = (
        args.chunk_seconds
        if args.chunk_seconds is not None
        else (480 if applied_profile == "large_room" else 600)
    )
    if args.overlap_seconds >= chunk_seconds:
        print(
            f"[ERROR] --overlap-seconds ({args.overlap_seconds}) は chunk_seconds ({chunk_seconds}) 未満を指定してください。",
            file=sys.stderr,
        )
        sys.exit(1)

    print(
        f"[2/4] 聴取用クリーン音声を生成中 (requested={args.profile}, applied={applied_profile}) -> {clean_path.name}"
    )
    build_clean_audio(ffmpeg_bin, input_path, clean_path, applied_profile, args.bitrate)
    clean_volume_info = analyze_volume(ffmpeg_bin, clean_path)

    duration = probe_info["duration_sec"]
    chunks_meta: list[dict[str, Any]] = []
    silences_count = 0

    if duration > chunk_seconds + 60:
        print(
            f"[3/4] 長尺音声 ({probe_info['duration_formatted']}) の無音区間を検出してチャンク分割中 (目標 {chunk_seconds}秒)..."
        )
        silences = detect_silences(ffmpeg_bin, clean_path)
        silences_count = len(silences)
        split_points = compute_split_points(duration, chunk_seconds, silences)
        chunks_meta = export_chunks(
            ffmpeg_bin,
            clean_path,
            out_dir / "chunks",
            split_points,
            args.overlap_seconds,
            args.bitrate,
        )
    else:
        print(f"[3/4] 単一チャンクで処理可能な長さ ({probe_info['duration_formatted']}) のため分割をスキップします。")
        chunks_meta = [
            {
                "index": 1,
                "file": str(clean_path.resolve()),
                "filename": clean_path.name,
                "actual_start_sec": 0.0,
                "actual_start_timestamp": "00:00",
                "logical_start_sec": 0.0,
                "logical_start_timestamp": "00:00",
                "end_sec": duration,
                "end_timestamp": format_timestamp(duration),
                "duration_sec": duration,
                "overlap_leading_sec": 0.0,
            }
        ]

    transcription_summary: dict[str, Any] | None = None
    if args.transcribe or args.transcribe_dry_run:
        anchors_dir = out_dir / "chunks"
        anchors_dir.mkdir(parents=True, exist_ok=True)
        mode_lbl = "DRY-RUN" if args.transcribe_dry_run else args.transcribe_model
        print(
            f"[3.5/4] {mode_lbl} 補助アンカーを生成中 (chunks={len(chunks_meta)}, glossary_terms={len(glossary_terms)})..."
        )
        anchor_files: list[str] = []
        for ch in chunks_meta:
            c_idx = int(ch["index"])
            c_path = Path(ch["file"])
            anchor_path = anchors_dir / f"chunk_{c_idx:03d}_anchor.json"
            if args.transcribe_dry_run:
                sample_payload = build_transcribe_request_payload(
                    b"DRY_RUN",
                    mime_type="audio/mpeg",
                    glossary_terms=glossary_terms,
                    diarization=float(ch["duration_sec"]) < 900.0,
                )
                anchor_obj: dict[str, Any] = {
                    "dry_run": True,
                    "authority_notice": "補助アンカー専用。話者プロファイル確定およびLv.1〜4ラベリングは必ず実音声聴取を正本とすること。",
                    "chunk_index": c_idx,
                    "model": args.transcribe_model,
                    "actual_start_sec": ch["actual_start_sec"],
                    "logical_start_sec": ch["logical_start_sec"],
                    "glossary_terms_count": len(glossary_terms),
                    "generation_config": sample_payload["generationConfig"],
                }
            else:
                tr_res = transcribe_chunk_with_retry(
                    c_path,
                    api_key=api_key,
                    model=args.transcribe_model,
                    glossary_terms=glossary_terms,
                    chunk_actual_start_sec=float(ch["actual_start_sec"]),
                    chunk_duration_sec=float(ch["duration_sec"]),
                )
                anchor_obj = {
                    "dry_run": False,
                    "authority_notice": "補助アンカー専用。話者プロファイル確定およびLv.1〜4ラベリングは必ず実音声聴取を正本とすること。",
                    "chunk_index": c_idx,
                    "model": args.transcribe_model,
                    "actual_start_sec": ch["actual_start_sec"],
                    "logical_start_sec": ch["logical_start_sec"],
                    "glossary_terms_count": len(glossary_terms),
                    **tr_res,
                }
            anchor_path.write_text(json.dumps(anchor_obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            ch["anchor_file"] = str(anchor_path.resolve())
            anchor_files.append(str(anchor_path.resolve()))

        transcription_summary = {
            "enabled": True,
            "dry_run": bool(args.transcribe_dry_run),
            "model": args.transcribe_model,
            "glossary_source": glossary_source,
            "glossary_terms_count": len(glossary_terms),
            "glossary_truncated": glossary_truncated,
            "anchor_files": anchor_files,
            "authority_notice": "補助アンカー専用。話者プロファイル確定およびLv.1〜4ラベリングは必ず実音声聴取を正本とすること。",
        }

    manifest = {
        "source_file": str(input_path),
        "source_filename": input_path.name,
        "requested_profile": args.profile,
        "recommended_profile": rec_profile,
        "recommended_reason": rec_reason,
        "profile": applied_profile,
        "filter_chain": FILTER_PROFILES[applied_profile],
        "chunk_seconds_used": chunk_seconds,
        "probe": probe_info,
        "source_volume": volume_info,
        "clean_full_file": str(clean_path.resolve()),
        "clean_volume": clean_volume_info,
        "silences_detected": silences_count,
        "chunk_count": len(chunks_meta),
        "chunks": chunks_meta,
    }
    if transcription_summary is not None:
        manifest["transcription_anchor"] = transcription_summary

    manifest_path = out_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"[4/4] 完了しました: {manifest_path}")
    print(f"  - 長さ: {probe_info['duration_formatted']} ({duration:.1f}秒)")
    print(f"  - 適用プロファイル: {applied_profile} (推奨: {rec_profile} / {rec_reason})")
    print(
        f"  - 音量変化: 平均 {volume_info['mean_volume_db']} dB -> {clean_volume_info['mean_volume_db']} dB"
    )
    print(f"  - チャンク数: {len(chunks_meta)} (目標長: {chunk_seconds}秒)")
    if volume_info["warnings"]:
        print("  - 診断メモ:")
        for w in volume_info["warnings"]:
            print(f"    * {w}")


if __name__ == "__main__":
    main()
