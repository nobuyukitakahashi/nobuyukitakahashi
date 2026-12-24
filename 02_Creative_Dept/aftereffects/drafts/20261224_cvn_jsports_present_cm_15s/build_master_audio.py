# -*- coding: utf-8 -*-
"""
Build 15.000s Master Audio (48kHz / 24-bit Stereo) for J SPORTS x cvn Present 15s CM.
STRICT RULES:
- Total length: 15.000s (720,000 samples @ 48kHz)
- ALL audio (BGM + Narration + SE) MUST finish cleanly BEFORE 14.000s (1 second before end!)
- Tail 14.000s..15.000s (last 1.000s = 48,000 samples): STRICT DIGITAL SILENCE (max abs == 0.0)
- Uses Lyria 4 high-speed sports promo BGM sped up slightly (1.06x -> ~136 BPM) for crisp J SPORTS speed feel
- Combines 4 subtractive Fenrir TTS narration cuts with auto-fit & sidechain ducking
- Adds 5 crisp broadcast SEs synced to 3D origami transitions (0.00s, 3.10s, 7.20s, 8.10s, 11.90s)
- Outputs:
  - masters/cm_master_audio_15s_48k24b.wav
  - masters/cm_master_audio_report.json
  - masters/cm_master_audio_audit_board.png
"""
import os
import re
import json
import subprocess
import numpy as np
from PIL import Image, ImageDraw

BASE_DIR = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\aftereffects\drafts\20261224_cvn_jsports_present_cm_15s"
AUDIO_DIR = os.path.join(BASE_DIR, "audio")
MASTERS_DIR = os.path.join(BASE_DIR, "masters")
TMP_DIR = os.path.join(MASTERS_DIR, "_tmp_ma")
os.makedirs(TMP_DIR, exist_ok=True)

BGM_SRC = os.path.join(MASTERS_DIR, "20261224_cvn_jsports_present_cm_15s_turn01_master_48k24b.wav")

SR = 48000
DUR = 15.0
AUDIO_END_S = 14.0  # Strict cutoff: 1 second before 15.0s end!
N_SAMPLES = int(SR * DUR)
N_ACTIVE = int(SR * AUDIO_END_S)


def run_cmd(cmd):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\nSTDERR:\n{p.stderr}")
    return p.stdout, p.stderr


def load_wav_float(path, channels=2):
    cmd = ["ffmpeg", "-y", "-i", path, "-ar", str(SR), "-ac", str(channels), "-f", "f32le", "-"]
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise RuntimeError(f"ffmpeg load failed for {path}: {p.stderr.decode('utf-8', 'ignore')}")
    arr = np.frombuffer(p.stdout, dtype=np.float32)
    if channels > 1:
        arr = arr.reshape(-1, channels)
    return arr


def save_wav_24bit(path, stereo_float):
    clipped = np.clip(stereo_float, -0.9999, 0.9999).astype(np.float32)
    cmd = ["ffmpeg", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_s24le", path]
    p = subprocess.run(cmd, input=clipped.tobytes(), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise RuntimeError(f"ffmpeg save failed: {p.stderr.decode('utf-8', 'ignore')}")


def save_mono_wav_float(path, mono_float):
    clipped = np.clip(mono_float, -0.9999, 0.9999).astype(np.float32)
    cmd = ["ffmpeg", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-", "-c:a", "pcm_s24le", path]
    p = subprocess.run(cmd, input=clipped.tobytes(), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise RuntimeError(f"ffmpeg save mono failed: {p.stderr.decode('utf-8', 'ignore')}")


def tighten_pauses_and_trim(mono, sr=SR, thresh=0.008, max_pause_s=0.09, min_pause_s=0.10, xfade_s=0.015):
    win = int(sr * 0.02)
    rms = np.sqrt(np.convolve(mono ** 2, np.ones(win) / win, mode="same"))
    active = np.where(rms > thresh)[0]
    if len(active) == 0:
        return mono
    pad = int(sr * 0.015)
    trimmed = mono[max(0, active[0] - pad):min(len(mono), active[-1] + pad)].copy()

    rms2 = np.sqrt(np.convolve(trimmed ** 2, np.ones(win) / win, mode="same"))
    silent = rms2 < thresh
    spans = []
    in_s = False
    s0 = 0
    for idx, val in enumerate(silent):
        if val and not in_s:
            in_s = True
            s0 = idx
        elif not val and in_s:
            in_s = False
            if (idx - s0) / sr >= min_pause_s:
                spans.append((s0, idx))
    if not spans:
        return trimmed

    xf = int(sr * xfade_s)
    keep_len = int(sr * max_pause_s)
    out_chunks = []
    cursor = 0
    for s0, s1 in spans:
        if (s1 - s0) <= keep_len:
            continue
        cut_start = s0 + keep_len // 2
        cut_end = s1 - (keep_len - keep_len // 2)
        if cut_end <= cut_start + xf:
            continue
        seg = trimmed[cursor:cut_start + xf].copy()
        if out_chunks:
            prev = out_chunks[-1]
            fo = np.linspace(1.0, 0.0, xf, dtype=np.float32)
            fi = np.linspace(0.0, 1.0, xf, dtype=np.float32)
            prev[-xf:] = prev[-xf:] * fo + seg[:xf] * fi
            out_chunks.append(seg[xf:])
        else:
            out_chunks.append(seg)
        cursor = cut_end - xf

    tail = trimmed[cursor:].copy()
    if out_chunks and len(tail) >= xf and len(out_chunks[-1]) >= xf:
        prev = out_chunks[-1]
        fo = np.linspace(1.0, 0.0, xf, dtype=np.float32)
        fi = np.linspace(0.0, 1.0, xf, dtype=np.float32)
        prev[-xf:] = prev[-xf:] * fo + tail[:xf] * fi
        out_chunks.append(tail[xf:])
    else:
        out_chunks.append(tail)
    return np.concatenate(out_chunks)


def process_narration_autofit(fname, max_dur_s, min_tempo=1.03, max_tempo=1.36):
    src = os.path.join(AUDIO_DIR, fname)
    mono = load_wav_float(src, channels=1)
    mono = tighten_pauses_and_trim(mono)
    raw_dur = len(mono) / SR

    needed = max(min_tempo, raw_dur / max_dur_s)
    atempo = min(max_tempo, needed)
    if needed > min_tempo:
        atempo = min(max_tempo, round(atempo + 0.015, 3))

    tmp_in = os.path.join(TMP_DIR, f"{fname}_pre.wav")
    tmp_out = os.path.join(TMP_DIR, f"{fname}_proc.wav")
    save_mono_wav_float(tmp_in, mono)

    filters = [
        "highpass=f=85",
        "equalizer=f=250:t=q:w=1.2:g=-1.5",
        "equalizer=f=3200:t=q:w=1.1:g=2.8",
        "equalizer=f=8200:t=q:w=1.0:g=1.4",
        "acompressor=threshold=-20dB:ratio=3.2:attack=8:release=85:makeup=2.6",
    ]
    if abs(atempo - 1.0) > 0.005:
        filters.append(f"atempo={atempo:.4f}")
    run_cmd(["ffmpeg", "-y", "-i", tmp_in, "-af", ",".join(filters), "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s24le", tmp_out])
    out_mono = load_wav_float(tmp_out, channels=1)

    win = int(SR * 0.02)
    rms_env = np.sqrt(np.convolve(out_mono ** 2, np.ones(win) / win, mode="same"))
    active_s = out_mono[rms_env > 0.012]
    cur_rms = np.sqrt(np.mean(active_s ** 2)) if len(active_s) else 0.1
    target_rms = 10 ** (-14.8 / 20.0)
    out_mono = out_mono * (target_rms / max(cur_rms, 1e-6))
    peak_lim = 10 ** (-1.5 / 20.0)
    out_mono = peak_lim * np.tanh(out_mono / peak_lim)

    fade_n = min(int(SR * 0.008), len(out_mono) // 4)
    out_mono[:fade_n] *= np.linspace(0.0, 1.0, fade_n, dtype=np.float32)
    out_mono[-fade_n:] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)
    return out_mono, atempo, raw_dur


def prepare_highspeed_bgm():
    """Speed up Lyria 4 sports promo track slightly (1.06x -> ~136 BPM) and pick punchy opening + crisp 13.95s finish."""
    tmp_fast = os.path.join(TMP_DIR, "bgm_fast.wav")
    # Extract first 25s (opening explosive fanfare + driving groove) at 1.06x tempo with bright punchy sports EQ
    af = "atempo=1.06,highpass=f=35,equalizer=f=100:t=q:w=1.0:g=1.4,equalizer=f=3000:t=q:w=1.2:g=-1.2,equalizer=f=10000:t=q:w=1.0:g=1.2"
    run_cmd(["ffmpeg", "-y", "-ss", "0.05", "-t", "20.0", "-i", BGM_SRC, "-af", af, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", tmp_fast])
    bgm_full = load_wav_float(tmp_fast, channels=2)

    # Also take the very end sting of the Lyria track or cleanly resolve at 13.75s..13.96s
    bgm = np.zeros((N_SAMPLES, 2), dtype=np.float32)
    take_n = min(len(bgm_full), N_ACTIVE)
    bgm[:take_n] = bgm_full[:take_n]

    # Normalize BGM active RMS to -17.5 dBFS (energetic bed, ducks smoothly under narration)
    rms = np.sqrt(np.mean(bgm[:int(SR * 13.0)] ** 2))
    bgm *= (10 ** (-17.2 / 20.0)) / max(rms, 1e-6)

    # Crisp 20ms fade-in at 0.00s
    fi = int(SR * 0.02)
    bgm[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)[:, None]

    # Sharp broadcast finish: smooth exponential curve from 13.35s -> 13.95s, then STRICT ZERO from 13.96s..15.00s!
    f0 = int(SR * 13.35)
    f1 = int(SR * 13.95)
    fade_curve = np.linspace(1.0, 0.0, f1 - f0, dtype=np.float32) ** 1.8
    bgm[f0:f1] *= fade_curve[:, None]
    bgm[f1:] = 0.0
    return bgm


def synth_se_impact_open():
    dur = 0.70
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    f_sub = 38.0 + 95.0 * np.exp(-t * 18.0)
    sub = np.sin(2 * np.pi * np.cumsum(f_sub) / SR) * np.exp(-t * 6.0) * (1.0 - np.exp(-t * 320.0))
    rng = np.random.default_rng(11)
    noise = rng.standard_normal(n).astype(np.float32)
    whoosh = np.convolve(noise, np.ones(6) / 6.0, mode="same") * np.exp(-t * 14.0) * 0.35
    chime = (np.sin(2 * np.pi * 880 * t) + 0.5 * np.sin(2 * np.pi * 1320 * t)) * np.exp(-t * 9.0) * 0.14
    L = 0.65 * sub + 0.40 * whoosh + 0.90 * chime
    R = 0.65 * sub + 0.38 * whoosh + 1.10 * chime
    return np.clip(np.stack([L, R], axis=1) * 0.55, -0.9, 0.9)


def synth_se_origami_whoosh(seed=108, pitch_mul=1.0):
    dur = 0.48
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(seed)
    noise = rng.standard_normal(n).astype(np.float32)
    env = np.exp(-((t - 0.14) / 0.075) ** 2)
    # Fast swoosh sweep
    sw = np.sin(2 * np.pi * np.cumsum((420.0 + 2200.0 * np.exp(-((t - 0.14) / 0.08) ** 2)) * pitch_mul) / SR)
    air = np.convolve(noise, np.ones(5) / 5.0, mode="same") * env * 0.55
    hit = np.sin(2 * np.pi * 120.0 * t * np.exp(-t * 10.0)) * np.exp(-((t - 0.14) / 0.035) ** 2) * 0.45
    L = (air + 0.16 * sw * env + hit) * 0.52
    R = (air * 0.95 + 0.18 * sw * env + hit) * 0.52
    return np.clip(np.stack([L, R], axis=1), -0.9, 0.9)


def synth_se_qr_sparkle():
    dur = 0.55
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    # Crisp upbeat 2-note broadcast ping (A5 -> E6)
    n1 = np.sin(2 * np.pi * 880.0 * t) * np.exp(-t * 14.0) * (t < 0.25)
    t2 = np.maximum(0.0, t - 0.085)
    n2 = (np.sin(2 * np.pi * 1318.5 * t2) + 0.35 * np.sin(2 * np.pi * 2637.0 * t2)) * np.exp(-t2 * 10.0) * (t >= 0.085)
    sig = (0.45 * n1 + 0.55 * n2) * 0.32
    return np.stack([sig * 0.95, sig * 1.05], axis=1).astype(np.float32)


def add_stereo(mix, clip, start_s, gain=1.0):
    i0 = int(round(start_s * SR))
    if i0 < 0 or i0 >= N_ACTIVE:
        return
    i1 = min(N_ACTIVE, i0 + len(clip))
    seg = clip[:i1 - i0] * gain
    # Guarantee smooth fade if near 14.00s cutoff
    if i1 == N_ACTIVE:
        fn = min(int(SR * 0.04), len(seg))
        seg[-fn:] *= np.linspace(1.0, 0.0, fn, dtype=np.float32)[:, None]
    mix[i0:i1] += seg


def main():
    bgm = prepare_highspeed_bgm()

    # Narration layout — ALL finishing cleanly well before 14.00s!
    # CUT 1: 0.00s..3.20s  | CUT 2: 3.20s..7.30s | CUT 3: 7.30s..12.00s | CUT 4: 12.00s..15.00s (audio ends <= 13.85s)
    na_specs = [
        ("na_cut1_v2.wav", 0.14, 2.92),
        ("na_cut2_v2.wav", 3.38, 3.65),
        ("na_cut3_v2.wav", 7.48, 4.25),
        ("na_cut4_v2.wav", 12.14, 1.55),  # ends <= 13.69s!
    ]

    na_track = np.zeros((N_SAMPLES, 2), dtype=np.float32)
    duck_mask = np.zeros(N_SAMPLES, dtype=np.float32)
    na_report = []

    for fname, t0, max_dur in na_specs:
        mono, atempo, raw_dur = process_narration_autofit(fname, max_dur)
        actual_dur = len(mono) / SR
        end_t = t0 + actual_dur
        if end_t > 13.88:
            raise RuntimeError(f"Narration {fname} exceeds 13.88s cutoff: {end_t:.3f}s")
        st = np.stack([mono, mono], axis=1)
        add_stereo(na_track, st, t0, gain=1.05)

        i0 = max(0, int((t0 - 0.08) * SR))
        i1 = min(N_ACTIVE, int((end_t + 0.10) * SR))
        duck_mask[i0:i1] = 1.0
        na_report.append({
            "file": fname,
            "start_s": round(t0, 3),
            "end_s": round(end_t, 3),
            "dur_s": round(actual_dur, 3),
            "raw_dur_s": round(raw_dur, 3),
            "atempo": round(atempo, 3),
        })
        print(f"NA {fname}: {t0:.2f}s -> {end_t:.2f}s (dur={actual_dur:.2f}s, atempo={atempo:.3f})")

    # Smooth sidechain ducking envelope (BGM dips -6.2 dB under narration, surges back in gaps)
    kern = np.hanning(int(SR * 0.16))
    kern = (kern / kern.sum()).astype(np.float32)
    smooth_duck = np.convolve(duck_mask, kern, mode="same")
    bgm_gain = 1.0 - smooth_duck * 0.52  # ~ -6.4 dB under voice
    bgm_ducked = bgm * bgm_gain[:, None]

    # SE track synced to transitions
    se_track = np.zeros((N_SAMPLES, 2), dtype=np.float32)
    add_stereo(se_track, synth_se_impact_open(), 0.00, gain=0.85)
    add_stereo(se_track, synth_se_origami_whoosh(101, 1.05), 3.08, gain=0.80)
    add_stereo(se_track, synth_se_origami_whoosh(202, 1.15), 7.18, gain=0.80)
    add_stereo(se_track, synth_se_qr_sparkle(), 7.85, gain=0.72)
    add_stereo(se_track, synth_se_origami_whoosh(303, 0.95), 11.88, gain=0.72)

    # Combine & enforce strict pre-14.00s finish
    pre_mix = bgm_ducked + na_track + se_track
    # Safety taper 13.88s..13.98s -> hard zero 13.98s..15.00s
    z0 = int(SR * 13.88)
    z1 = int(SR * 13.98)
    pre_mix[z0:z1] *= np.linspace(1.0, 0.0, z1 - z0, dtype=np.float32)[:, None]
    pre_mix[z1:] = 0.0

    pre_path = os.path.join(TMP_DIR, "pre_mix_15s.wav")
    save_wav_24bit(pre_path, pre_mix)

    # 2-pass EBU R128 loudnorm on active 0..14s so loudness is calibrated purely on active content (-16 LUFS / -1.5 dBTP)
    # Then re-zero tail 14.00s..15.00s strictly so ZERO noise floor leaks into last 1 second!
    _, stderr1 = run_cmd([
        "ffmpeg", "-y", "-i", pre_path,
        "-af", "loudnorm=I=-16.0:TP=-1.5:LRA=7.0:print_format=json",
        "-f", "null", "-"
    ])
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", stderr1, re.DOTALL)
    if not m:
        raise RuntimeError(f"loudnorm pass1 JSON not found:\n{stderr1}")
    st1 = json.loads(m.group(0))

    norm_path = os.path.join(TMP_DIR, "norm_mix_15s.wav")
    af2 = (
        f"loudnorm=I=-16.0:TP=-1.5:LRA=7.0:linear=true:"
        f"measured_I={st1['input_i']}:measured_TP={st1['input_tp']}:"
        f"measured_LRA={st1['input_lra']}:measured_thresh={st1['input_thresh']}:"
        f"offset={st1['target_offset']}"
    )
    run_cmd(["ffmpeg", "-y", "-i", pre_path, "-af", af2, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le", norm_path])

    final_arr = load_wav_float(norm_path, channels=2)
    if len(final_arr) < N_SAMPLES:
        pad = np.zeros((N_SAMPLES - len(final_arr), 2), dtype=np.float32)
        final_arr = np.vstack([final_arr, pad])
    else:
        final_arr = final_arr[:N_SAMPLES].copy()

    # Enforce strict digital silence from 14.000s to 15.000s (last 1.000s!)
    f_tail0 = int(SR * 13.94)
    f_tail1 = int(SR * 13.995)
    final_arr[f_tail0:f_tail1] *= np.linspace(1.0, 0.0, f_tail1 - f_tail0, dtype=np.float32)[:, None]
    final_arr[N_ACTIVE:] = 0.0

    out_wav = os.path.join(MASTERS_DIR, "cm_master_audio_15s_48k24b.wav")
    save_wav_24bit(out_wav, final_arr)

    # Measure final stats
    tail_max = float(np.max(np.abs(final_arr[N_ACTIVE:])))
    active_peak = float(np.max(np.abs(final_arr[:N_ACTIVE])))
    active_peak_db = 20.0 * np.log10(max(active_peak, 1e-9))

    _, stderr_m = run_cmd([
        "ffmpeg", "-y", "-i", out_wav,
        "-af", "loudnorm=I=-16.0:TP=-1.5:LRA=7.0:print_format=json",
        "-f", "null", "-"
    ])
    m2 = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", stderr_m, re.DOTALL)
    st_final = json.loads(m2.group(0)) if m2 else {}

    report = {
        "output_wav": out_wav,
        "duration_s": DUR,
        "sample_rate": SR,
        "audio_cutoff_s": AUDIO_END_S,
        "tail_14s_to_15s_max_abs": tail_max,
        "tail_strict_silence_pass": (tail_max == 0.0),
        "active_peak_dbfs": round(active_peak_db, 2),
        "loudness_final": st_final,
        "narration_cuts": na_report,
    }
    rep_path = os.path.join(MASTERS_DIR, "cm_master_audio_report.json")
    with open(rep_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    # Render audit board PNG (waveform + spectrogram + 14.00s cutoff line)
    W_IMG, H_IMG = 1600, 780
    img = Image.new("RGB", (W_IMG, H_IMG), (14, 20, 36))
    draw = ImageDraw.Draw(img)
    mono_f = np.mean(final_arr, axis=1)

    # Header bar
    hdr = (
        f"J SPORTS x cvn PRESENT 15s CM MASTER AUDIO | 48kHz 24-bit Stereo | "
        f"I={st_final.get('input_i','?')} LUFS | TP={st_final.get('input_tp','?')} dBTP | "
        f"Tail 14-15s Max={tail_max:.6f} (SILENCE PASS={tail_max==0.0})"
    )
    draw.text((24, 16), hdr, fill=(130, 235, 190))

    # Waveform panel (y=60..320)
    wx0, wy0, ww, wh = 40, 60, 1520, 260
    draw.rectangle([wx0, wy0, wx0 + ww, wy0 + wh], fill=(10, 14, 26), outline=(55, 70, 110))
    mid_y = wy0 + wh // 2
    step = len(mono_f) / ww
    for x in range(ww):
        s0 = int(x * step)
        s1 = max(s0 + 1, int((x + 1) * step))
        pk = float(np.max(np.abs(mono_f[s0:s1])))
        hh = int(pk * (wh * 0.46))
        col = (60, 195, 255) if (s0 / SR) < 14.0 else (255, 90, 90)
        draw.line([(wx0 + x, mid_y - hh), (wx0 + x, mid_y + hh)], fill=col)

    # Cut boundaries & 14.00s silence line
    for t_mark, lbl, col in [
        (3.20, "CUT2 3.2s", (255, 210, 80)),
        (7.30, "CUT3 7.3s", (255, 210, 80)),
        (12.00, "CUT4 12.0s", (255, 210, 80)),
        (14.00, "SILENCE 14.0s", (255, 75, 95)),
    ]:
        mx = wx0 + int((t_mark / DUR) * ww)
        draw.line([(mx, wy0), (mx, wy0 + wh)], fill=col, width=2)
        draw.text((mx + 6, wy0 + 8), lbl, fill=col)

    # Spectrogram panel (y=360..730) using pure numpy STFT
    sx0, sy0, sw, sh = 40, 360, 1520, 360
    nfft = 1024
    hop = 256
    win_h = np.hanning(nfft).astype(np.float32)
    n_frames = max(1, (len(mono_f) - nfft) // hop)
    spec_cols = []
    for fi in range(n_frames):
        seg = mono_f[fi * hop : fi * hop + nfft] * win_h
        mag = np.abs(np.fft.rfft(seg)) ** 2
        spec_cols.append(mag)
    Sxx = np.stack(spec_cols, axis=1)
    db = 10.0 * np.log10(np.maximum(Sxx, 1e-12))
    db_norm = np.clip((db + 65.0) / 85.0, 0.0, 1.0)
    # Flip vertically (low freq at bottom)
    db_norm = np.flipud(db_norm)
    r = np.clip(db_norm * 1.8, 0, 1) * 255
    g = np.clip((db_norm - 0.35) * 1.9, 0, 1) * 255
    b = np.clip(np.sin(db_norm * np.pi) * 0.9, 0, 1) * 255
    spec_rgb = np.stack([r, g, b], axis=2).astype(np.uint8)
    spec_im = Image.fromarray(spec_rgb, mode="RGB").resize((sw, sh), Image.Resampling.BILINEAR)
    img.paste(spec_im, (sx0, sy0))
    draw.rectangle([sx0, sy0, sx0 + sw, sy0 + sh], outline=(55, 70, 110))
    mx14 = sx0 + int((14.0 / DUR) * sw)
    draw.line([(mx14, sy0), (mx14, sy0 + sh)], fill=(255, 75, 95), width=2)
    draw.text((mx14 + 6, sy0 + 8), "14.0s..15.0s SILENCE", fill=(255, 75, 95))

    board_path = os.path.join(MASTERS_DIR, "cm_master_audio_audit_board.png")
    img.save(board_path, "PNG")
    print(f"MASTER AUDIO READY: {out_wav}")
    print(f"TAIL 14s..15s MAX: {tail_max} | LUFS: {st_final.get('input_i')} | TP: {st_final.get('input_tp')}")
    print(f"AUDIT BOARD: {board_path}")


if __name__ == "__main__":
    main()
