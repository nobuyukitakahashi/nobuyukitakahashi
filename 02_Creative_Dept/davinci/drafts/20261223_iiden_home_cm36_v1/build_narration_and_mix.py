# -*- coding: utf-8 -*-
"""Generate parent-child dialogue narration (Mom: Hinata / Daughter: Koharu)
using Gemini 3.8 Flash TTS via gemini_video.py, trim leading/trailing silence,
fit each cut strictly inside its time slot, build clean dialogue stems,
and duck the existing 36s Suno Pro BGM smoothly during speech.

Outputs (both Clay and Watercolor):
  - audio/lines/*.wav (individual trimmed TTS lines)
  - audio/narration_clay_36s.wav / narration_wc_36s.wav (isolated dialogue stem, 48kHz 24-bit stereo)
  - audio/master_mix_clay_36s.wav / master_mix_wc_36s.wav (ducked BGM + dialogue, -18 LUFS, 0-3s & 33-36s digital silence)
  - audio/audio_mix_report.json (exact timings, LUFS, true peak, head/tail silence metrics)
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

WORK = Path(r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_home_cm36_v1")
AUDIO_DIR = WORK / "audio"
LINES_DIR = AUDIO_DIR / "lines"
AUDIO_DIR.mkdir(parents=True, exist_ok=True)
LINES_DIR.mkdir(parents=True, exist_ok=True)

GV_SCRIPT = Path(r"G:\マイドライブ\git\nobuyukitakahashi\.agents\skills\gemini-video\scripts\gemini_video.py")
BGM_36S_MASTER = Path(r"G:\マイドライブ\git\antigravity\iiden.co.jp\outputs\2026-12-14_GoogleFlow_CM本編36s_前後カラーバー音楽付\audio\飯田まちづくり電力_CM用音楽_30s本編_前後3s無音付_36s_master.wav")

SR = 48000
TOTAL_SEC = 36.0
TOTAL_SAMPLES = int(SR * TOTAL_SEC)

MOM_VOICE = "Kore"
MOM_STYLE = "明るくハキハキしたテンポの良い日本の30秒テレビCMのお母さんナレーター。少し早口で歯切れよく、聞き取りやすく温かく"
KID_VOICE = "Leda"
KID_STYLE = "元気で可愛らしくハキハキした日本の6歳の女の子の声。テレビCM向けにテンポ良くコンパクトに、高めで弾むトーン"

# Individual lines to generate (v2 crisp TV-CM pacing; c3_*, c4_kid, c6_* already fit perfectly)
LINES = [
    # Cut 01 - Clay (5.0s -> 3.00..8.00)
    ("c1_clay_kid_v2", KID_VOICE, KID_STYLE, "わぁ、おっきなゼロ！"),
    ("c1_clay_mom_v2", MOM_VOICE, MOM_STYLE, "えっ、おうちの電気、基本料金ゼロ円！？"),
    # Cut 01 - Watercolor (5.0s -> 3.00..8.00)
    ("c1_wc_kid_v2", KID_VOICE, KID_STYLE, "ママ、どうしたの？"),
    ("c1_wc_mom_v2", MOM_VOICE, MOM_STYLE, "毎月の基本料金、見直したいなぁ。"),
    # Cut 02 - Common (5.0s -> 8.00..13.00)
    ("c2_mom_v2", MOM_VOICE, MOM_STYLE, "飯田まちづくり電力なら、基本料金ゼロ円！"),
    ("c2_kid_v2", KID_VOICE, KID_STYLE, "ゼロ円ってすごいね！"),
    # Cut 03 - Common (6.0s -> 13.00..19.00) [reused]
    ("c3_mom", MOM_VOICE, MOM_STYLE, "しかも、ずっと変わらないワンプライス！"),
    ("c3_kid", KID_VOICE, KID_STYLE, "使った分だけお支払いなんだね！"),
    # Cut 04 - Common (5.0s -> 19.00..24.00)
    ("c4_mom_v2", MOM_VOICE, MOM_STYLE, "切替費用ゼロ円、工事不要で品質そのまま！"),
    ("c4_kid", KID_VOICE, KID_STYLE, "安心だね！"),
    # Cut 05 - Common (4.0s -> 24.00..28.00)
    ("c5_mom_v2", MOM_VOICE, MOM_STYLE, "検針票で、無料料金シミュレーション！"),
    ("c5_kid_v2", KID_VOICE, KID_STYLE, "まずはお問い合わせしてね！"),
    # Cut 06 - Common (5.0s -> 28.00..33.00) [reused]
    ("c6_mom", MOM_VOICE, MOM_STYLE, "お申し込み・お問い合わせは、飯田まちづくり電力へ！"),
    ("c6_kid", KID_VOICE, KID_STYLE, "待ってるよ！"),
]

# Cut windows in 36s master timeline (Plan A):
# Cut 01-05 (3.00..27.50s): Parent-child dialogue over original CM master instrumental section
# Cut 06 (27.70..33.00s): ZERO narration overlay -> original official vocal sound logo shines at full clarity!
CLAY_TIMELINE = [
    (1, 3.0, 5.0, [("c1_clay_kid_v2", 0.12), ("c1_clay_mom_v2", 0.0)]),
    (2, 8.0, 5.0, [("c2_mom_v2", 0.10), ("c2_kid_v2", 0.0)]),
    (3, 13.0, 6.0, [("c3_mom", 0.14), ("c3_kid", 0.0)]),
    (4, 19.0, 5.0, [("c4_mom_v2", 0.10), ("c4_kid", 0.0)]),
    (5, 24.0, 3.55, [("c5_mom_v2", 0.08), ("c5_kid_v2", 0.0)]),  # Ends <= 27.49s cleanly before 27.70s vocal sound logo!
]

WC_TIMELINE = [
    (1, 3.0, 5.0, [("c1_wc_kid_v2", 0.12), ("c1_wc_mom_v2", 0.0)]),
    (2, 8.0, 5.0, [("c2_mom_v2", 0.10), ("c2_kid_v2", 0.0)]),
    (3, 13.0, 6.0, [("c3_mom", 0.14), ("c3_kid", 0.0)]),
    (4, 19.0, 5.0, [("c4_mom_v2", 0.10), ("c4_kid", 0.0)]),
    (5, 24.0, 3.55, [("c5_mom_v2", 0.08), ("c5_kid_v2", 0.0)]),  # Ends <= 27.49s cleanly before 27.70s vocal sound logo!
]


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\nSTDOUT:\n{p.stdout}\nSTDERR:\n{p.stderr}")
    return p


def read_wav_float(path: Path) -> tuple[np.ndarray, int]:
    """Decode any audio file via ffmpeg to 48kHz stereo float32 numpy array."""
    tmp = path.with_suffix(".tmp48k.wav")
    run(["ffmpeg", "-y", "-i", str(path), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(tmp)])
    with wave.open(str(tmp), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    tmp.unlink(missing_ok=True)
    arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    return arr.reshape(-1, 2), SR


def write_wav_24bit(path: Path, stereo: np.ndarray) -> None:
    """Write float32 [-1, 1] stereo array as 48kHz 24-bit PCM WAV via ffmpeg."""
    clipped = np.clip(stereo, -0.9999, 0.9999)
    i32 = (clipped * 2147483647.0).astype(np.int32)
    tmp_raw = path.with_suffix(".f32.raw")
    clipped.astype(np.float32).tofile(tmp_raw)
    run([
        "ffmpeg", "-y",
        "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", str(tmp_raw),
        "-c:a", "pcm_s24le", str(path)
    ])
    tmp_raw.unlink(missing_ok=True)


def generate_all_lines() -> None:
    for lid, voice, style, text in LINES:
        raw_wav = LINES_DIR / f"{lid}_raw.wav"
        txt_p = LINES_DIR / f"{lid}.txt"
        txt_p.write_text(text, encoding="utf-8")
        if raw_wav.exists() and raw_wav.stat().st_size > 10000:
            print(f"[SKIP existing] {raw_wav.name}")
            continue
        print(f"[TTS] {lid} ({voice}): {text}")
        run([
            sys.executable, str(GV_SCRIPT), "tts",
            "--text-file", str(txt_p),
            "--voice", voice,
            "--style", style,
            "-o", str(raw_wav),
        ])


def clean_and_trim_line(lid: str, is_kid: bool) -> np.ndarray:
    """Apply clean broadcast voice EQ/highpass, slight brightness for kid voice,
    trim leading/trailing silence, and normalize speech RMS consistently."""
    raw_wav = LINES_DIR / f"{lid}_raw.wav"
    proc_wav = LINES_DIR / f"{lid}_clean.wav"

    # Subtle voice polish: highpass 85Hz, warm presence boost at 3.2kHz, gentle de-harsh,
    # and for kid voice a very gentle +1.0 semitone formant-friendly lift only if needed?
    # Keep natural pitch from Leda so there's zero robotic artifact! Just subtle airy clarity.
    af = (
        "highpass=f=90,"
        "equalizer=f=280:width_type=o:width=1.2:g=-1.5,"
        "equalizer=f=3200:width_type=o:width=1.2:g=2.0,"
        "acompressor=threshold=-20dB:ratio=2.8:attack=8:release=80:makeup=2"
    )
    if is_kid:
        af = (
            "highpass=f=120,"
            "equalizer=f=3800:width_type=o:width=1.2:g=2.5,"
            "acompressor=threshold=-20dB:ratio=2.6:attack=8:release=80:makeup=2"
        )
    run(["ffmpeg", "-y", "-i", str(raw_wav), "-af", af, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", str(proc_wav)])
    arr, _ = read_wav_float(proc_wav)

    # Energy-based silence trim
    mono = np.mean(np.abs(arr), axis=1)
    peak = float(np.max(mono)) if len(mono) else 0.0
    if peak < 1e-5:
        return arr
    thresh = max(peak * 0.025, 0.004)
    idx = np.where(mono > thresh)[0]
    if len(idx) == 0:
        return arr
    pad_pre = int(0.03 * SR)
    pad_post = int(0.07 * SR)
    s0 = max(0, int(idx[0]) - pad_pre)
    s1 = min(len(arr), int(idx[-1]) + pad_post)
    trimmed = arr[s0:s1].copy()

    # Smooth 8ms fade in/out to avoid any click
    fi = min(int(0.008 * SR), len(trimmed) // 4)
    if fi > 1:
        ramp = np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]
        trimmed[:fi] *= ramp
        trimmed[-fi:] *= ramp[::-1]

    # RMS normalize voice lines to consistent -17.5 dBFS active level
    rms = float(np.sqrt(np.mean(trimmed ** 2))) + 1e-9
    target_rms = 10 ** (-17.5 / 20.0)
    gain = min(target_rms / rms, 3.0)
    trimmed *= gain
    # Peak limit at -2.0 dBFS
    pk = float(np.max(np.abs(trimmed)))
    if pk > 0.79:
        trimmed *= (0.79 / pk)
    return trimmed


def time_stretch_array(arr: np.ndarray, tempo: float, tag: str) -> np.ndarray:
    """Use ffmpeg atempo for natural pitch-preserving speed adjustment when a cut needs minor tightening."""
    tmp_in = LINES_DIR / f"_tmp_in_{tag}.wav"
    tmp_out = LINES_DIR / f"_tmp_out_{tag}.wav"
    write_wav_24bit(tmp_in, arr)
    run(["ffmpeg", "-y", "-i", str(tmp_in), "-af", f"atempo={tempo:.4f}", "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", str(tmp_out)])
    res, _ = read_wav_float(tmp_out)
    tmp_in.unlink(missing_ok=True)
    tmp_out.unlink(missing_ok=True)
    return res


def assemble_variant(name: str, timeline: list, cleaned: dict[str, np.ndarray], bgm: np.ndarray) -> dict:
    nar = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float32)
    speech_mask = np.zeros(TOTAL_SAMPLES, dtype=np.float32)
    placements = []

    for cut_id, cut_start, cut_dur, items in timeline:
        # Leave 0.12s lead-in for tight cut 5 (3.55s window before 27.70s vocal sound logo)
        lead = 0.10 if cut_dur <= 4.0 else 0.22
        tail_margin = 0.08 if cut_dur <= 4.0 else 0.22
        avail = cut_dur - lead - tail_margin

        # Check total raw speech + gaps
        segs = [(lid, cleaned[lid], gap) for lid, gap in items]
        total_gaps = sum(g for _, _, g in segs[:-1])
        total_speech = sum(len(a) / SR for _, a, _ in segs)
        total_needed = total_speech + total_gaps

        tempo = 1.0
        if total_needed > avail:
            # Fit strictly inside cut window (never bleed into next cut or 27.70s sound logo!)
            req_tempo = (total_speech / max(0.5, avail - total_gaps)) * 1.02
            tempo = min(1.42, max(1.02, req_tempo))
            segs = [(lid, time_stretch_array(a, tempo, f"{name}_c{cut_id}_{lid}"), gap) for lid, a, gap in segs]
            total_speech = sum(len(a) / SR for _, a, _ in segs)
            total_needed = total_speech + total_gaps

        # Center slightly earlier in the cut so it feels responsive to visual cut-in
        extra = max(0.0, avail - total_needed)
        cursor = cut_start + lead + min(0.15, extra * 0.25)

        cut_log = []
        for idx_i, (lid, a, gap) in enumerate(segs):
            s0 = int(round(cursor * SR))
            s1 = min(TOTAL_SAMPLES, s0 + len(a))
            n = s1 - s0
            if n > 0:
                nar[s0:s1] += a[:n]
                # Mark speech envelope for smooth ducking (never hold ducking past 27.55s so official Cut 06 vocal logo plays at 100% clarity!)
                m0 = max(int(3.0 * SR), s0 - int(0.14 * SR))
                m1 = min(int(27.55 * SR), s1 + int(0.20 * SR))
                if m1 > m0:
                    speech_mask[m0:m1] = 1.0
            dur_s = n / SR
            end_s = cursor + dur_s
            assert end_s <= cut_start + cut_dur - 0.06, (
                f"[{name}] Cut {cut_id} line {lid} overflowed window: end={end_s:.3f}s > limit={cut_start+cut_dur-0.06:.3f}s"
            )
            cut_log.append({
                "line_id": lid,
                "start_s": round(cursor, 3),
                "end_s": round(end_s, 3),
                "dur_s": round(dur_s, 3),
                "tempo_applied": round(tempo, 3),
            })
            cursor += dur_s + (gap if idx_i < len(segs) - 1 else 0.0)
        placements.append({"cut": cut_id, "window": [cut_start, cut_start + cut_dur], "lines": cut_log})

    # Smooth ducking gain envelope via moving average (180ms attack/release feel)
    win = int(0.18 * SR)
    kernel = np.ones(win, dtype=np.float32) / win
    smooth_env = np.convolve(speech_mask, kernel, mode="same")
    smooth_env = np.clip(smooth_env, 0.0, 1.0)

    # BGM base level vs ducked level:
    # Original 36s CM master sits at 0.0 dB during un-ducked sections (including full official Cut 06 vocal sound logo!),
    # smoothly ducked by -9.0 dB during Cut 01-05 parent-child dialogue so both dialogue & sound logo shine!
    bgm_gain_idle = 1.0
    bgm_gain_duck = 10 ** (-9.0 / 20.0)
    duck_curve = bgm_gain_idle * (1.0 - smooth_env) + bgm_gain_duck * smooth_env

    # Pad/trim BGM to exact TOTAL_SAMPLES
    bgm_aligned = np.zeros((TOTAL_SAMPLES, 2), dtype=np.float32)
    m_len = min(len(bgm), TOTAL_SAMPLES)
    bgm_aligned[:m_len] = bgm[:m_len]

    # Voice boost +1.5 dB for clear broadcast intelligibility
    nar_gain = 10 ** (1.5 / 20.0)
    mix = bgm_aligned * duck_curve[:, None] + nar * nar_gain

    # Strictly enforce digital silence on Head (0.00-3.00s) and Tail (33.00-36.00s) colorbar zones
    s_head = int(3.0 * SR)
    s_tail = int(33.0 * SR)
    fade_edge = int(0.03 * SR)
    ramp = np.linspace(0.0, 1.0, fade_edge, dtype=np.float32)[:, None]
    mix[:s_head] = 0.0
    mix[s_tail:] = 0.0
    mix[s_head:s_head + fade_edge] *= ramp
    mix[s_tail - fade_edge:s_tail] *= ramp[::-1]

    nar_path = AUDIO_DIR / f"narration_{name}_36s.wav"
    raw_mix_path = AUDIO_DIR / f"_raw_mix_{name}_36s.wav"
    final_mix_path = AUDIO_DIR / f"master_mix_{name}_36s.wav"
    write_wav_24bit(nar_path, nar)
    write_wav_24bit(raw_mix_path, mix)

    # Normalize loudness on main 30s (3..33s) to -16.5 LUFS (gives ~-17.3 LUFS across 36s, True Peak <= -1.2 dBTP)
    # Measure integrated LUFS of the 30s main program first, then apply exact linear gain + transparent true-peak limiter
    p_eb = run([
        "ffmpeg", "-i", str(raw_mix_path),
        "-af", "atrim=start=3.0:end=33.0,ebur128=peak=true",
        "-f", "null", "-"
    ])
    meas_i = -18.0
    for line in p_eb.stderr.splitlines():
        s = line.strip()
        if s.startswith("I:") and "LUFS" in s:
            try:
                meas_i = float(s.split()[1])
            except Exception:
                pass
    target_main_lufs = -16.5  # yields ~-17.3 LUFS across 36s broadcast file (matches existing -17.8 LUFS reference!)
    adj_db = max(-6.0, min(6.0, target_main_lufs - meas_i))

    # Apply exact linear gain + gentle true peak limiter on main 30s, then re-zero head/tail strictly
    run([
        "ffmpeg", "-y", "-i", str(raw_mix_path),
        "-af", f"volume={adj_db:.2f}dB,alimiter=limit=-1.2dB:attack=5:release=60:level=disabled",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", str(final_mix_path)
    ])
    # Re-enforce exact 0.0 digital silence on head/tail after limiter
    fin_arr, _ = read_wav_float(final_mix_path)
    fin_arr = fin_arr[:TOTAL_SAMPLES]
    if len(fin_arr) < TOTAL_SAMPLES:
        pad = np.zeros((TOTAL_SAMPLES - len(fin_arr), 2), dtype=np.float32)
        fin_arr = np.vstack([fin_arr, pad])
    fin_arr[:s_head] = 0.0
    fin_arr[s_tail:] = 0.0
    write_wav_24bit(final_mix_path, fin_arr)
    raw_mix_path.unlink(missing_ok=True)

    # Measure final 36s ebur128 & silence metrics
    eb_fin = run(["ffmpeg", "-i", str(final_mix_path), "-af", "ebur128=peak=true", "-f", "null", "-"])
    eb_meta = {}
    for line in eb_fin.stderr.splitlines():
        s = line.strip()
        if s.startswith("I:") and "LUFS" in s:
            eb_meta["integrated_lufs_36s"] = float(s.split()[1])
        elif s.startswith("LRA:") and "LU" in s:
            eb_meta["lra_lu"] = float(s.split()[1])
        elif s.startswith("Peak:") and "dBFS" in s:
            eb_meta["true_peak_dbfs"] = float(s.split()[1])

    def peak_dbfs(a: np.ndarray) -> float:
        pk = float(np.max(np.abs(a))) if len(a) else 0.0
        return -180.0 if pk <= 1e-9 else round(20.0 * np.log10(pk), 2)

    eb_meta["head_0_2_98_peak_dbfs"] = peak_dbfs(fin_arr[:int(2.98 * SR)])
    eb_meta["tail_33_02_36_peak_dbfs"] = peak_dbfs(fin_arr[int(33.02 * SR):])
    eb_meta["main_30s_measured_before_gain_lufs"] = meas_i
    eb_meta["applied_gain_db"] = round(adj_db, 2)

    print(f"[{name}] Mix saved: {final_mix_path.name} -> {eb_meta}")
    return {
        "variant": name,
        "narration_stem": str(nar_path),
        "master_mix_wav": str(final_mix_path),
        "metrics": eb_meta,
        "placements": placements,
    }


def main():
    generate_all_lines()
    cleaned = {}
    for lid, voice, _, _ in LINES:
        cleaned[lid] = clean_and_trim_line(lid, is_kid=(voice == KID_VOICE))
        print(f"Cleaned {lid}: {len(cleaned[lid]) / SR:.3f}s")

    bgm, _ = read_wav_float(BGM_36S_MASTER)
    print(f"Loaded ORIGINAL 36s CM master audio (unchanged!): {len(bgm) / SR:.3f}s")

    rep = {
        "clay": assemble_variant("clay", CLAY_TIMELINE, cleaned, bgm),
        "wc": assemble_variant("wc", WC_TIMELINE, cleaned, bgm),
    }
    rep_path = AUDIO_DIR / "audio_mix_report.json"
    rep_path.write_text(json.dumps(rep, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Saved audio report:", rep_path)


if __name__ == "__main__":
    main()
