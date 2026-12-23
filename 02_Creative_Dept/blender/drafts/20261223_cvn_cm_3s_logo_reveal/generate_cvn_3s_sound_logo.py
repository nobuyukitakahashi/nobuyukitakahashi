#!/usr/bin/env python3
"""
CVN 4-Second Broadcast CM Sound Logo & Master Video Muxer (v4.0 Crisp High-Transient Snap Edition)
==================================================================================================
Synthesizes a razor-sharp, high-transient 48kHz / 24-bit stereo broadcast sound logo synchronized
frame-for-frame with the 120-frame (29.97fps = 4.0040s) Blender 5.3 Wide-Frame Overshoot Logo Reveal:
  - 0.00s..0.06s (F01..F02): Sharp optical laser ignition burst (FM prism spark + 1.5ms transient edge)
  - 0.04s..0.52s (F02..F16): Center-to-extreme-wide stereo burst (120 crisp micro-laser grains expanding past L/R)
  - 0.48s..0.95s (F15..F29): High-acceleration wide-to-center vacuum whip riser + 25ms pre-impact micro-pinch
  - 0.968s       (F29..F30): High-transient crystalline snap lock (0.8ms prism click + tight punchy sub-drop
                             155Hz->41.2Hz + synchronized razor-crisp Eadd9 FM crystal chord hit)
  - 1.08s..2.18s (F33..F65): Crisp glossy edge laser sheen sweeping L->R across beveled #00AC7C glyphs
  - 2.20s..4.004s(F66..F120): Clean corporate emerald chord decay & zero-crossing cosine fade-out (0 clicks)

Also multiplexes rendered 120 PNG frames + 48kHz/24bit WAV into:
  1. Broadcast White-Studio MP4 (1920x1080, 29.97fps, 4.004s, H.264 yuv420p, AAC 320kbps)
  2. Transparent Overlay MOV (1920x1080, 29.97fps, 4.004s, Apple ProRes 4444 yuva444p10le + PCM 24-bit)
  3. 4-Phase Storyboard & Benchmark Comparison Audit Boards
"""
from __future__ import annotations

import math
from pathlib import Path
import shutil
import subprocess
import wave
from PIL import Image
import numpy as np
from scipy import signal

PROJECT_DIR = Path(__file__).resolve().parent
SR = 48000
N_FRAMES = 120
DURATION = N_FRAMES * 1.001 / 30.0  # Exact 4.0040 seconds (120 frames @ 29.97fps)
N_SAMPLES = int(round(SR * DURATION))


def _pan_gains(pan: float | np.ndarray) -> tuple[float | np.ndarray, float | np.ndarray]:
    p = np.clip(pan, -1.0, 1.0)
    return np.sqrt(0.5 * (1.0 - p)), np.sqrt(0.5 * (1.0 + p))


def synthesize_sound_logo(wav_path: Path) -> None:
    t = np.linspace(0.0, DURATION, N_SAMPLES, endpoint=False, dtype=np.float64)
    rng = np.random.default_rng(20261224)

    left = np.zeros(N_SAMPLES, dtype=np.float64)
    right = np.zeros(N_SAMPLES, dtype=np.float64)

    noise_l = rng.standard_normal(N_SAMPLES)
    noise_r = rng.standard_normal(N_SAMPLES)

    # --------------------------------------------------------------------------
    # 1. Optical Laser Core Ignition Transient at F01 (t = 0.012s)
    # --------------------------------------------------------------------------
    t_ign = 0.012
    m_ign = (t >= t_ign) & (t < t_ign + 0.16)
    di = t[m_ign] - t_ign
    ign_atk = 1.0 - np.exp(-di * 1800.0)
    # Fast upward prism chirp (1.6kHz -> 7.8kHz) + crisp metallic spark
    ign_phase = 2.0 * math.pi * (1650.0 * di + 34000.0 * (di ** 1.85))
    ign_chirp = np.sin(ign_phase + 0.9 * np.sin(ign_phase * 1.414)) * ign_atk * np.exp(-di * 38.0) * 0.20
    sos_ign = signal.butter(3, [2600.0 / (SR * 0.5), 14500.0 / (SR * 0.5)], btype="bandpass", output="sos")
    ign_burst_l = signal.sosfilt(sos_ign, noise_l)[m_ign] * ign_atk * np.exp(-di * 58.0) * 0.22
    ign_burst_r = signal.sosfilt(sos_ign, noise_r)[m_ign] * ign_atk * np.exp(-di * 58.0) * 0.22
    left[m_ign] += ign_chirp + ign_burst_l
    right[m_ign] += ign_chirp + ign_burst_r

    # --------------------------------------------------------------------------
    # 2. 120 Razor-Crisp Micro-Laser Grains: Center -> Extreme Wide L/R -> Snap Center (0.02s..0.825s)
    # --------------------------------------------------------------------------
    shimmer_pool = [
        659.25, 739.99, 830.61, 987.77, 1174.66, 1318.51, 1479.98, 1661.22,
        1975.53, 2217.46, 2489.02, 2637.02, 2959.96, 3322.44, 3951.07, 4978.03, 5274.04, 6644.88,
    ]
    n_grains = 120
    for idx in range(n_grains):
        frac = idx / float(n_grains - 1)
        # Accelerate grain density sharply toward the 0.851s (F25.5) convergence snap!
        gt = 0.020 + (1.0 - (1.0 - frac) ** 1.55) * 0.798 + float(rng.uniform(-0.004, 0.004))
        gt = max(0.014, min(0.822, gt))
        # Stereo envelope follows camera-frustum overshoot: Center (0.0) -> Extreme Wide (+-0.96 at frac=0.45) -> Center (0.0)
        pan_width = math.sin(min(1.0, frac ** 0.85) * math.pi)
        side = 1.0 if (idx % 2 == 0) else -1.0
        g_pan = float(np.clip(side * pan_width * (0.65 + 0.33 * math.sin(idx * 1.618)), -0.96, 0.96))

        pool_idx = min(len(shimmer_pool) - 1, int(frac * (len(shimmer_pool) - 4)) + int(rng.integers(0, 4)))
        gf = shimmer_pool[pool_idx]
        dur_g = 0.085 if frac < 0.72 else 0.045
        g_mask = (t >= gt) & (t < gt + dur_g)
        dt = t[g_mask] - gt
        if dt.size == 0:
            continue
        # Crisp FM crystalline transient (0.9ms attack, tight decay -> zero muddy smear!)
        fm_mod = 0.85 * np.exp(-dt * 105.0) * np.sin(2.0 * math.pi * (gf * 2.414) * dt)
        g_sig = np.sin(2.0 * math.pi * gf * dt + fm_mod)
        g_env = (1.0 - np.exp(-dt * 1550.0)) * np.exp(-dt * (52.0 + 34.0 * frac)) * (0.024 + 0.014 * frac)
        gl, gr = _pan_gains(g_pan)
        left[g_mask] += g_sig * g_env * gl
        right[g_mask] += g_sig * g_env * gr

    # --------------------------------------------------------------------------
    # 3. Wide-Outward Swoosh -> High-Velocity Vacuum Whip Suck-In (0.04s..0.846s)
    # --------------------------------------------------------------------------
    out_bands = [
        (0.12, 0.095, 450, 1800, -0.80, 0.15),
        (0.21, 0.105, 950, 3800, 0.84, 0.16),
        (0.31, 0.105, 1800, 7600, -0.94, 0.17),
        (0.40, 0.095, 2400, 9800, 0.96, 0.16),
    ]
    for ct, wt, flo, fhi, pan, gain in out_bands:
        sos = signal.butter(3, [flo / (SR * 0.5), fhi / (SR * 0.5)], btype="bandpass", output="sos")
        bl = signal.sosfilt(sos, noise_l)
        br = signal.sosfilt(sos, noise_r)
        env = np.exp(-0.5 * ((t - ct) / wt) ** 2) * gain
        gl, gr = _pan_gains(pan)
        left += bl * env * gl
        right += br * env * gr

    # High-velocity inward whip suck-in riser (0.42s..0.846s -> sharp exponential pull into t_hit=0.851s!)
    m_whip = (t >= 0.42) & (t < 0.846)
    tw = (t[m_whip] - 0.42) / (0.846 - 0.42)  # 0.0 -> 1.0
    whip_phase = 2.0 * math.pi * (230.0 * (t[m_whip] - 0.42) + 440.0 * (tw ** 3.6))
    pinch = np.where(tw < 0.94, tw ** 2.3, np.cos((tw - 0.94) / 0.06 * (math.pi * 0.5)) ** 2 * (0.94 ** 2.3))
    whip_tone = np.sin(whip_phase + 0.45 * np.sin(whip_phase * 2.0)) * pinch * 0.22

    sos_whip_hi = signal.butter(3, [2200.0 / (SR * 0.5), 13500.0 / (SR * 0.5)], btype="bandpass", output="sos")
    whip_air_l = signal.sosfilt(sos_whip_hi, noise_l)[m_whip] * (pinch ** 1.25) * 0.29
    whip_air_r = signal.sosfilt(sos_whip_hi, noise_r)[m_whip] * (pinch ** 1.25) * 0.29
    collapse = 1.0 - (tw ** 1.6)
    left[m_whip] += whip_tone + whip_air_l * (0.5 + 0.5 * collapse) + whip_air_r * (0.5 - 0.5 * collapse)
    right[m_whip] += whip_tone + whip_air_r * (0.5 + 0.5 * collapse) + whip_air_l * (0.5 - 0.5 * collapse)

    # Master pre-snap vacuum gate (0.825s..0.850s): ducks lingering pre-hit tails by -16dB right before impact for razor snap!
    m_gate = (t >= 0.825) & (t < 0.851)
    u_gate = (t[m_gate] - 0.825) / (0.851 - 0.825)
    duck_curve = 1.0 - 0.84 * (np.sin(u_gate * math.pi) ** 1.4)
    left[m_gate] *= duck_curve
    right[m_gate] *= duck_curve

    # --------------------------------------------------------------------------
    # 4. Razor-Crisp Crystalline Convergence Snap Lock at t = 0.851s (Frame 25.5 Exact!)
    # --------------------------------------------------------------------------
    t_hit = 0.851
    m_hit = t >= t_hit
    dh = t[m_hit] - t_hit

    # 4a. Ultra-fast 0.5ms transient prism snap click + pitch-drop transient
    snap_atk = 1.0 - np.exp(-dh * 3400.0)
    snap_click_phase = 2.0 * math.pi * (1318.51 * dh + 52.0 * (1.0 - np.exp(-dh * 150.0)))
    snap_prism = (
        np.sin(snap_click_phase + 1.40 * np.exp(-dh * 165.0) * np.sin(snap_click_phase * 2.73))
        * snap_atk
        * np.exp(-dh * 56.0)
        * 0.31
    )
    sos_transient = signal.butter(2, [3800.0 / (SR * 0.5), 15500.0 / (SR * 0.5)], btype="bandpass", output="sos")
    transient_l = signal.sosfilt(sos_transient, noise_l)[m_hit] * snap_atk * np.exp(-dh * 155.0) * 0.27
    transient_r = signal.sosfilt(sos_transient, noise_r)[m_hit] * snap_atk * np.exp(-dh * 155.0) * 0.27

    # 4b. Tight, punchy modern broadcast sub-impact (155Hz -> 41.2Hz E1 pitch drop, fast tight decay)
    sub_atk = 1.0 - np.exp(-dh * 1200.0)
    sub_phase = 2.0 * math.pi * (41.203 * dh + 2.40 * (1.0 - np.exp(-dh * 54.0)))
    punch_phase = 2.0 * math.pi * (82.407 * dh + 2.15 * (1.0 - np.exp(-dh * 70.0)))
    sub_lock = (
        np.sin(sub_phase) * np.exp(-dh * 14.0) * 0.34
        + np.sin(punch_phase) * np.exp(-dh * 23.0) * 0.23
    ) * sub_atk

    # 4c. High-clarity upper diamond harmonic ping (B6 1975.5Hz + E7 2637.0Hz + G#7 3322.4Hz)
    diamond_ping = (
        np.sin(2.0 * math.pi * 1975.53 * dh) * np.exp(-dh * 26.0) * 0.11
        + np.sin(2.0 * math.pi * 2637.02 * dh) * np.exp(-dh * 34.0) * 0.10
        + np.sin(2.0 * math.pi * 3322.44 * dh) * np.exp(-dh * 48.0) * 0.07
    ) * snap_atk

    left[m_hit] += sub_lock + snap_prism + transient_l + diamond_ping * 0.94
    right[m_hit] += sub_lock + snap_prism + transient_r + diamond_ping * 1.06

    # --------------------------------------------------------------------------
    # 5. Synchronized Crisp Corporate Emerald Chord Lock (Eadd9: E3, E4, B4, F#5, G#5, B5, E6)
    # --------------------------------------------------------------------------
    chord_notes = [
        (0.851, 164.81, 0.13, 1.85, 0.00),   # E3 crisp warm anchor
        (0.851, 329.63, 0.19, 1.55, -0.08),  # E4 fundamental body
        (0.854, 493.88, 0.16, 1.65, 0.16),   # B4 fifth clarity
        (0.857, 739.99, 0.15, 1.75, -0.26),  # F#5 add9 modern brilliance
        (0.860, 830.61, 0.15, 1.82, 0.28),   # G#5 major third shine
        (0.863, 987.77, 0.13, 1.98, -0.34),  # B5 air clarity
        (0.866, 1318.51, 0.12, 2.15, 0.22),  # E6 crystalline crown
    ]
    for nt_start, freq, amp, decay, pan in chord_notes:
        mn = t >= nt_start
        dn = t[mn] - nt_start
        fm_idx = 1.45 * np.exp(-dn * 26.0) + 0.18 * np.exp(-dn * 3.2)
        mod = fm_idx * np.sin(2.0 * math.pi * (freq * 2.0) * dn)
        tone_a = np.sin(2.0 * math.pi * freq * dn + mod)
        tone_b = np.sin(2.0 * math.pi * (freq * 1.0018) * dn) * 0.42
        atk = 1.0 - np.exp(-dn * 850.0)
        env = atk * (0.38 * np.exp(-dn * (decay * 2.6)) + 0.62 * np.exp(-dn * decay)) * amp
        gl, gr = _pan_gains(pan)
        left[mn] += (tone_a + tone_b) * env * gl
        right[mn] += (tone_a * 0.96 + tone_b * 1.04) * env * gr

    # --------------------------------------------------------------------------
    # 6. Diagonal Light-Sweep Gloss Sparkle (1.02s..2.05s = F30..F62 L->R Bevel Highlight)
    # --------------------------------------------------------------------------
    sweep_sparkles = [
        (1.06, 1975.53, -0.48, 0.052),
        (1.18, 2217.46, -0.26, 0.048),
        (1.30, 2489.02, -0.04, 0.050),
        (1.42, 2637.02, 0.18, 0.054),
        (1.55, 3322.44, 0.38, 0.046),
        (1.68, 3951.07, 0.54, 0.040),
    ]
    for st_t, sf, sp_pan, s_amp in sweep_sparkles:
        ms = (t >= st_t) & (t < st_t + 0.36)
        ds = t[ms] - st_t
        s_sig = np.sin(2.0 * math.pi * sf * ds + 0.4 * np.exp(-ds * 30.0) * np.sin(2.0 * math.pi * sf * 2.0 * ds))
        s_env = (1.0 - np.exp(-ds * 1200.0)) * np.exp(-ds * 14.0) * s_amp
        gl, gr = _pan_gains(sp_pan)
        left[ms] += s_sig * s_env * gl
        right[ms] += s_sig * s_env * gr

    sos_hi = signal.butter(2, [5200.0 / (SR * 0.5), 13500.0 / (SR * 0.5)], btype="bandpass", output="sos")
    sheen_l = signal.sosfilt(sos_hi, noise_l)
    sheen_r = signal.sosfilt(sos_hi, noise_r)
    sheen_env = np.exp(-0.5 * ((t - 1.42) / 0.25) ** 2) * 0.055
    sheen_pan = np.clip((t - 1.42) / 0.44, -0.65, 0.65)
    s_gl, s_gr = _pan_gains(sheen_pan)
    left += sheen_l * sheen_env * s_gl
    right += sheen_r * sheen_env * s_gr

    # --------------------------------------------------------------------------
    # 7. Tight Studio Early Reflections + Re-apply Pre-Snap Pinch so Reverb Never Smears the Impact!
    # --------------------------------------------------------------------------
    for delay_ms, gain in [(19.0, 0.14), (37.0, 0.09), (61.0, 0.055)]:
        d_samp = int(round(SR * delay_ms / 1000.0))
        if d_samp < N_SAMPLES:
            l_copy = left.copy()
            r_copy = right.copy()
            left[d_samp:] += r_copy[:-d_samp] * gain
            right[d_samp:] += l_copy[:-d_samp] * gain

    left[m_gate] *= duck_curve
    right[m_gate] *= duck_curve

    head_n = int(0.003 * SR)
    left[:head_n] *= np.linspace(0.0, 1.0, head_n)
    right[:head_n] *= np.linspace(0.0, 1.0, head_n)

    # Smooth zero-crossing cosine fade over final 0.42s of the 4.004s hold
    tail_n = int(0.42 * SR)
    tail_curve = 0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, tail_n)))
    left[-tail_n:] *= tail_curve
    right[-tail_n:] *= tail_curve

    # Preserve transient punch (light transparent soft-knee only above 0.85, normalized to -1.8 dBFS = 0.8128)
    stereo = np.stack([left, right], axis=1)
    raw_peak = float(np.max(np.abs(stereo)))
    if raw_peak > 1e-6:
        stereo = stereo / raw_peak
    stereo = np.tanh(stereo * 1.08) / math.tanh(1.08)
    stereo = stereo * 0.81283  # Exact -1.80 dBFS true-peak safe broadcast master

    pcm32 = np.clip(np.round(stereo * 8388607.0), -8388608, 8388607).astype(np.int32)
    b0 = (pcm32 & 0xFF).astype(np.uint8)
    b1 = ((pcm32 >> 8) & 0xFF).astype(np.uint8)
    b2 = ((pcm32 >> 16) & 0xFF).astype(np.uint8)
    raw24 = np.stack([b0, b1, b2], axis=-1).tobytes()

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(3)
        wf.setframerate(SR)
        wf.writeframes(raw24)
    print(f"Synthesized 48kHz/24bit high-transient 4s sound logo: {wav_path} ({DURATION:.4f}s)")


def mux_videos_and_build_board(wav_path: Path) -> None:
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise RuntimeError("ffmpeg not found in PATH")

    white_pattern = str(PROJECT_DIR / "frames_white" / "frame_%04d.png")
    alpha_pattern = str(PROJECT_DIR / "frames_alpha" / "frame_%04d.png")

    mp4_out = PROJECT_DIR / "cvn_cm_logo_reveal_4s_white_2997fps.mp4"
    mov_alpha_out = PROJECT_DIR / "cvn_cm_logo_reveal_4s_alpha_overlay.mov"

    # 1. Broadcast White-Studio MP4 (29.97fps = 30000/1001, 120 frames = 4.004s, H.264 High Profile, yuv420p, AAC 320k)
    cmd_mp4 = [
        ffmpeg_bin, "-y", "-v", "error",
        "-framerate", "30000/1001",
        "-i", white_pattern,
        "-i", str(wav_path),
        "-c:v", "libx264", "-preset", "slow", "-crf", "15",
        "-pix_fmt", "yuv420p",
        "-r", "30000/1001",
        "-c:a", "aac", "-b:a", "320k", "-ar", "48000",
        "-shortest", "-movflags", "+faststart",
        str(mp4_out),
    ]
    subprocess.run(cmd_mp4, check=True)
    print("Muxed 4s broadcast MP4:", mp4_out)

    # 2. Broadcast Transparent Alpha Overlay MOV (ProRes 4444 yuva444p10le + 24-bit PCM)
    cmd_mov = [
        ffmpeg_bin, "-y", "-v", "error",
        "-framerate", "30000/1001",
        "-i", alpha_pattern,
        "-i", str(wav_path),
        "-c:v", "prores_ks", "-profile:v", "4444",
        "-pix_fmt", "yuva444p10le",
        "-r", "30000/1001",
        "-c:a", "pcm_s24le",
        "-shortest",
        str(mov_alpha_out),
    ]
    subprocess.run(cmd_mov, check=True)
    print("Muxed 4s transparent ProRes 4444 MOV:", mov_alpha_out)

    def load_rgb_resized(p: Path, size: tuple[int, int]) -> np.ndarray | None:
        if not p.is_file():
            return None
        with Image.open(p) as im:
            return np.asarray(im.convert("RGB").resize(size, Image.Resampling.LANCZOS))

    assets_dir = PROJECT_DIR / "assets"
    tw, th = 640, 360
    b1 = load_rgb_resized(assets_dir / "bench_F1_Burst_Streaks.png", (tw, th))
    b2 = load_rgb_resized(assets_dir / "bench_F2_3D_Pieces_FlyIn.png", (tw, th))
    b3 = load_rgb_resized(assets_dir / "bench_F3_Clean_White_Landing.png", (tw, th))

    c1 = load_rgb_resized(PROJECT_DIR / "frames_white" / "frame_0010.png", (tw, th))
    c2 = load_rgb_resized(PROJECT_DIR / "frames_white" / "frame_0022.png", (tw, th))
    c4 = load_rgb_resized(PROJECT_DIR / "frames_white" / "frame_0085.png", (tw, th))

    audit_dir = PROJECT_DIR / "audit_stills"
    audit_dir.mkdir(parents=True, exist_ok=True)
    if all(x is not None for x in (b1, b2, b3, c1, c2, c4)):
        comp_board = np.vstack([
            np.hstack([b1, b2, b3]),
            np.hstack([c1, c2, c4]),
        ])
        board_path = audit_dir / "benchmark_vs_cvn_comparison_board.png"
        Image.fromarray(comp_board).save(board_path)
        print("Saved side-by-side benchmark comparison board:", board_path)

    # 4-Phase Storyboard: F10 (Full-Frustum Burst), F18 (Off-Screen Helical Silk Vortex), F23 (Inward Whip Convergence & Crystal Flash), F85 (Clean 4s Corporate Hold)
    s1 = load_rgb_resized(PROJECT_DIR / "frames_white" / "frame_0010.png", (960, 540))
    s2 = load_rgb_resized(PROJECT_DIR / "frames_white" / "frame_0018.png", (960, 540))
    s3 = load_rgb_resized(PROJECT_DIR / "frames_white" / "frame_0023.png", (960, 540))
    s4 = load_rgb_resized(PROJECT_DIR / "frames_white" / "frame_0085.png", (960, 540))
    if all(x is not None for x in (s1, s2, s3, s4)):
        grid_4 = np.vstack([np.hstack([s1, s2]), np.hstack([s3, s4])])
        Image.fromarray(grid_4).save(audit_dir / "cvn_4phase_storyboard.png")
        shutil.copy2(PROJECT_DIR / "frames_white" / "frame_0085.png", PROJECT_DIR / "cvn_cm_logo_reveal_hero_still.png")


def main() -> None:
    wav_path = PROJECT_DIR / "cvn_cm_4s_sound_logo_48k24b.wav"
    synthesize_sound_logo(wav_path)
    if (PROJECT_DIR / "frames_white" / "frame_0120.png").is_file():
        mux_videos_and_build_board(wav_path)


if __name__ == "__main__":
    main()
