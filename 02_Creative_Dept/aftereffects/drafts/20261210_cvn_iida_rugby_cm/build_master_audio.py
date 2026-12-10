# -*- coding: utf-8 -*-
"""
Build 30.0s Master Audio (48kHz / 24-bit Stereo) for CVN Iida High School Rugby CM.
Combines:
- Approved Suno v6 Pro WAV Master BGM (masters/cvn_iida_rugby_sports_cm_take02_master_48k24b.wav)
- 5 Google TTS Male MC Narration cuts (audio/na_cut1..5.wav) with smart pause-tightening & tempo fit for cut2/cut3
- 4 Procedural Broadcast SEs (Sub Impact + Rugby Whistle, Metallic Clash, Bright Chime, Transition Hit; CUT5 Closing Jingle removed)
- Smooth Sidechain Ducking & 2-pass EBU R128 loudnorm (-16 LUFS / -1.5 dBTP)
- Generates visual audit board PNG (masters/cm_master_audio_audit_board.png)
"""
import os
import re
import json
import wave
import struct
import subprocess
import numpy as np
from scipy.signal import spectrogram
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\aftereffects\drafts\20261210_cvn_iida_rugby_cm"
AUDIO_DIR = os.path.join(BASE_DIR, "audio")
MASTERS_DIR = os.path.join(BASE_DIR, "masters")
TMP_DIR = os.path.join(MASTERS_DIR, "_tmp_ma")
os.makedirs(TMP_DIR, exist_ok=True)

SR = 48000
DUR = 30.0
N_SAMPLES = int(SR * DUR)


def run_cmd(cmd):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\nSTDERR:\n{p.stderr}")
    return p.stdout, p.stderr


def load_wav_float(path, channels=2):
    """Load any WAV via ffmpeg to 48kHz float32 raw PCM."""
    cmd = [
        "ffmpeg", "-y", "-i", path,
        "-ar", str(SR), "-ac", str(channels),
        "-f", "f32le", "-"
    ]
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise RuntimeError(f"ffmpeg load failed for {path}: {p.stderr.decode('utf-8', 'ignore')}")
    arr = np.frombuffer(p.stdout, dtype=np.float32)
    if channels > 1:
        arr = arr.reshape(-1, channels)
    return arr


def save_wav_24bit(path, stereo_float):
    """Save float32 [-1, 1] stereo array to 48kHz 24-bit WAV via ffmpeg."""
    clipped = np.clip(stereo_float, -0.9999, 0.9999).astype(np.float32)
    cmd = [
        "ffmpeg", "-y",
        "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-",
        "-c:a", "pcm_s24le", path
    ]
    p = subprocess.run(cmd, input=clipped.tobytes(), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise RuntimeError(f"ffmpeg save failed: {p.stderr.decode('utf-8', 'ignore')}")


def save_mono_wav_float(path, mono_float):
    clipped = np.clip(mono_float, -0.9999, 0.9999).astype(np.float32)
    cmd = [
        "ffmpeg", "-y",
        "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
        "-c:a", "pcm_s24le", path
    ]
    p = subprocess.run(cmd, input=clipped.tobytes(), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise RuntimeError(f"ffmpeg save mono failed: {p.stderr.decode('utf-8', 'ignore')}")


def tighten_pauses_and_trim(mono, sr=SR, thresh=0.008, max_pause_s=0.14, min_pause_s=0.15, xfade_s=0.015):
    """Trim leading/trailing silence and shorten long internal pauses cleanly with crossfade."""
    win = int(sr * 0.02)
    rms = np.sqrt(np.convolve(mono ** 2, np.ones(win) / win, mode="same"))
    active = np.where(rms > thresh)[0]
    if len(active) == 0:
        return mono
    pad = int(sr * 0.015)
    start_idx = max(0, active[0] - pad)
    end_idx = min(len(mono), active[-1] + pad)
    trimmed = mono[start_idx:end_idx].copy()

    # Re-evaluate silent spans inside trimmed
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
        pause_len = s1 - s0
        if pause_len <= keep_len:
            continue
        # Keep first half of max_pause and second half of max_pause
        cut_start = s0 + keep_len // 2
        cut_end = s1 - (keep_len - keep_len // 2)
        if cut_end <= cut_start + xf:
            continue
        seg = trimmed[cursor:cut_start + xf].copy()
        if out_chunks:
            # Crossfade with tail of previous chunk
            prev = out_chunks[-1]
            fade_out = np.linspace(1.0, 0.0, xf, dtype=np.float32)
            fade_in = np.linspace(0.0, 1.0, xf, dtype=np.float32)
            prev[-xf:] = prev[-xf:] * fade_out + seg[:xf] * fade_in
            out_chunks.append(seg[xf:])
        else:
            out_chunks.append(seg)
        cursor = cut_end - xf

    # Final segment
    tail = trimmed[cursor:].copy()
    if out_chunks:
        prev = out_chunks[-1]
        if len(tail) >= xf and len(prev) >= xf:
            fade_out = np.linspace(1.0, 0.0, xf, dtype=np.float32)
            fade_in = np.linspace(0.0, 1.0, xf, dtype=np.float32)
            prev[-xf:] = prev[-xf:] * fade_out + tail[:xf] * fade_in
            out_chunks.append(tail[xf:])
        else:
            out_chunks.append(tail)
    else:
        out_chunks.append(tail)

    return np.concatenate(out_chunks)


def process_narration(idx, atempo=1.0, tighten=False, max_pause_s=0.14):
    """Load NA cut, optionally tighten pauses, apply broadcast voice EQ/comp + atempo via ffmpeg."""
    src = os.path.join(AUDIO_DIR, f"na_cut{idx}.wav")
    mono = load_wav_float(src, channels=1)
    if tighten:
        mono = tighten_pauses_and_trim(mono, max_pause_s=max_pause_s)
    else:
        # Light trim only (no internal shortening)
        mono = tighten_pauses_and_trim(mono, max_pause_s=9.9, min_pause_s=9.9)

    tmp_in = os.path.join(TMP_DIR, f"na_cut{idx}_pre.wav")
    tmp_out = os.path.join(TMP_DIR, f"na_cut{idx}_proc.wav")
    save_mono_wav_float(tmp_in, mono)

    filters = [
        "highpass=f=85",
        "equalizer=f=250:t=q:w=1.2:g=-1.5",
        "equalizer=f=3200:t=q:w=1.1:g=2.5",
        "equalizer=f=8000:t=q:w=1.0:g=1.2",
        "acompressor=threshold=-20dB:ratio=3.2:attack=8:release=90:makeup=2.5"
    ]
    if abs(atempo - 1.0) > 0.005:
        filters.append(f"atempo={atempo:.4f}")
    af = ",".join(filters)

    run_cmd(["ffmpeg", "-y", "-i", tmp_in, "-af", af, "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s24le", tmp_out])
    out_mono = load_wav_float(tmp_out, channels=1)

    # Normalize active RMS to -15.5 dBFS for uniform vocal energy across all 5 cuts
    win = int(SR * 0.02)
    rms_env = np.sqrt(np.convolve(out_mono ** 2, np.ones(win) / win, mode="same"))
    active_samples = out_mono[rms_env > 0.012]
    cur_rms = np.sqrt(np.mean(active_samples ** 2)) if len(active_samples) else 0.1
    target_rms = 10 ** (-15.5 / 20.0)
    gain = target_rms / max(cur_rms, 1e-6)
    out_mono = out_mono * gain
    # Soft limit peaks at -1.5 dBFS
    peak_lim = 10 ** (-1.5 / 20.0)
    out_mono = peak_lim * np.tanh(out_mono / peak_lim)

    # 8ms edge fades to avoid clicks
    fade_n = min(int(SR * 0.008), len(out_mono) // 4)
    out_mono[:fade_n] *= np.linspace(0.0, 1.0, fade_n, dtype=np.float32)
    out_mono[-fade_n:] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)
    return out_mono


def synth_se_impact_whistle():
    """SE1: Deep sub impact (Don!) + sharp rugby referee whistle."""
    dur = 1.25
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR

    # Sub-bass pitch drop 95Hz -> 30Hz
    f_sub = 30.0 + 65.0 * np.exp(-t * 14.0)
    phase_sub = 2 * np.pi * np.cumsum(f_sub) / SR
    sub = np.sin(phase_sub) * np.exp(-t * 3.8) * (1.0 - np.exp(-t * 250.0))

    # Punch click transient
    rng = np.random.default_rng(42)
    noise = rng.standard_normal(n).astype(np.float32)
    # Low-pass noise slightly by simple moving average
    punch = np.convolve(noise, np.ones(8) / 8.0, mode="same") * np.exp(-t * 28.0) * 0.45

    # Rugby referee whistle (0.14s to 0.56s) with pea-trill modulation ~28Hz
    w_mask = np.clip((t - 0.14) / 0.015, 0.0, 1.0) * np.clip((0.56 - t) / 0.04, 0.0, 1.0)
    trill = 1.0 + 0.035 * np.sin(2 * np.pi * 29.0 * t)
    w_freq = 2850.0 * trill
    w_phase = 2 * np.pi * np.cumsum(w_freq) / SR
    whistle = (0.75 * np.sin(w_phase) + 0.20 * np.sin(2 * w_phase) + 0.08 * noise) * w_mask * 0.24

    # Stereo subtle width
    L = 0.72 * sub + 0.45 * punch + 0.95 * whistle
    R = 0.72 * sub + 0.42 * punch + 1.05 * whistle
    st = np.stack([L, R], axis=1)
    return np.clip(st * 0.70, -0.95, 0.95)


def synth_se_metallic_clash():
    """SE2: J SPORTS style metallic slash + heavy impact at CUT 2 (6.00s)."""
    dur = 0.95
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(108)
    noise = rng.standard_normal(n).astype(np.float32)

    # Sub thump
    f_sub = 36.0 + 75.0 * np.exp(-t * 18.0)
    sub = np.sin(2 * np.pi * np.cumsum(f_sub) / SR) * np.exp(-t * 5.2) * 0.65

    # Inharmonic metallic partials
    partials = [612.0, 943.0, 1488.0, 2175.0, 3290.0, 4410.0]
    metal = np.zeros(n, dtype=np.float32)
    for k, freq in enumerate(partials):
        decay = 4.5 + k * 2.2
        metal += (0.28 / (k + 1)) * np.sin(2 * np.pi * freq * t + k * 0.7) * np.exp(-t * decay)

    # High slash burst
    slash = (noise - np.convolve(noise, np.ones(6) / 6.0, mode="same")) * np.exp(-t * 16.0) * 0.55

    L = sub + metal * 0.85 + slash * 0.95
    R = sub + np.roll(metal, 48) * 0.85 + np.roll(slash, 24) * 0.95
    st = np.stack([L, R], axis=1) * (1.0 - np.exp(-t * 400.0))[:, None]
    return np.clip(st * 0.62, -0.95, 0.95)


def synth_se_pinpon():
    """SE3: Bright, clean 'Pin-Pon!' notification chime at CUT 3 (12.00s)."""
    dur = 1.05
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR

    def bell_tone(t_arr, t0, freq, decay):
        dt = np.maximum(0.0, t_arr - t0)
        gate = (t_arr >= t0).astype(np.float32)
        env = gate * (1.0 - np.exp(-dt * 400.0)) * np.exp(-dt * decay)
        sig = (
            1.00 * np.sin(2 * np.pi * freq * dt) +
            0.35 * np.sin(2 * np.pi * freq * 2.0 * dt) * np.exp(-dt * 4.0) +
            0.15 * np.sin(2 * np.pi * freq * 3.0 * dt) * np.exp(-dt * 7.0)
        )
        return sig * env

    # Pin (E6=1318.5Hz) -> Pon (C6=1046.5Hz) + sparkle octave
    n1 = bell_tone(t, 0.00, 1318.51, 5.5)
    n2 = bell_tone(t, 0.17, 1046.50, 3.6) + 0.25 * bell_tone(t, 0.17, 2093.00, 6.0)
    L = (0.95 * n1 + 0.85 * n2) * 0.34
    R = (0.85 * n1 + 0.95 * n2) * 0.34
    return np.clip(np.stack([L, R], axis=1), -0.95, 0.95)


def synth_se_whoosh_hit():
    """SE4: Fast broadcast whoosh-hit transition at CUT 4 (19.85s -> impact at 20.00s)."""
    dur = 0.70
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(77)
    noise = rng.standard_normal(n).astype(np.float32)

    # Pre-riser (0.00..0.15s) + tight hit at 0.15s
    riser_env = np.where(t < 0.15, (t / 0.15) ** 2.2, np.exp(-(t - 0.15) * 14.0))
    whoosh = np.convolve(noise, np.ones(10) / 10.0, mode="same") * riser_env * 0.50

    dt = np.maximum(0.0, t - 0.15)
    hit_gate = (t >= 0.15).astype(np.float32)
    f_sub = 42.0 + 70.0 * np.exp(-dt * 20.0)
    hit = hit_gate * np.sin(2 * np.pi * np.cumsum(f_sub * hit_gate) / SR) * np.exp(-dt * 7.0) * 0.58

    L = whoosh * 0.9 + hit
    R = np.roll(whoosh, 32) * 0.9 + hit
    return np.clip(np.stack([L, R], axis=1) * 0.62, -0.95, 0.95)


def synth_se_closing_jingle():
    """SE5: Bright, trustworthy CVN corporate closing jingle at CUT 5 (27.00s)."""
    dur = 2.60
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR

    # Ascending warm major-9th crystal chord: C5, E5, G5, B5, D6, C6
    notes = [
        (0.00, 523.25, 0.25, -0.35),
        (0.06, 659.25, 0.24, 0.35),
        (0.12, 783.99, 0.26, -0.20),
        (0.18, 987.77, 0.22, 0.25),
        (0.24, 1046.50, 0.34, 0.00),
        (0.24, 261.63, 0.24, 0.00),  # warm bass root C4
    ]
    L = np.zeros(n, dtype=np.float32)
    R = np.zeros(n, dtype=np.float32)
    for t0, freq, amp, pan in notes:
        dt = np.maximum(0.0, t - t0)
        gate = (t >= t0).astype(np.float32)
        env = gate * (1.0 - np.exp(-dt * 120.0)) * np.exp(-dt * 1.9)
        tone = (
            1.0 * np.sin(2 * np.pi * freq * dt) +
            0.28 * np.sin(2 * np.pi * freq * 2.0 * dt) * np.exp(-dt * 3.0) +
            0.10 * np.sin(2 * np.pi * freq * 3.0 * dt) * np.exp(-dt * 5.0)
        ) * env * amp
        pan_l = np.sqrt(0.5 * (1.0 - pan))
        pan_r = np.sqrt(0.5 * (1.0 + pan))
        L += tone * pan_l
        R += tone * pan_r

    # Smooth tail fade-out to zero by 2.55s
    fade = np.clip((2.55 - t) / 0.35, 0.0, 1.0)
    return np.clip(np.stack([L * fade, R * fade], axis=1) * 0.52, -0.95, 0.95)


def add_stereo(bus, clip, start_s, gain=1.0):
    i0 = int(round(start_s * SR))
    if i0 < 0:
        clip = clip[-i0:]
        i0 = 0
    i1 = min(len(bus), i0 + len(clip))
    if i1 > i0:
        bus[i0:i1] += clip[:i1 - i0] * gain


def measure_loudnorm(wav_path):
    cmd = [
        "ffmpeg", "-i", wav_path,
        "-af", "loudnorm=I=-16:TP=-1.5:LRA=7:print_format=json",
        "-f", "null", "-"
    ]
    _, err = run_cmd(cmd)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", err, re.S)
    if not m:
        raise RuntimeError(f"Could not parse loudnorm JSON:\n{err[-800:]}")
    return json.loads(m.group(0))


def main():
    print("=== Step 2: Building 30.0s Master Audio MA ===")

    # 1. Load approved Suno v6 Pro BGM (48kHz/24bit WAV master)
    bgm_path = os.path.join(MASTERS_DIR, "cvn_iida_rugby_sports_cm_take02_master_48k24b.wav")
    bgm_raw = load_wav_float(bgm_path, channels=2)
    bgm = np.zeros((N_SAMPLES, 2), dtype=np.float32)
    copy_len = min(len(bgm_raw), N_SAMPLES)
    bgm[:copy_len] = bgm_raw[:copy_len]

    # Bring BGM up from -22 LUFS so sports energy & cut-between punches hit hard (ducking preserves NA clarity)
    bgm *= 10 ** (5.0 / 20.0)

    # Smooth fade-in (0.04s) and musical S-curve fade-out (27.8s -> 29.82s)
    t_all = np.arange(N_SAMPLES, dtype=np.float32) / SR
    fade_in = np.clip(t_all / 0.04, 0.0, 1.0)
    fo_u = np.clip((29.82 - t_all) / (29.82 - 27.60), 0.0, 1.0)
    fade_out = 0.5 - 0.5 * np.cos(np.pi * fo_u)
    bgm *= (fade_in * fade_out)[:, None]

    # 2. Process 5 narration cuts
    na_specs = [
        (1, 0.45, 1.00, False, 0.14, 0.0, 6.0),
        (2, 6.32, 1.24, True,  0.09, 6.0, 12.0),  # tighten pauses + natural 1.24x -> <=5.30s
        (3, 12.25, 1.03, True, 0.15, 12.0, 20.0), # gentle tighten + 1.03x -> ~7.1s
        (4, 20.22, 1.00, False, 0.14, 20.0, 27.0),
        (5, 27.42, 1.00, False, 0.14, 27.0, 30.0),
    ]

    na_bus = np.zeros((N_SAMPLES, 2), dtype=np.float32)
    na_timeline = []
    for idx, start_s, atempo, tighten, max_p, cut_s, cut_e in na_specs:
        mono = process_narration(idx, atempo=atempo, tighten=tighten, max_pause_s=max_p)
        dur_s = len(mono) / SR
        end_s = start_s + dur_s
        if end_s > cut_e - 0.12:
            print(f"[WARN] na_cut{idx} ends at {end_s:.3f}s (cut end {cut_e:.1f}s)")
        st_na = np.stack([mono, mono], axis=1)
        add_stereo(na_bus, st_na, start_s, gain=1.05)
        na_timeline.append({
            "cut": idx,
            "start_s": round(start_s, 3),
            "dur_s": round(dur_s, 3),
            "end_s": round(end_s, 3),
            "cut_window": [cut_s, cut_e],
            "atempo": atempo,
            "fits_window": bool(end_s <= cut_e - 0.10)
        })
        print(f"NA Cut {idx}: start={start_s:.2f}s, dur={dur_s:.3f}s, end={end_s:.3f}s (cut {cut_s:.0f}-{cut_e:.0f}s) fits={end_s <= cut_e - 0.10}")

    # 3. Compute smooth sidechain ducking envelope from NA bus
    na_abs = np.abs(na_bus[:, 0])
    # Block-wise RMS at 10ms resolution for fast smooth envelope
    hop = int(SR * 0.01)
    n_blocks = N_SAMPLES // hop
    blk_rms = np.sqrt(np.mean(na_abs[:n_blocks * hop].reshape(n_blocks, hop) ** 2, axis=1))
    # Binary speech activity with hold
    is_speech = (blk_rms > 0.014).astype(np.float32)
    # Dilate speech activity by 80ms lookahead and 180ms hold
    dilated = np.zeros_like(is_speech)
    for k in range(n_blocks):
        if is_speech[k] > 0.5:
            a = max(0, k - 8)
            b = min(n_blocks, k + 18)
            dilated[a:b] = 1.0
    # Smooth with Gaussian-like kernel (160ms)
    ker_len = 17
    ker = np.hanning(ker_len + 2)[1:-1]
    ker /= ker.sum()
    duck_amt = np.convolve(dilated, ker, mode="same")
    # Upsample ducking gain to sample rate: 0 -> 1.0 (0dB), 1 -> 0.447 (-7.0dB)
    duck_gain_blk = 1.0 - duck_amt * (1.0 - 10 ** (-7.0 / 20.0))
    # Gently settle BGM during CUT 5 (27.0..30.0s) so closing NA & musical fade-out sound clean and natural (no closing jingle SE)
    t_blk = (np.arange(n_blocks) + 0.5) * hop / SR
    cut5_atten = np.where(t_blk >= 26.8, np.interp(t_blk, [26.8, 27.25, 30.0], [1.0, 0.65, 0.65]), 1.0)
    duck_gain_blk *= cut5_atten
    duck_gain = np.interp(np.arange(N_SAMPLES), np.arange(n_blocks) * hop, duck_gain_blk).astype(np.float32)

    bgm_ducked = bgm * duck_gain[:, None]

    # 4. Synthesize and place 4 broadcast SEs (CUT5 Closing Jingle SE5 removed per user feedback)
    se_bus = np.zeros((N_SAMPLES, 2), dtype=np.float32)
    se_events = [
        ("SE1: Sub Impact + Whistle", 0.02, synth_se_impact_whistle(), 0.78),
        ("SE2: Metallic Clash",       6.00, synth_se_metallic_clash(), 0.72),
        ("SE3: Pin-Pon Chime",       12.00, synth_se_pinpon(),         0.85),
        ("SE4: Whoosh-Hit",          19.85, synth_se_whoosh_hit(),     0.72),
    ]
    for name, st_s, clip, gn in se_events:
        add_stereo(se_bus, clip, st_s, gain=gn)
        print(f"Placed {name} at {st_s:.2f}s (dur={len(clip)/SR:.2f}s)")

    # 5. Mix pre-master & run 2-pass loudnorm (-16 LUFS / -1.5 dBTP)
    pre_mix = bgm_ducked + na_bus + se_bus
    # Gentle pre-limiter safety
    pre_peak = float(np.max(np.abs(pre_mix)))
    if pre_peak > 0.92:
        pre_mix *= (0.92 / pre_peak)

    pre_wav = os.path.join(TMP_DIR, "cm_pre_master_30s.wav")
    final_wav = os.path.join(MASTERS_DIR, "cm_master_audio_30s_48k24b.wav")
    save_wav_24bit(pre_wav, pre_mix)

    stats1 = measure_loudnorm(pre_wav)
    print("Pass 1 loudnorm:", json.dumps(stats1))

    ln_filter = (
        f"loudnorm=I=-16:TP=-1.5:LRA=7:"
        f"measured_I={stats1['input_i']}:"
        f"measured_TP={stats1['input_tp']}:"
        f"measured_LRA={stats1['input_lra']}:"
        f"measured_thresh={stats1['input_thresh']}:"
        f"offset={stats1['target_offset']}:"
        f"linear=true:print_format=json"
    )
    _, err2 = run_cmd([
        "ffmpeg", "-y", "-i", pre_wav,
        "-af", ln_filter,
        "-t", "30.000",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le",
        final_wav
    ])
    final_stats = measure_loudnorm(final_wav)
    print("Final Master loudnorm:", json.dumps(final_stats))

    # Also save stems for reference / debugging
    save_wav_24bit(os.path.join(TMP_DIR, "stem_bgm_ducked.wav"), bgm_ducked)
    save_wav_24bit(os.path.join(TMP_DIR, "stem_na.wav"), na_bus)
    save_wav_24bit(os.path.join(TMP_DIR, "stem_se.wav"), se_bus)

    # 6. Generate 4-panel Visual Audit Board PNG via Pillow + SciPy
    final_st = load_wav_float(final_wav, channels=2)
    dur_actual = len(final_st) / SR
    i_lufs = float(final_stats["input_i"])
    tp_db = float(final_stats["input_tp"])
    lra = float(final_stats["input_lra"])
    all_fit = all(x["fits_window"] for x in na_timeline)
    qc_pass = (-17.5 <= i_lufs <= -14.5) and (tp_db <= -1.0) and (abs(dur_actual - 30.0) < 0.02) and all_fit

    W, H = 1920, 1280
    img = Image.new("RGB", (W, H), (11, 18, 32))
    draw = ImageDraw.Draw(img)

    def get_font(size):
        for p in [r"C:\Windows\Fonts\consolab.ttf", r"C:\Windows\Fonts\meiryob.ttc", r"C:\Windows\Fonts\arialbd.ttf"]:
            if os.path.exists(p):
                try:
                    return ImageFont.truetype(p, size)
                except Exception:
                    pass
        return ImageFont.load_default()

    f_title = get_font(22)
    f_sub = get_font(17)
    f_small = get_font(14)

    margin_l, margin_r = 70, 40
    pw = W - margin_l - margin_r
    cut_bounds = [0, 6, 12, 20, 27, 30]

    def tx(sec):
        return int(margin_l + (sec / 30.0) * pw)

    # Header bar
    status_col = (74, 222, 128) if qc_pass else (248, 113, 113)
    draw.rectangle([0, 0, W, 64], fill=(15, 23, 42))
    draw.text((28, 18), f"CM 30s MASTER AUDIO AUDIT BOARD  |  QC: {'PASS' if qc_pass else 'CHECK'}", fill=status_col, font=f_title)
    draw.text((920, 22), f"48kHz/24bit Stereo | {dur_actual:.3f}s | {i_lufs:.2f} LUFS | TP {tp_db:.2f} dBTP | LRA {lra:.2f} LU", fill=(226, 232, 240), font=f_sub)

    # Panel 1: Final Master Stereo Waveform (y: 85..385)
    p1_y0, p1_y1 = 105, 385
    p1_mid = (p1_y0 + p1_y1) // 2
    p1_h = (p1_y1 - p1_y0) // 2 - 8
    draw.text((margin_l, 78), "1. Final 30.0s Master Waveform (L: Cyan / R: Rose) — Cut Bounds (Yellow), NA Spans (Green), SE (Orange)", fill=(248, 250, 252), font=f_sub)
    draw.rectangle([margin_l, p1_y0, margin_l + pw, p1_y1], fill=(17, 27, 46), outline=(51, 65, 85))

    # NA spans background
    for item in na_timeline:
        x0, x1 = tx(item["start_s"]), tx(item["end_s"])
        draw.rectangle([x0, p1_y0 + 1, x1, p1_y1 - 1], fill=(22, 54, 48))
        draw.text(((x0 + x1) // 2 - 48, p1_y0 + 6), f"NA{item['cut']} {item['dur_s']:.2f}s", fill=(134, 239, 172), font=f_small)

    draw.line([(margin_l, p1_mid), (margin_l + pw, p1_mid)], fill=(51, 65, 85), width=1)
    # Peak min/max per pixel column
    spp = max(1, len(final_st) // pw)
    for x in range(pw):
        i0 = x * spp
        i1 = min(len(final_st), i0 + spp)
        if i1 <= i0:
            break
        segL = final_st[i0:i1, 0]
        segR = final_st[i0:i1, 1]
        yL0 = int(p1_mid - np.max(segL) * p1_h)
        yL1 = int(p1_mid - np.min(segL) * p1_h)
        yR0 = int(p1_mid - np.max(segR) * p1_h)
        yR1 = int(p1_mid - np.min(segR) * p1_h)
        draw.line([(margin_l + x, yL0), (margin_l + x, yL1)], fill=(56, 189, 248), width=1)
        draw.line([(margin_l + x, yR0), (margin_l + x, yR1)], fill=(244, 63, 94), width=1)

    for cb in cut_bounds:
        cx = tx(cb)
        draw.line([(cx, p1_y0), (cx, p1_y1)], fill=(250, 204, 21), width=2)
        draw.text((cx + 4, p1_y1 - 20), f"{cb}s", fill=(250, 204, 21), font=f_small)
    for name, st_s, _, _ in se_events:
        sx = tx(st_s)
        draw.line([(sx, p1_y0), (sx, p1_y1)], fill=(251, 146, 60), width=1)
        draw.text((sx + 3, p1_y1 - 38), name.split(":")[0], fill=(253, 186, 116), font=f_small)

    # Panel 2: Stem Envelopes & Ducking (y: 435..685)
    p2_y0, p2_y1 = 435, 685
    draw.text((margin_l, 408), "2. Stem RMS Envelopes & Sidechain Ducking  |  Blue: BGM Ducked  |  Green: MC Narration  |  Orange: SE  |  Magenta: Duck Gain", fill=(248, 250, 252), font=f_sub)
    draw.rectangle([margin_l, p2_y0, margin_l + pw, p2_y1], fill=(17, 27, 46), outline=(51, 65, 85))

    bgm_env = np.sqrt(np.mean(bgm_ducked[:n_blocks * hop, 0].reshape(n_blocks, hop) ** 2, axis=1))
    na_env = np.sqrt(np.mean(na_bus[:n_blocks * hop, 0].reshape(n_blocks, hop) ** 2, axis=1))
    se_env = np.sqrt(np.mean(se_bus[:n_blocks * hop, 0].reshape(n_blocks, hop) ** 2, axis=1))
    max_env = max(float(np.max(na_env)), float(np.max(bgm_env)), float(np.max(se_env)), 0.35)

    def plot_series(arr, scale, color, width=2):
        pts = []
        step_k = max(1, len(arr) // pw)
        for k in range(0, len(arr), step_k):
            x = int(margin_l + (k / len(arr)) * pw)
            val = min(1.0, float(arr[k]) / scale)
            y = int(p2_y1 - 8 - val * (p2_y1 - p2_y0 - 16))
            pts.append((x, y))
        if len(pts) > 1:
            draw.line(pts, fill=color, width=width)

    plot_series(bgm_env, max_env, (96, 165, 250), 2)
    plot_series(na_env, max_env, (74, 222, 128), 2)
    plot_series(se_env, max_env, (251, 146, 60), 2)
    plot_series(duck_gain_blk, 1.05, (232, 121, 249), 2)
    for cb in cut_bounds:
        draw.line([(tx(cb), p2_y0), (tx(cb), p2_y1)], fill=(250, 204, 21), width=1)

    # Panel 3: Spectrogram 0-16 kHz (y: 735..1065)
    p3_y0, p3_y1 = 735, 1065
    p3_h = p3_y1 - p3_y0
    draw.text((margin_l, 708), "3. Master Spectrogram (0 - 16 kHz) — Check Clean Transitions, Full Frequency Body & Zero Clipping", fill=(248, 250, 252), font=f_sub)

    mono_fin = 0.5 * (final_st[:, 0] + final_st[:, 1])
    freqs, times, Sxx = spectrogram(mono_fin, fs=SR, nperseg=1024, noverlap=512)
    f_mask = freqs <= 16000
    S_db = 10.0 * np.log10(np.maximum(Sxx[f_mask, :], 1e-12))
    # Normalize -105..-15 dB -> [0, 1]
    S_norm = np.clip((S_db + 105.0) / 90.0, 0.0, 1.0)
    # Magma-like colormap LUT
    r = np.clip(255 * np.power(S_norm, 0.75) * 1.15, 0, 255).astype(np.uint8)
    g = np.clip(255 * np.power(np.maximum(0, S_norm - 0.35) / 0.65, 1.25), 0, 255).astype(np.uint8)
    b = np.clip(255 * np.sin(S_norm * np.pi * 0.92) * 0.95 + 25 * S_norm, 0, 255).astype(np.uint8)
    rgb_spec = np.stack([r, g, b], axis=-1)[::-1, :, :]  # flip so high freq is top
    spec_img = Image.fromarray(rgb_spec, mode="RGB").resize((pw, p3_h), Image.Resampling.BILINEAR)
    img.paste(spec_img, (margin_l, p3_y0))
    draw.rectangle([margin_l, p3_y0, margin_l + pw, p3_y1], outline=(51, 65, 85))
    for cb in cut_bounds:
        draw.line([(tx(cb), p3_y0), (tx(cb), p3_y1)], fill=(250, 204, 21), width=1)
    for f_khz in [0, 4, 8, 12, 16]:
        fy = int(p3_y1 - (f_khz / 16.0) * p3_h)
        draw.text((14, fy - 8), f"{f_khz:2d}k", fill=(148, 163, 184), font=f_small)

    # Panel 4: Summary Table (y: 1090..1260)
    draw.rectangle([margin_l, 1090, margin_l + pw, 1255], fill=(15, 23, 42), outline=(51, 65, 85))
    draw.text((margin_l + 18, 1106), "4. Timeline & QC Verification Summary", fill=(248, 250, 252), font=f_sub)
    line1 = f"BGM: Suno v6 Pro WAV Master (take02_master_48k24b.wav)  |  MC: Google TTS Fenrir (5 cuts, -15.5 dBFS RMS matched)  |  SE: 4 Broadcast Cues (CUT5 SE removed)"
    draw.text((margin_l + 18, 1138), line1, fill=(203, 213, 225), font=f_small)
    y_row = 1168
    for idx_c, x in enumerate(na_timeline):
        col = (134, 239, 172) if x["fits_window"] else (248, 113, 113)
        cx = margin_l + 18 + idx_c * 355
        txt = f"CUT{x['cut']}: {x['start_s']:.2f}-{x['end_s']:.2f}s ({x['dur_s']:.2f}s, {x['atempo']:.2f}x) [{'OK' if x['fits_window'] else 'OVER'}]"
        draw.text((cx, y_row), txt, fill=col, font=f_small)
    se_str = "SE Sync:  " + "   |   ".join([f"{n} @ {s:.2f}s" for n, s, _, _ in se_events])
    draw.text((margin_l + 18, 1205), se_str, fill=(253, 186, 116), font=f_small)

    board_path = os.path.join(MASTERS_DIR, "cm_master_audio_audit_board.png")
    img.save(board_path)

    # Save JSON report
    report = {
        "master_wav": final_wav,
        "audit_board_png": board_path,
        "duration_s": round(dur_actual, 4),
        "sample_rate": SR,
        "channels": 2,
        "integrated_lufs": i_lufs,
        "true_peak_dbtp": tp_db,
        "lra_lu": lra,
        "na_timeline": na_timeline,
        "qc_pass": qc_pass
    }
    report_path = os.path.join(MASTERS_DIR, "cm_master_audio_report.json")
    with open(report_path, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"Saved: {final_wav}")
    print(f"Saved: {board_path}")
    print(f"QC PASS = {qc_pass}")


if __name__ == "__main__":
    main()
