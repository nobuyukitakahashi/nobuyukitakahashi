# -*- coding: utf-8 -*-
"""ElevenLabs v4 Narration & 30s/36s CM Master Builder for A/B Comparison with Gemini 3.8 TTS (v4).

Strictly matches Gemini v4 CM script, cut windows, ZERO-atempo (1.00x) policy,
same 36s official BGM master (with vocal sound logo from ~27.70s),
same broadcast voice polish EQ/comp, same -9.0dB ducking curve, and same -16.5 LUFS target.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import wave
from pathlib import Path

import numpy as np

# Reuse API key resolver from elevenlabs_cli.py
CLI_DIR = Path(r"G:\マイドライブ\git\nobuyukitakahashi\.agents\skills\elevenlabs\scripts")
sys.path.insert(0, str(CLI_DIR))
from elevenlabs_cli import resolve_api_key, sanitize_text  # noqa: E402

WORK = Path(r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261225_iiden_home_cm30_elevenlabs_cmp")
AUDIO_DIR = WORK / "audio"
SEG_DIR = AUDIO_DIR / "segments"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)
SEG_DIR.mkdir(parents=True, exist_ok=True)

BGM_36S_MASTER = Path(
    r"G:\マイドライブ\git\antigravity\iiden.co.jp\outputs\2026-12-14_GoogleFlow_CM本編36s_前後カラーバー音楽付\audio\飯田まちづくり電力_CM用音楽_30s本編_前後3s無音付_36s_master.wav"
)
GEMINI_MASTER_36S = Path(
    r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_home_cm36_v2\v4_clay_narration\audio\master_mix_clay_36s_v4.wav"
)
GEMINI_NAR_36S = Path(
    r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_home_cm36_v2\v4_clay_narration\audio\narration_clay_36s_v4.wav"
)
GEMINI_REPORT_V4 = Path(
    r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_home_cm36_v2\v4_clay_narration\audio\audio_mix_report_v4.json"
)

SR = 48000
TOTAL_SEC = 36.0
TOTAL_SAMPLES = int(SR * TOTAL_SEC)

DEFAULT_VOICE_ID = "DpPUi15aFdxHd3pJG2EF"  # MIKI - Japanese Lady (bright, warm, expressive CM narrator)
DEFAULT_VOICE_NAME = "MIKI - Japanese Lady"
DEFAULT_MODEL_ID = "eleven_v4"

# Exact same 5 scenes as Gemini v4 (with ElevenLabs v4 audio tags matching excited/warm styles)
SCRIPT = [
    (1, "飯田まちづくり電力のシンプルプランは、基本料金ゼロ円！", "[excited] [happy] 飯田まちづくり電力のシンプルプランは、基本料金ゼロ円！"),
    (2, "金額は、使った分だけお支払い！", "[excited] 金額は、使った分だけお支払い！"),
    (3, "わかりやすい、ワンプライス、料金設定！", "[excited] わかりやすい、ワンプライス、料金設定！"),
    (4, "地域の電力会社で、電気代をみなおしてみませんか？", "[warmly] 地域の電力会社で、電気代をみなおしてみませんか？"),
    (5, "まずは、お気軽にごそうだんください！", "[warmly] [happy] まずは、お気軽にごそうだんください！"),
]

# Exact same cut windows as Gemini v4 (36s timeline: 0-3s color bar, 3-33s main 30s, 33-36s color bar)
CUT_WINDOWS = {
    1: (3.00, 8.00),   # 5.00s
    2: (8.00, 14.00),  # 6.00s
    3: (14.00, 19.00), # 5.00s
    4: (19.00, 24.00), # 5.00s
    5: (24.00, 27.58), # 3.58s -> ends cleanly before ~27.70s official vocal sound logo
}


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\nSTDERR:\n{p.stderr}")
    return p


def read_wav_float(path: Path) -> np.ndarray:
    tmp = path.with_suffix(".tmp48.wav")
    run(["ffmpeg", "-y", "-i", str(path), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(tmp)])
    with wave.open(str(tmp), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    tmp.unlink(missing_ok=True)
    return (np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0).reshape(-1, 2)


def write_wav_24bit(path: Path, stereo: np.ndarray) -> None:
    clipped = np.clip(stereo, -0.9999, 0.9999).astype(np.float32)
    tmp_raw = path.with_suffix(".f32.raw")
    clipped.tofile(tmp_raw)
    run([
        "ffmpeg", "-y",
        "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(tmp_raw),
        "-c:a", "pcm_s24le", str(path),
    ])
    tmp_raw.unlink(missing_ok=True)


def call_elevenlabs_tts(
    text: str,
    voice_id: str,
    model_id: str,
    out_path: Path,
    api_key: str,
    output_format: str = "mp3_44100_128",
    previous_text: str | None = None,
    next_text: str | None = None,
    seed: int | None = None,
) -> dict:
    payload: dict = {
        "text": text,
        "model_id": model_id,
        "language_code": "ja",
    }
    if previous_text:
        payload["previous_text"] = previous_text
    if next_text:
        payload["next_text"] = next_text
    if seed is not None:
        payload["seed"] = seed

    qs = urllib.parse.urlencode({"output_format": output_format})
    url = f"https://api.elevenlabs.io/v1/text-to-speech/{urllib.parse.quote(voice_id, safe='')}?{qs}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Accept": "audio/mpeg",
            "xi-api-key": api_key,
            "User-Agent": "Antigravity-ElevenLabs-CM30/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            audio_bytes = resp.read()
            req_id = resp.headers.get("request-id") or ""
            char_cost = resp.headers.get("character-cost") or ""
    except urllib.error.HTTPError as exc:
        body = sanitize_text(exc.read().decode("utf-8", errors="replace"), [api_key])
        raise RuntimeError(f"ElevenLabs HTTP {exc.code} {exc.reason}: {body}") from None

    out_path.write_bytes(audio_bytes)
    return {
        "output_path": str(out_path),
        "bytes": len(audio_bytes),
        "request_id": req_id,
        "character_cost": char_cost,
        "output_format": output_format,
    }


def trim_silence(arr: np.ndarray, pad_pre_s: float = 0.030, pad_post_s: float = 0.060) -> np.ndarray:
    mono = np.mean(np.abs(arr), axis=1)
    hop = int(0.005 * SR)
    win = int(0.020 * SR)
    n_frames = max(1, (len(mono) - win) // hop)
    rms = np.array([np.sqrt(np.mean(mono[i * hop : i * hop + win] ** 2)) for i in range(n_frames)])
    peak_rms = float(np.max(rms)) if len(rms) else 0.0
    thresh = max(peak_rms * 0.030, 0.003)
    idx = np.where(rms > thresh)[0]
    if len(idx) == 0:
        return arr
    sa = max(0, int(idx[0] * hop - pad_pre_s * SR))
    sb = min(len(arr), int(idx[-1] * hop + win + pad_post_s * SR))
    return arr[sa:sb].copy()


def generate_oneshot_or_per_cut(
    mode: str,
    voice_id: str,
    model_id: str,
    api_key: str,
    force: bool,
    seed: int | None,
    force_cuts: set[int] | None = None,
) -> tuple[dict[int, Path], list[dict]]:
    """Generate audio in either 'per_cut' (with previous/next_text context for consistent timbre
    & exact zero-mis-split per cut) or 'oneshot' mode."""
    meta_log = []
    cut_raw_paths: dict[int, Path] = {}
    force_cuts = force_cuts or set()

    if mode == "per_cut":
        for i, (cut_id, plain_txt, tagged_txt) in enumerate(SCRIPT):
            out_mp3 = SEG_DIR / f"raw_s{cut_id:02d}.mp3"
            prev_txt = SCRIPT[i - 1][1] if i > 0 else None
            next_txt = SCRIPT[i + 1][1] if i < len(SCRIPT) - 1 else None
            need_gen = force or (cut_id in force_cuts) or (not out_mp3.exists()) or (out_mp3.stat().st_size <= 4000)
            if not need_gen:
                print(f"[SKIP existing] {out_mp3.name}", flush=True)
                meta_log.append({"cut": cut_id, "skipped": True, "path": str(out_mp3)})
            else:
                print(f"[TTS] Cut {cut_id:02d} ({model_id} / {voice_id}): {tagged_txt}", flush=True)
                info = call_elevenlabs_tts(
                    text=tagged_txt,
                    voice_id=voice_id,
                    model_id=model_id,
                    out_path=out_mp3,
                    api_key=api_key,
                    output_format="mp3_44100_128",
                    previous_text=prev_txt,
                    next_text=next_txt,
                    seed=seed,
                )
                info["cut"] = cut_id
                info["text"] = plain_txt
                info["tagged_text"] = tagged_txt
                meta_log.append(info)
            cut_raw_paths[cut_id] = out_mp3
        return cut_raw_paths, meta_log

    raise ValueError(f"Unsupported mode: {mode}")


def polish_audio(in_path: Path, out_wav: Path) -> np.ndarray:
    """Apply the EXACT SAME broadcast voice polish EQ & compressor as Gemini v4."""
    af = (
        "highpass=f=95,"
        "equalizer=f=280:width_type=o:width=1.2:g=-1.2,"
        "equalizer=f=3400:width_type=o:width=1.2:g=2.0,"
        "acompressor=threshold=-20dB:ratio=2.6:attack=8:release=80:makeup=2"
    )
    run(["ffmpeg", "-y", "-i", str(in_path), "-af", af, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", str(out_wav)])
    return read_wav_float(out_wav)


def measure_ebur128(path: Path, trim_main30: bool = False) -> dict:
    af = "atrim=start=3.0:end=33.0,ebur128=peak=true" if trim_main30 else "ebur128=peak=true"
    p = run(["ffmpeg", "-i", str(path), "-af", af, "-f", "null", "-"])
    meta: dict[str, float] = {}
    for line in p.stderr.splitlines():
        s = line.strip()
        if s.startswith("I:") and "LUFS" in s:
            try:
                meta["integrated_lufs"] = float(s.split()[1])
            except Exception:
                pass
        elif s.startswith("Peak:") and "dBFS" in s:
            try:
                meta["true_peak_dbfs"] = float(s.split()[1])
            except Exception:
                pass
        elif s.startswith("LRA:") and "LU" in s:
            try:
                meta["lra_lu"] = float(s.split()[1])
            except Exception:
                pass
    return meta


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--voice-id", default=DEFAULT_VOICE_ID)
    parser.add_argument("--voice-name", default=DEFAULT_VOICE_NAME)
    parser.add_argument("--model-id", default=DEFAULT_MODEL_ID)
    parser.add_argument("--seed", type=int, default=20261225)
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--force-cut", type=int, action="append", default=[], help="Force regenerate specific cut(s)")
    parser.add_argument("--only-generate", action="store_true", help="Stop after generating & saving cut WAVs for listening check")
    args = parser.parse_args()

    api_key, key_src = resolve_api_key()
    if not api_key:
        raise RuntimeError("ELEVENLABS_API_KEY not found.")
    print(f"[Auth] API key loaded from {key_src}", flush=True)

    cut_raw_paths, tts_meta = generate_oneshot_or_per_cut(
        mode="per_cut",
        voice_id=args.voice_id,
        model_id=args.model_id,
        api_key=api_key,
        force=args.force,
        seed=args.seed,
        force_cuts=set(args.force_cut),
    )

    by_cut: dict[int, tuple[str, np.ndarray]] = {}
    for cut_id, plain_txt, _ in SCRIPT:
        clean_wav = SEG_DIR / f"clean_s{cut_id:02d}.wav"
        arr = polish_audio(cut_raw_paths[cut_id], clean_wav)
        seg = trim_silence(arr, pad_pre_s=0.030, pad_post_s=0.060)
        fi = min(int(0.008 * SR), len(seg) // 4)
        if fi > 1:
            ramp = np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
            seg[:fi] *= ramp
            seg[-fi:] *= ramp[::-1]
        rms = float(np.sqrt(np.mean(seg ** 2))) + 1e-9
        target_rms = 10 ** (-17.5 / 20.0)
        gain = max(0.75, min(1.55, target_rms / rms))
        seg *= gain
        pk = float(np.max(np.abs(seg)))
        if pk > 0.80:
            seg *= (0.80 / pk)
        seg_wav = SEG_DIR / f"seg_s{cut_id:02d}.wav"
        write_wav_24bit(seg_wav, seg)
        dur_s = len(seg) / SR
        w_start, w_end = CUT_WINDOWS[cut_id]
        print(f"  Cut {cut_id:02d}: dur={dur_s:.3f}s (window={w_end - w_start:.2f}s) | {plain_txt}", flush=True)
        by_cut[cut_id] = (plain_txt, seg)

    if args.only_generate:
        print("[only-generate] Done saving segments for listening audit.", flush=True)
        return 0

    bgm = read_wav_float(BGM_36S_MASTER)
    nar = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float32)
    speech_mask = np.zeros(TOTAL_SAMPLES, dtype=np.float32)
    placements = []
    overflows = []

    for cut_id in range(1, 6):
        c_start, c_end = CUT_WINDOWS[cut_id]
        c_dur = c_end - c_start
        txt, a = by_cut[cut_id]
        total_speech = len(a) / SR
        lead = 0.25 if cut_id != 5 else 0.16
        tail_margin = 0.10 if cut_id != 5 else 0.06
        avail = c_dur - lead - tail_margin
        if total_speech > avail:
            lead = 0.05
            tail_margin = 0.03
            avail = c_dur - lead - tail_margin
            if total_speech > avail:
                overflows.append((cut_id, total_speech, c_dur))
        extra = max(0.0, avail - total_speech)
        cursor = c_start + lead + min(0.28, extra * 0.30)

        s0 = int(round(cursor * SR))
        s1 = min(TOTAL_SAMPLES, s0 + len(a))
        n = s1 - s0
        nar[s0:s1] += a[:n]
        m0 = max(int(3.0 * SR), s0 - int(0.14 * SR))
        m1 = min(int(27.58 * SR), s1 + int(0.20 * SR))
        if m1 > m0:
            speech_mask[m0:m1] = 1.0
        dur_s = n / SR
        placements.append({
            "cut": cut_id,
            "window": [c_start, c_end],
            "lines": [
                {
                    "speaker": args.voice_name,
                    "text": txt,
                    "start_s": round(cursor, 3),
                    "end_s": round(cursor + dur_s, 3),
                    "dur_s": round(dur_s, 3),
                    "window_remaining_s": round(c_end - (cursor + dur_s), 3),
                    "tempo_applied": 1.0,
                }
            ],
        })

    if overflows:
        msg = "; ".join(f"Cut {cid}: {sp:.3f}s > window {wd:.2f}s" for cid, sp, wd in overflows)
        raise RuntimeError(f"Natural speech exceeds cut window(s) (ZERO atempo policy): {msg}")

    # EXACT SAME ducking & gain mix as Gemini v4
    win = int(0.18 * SR)
    smooth_env = np.clip(np.convolve(speech_mask, np.ones(win, dtype=np.float32) / win, mode="same"), 0.0, 1.0)
    bgm_gain_duck = 10 ** (-9.0 / 20.0)
    duck_curve = 1.0 * (1.0 - smooth_env) + bgm_gain_duck * smooth_env

    bgm_aligned = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float32)
    m_len = min(len(bgm), TOTAL_SAMPLES)
    bgm_aligned[:m_len] = bgm[:m_len]

    nar_gain = 10 ** (1.5 / 20.0)
    mix = bgm_aligned * duck_curve[:, None] + nar * nar_gain

    s_head, s_tail = int(3.0 * SR), int(33.0 * SR)
    fe = int(0.03 * SR)
    ramp = np.linspace(0.0, 1.0, fe, dtype=np.float32)[:, None]
    mix[:s_head] = 0.0
    mix[s_tail:] = 0.0
    mix[s_head : s_head + fe] *= ramp
    mix[s_tail - fe : s_tail] *= ramp[::-1]

    nar_36s_wav = AUDIO_DIR / "narration_elevenlabs_36s.wav"
    raw_mix = AUDIO_DIR / "_raw_mix_elevenlabs_36s.wav"
    final_36s_wav = AUDIO_DIR / "飯田まちづくり電力_CM36秒_ElevenLabs版_放送用完パケ音源_48k24b.wav"
    write_wav_24bit(nar_36s_wav, nar)
    write_wav_24bit(raw_mix, mix)

    # Loudness normalize main 30s to -16.5 LUFS (exact same target as Gemini v4)
    eb_raw = measure_ebur128(raw_mix, trim_main30=True)
    meas_i = eb_raw.get("integrated_lufs", -18.0)
    adj_db = max(-6.0, min(6.0, -16.5 - meas_i))
    run([
        "ffmpeg", "-y", "-i", str(raw_mix),
        "-af", f"volume={adj_db:.2f}dB,alimiter=limit=-1.2dB:attack=5:release=60:level=disabled",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", str(final_36s_wav),
    ])
    fin_arr = read_wav_float(final_36s_wav)[:TOTAL_SAMPLES]
    fin_arr[:s_head] = 0.0
    fin_arr[s_tail:] = 0.0
    write_wav_24bit(final_36s_wav, fin_arr)
    raw_mix.unlink(missing_ok=True)

    # Export 30.0s Main Masters (WAV 48k24b & MP3 320kbps)
    final_30s_wav = AUDIO_DIR / "飯田まちづくり電力_CM30秒_ElevenLabs版_完パケ音源_NA音楽入り_48k24b.wav"
    final_30s_mp3 = AUDIO_DIR / "飯田まちづくり電力_CM30秒_ElevenLabs版_完パケ音源_NA音楽入り_試聴用.mp3"
    nar_30s_wav = AUDIO_DIR / "飯田まちづくり電力_CM30秒_ElevenLabs版_ナレーション単体_48k24b.wav"
    nar_30s_mp3 = AUDIO_DIR / "飯田まちづくり電力_CM30秒_ElevenLabs版_ナレーション単体_試聴用.mp3"

    run(["ffmpeg", "-y", "-ss", "3.0", "-t", "30.0", "-i", str(final_36s_wav), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", str(final_30s_wav)])
    run(["ffmpeg", "-y", "-i", str(final_30s_wav), "-ar", str(SR), "-ac", "2", "-c:a", "libmp3lame", "-b:a", "320k", str(final_30s_mp3)])
    run(["ffmpeg", "-y", "-ss", "3.0", "-t", "30.0", "-i", str(nar_36s_wav), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", str(nar_30s_wav)])
    run(["ffmpeg", "-y", "-i", str(nar_30s_wav), "-ar", str(SR), "-ac", "2", "-c:a", "libmp3lame", "-b:a", "320k", str(nar_30s_mp3)])

    # Export Gemini 30s narration-only MP3 & A/B Back-to-Back comparison MP3s (non-destructive copies in draft dir)
    gem_30s_wav = AUDIO_DIR / "_tmp_gemini_30s.wav"
    gem_nar_30s_wav = AUDIO_DIR / "_tmp_gemini_nar_30s.wav"
    gem_nar_30s_mp3 = AUDIO_DIR / "比較参照_Gemini版_CM30秒_ナレーション単体_試聴用.mp3"
    run(["ffmpeg", "-y", "-ss", "3.0", "-t", "30.0", "-i", str(GEMINI_MASTER_36S), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", str(gem_30s_wav)])
    run(["ffmpeg", "-y", "-ss", "3.0", "-t", "30.0", "-i", str(GEMINI_NAR_36S), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", str(gem_nar_30s_wav)])
    run(["ffmpeg", "-y", "-i", str(gem_nar_30s_wav), "-ar", str(SR), "-ac", "2", "-c:a", "libmp3lame", "-b:a", "320k", str(gem_nar_30s_mp3)])

    # A/B Full CM comparison (0-30s Gemini -> 1.5s silence -> 31.5-61.5s ElevenLabs)
    ab_mix_mp3 = AUDIO_DIR / "AB聴き比べ_Gemini版_vs_ElevenLabs版_CM30秒完パケ.mp3"
    run([
        "ffmpeg", "-y",
        "-i", str(gem_30s_wav),
        "-f", "lavfi", "-t", "1.5", "-i", "anullsrc=r=48000:cl=stereo",
        "-i", str(final_30s_wav),
        "-filter_complex", "[0:a][1:a][2:a]concat=n=3:v=0:a=1[out]",
        "-map", "[out]", "-ar", str(SR), "-ac", "2", "-c:a", "libmp3lame", "-b:a", "320k",
        str(ab_mix_mp3),
    ])

    # A/B Cut-by-Cut narration comparison (Cut 1 Gemini -> 0.5s -> Cut 1 ElevenLabs -> 1.0s -> ...)
    gem_seg_dir = GEMINI_MASTER_36S.parent / "segments"
    concat_inputs = []
    filter_parts = []
    idx_in = 0
    for cut_id in range(1, 6):
        g_seg = gem_seg_dir / f"seg_s{cut_id:02d}.wav"
        e_seg = SEG_DIR / f"seg_s{cut_id:02d}.wav"
        concat_inputs.extend(["-i", str(g_seg), "-f", "lavfi", "-t", "0.5", "-i", "anullsrc=r=48000:cl=stereo", "-i", str(e_seg)])
        filter_parts.extend([f"[{idx_in}:a]", f"[{idx_in+1}:a]", f"[{idx_in+2}:a]"])
        idx_in += 3
        if cut_id < 5:
            concat_inputs.extend(["-f", "lavfi", "-t", "1.0", "-i", "anullsrc=r=48000:cl=stereo"])
            filter_parts.append(f"[{idx_in}:a]")
            idx_in += 1
    ab_cuts_mp3 = AUDIO_DIR / "AB聴き比べ_カット別交互再生_Gemini_then_ElevenLabs.mp3"
    run([
        "ffmpeg", "-y",
        *concat_inputs,
        "-filter_complex", "".join(filter_parts) + f"concat=n={idx_in}:v=0:a=1[out]",
        "-map", "[out]", "-ar", str(SR), "-ac", "2", "-c:a", "libmp3lame", "-b:a", "320k",
        str(ab_cuts_mp3),
    ])

    gem_30s_wav.unlink(missing_ok=True)
    gem_nar_30s_wav.unlink(missing_ok=True)

    # Measure final metrics
    eb_36 = measure_ebur128(final_36s_wav, trim_main30=False)
    eb_30 = measure_ebur128(final_30s_wav, trim_main30=False)
    gem_eb_36 = measure_ebur128(GEMINI_MASTER_36S, trim_main30=False)
    gem_eb_30 = measure_ebur128(GEMINI_MASTER_36S, trim_main30=True)

    # Verify head/tail digital silence on 36s master
    fin_check = read_wav_float(final_36s_wav)
    head_pk = float(np.max(np.abs(fin_check[: int(2.98 * SR)])))
    tail_pk = float(np.max(np.abs(fin_check[int(33.02 * SR) :])))

    gem_rep = json.loads(GEMINI_REPORT_V4.read_text(encoding="utf-8"))
    report = {
        "engine": "ElevenLabs REST API v1",
        "model_id": args.model_id,
        "voice_id": args.voice_id,
        "voice_name": args.voice_name,
        "seed": args.seed,
        "tts_meta": tts_meta,
        "outputs": {
            "master_30s_wav": str(final_30s_wav),
            "master_30s_mp3": str(final_30s_mp3),
            "master_36s_wav": str(final_36s_wav),
            "narration_30s_wav": str(nar_30s_wav),
            "narration_30s_mp3": str(nar_30s_mp3),
            "ab_full_cm_mp3": str(ab_mix_mp3),
            "ab_cut_by_cut_mp3": str(ab_cuts_mp3),
            "gemini_narration_30s_mp3": str(gem_nar_30s_mp3),
        },
        "metrics": {
            "elevenlabs_36s": eb_36,
            "elevenlabs_30s": eb_30,
            "gemini_36s": gem_eb_36,
            "gemini_30s": gem_eb_30,
            "head_0_to_2_98s_max_abs": head_pk,
            "tail_33_02_to_36s_max_abs": tail_pk,
            "adj_db_applied": round(adj_db, 2),
        },
        "placements": placements,
        "gemini_placements": gem_rep.get("placements", []),
    }
    rep_path = AUDIO_DIR / "comparison_report.json"
    rep_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n=== DONE ===", flush=True)
    print(json.dumps(report["metrics"], ensure_ascii=False, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
