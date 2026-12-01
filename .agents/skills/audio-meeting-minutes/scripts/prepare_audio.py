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
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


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
