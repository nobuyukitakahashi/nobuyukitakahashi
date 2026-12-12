# -*- coding: utf-8 -*-
"""
Build 30.0s Master Audio (48kHz / 24-bit Stereo) for CVN Iida High School Rugby 30s Photo Hybrid CM.
Combines:
- Approved Suno v6 Pro WAV Master BGM (masters/cvn_iida_rugby_sports_cm_take02_master_48k24b.wav, 32.68s)
- 5 Google TTS Male MC Narration cuts (audio/na_cut1..5.wav) with smart pause-tightening & gentle tempo-fit
- 6 Procedural Broadcast SEs synced to 3D origami transitions & photo reveals
- Smooth Sidechain Ducking & 2-pass EBU R128 loudnorm (-16 LUFS / -1.5 dBTP)
- Generates visual audit board PNG (masters/cm_master_audio_30s_audit_board.png)
"""
import os
import re
import json
import subprocess
import numpy as np
from scipy.signal import spectrogram
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\aftereffects\drafts\20261212_cvn_iida_rugby_cm_30s"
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


def tighten_pauses_and_trim(mono, sr=SR, thresh=0.008, max_pause_s=0.12, min_pause_s=0.13, xfade_s=0.015):
    win = int(sr * 0.02)
    rms = np.sqrt(np.convolve(mono ** 2, np.ones(win) / win, mode="same"))
    active = np.where(rms > thresh)[0]
    if len(active) == 0:
        return mono
    pad = int(sr * 0.015)
    start_idx = max(0, active[0] - pad)
    end_idx = min(len(mono), active[-1] + pad)
    trimmed = mono[start_idx:end_idx].copy()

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
        cut_start = s0 + keep_len // 2
        cut_end = s1 - (keep_len - keep_len // 2)
        if cut_end <= cut_start + xf:
            continue
        seg = trimmed[cursor:cut_start + xf].copy()
        if out_chunks:
            prev = out_chunks[-1]
            fade_out = np.linspace(1.0, 0.0, xf, dtype=np.float32)
            fade_in = np.linspace(0.0, 1.0, xf, dtype=np.float32)
            prev[-xf:] = prev[-xf:] * fade_out + seg[:xf] * fade_in
            out_chunks.append(seg[xf:])
        else:
            out_chunks.append(seg)
        cursor = cut_end - xf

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


def process_narration_autofit(idx, max_dur_s, max_pause_s=0.11, min_tempo=1.00, max_tempo=1.28):
    src = os.path.join(AUDIO_DIR, f"na_cut{idx}.wav")
    mono = load_wav_float(src, channels=1)
    mono = tighten_pauses_and_trim(mono, max_pause_s=max_pause_s, min_pause_s=max_pause_s + 0.01)
    raw_dur = len(mono) / SR

    needed_tempo = max(min_tempo, raw_dur / max_dur_s)
    atempo = min(max_tempo, needed_tempo)
    if needed_tempo > min_tempo:
        atempo = min(max_tempo, round(atempo + 0.015, 3))

    tmp_in = os.path.join(TMP_DIR, f"na_cut{idx}_pre.wav")
    tmp_out = os.path.join(TMP_DIR, f"na_cut{idx}_proc.wav")
    save_mono_wav_float(tmp_in, mono)

    filters = [
        "highpass=f=85",
        "equalizer=f=250:t=q:w=1.2:g=-1.5",
        "equalizer=f=3200:t=q:w=1.1:g=2.6",
        "equalizer=f=8000:t=q:w=1.0:g=1.3",
        "acompressor=threshold=-20dB:ratio=3.2:attack=8:release=85:makeup=2.5",
    ]
    if abs(atempo - 1.0) > 0.005:
        filters.append(f"atempo={atempo:.4f}")
    af = ",".join(filters)

    run_cmd(["ffmpeg", "-y", "-i", tmp_in, "-af", af, "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s24le", tmp_out])
    out_mono = load_wav_float(tmp_out, channels=1)

    win = int(SR * 0.02)
    rms_env = np.sqrt(np.convolve(out_mono ** 2, np.ones(win) / win, mode="same"))
    active_samples = out_mono[rms_env > 0.012]
    cur_rms = np.sqrt(np.mean(active_samples ** 2)) if len(active_samples) else 0.1
    target_rms = 10 ** (-15.2 / 20.0)
    out_mono = out_mono * (target_rms / max(cur_rms, 1e-6))
    peak_lim = 10 ** (-1.5 / 20.0)
    out_mono = peak_lim * np.tanh(out_mono / peak_lim)

    fade_n = min(int(SR * 0.008), len(out_mono) // 4)
    out_mono[:fade_n] *= np.linspace(0.0, 1.0, fade_n, dtype=np.float32)
    out_mono[-fade_n:] *= np.linspace(1.0, 0.0, fade_n, dtype=np.float32)
    return out_mono, atempo, raw_dur


def synth_se_impact_whistle():
    dur = 1.05
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    f_sub = 32.0 + 70.0 * np.exp(-t * 16.0)
    sub = np.sin(2 * np.pi * np.cumsum(f_sub) / SR) * np.exp(-t * 4.5) * (1.0 - np.exp(-t * 280.0))
    rng = np.random.default_rng(42)
    noise = rng.standard_normal(n).astype(np.float32)
    punch = np.convolve(noise, np.ones(8) / 8.0, mode="same") * np.exp(-t * 30.0) * 0.45
    w_mask = np.clip((t - 0.10) / 0.012, 0.0, 1.0) * np.clip((0.46 - t) / 0.035, 0.0, 1.0)
    trill = 1.0 + 0.035 * np.sin(2 * np.pi * 29.0 * t)
    w_phase = 2 * np.pi * np.cumsum(2850.0 * trill) / SR
    whistle = (0.75 * np.sin(w_phase) + 0.20 * np.sin(2 * w_phase) + 0.07 * noise) * w_mask * 0.22
    L = 0.72 * sub + 0.45 * punch + 0.95 * whistle
    R = 0.72 * sub + 0.42 * punch + 1.05 * whistle
    return np.clip(np.stack([L, R], axis=1) * 0.68, -0.95, 0.95)


def synth_se_shutter_whoosh():
    """Camera shutter flash + low-end stadium impact into CUT 2 photo closeup."""
    dur = 0.72
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(202)
    noise = rng.standard_normal(n).astype(np.float32)
    riser = np.where(t < 0.14, (t / 0.14) ** 2.0, np.exp(-(t - 0.14) * 14.0))
    whoosh = np.convolve(noise, np.ones(7) / 7.0, mode="same") * riser * 0.50
    dt = np.maximum(0.0, t - 0.14)
    gate = (t >= 0.14).astype(np.float32)
    click = gate * (noise - np.convolve(noise, np.ones(4) / 4.0, mode="same")) * np.exp(-dt * 45.0) * 0.55
    f_sub = 36.0 + 72.0 * np.exp(-dt * 18.0)
    sub = gate * np.sin(2 * np.pi * np.cumsum(f_sub * gate) / SR) * np.exp(-dt * 5.8) * 0.64
    L = whoosh * 0.9 + sub + click
    R = np.roll(whoosh, 24) * 0.9 + sub + np.roll(click, 14)
    return np.clip(np.stack([L, R], axis=1) * 0.64, -0.95, 0.95)


def synth_se_origami_slash():
    dur = 0.75
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(108)
    noise = rng.standard_normal(n).astype(np.float32)
    whoosh_env = np.where(t < 0.14, (t / 0.14) ** 2.0, np.exp(-(t - 0.14) * 14.0))
    whoosh = np.convolve(noise, np.ones(6) / 6.0, mode="same") * whoosh_env * 0.55
    dt = np.maximum(0.0, t - 0.14)
    gate = (t >= 0.14).astype(np.float32)
    f_sub = 38.0 + 78.0 * np.exp(-dt * 20.0)
    sub = gate * np.sin(2 * np.pi * np.cumsum(f_sub * gate) / SR) * np.exp(-dt * 6.5) * 0.65
    partials = [680.0, 1080.0, 1690.0, 2480.0, 3620.0]
    metal = np.zeros(n, dtype=np.float32)
    for k, freq in enumerate(partials):
        metal += gate * (0.24 / (k + 1)) * np.sin(2 * np.pi * freq * dt + k * 0.6) * np.exp(-dt * (6.0 + k * 2.5))
    L = whoosh * 0.85 + sub + metal * 0.85
    R = np.roll(whoosh, 28) * 0.85 + sub + np.roll(metal, 42) * 0.85
    return np.clip(np.stack([L, R], axis=1) * 0.64, -0.95, 0.95)


def synth_se_ribbon_snap():
    dur = 0.45
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(303)
    noise = rng.standard_normal(n).astype(np.float32)
    f_sub = 48.0 + 85.0 * np.exp(-t * 28.0)
    sub = np.sin(2 * np.pi * np.cumsum(f_sub) / SR) * np.exp(-t * 10.0) * 0.52
    snap = (noise - np.convolve(noise, np.ones(5) / 5.0, mode="same")) * np.exp(-t * 24.0) * 0.45
    spark = np.sin(2 * np.pi * 1920.0 * t) * np.exp(-t * 14.0) * 0.18
    L = sub + snap + spark
    R = sub + np.roll(snap, 18) + spark * 0.9
    return np.clip(np.stack([L, R], axis=1) * 0.60, -0.95, 0.95)


def synth_se_origami_bright_wipe():
    dur = 0.65
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(77)
    noise = rng.standard_normal(n).astype(np.float32)
    riser = np.where(t < 0.14, (t / 0.14) ** 2.2, np.exp(-(t - 0.14) * 15.0))
    whoosh = np.convolve(noise, np.ones(9) / 9.0, mode="same") * riser * 0.52
    dt = np.maximum(0.0, t - 0.14)
    gate = (t >= 0.14).astype(np.float32)
    f_sub = 44.0 + 68.0 * np.exp(-dt * 22.0)
    hit = gate * np.sin(2 * np.pi * np.cumsum(f_sub * gate) / SR) * np.exp(-dt * 8.0) * 0.55
    bell = gate * (np.sin(2 * np.pi * 1318.5 * dt) * 0.22 + np.sin(2 * np.pi * 1760.0 * dt) * 0.14) * np.exp(-dt * 7.5)
    L = whoosh * 0.9 + hit + bell
    R = np.roll(whoosh, 30) * 0.9 + hit + bell * 0.95
    return np.clip(np.stack([L, R], axis=1) * 0.62, -0.95, 0.95)


def synth_se_airy_swish():
    dur = 0.42
    n = int(SR * dur)
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(512)
    noise = rng.standard_normal(n).astype(np.float32)
    env = np.sin(np.pi * np.clip(t / dur, 0.0, 1.0)) ** 1.6
    air = np.convolve(noise, np.ones(12) / 12.0, mode="same") * env * 0.34
    L = air
    R = np.roll(air, 40)
    return np.clip(np.stack([L, R], axis=1) * 0.55, -0.95, 0.95)


def add_stereo(bus, clip, start_s, gain=1.0):
    i0 = int(round(start_s * SR))
    if i0 < 0:
        clip = clip[-i0:]
        i0 = 0
    i1 = min(len(bus), i0 + len(clip))
    if i1 > i0:
        bus[i0:i1] += clip[:i1 - i0] * gain


def measure_loudnorm(wav_path):
    cmd = ["ffmpeg", "-i", wav_path, "-af", "loudnorm=I=-16:TP=-1.5:LRA=7:print_format=json", "-f", "null", "-"]
    _, err = run_cmd(cmd)
    m = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", err, re.S)
    if not m:
        raise RuntimeError(f"Could not parse loudnorm JSON:\n{err[-800:]}")
    return json.loads(m.group(0))


def main():
    print("=== Building 30.0s Master Audio MA (48kHz / 24-bit Stereo) ===")

    # 1. Load approved Suno v6 Pro WAV Master BGM (32.68s)
    bgm_path = os.path.join(MASTERS_DIR, "cvn_iida_rugby_sports_cm_take02_master_48k24b.wav")
    bgm_raw = load_wav_float(bgm_path, channels=2)
    bgm = np.zeros((N_SAMPLES, 2), dtype=np.float32)
    copy_len = min(len(bgm_raw), N_SAMPLES)
    bgm[:copy_len] = bgm_raw[:copy_len]

    # Lift BGM so energetic sports guitars/drums drive cleanly between narration
    bgm *= 10 ** (5.2 / 20.0)

    t_all = np.arange(N_SAMPLES, dtype=np.float32) / SR
    fade_in = np.clip(t_all / 0.03, 0.0, 1.0)
    # Musical S-curve fade-out during closing hold (28.00s -> 29.85s)
    fo_u = np.clip((29.85 - t_all) / (29.85 - 28.00), 0.0, 1.0)
    fade_out = 0.5 - 0.5 * np.cos(np.pi * fo_u)
    bgm *= (fade_in * fade_out)[:, None]

    # 2. Process 5 narration cuts with natural auto-fit into 30s cut windows
    # CUT1: 0.00-5.80 (5.8s), CUT2: 5.80-11.60 (5.8s), CUT3: 11.60-20.40 (8.8s),
    # CUT4: 20.40-26.80 (6.4s), CUT5: 26.80-30.00 (3.2s)
    na_specs = [
        (1,  0.25, 5.25,  0.00,  5.80, 0.11),
        (2,  6.10, 5.20,  5.80, 11.60, 0.11),
        (3, 11.95, 8.15, 11.60, 20.40, 0.11),
        (4, 20.75, 5.75, 20.40, 26.80, 0.11),
        (5, 27.15, 2.40, 26.80, 30.00, 0.10),
    ]

    na_bus = np.zeros((N_SAMPLES, 2), dtype=np.float32)
    na_timeline = []
    for idx, start_s, max_dur, cut_s, cut_e, max_p in na_specs:
        mono, atempo, raw_dur = process_narration_autofit(idx, max_dur_s=max_dur, max_pause_s=max_p)
        dur_s = len(mono) / SR
        end_s = start_s + dur_s
        fits = bool(end_s <= cut_e - 0.06)
        if not fits:
            print(f"[WARN] na_cut{idx} ends at {end_s:.3f}s (cut end {cut_e:.2f}s)")
        st_na = np.stack([mono, mono], axis=1)
        add_stereo(na_bus, st_na, start_s, gain=1.06)
        na_timeline.append({
            "cut": idx,
            "start_s": round(start_s, 3),
            "raw_trimmed_s": round(raw_dur, 3),
            "dur_s": round(dur_s, 3),
            "end_s": round(end_s, 3),
            "cut_window": [cut_s, cut_e],
            "atempo": round(atempo, 3),
            "fits_window": fits,
        })
        print(f"NA Cut {idx}: start={start_s:.2f}s, raw={raw_dur:.2f}s -> dur={dur_s:.3f}s ({atempo:.2f}x), end={end_s:.3f}s [{cut_s:.2f}-{cut_e:.2f}s] fits={fits}")

    # 3. Smooth sidechain ducking
    na_abs = np.abs(na_bus[:, 0])
    hop = int(SR * 0.01)
    n_blocks = N_SAMPLES // hop
    blk_rms = np.sqrt(np.mean(na_abs[:n_blocks * hop].reshape(n_blocks, hop) ** 2, axis=1))
    is_speech = (blk_rms > 0.014).astype(np.float32)
    dilated = np.zeros_like(is_speech)
    for k in range(n_blocks):
        if is_speech[k] > 0.5:
            dilated[max(0, k - 7):min(n_blocks, k + 15)] = 1.0
    ker = np.hanning(15 + 2)[1:-1]
    ker /= ker.sum()
    duck_amt = np.convolve(dilated, ker, mode="same")
    duck_gain_blk = 1.0 - duck_amt * (1.0 - 10 ** (-6.8 / 20.0))
    t_blk = (np.arange(n_blocks) + 0.5) * hop / SR
    closing_atten = np.where(t_blk >= 26.60, np.interp(t_blk, [26.60, 27.10, 30.0], [1.0, 0.58, 0.58]), 1.0)
    duck_gain_blk *= closing_atten
    duck_gain = np.interp(np.arange(N_SAMPLES), np.arange(n_blocks) * hop, duck_gain_blk).astype(np.float32)
    bgm_ducked = bgm * duck_gain[:, None]

    # 4. Synthesize & place 6 broadcast SE cues synced to AE timeline
    se_bus = np.zeros((N_SAMPLES, 2), dtype=np.float32)
    se_events = [
        ("SE1: Impact+Whistle",    0.02, synth_se_impact_whistle(),     0.76),
        ("SE2: ShutterWhoosh",     5.68, synth_se_shutter_whoosh(),     0.74),
        ("SE3: OrigamiSlash",     11.48, synth_se_origami_slash(),      0.74),
        ("SE4: RibbonSnap",       14.95, synth_se_ribbon_snap(),        0.66),
        ("SE5: OrigamiBrightWipe",20.28, synth_se_origami_bright_wipe(),0.74),
        ("SE6: AirySwish",        26.66, synth_se_airy_swish(),         0.68),
    ]
    for name, st_s, clip, gn in se_events:
        add_stereo(se_bus, clip, st_s, gain=gn)
        print(f"Placed {name} at {st_s:.2f}s (dur={len(clip)/SR:.2f}s)")

    # 5. Pre-mix + 2-pass EBU R128 loudnorm (-16 LUFS / -1.5 dBTP)
    pre_mix = bgm_ducked + na_bus + se_bus
    pre_peak = float(np.max(np.abs(pre_mix)))
    if pre_peak > 0.92:
        pre_mix *= (0.92 / pre_peak)

    pre_wav = os.path.join(TMP_DIR, "cm_pre_master_30s.wav")
    final_wav = os.path.join(MASTERS_DIR, "cm_master_audio_30s_48k24b.wav")
    save_wav_24bit(pre_wav, pre_mix)

    stats1 = measure_loudnorm(pre_wav)
    ln_filter = (
        f"loudnorm=I=-16:TP=-1.5:LRA=7:"
        f"measured_I={stats1['input_i']}:"
        f"measured_TP={stats1['input_tp']}:"
        f"measured_LRA={stats1['input_lra']}:"
        f"measured_thresh={stats1['input_thresh']}:"
        f"offset={stats1['target_offset']}:"
        f"linear=true:print_format=json"
    )
    run_cmd([
        "ffmpeg", "-y", "-i", pre_wav,
        "-af", ln_filter,
        "-t", "30.000",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le",
        final_wav
    ])
    final_stats = measure_loudnorm(final_wav)
    print("Final 30s Master loudnorm:", json.dumps(final_stats))

    # 6. Visual Audit Board PNG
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

    f_title, f_sub, f_small = get_font(22), get_font(17), get_font(14)
    margin_l, margin_r = 70, 40
    pw = W - margin_l - margin_r
    cut_bounds = [0.0, 5.8, 11.6, 20.4, 26.8, 30.0]

    def tx(sec):
        return int(margin_l + (sec / 30.0) * pw)

    status_col = (74, 222, 128) if qc_pass else (248, 113, 113)
    draw.rectangle([0, 0, W, 64], fill=(15, 23, 42))
    draw.text((28, 18), f"CM 30s PHOTO HYBRID MASTER AUDIO AUDIT BOARD  |  QC: {'PASS' if qc_pass else 'CHECK'}", fill=status_col, font=f_title)
    draw.text((1020, 22), f"48kHz/24bit | {dur_actual:.3f}s | {i_lufs:.2f} LUFS | TP {tp_db:.2f} dBTP | LRA {lra:.2f} LU", fill=(226, 232, 240), font=f_sub)

    p1_y0, p1_y1 = 105, 385
    p1_mid = (p1_y0 + p1_y1) // 2
    p1_h = (p1_y1 - p1_y0) // 2 - 8
    draw.text((margin_l, 78), "1. Final 30.0s Master Waveform (L: Cyan / R: Rose) - Cut Bounds (Yellow), NA Spans (Green), SE (Orange)", fill=(248, 250, 252), font=f_sub)
    draw.rectangle([margin_l, p1_y0, margin_l + pw, p1_y1], fill=(17, 27, 46), outline=(51, 65, 85))

    for item in na_timeline:
        x0, x1 = tx(item["start_s"]), tx(item["end_s"])
        draw.rectangle([x0, p1_y0 + 1, x1, p1_y1 - 1], fill=(22, 54, 48))
        draw.text(((x0 + x1) // 2 - 48, p1_y0 + 6), f"NA{item['cut']} {item['dur_s']:.2f}s", fill=(134, 239, 172), font=f_small)

    draw.line([(margin_l, p1_mid), (margin_l + pw, p1_mid)], fill=(51, 65, 85), width=1)
    spp = max(1, len(final_st) // pw)
    for x in range(pw):
        i0 = x * spp
        i1 = min(len(final_st), i0 + spp)
        if i1 <= i0:
            break
        segL, segR = final_st[i0:i1, 0], final_st[i0:i1, 1]
        draw.line([(margin_l + x, int(p1_mid - np.max(segL) * p1_h)), (margin_l + x, int(p1_mid - np.min(segL) * p1_h))], fill=(56, 189, 248), width=1)
        draw.line([(margin_l + x, int(p1_mid - np.max(segR) * p1_h)), (margin_l + x, int(p1_mid - np.min(segR) * p1_h))], fill=(244, 63, 94), width=1)

    for cb in cut_bounds:
        cx = tx(cb)
        draw.line([(cx, p1_y0), (cx, p1_y1)], fill=(250, 204, 21), width=2)
        draw.text((cx + 4, p1_y1 - 20), f"{cb:.1f}s", fill=(250, 204, 21), font=f_small)
    for name, st_s, _, _ in se_events:
        sx = tx(st_s)
        draw.line([(sx, p1_y0), (sx, p1_y1)], fill=(251, 146, 60), width=1)
        draw.text((sx + 3, p1_y1 - 38), name.split(":")[0], fill=(253, 186, 116), font=f_small)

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

    p3_y0, p3_y1 = 735, 1065
    p3_h = p3_y1 - p3_y0
    draw.text((margin_l, 708), "3. Master Spectrogram (0 - 16 kHz)", fill=(248, 250, 252), font=f_sub)
    mono_fin = 0.5 * (final_st[:, 0] + final_st[:, 1])
    freqs, _, Sxx = spectrogram(mono_fin, fs=SR, nperseg=1024, noverlap=512)
    f_mask = freqs <= 16000
    S_norm = np.clip((10.0 * np.log10(np.maximum(Sxx[f_mask, :], 1e-12)) + 105.0) / 90.0, 0.0, 1.0)
    r = np.clip(255 * np.power(S_norm, 0.75) * 1.15, 0, 255).astype(np.uint8)
    g = np.clip(255 * np.power(np.maximum(0, S_norm - 0.35) / 0.65, 1.25), 0, 255).astype(np.uint8)
    b = np.clip(255 * np.sin(S_norm * np.pi * 0.92) * 0.95 + 25 * S_norm, 0, 255).astype(np.uint8)
    spec_img = Image.fromarray(np.stack([r, g, b], axis=-1)[::-1, :, :], mode="RGB").resize((pw, p3_h), Image.Resampling.BILINEAR)
    img.paste(spec_img, (margin_l, p3_y0))
    draw.rectangle([margin_l, p3_y0, margin_l + pw, p3_y1], outline=(51, 65, 85))
    for cb in cut_bounds:
        draw.line([(tx(cb), p3_y0), (tx(cb), p3_y1)], fill=(250, 204, 21), width=1)

    draw.rectangle([margin_l, 1090, margin_l + pw, 1255], fill=(15, 23, 42), outline=(51, 65, 85))
    draw.text((margin_l + 18, 1106), "4. 30s Timeline & QC Verification Summary", fill=(248, 250, 252), font=f_sub)
    draw.text((margin_l + 18, 1138), "BGM: Suno v6 Pro WAV Master (30s full)  |  MC: Google TTS Fenrir (5 cuts, auto-fit)  |  SE: 6 Hybrid Broadcast Cues", fill=(203, 213, 225), font=f_small)
    for idx_c, x in enumerate(na_timeline):
        col = (134, 239, 172) if x["fits_window"] else (248, 113, 113)
        draw.text((margin_l + 18 + idx_c * 360, 1168), f"C{x['cut']}:{x['start_s']:.1f}-{x['end_s']:.1f}s ({x['atempo']:.2f}x) [{'OK' if x['fits_window'] else 'NG'}]", fill=col, font=f_small)
    draw.text((margin_l + 18, 1205), "SE: " + " | ".join([f"{n.split(':')[0]}@{s:.2f}s" for n, s, _, _ in se_events]), fill=(253, 186, 116), font=f_small)

    board_path = os.path.join(MASTERS_DIR, "cm_master_audio_30s_audit_board.png")
    img.save(board_path)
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
        "qc_pass": qc_pass,
    }
    with open(os.path.join(MASTERS_DIR, "cm_master_audio_30s_report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(f"Saved: {final_wav}")
    print(f"QC PASS = {qc_pass}")
    if not qc_pass:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
