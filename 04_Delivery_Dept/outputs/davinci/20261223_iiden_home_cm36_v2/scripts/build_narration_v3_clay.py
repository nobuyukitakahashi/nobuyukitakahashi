# -*- coding: utf-8 -*-
"""Step 4a: Unified Single-Session Multi-Speaker Narration Generator (v3 Clay Spec)
Matches the exact swapped cut order & handwritten storyboard texts:
  - Scene 01 (03.00-08.00 / 5.0s): Daughter 'わぁ、ゼロ！' + Mom '基本料金、ゼロ円。' (matches A04 基本料金0円)
  - Scene 02 (08.00-14.00 / 6.0s): Mom '使った分だけ、お支払い。' (SWAPPED Raw Cut 03, matches A05)
  - Scene 03 (14.00-19.00 / 5.0s): Mom 'ワンプライス料金設定！' (SWAPPED Raw Cut 02, matches A06)
  - Scene 04 (19.00-24.00 / 5.0s): Music only (breathing room with aerial town + A01/A02)
  - Scene 05 (24.00-27.55 / 3.55s): Mom '検針票をお手元に、ご相談ください。' (matches new A03-style CTA)
  - Scene 06 (28.00-33.00 / 5.0s): Official vocal sound logo in unchanged 36s master BGM
Strict 1.00x natural speed (ZERO atempo), unified single Gemini 3.8 Flash TTS session (Mom=Kore, Daughter=Leda).
"""
from __future__ import annotations

import base64
import json
import os
import subprocess
import wave
from pathlib import Path

import numpy as np
from google import genai

WORK = Path(r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_home_cm36_v2")
AUDIO_DIR = WORK / "v3_clay_spec" / "audio"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)

BGM_36S_MASTER = Path(
    r"G:\マイドライブ\git\antigravity\iiden.co.jp\outputs\2026-12-14_GoogleFlow_CM本編36s_前後カラーバー音楽付\audio\飯田まちづくり電力_CM用音楽_30s本編_前後3s無音付_36s_master.wav"
)

SR = 48000
TOTAL_SEC = 36.0
TOTAL_SAMPLES = int(SR * TOTAL_SEC)

STYLE_UNIFIED = (
    "温かく親しみやすい日本の30秒テレビCMの親子掛け合い。"
    "最初から最後まで完全に一定の自然な話速・一定の声質・一定の明るさで、ハキハキと聞き取りやすく。"
    "早口になりすぎず、セリフとセリフの間ははっきり一拍あけること。"
)

CLAY_V3_SCRIPT = [
    (1, "Daughter", "わぁ、ゼロ！"),
    (1, "Mom", "基本料金、ゼロ円。"),
    (2, "Mom", "使った分だけ、お支払い。"),
    (3, "Mom", "ワンプライス料金設定！"),
    (5, "Mom", "検針票をお手元に、ご相談ください。"),
]

# Swapped order windows: 5s + 6s + 5s + 5s + 4s + 5s = 30.000s (inside 3.00..33.00s)
CUT_WINDOWS = {
    1: (3.00, 8.00),   # 5.00s (Raw Cut 01)
    2: (8.00, 14.00),  # 6.00s (Raw Cut 03 - SWAPPED)
    3: (14.00, 19.00), # 5.00s (Raw Cut 02 - SWAPPED)
    4: (19.00, 24.00), # 5.00s (Raw Cut 04)
    5: (24.00, 27.58), # 3.58s -> ends cleanly before 27.70s official vocal sound logo!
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


def generate_multispeaker_oneshot(script: list[tuple[int, str, str]]) -> Path:
    out_raw = AUDIO_DIR / "oneshot_clay_v3_raw.wav"
    if out_raw.exists() and out_raw.stat().st_size > 20000:
        print(f"[SKIP existing] {out_raw.name}")
        return out_raw

    client = genai.Client(
        api_key=os.environ["GEMINI_API_KEY"],
        http_options={"api_version": "v1beta"},
    )
    content = []
    for _, spk, txt in script:
        content.append({
            "type": "text",
            "text": txt,
            "annotations": [
                {
                    "type": "speech_metadata",
                    "speaker": spk,
                    "style": STYLE_UNIFIED,
                }
            ],
        })

    print(f"[TTS ONE-SHOT] Generating clay_v3 ({len(script)} turns in 1 session)...", flush=True)
    inter = client.interactions.create(
        model="gemini-3.8-flash-tts",
        input=[{"type": "user_input", "content": content}],
        response_format={"type": "audio"},
        generation_config={
            "speech_config": [
                {"voice": "Kore", "speaker": "Mom"},
                {"voice": "Leda", "speaker": "Daughter"},
            ]
        },
    )
    aud = getattr(inter, "output_audio", None)
    if not aud or not getattr(aud, "data", None):
        raise RuntimeError("No audio returned from Gemini TTS")
    out_raw.write_bytes(base64.b64decode(aud.data))
    print(f"[TTS ONE-SHOT] Saved {out_raw.name} ({out_raw.stat().st_size} bytes)", flush=True)
    return out_raw


def find_utterance_segments(arr: np.ndarray, expected_n: int) -> list[tuple[int, int]]:
    mono = np.mean(np.abs(arr), axis=1)
    hop = int(0.010 * SR)
    win = int(0.025 * SR)
    n_frames = max(1, (len(mono) - win) // hop)
    rms = np.array([np.sqrt(np.mean(mono[i * hop : i * hop + win] ** 2)) for i in range(n_frames)])
    peak_rms = float(np.max(rms)) if len(rms) else 0.0
    thresh = max(peak_rms * 0.035, 0.004)
    active = rms > thresh

    runs: list[tuple[int, int]] = []
    in_run = False
    s0 = 0
    for i, a in enumerate(active):
        if a and not in_run:
            in_run = True
            s0 = i
        elif not a and in_run:
            in_run = False
            runs.append((s0, i))
    if in_run:
        runs.append((s0, len(active)))

    runs = [(a, b) for a, b in runs if (b - a) >= 8]

    while len(runs) > expected_n:
        gaps = [(runs[i + 1][0] - runs[i][1], i) for i in range(len(runs) - 1)]
        gaps.sort()
        _, merge_idx = gaps[0]
        runs[merge_idx] = (runs[merge_idx][0], runs[merge_idx + 1][1])
        runs.pop(merge_idx + 1)

    print(f"  Detected {len(runs)} utterances (expected {expected_n}):")
    out_segs = []
    pad_pre = int(0.035 * SR)
    pad_post = int(0.075 * SR)
    for idx, (fa, fb) in enumerate(runs):
        sa = max(0, fa * hop - pad_pre)
        sb = min(len(arr), fb * hop + win + pad_post)
        print(f"    [{idx+1}] {sa/SR:6.3f}s .. {sb/SR:6.3f}s (dur={(sb-sa)/SR:.3f}s)")
        out_segs.append((sa, sb))
    return out_segs


def polish_oneshot(raw_wav: Path) -> np.ndarray:
    clean_wav = AUDIO_DIR / "oneshot_clay_v3_clean.wav"
    af = (
        "highpass=f=95,"
        "equalizer=f=280:width_type=o:width=1.2:g=-1.2,"
        "equalizer=f=3400:width_type=o:width=1.2:g=2.0,"
        "acompressor=threshold=-20dB:ratio=2.6:attack=8:release=80:makeup=2"
    )
    run(["ffmpeg", "-y", "-i", str(raw_wav), "-af", af, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", str(clean_wav)])
    return read_wav_float(clean_wav)


def main():
    bgm = read_wav_float(BGM_36S_MASTER)
    raw_wav = generate_multispeaker_oneshot(CLAY_V3_SCRIPT)
    full_arr = polish_oneshot(raw_wav)
    segs = find_utterance_segments(full_arr, len(CLAY_V3_SCRIPT))
    if len(segs) != len(CLAY_V3_SCRIPT):
        raise RuntimeError(f"Expected {len(CLAY_V3_SCRIPT)} segments, got {len(segs)}")

    by_cut: dict[int, list[tuple[str, str, np.ndarray]]] = {}
    for (cut_id, spk, txt), (sa, sb) in zip(CLAY_V3_SCRIPT, segs):
        seg = full_arr[sa:sb].copy()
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
        by_cut.setdefault(cut_id, []).append((spk, txt, seg))

    nar = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float32)
    speech_mask = np.zeros(TOTAL_SAMPLES, dtype=np.float32)
    placements = []

    for cut_id in range(1, 6):
        c_start, c_end = CUT_WINDOWS[cut_id]
        c_dur = c_end - c_start
        items = by_cut.get(cut_id, [])
        if not items:
            placements.append({"cut": cut_id, "window": [c_start, c_end], "lines": []})
            continue
        gap = 0.22 if len(items) > 1 else 0.0
        total_speech = sum(len(a) / SR for _, _, a in items) + gap * max(0, len(items) - 1)
        lead = 0.28 if cut_id != 5 else 0.18
        avail = c_dur - lead - 0.10
        if total_speech > avail:
            gap = 0.08 if len(items) > 1 else 0.0
            lead = 0.08
            total_speech = sum(len(a) / SR for _, _, a in items) + gap * max(0, len(items) - 1)
            if total_speech > (c_dur - lead - 0.03):
                raise RuntimeError(f"Cut {cut_id} speech ({total_speech:.3f}s) exceeds window ({c_dur:.2f}s)!")
        extra = max(0.0, (c_dur - lead - 0.10) - total_speech)
        cursor = c_start + lead + min(0.24, extra * 0.28)

        cut_log = []
        for idx, (spk, txt, a) in enumerate(items):
            s0 = int(round(cursor * SR))
            s1 = min(TOTAL_SAMPLES, s0 + len(a))
            n = s1 - s0
            nar[s0:s1] += a[:n]
            m0 = max(int(3.0 * SR), s0 - int(0.14 * SR))
            m1 = min(int(27.58 * SR), s1 + int(0.20 * SR))
            if m1 > m0:
                speech_mask[m0:m1] = 1.0
            dur_s = n / SR
            cut_log.append({
                "speaker": spk,
                "text": txt,
                "start_s": round(cursor, 3),
                "end_s": round(cursor + dur_s, 3),
                "dur_s": round(dur_s, 3),
                "tempo_applied": 1.0,
            })
            cursor += dur_s + (gap if idx < len(items) - 1 else 0.0)
        placements.append({"cut": cut_id, "window": [c_start, c_end], "lines": cut_log})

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

    nar_path = AUDIO_DIR / "narration_clay_36s_v3.wav"
    raw_mix = AUDIO_DIR / "_raw_mix_clay_36s_v3.wav"
    final_mix = AUDIO_DIR / "master_mix_clay_36s_v3.wav"
    write_wav_24bit(nar_path, nar)
    write_wav_24bit(raw_mix, mix)

    p_eb = run(["ffmpeg", "-i", str(raw_mix), "-af", "atrim=start=3.0:end=33.0,ebur128=peak=true", "-f", "null", "-"])
    meas_i = -18.0
    for line in p_eb.stderr.splitlines():
        s = line.strip()
        if s.startswith("I:") and "LUFS" in s:
            try:
                meas_i = float(s.split()[1])
            except Exception:
                pass
    adj_db = max(-6.0, min(6.0, -16.5 - meas_i))
    run([
        "ffmpeg", "-y", "-i", str(raw_mix),
        "-af", f"volume={adj_db:.2f}dB,alimiter=limit=-1.2dB:attack=5:release=60:level=disabled",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", str(final_mix),
    ])
    fin_arr = read_wav_float(final_mix)[:TOTAL_SAMPLES]
    fin_arr[:s_head] = 0.0
    fin_arr[s_tail:] = 0.0
    write_wav_24bit(final_mix, fin_arr)
    raw_mix.unlink(missing_ok=True)

    eb_fin = run(["ffmpeg", "-i", str(final_mix), "-af", "ebur128=peak=true", "-f", "null", "-"])
    eb_meta = {}
    for line in eb_fin.stderr.splitlines():
        s = line.strip()
        if s.startswith("I:") and "LUFS" in s:
            eb_meta["integrated_lufs_36s"] = float(s.split()[1])
        elif s.startswith("Peak:") and "dBFS" in s:
            eb_meta["true_peak_dbfs"] = float(s.split()[1])

    rep = {
        "variant": "clay_v3",
        "narration_stem": str(nar_path),
        "master_mix_wav": str(final_mix),
        "metrics": eb_meta,
        "placements": placements,
    }
    rep_p = AUDIO_DIR / "audio_mix_report_v3.json"
    rep_p.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[clay_v3] Final 36s mix ready: {final_mix.name} | {eb_meta}", flush=True)


if __name__ == "__main__":
    main()
