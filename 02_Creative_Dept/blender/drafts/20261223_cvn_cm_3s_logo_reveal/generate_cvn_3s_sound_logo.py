#!/usr/bin/env python3
"""
CVN 3-Second Broadcast CM Sound Logo & Master Video Muxer (v3 Optical Silk Edition)
===================================================================================
Synthesizes a 48kHz / 24-bit stereo broadcast sound logo synchronized frame-for-frame
with the 90-frame (29.97fps = 3.003s) Blender 5.3 4,000-Fiber Optical Silk Logo Reveal:
  - 0.00s..0.96s (F01..F29): Silky stereo optical aura sweep + 64-grain crystalline light-fiber cascade
  - 0.86s..1.16s (F26..F35): Refined crystalline convergence chime & tight warm sub-bass lock
  - 0.90s..2.92s (F27..F87): Clean corporate emerald chord (Eadd9 shimmer) + glossy sweep sheen
  - 2.74s..3.003s          : Zero-crossing cosine tail fade-out (0 clicks/pops)

Also multiplexes rendered 90 PNG frames + 48kHz/24bit WAV into:
  1. Broadcast White-Studio MP4 (1920x1080, 29.97fps, H.264 yuv420p, AAC 320kbps)
  2. Transparent Overlay MOV (1920x1080, 29.97fps, Apple ProRes 4444 yuva444p10le + PCM 24-bit)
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
DURATION = 90.0 * 1.001 / 30.0  # Exact 3.0030 seconds (90 frames @ 29.97fps)
N_SAMPLES = int(round(SR * DURATION))


def synthesize_sound_logo(wav_path: Path) -> None:
    t = np.linspace(0.0, DURATION, N_SAMPLES, endpoint=False, dtype=np.float64)
    rng = np.random.default_rng(20261224)

    left = np.zeros(N_SAMPLES, dtype=np.float64)
    right = np.zeros(N_SAMPLES, dtype=np.float64)

    # 1. Silky Stereo Optical Stream Sweep (0.00s -> 1.08s, airy & refined)
    noise_l = rng.standard_normal(N_SAMPLES)
    noise_r = rng.standard_normal(N_SAMPLES)
    bands = [
        (0.16, 0.20, 320, 920, -0.40, 0.16),
        (0.36, 0.22, 750, 2400, -0.15, 0.18),
        (0.56, 0.20, 1600, 5200, 0.18, 0.19),
        (0.76, 0.16, 3200, 10500, 0.42, 0.16),
    ]
    for center_t, width_t, f_lo, f_hi, pan, gain in bands:
        sos = signal.butter(3, [f_lo / (SR * 0.5), f_hi / (SR * 0.5)], btype="bandpass", output="sos")
        bl = signal.sosfilt(sos, noise_l)
        br = signal.sosfilt(sos, noise_r)
        env = np.exp(-0.5 * ((t - center_t) / width_t) ** 2) * gain
        gl = math.sqrt(0.5 * (1.0 - pan))
        gr = math.sqrt(0.5 * (1.0 + pan))
        left += bl * env * gl
        right += br * env * gr

    # Smooth harmonic silk lift (164.8Hz E3 -> 659.25Hz E5 convergence glide)
    mask_rise = t < 0.94
    tr = t[mask_rise]
    phase_rise = 2.0 * math.pi * (164.81 * tr + 260.0 * (tr ** 2.4))
    env_rise = np.sin(np.clip(tr / 0.94, 0.0, 1.0) * math.pi) ** 1.5 * 0.085
    left[mask_rise] += np.sin(phase_rise) * env_rise
    right[mask_rise] += np.sin(phase_rise + 0.42) * env_rise

    # 2. Thousands-of-Fibers Crystalline Shimmer Cascade (64 micro-harmonic light grains 0.03s..0.92s)
    # E major add9 / Lydian crystalline harmonic pool (E5..B7)
    shimmer_pool = [
        659.25, 739.99, 830.61, 987.77, 1174.66, 1318.51, 1479.98,
        1661.22, 1975.53, 2489.02, 2637.02, 2959.96, 3322.44, 3951.07, 4978.03, 5274.04,
    ]
    n_grains = 64
    for idx in range(n_grains):
        frac = idx / float(n_grains - 1)
        gt = 0.025 + (frac ** 0.92) * 0.86 + float(rng.uniform(-0.008, 0.008))
        gt = max(0.01, min(0.92, gt))
        # Ascend gently in register as fibers converge onto the logo
        pool_center = int(frac * (len(shimmer_pool) - 5))
        gf = shimmer_pool[min(len(shimmer_pool) - 1, pool_center + int(rng.integers(0, 5)))]
        g_pan = float(np.clip(math.sin(idx * 1.618 * math.pi) * 0.78, -0.82, 0.82))
        g_mask = (t >= gt) & (t < gt + 0.19)
        dt = t[g_mask] - gt
        if dt.size == 0:
            continue
        g_sig = np.sin(2.0 * math.pi * gf * dt + 0.35 * np.sin(2.0 * math.pi * (gf * 2.001) * dt))
        g_env = (1.0 - np.exp(-dt * 620.0)) * np.exp(-dt * 26.0) * 0.028
        left[g_mask] += g_sig * g_env * math.sqrt(0.5 * (1.0 - g_pan))
        right[g_mask] += g_sig * g_env * math.sqrt(0.5 * (1.0 + g_pan))

    # 3. Crystalline Materialization Convergence Lock at t = 0.88s (Frame ~26..33)
    t_hit = 0.88
    m_hit = t >= t_hit
    dh = t[m_hit] - t_hit
    sub_phase = 2.0 * math.pi * (55.0 * dh + 2.4 * (1.0 - np.exp(-dh * 34.0)))
    sub_sig = np.sin(sub_phase) * np.exp(-dh * 8.0) * 0.34
    crystal_ping = (
        np.sin(2.0 * math.pi * 1975.53 * dh) * np.exp(-dh * 38.0) * 0.09
        + np.sin(2.0 * math.pi * 2637.02 * dh) * np.exp(-dh * 52.0) * 0.07
    )
    left[m_hit] += sub_sig + crystal_ping * 0.95
    right[m_hit] += sub_sig + crystal_ping * 1.05

    # 4. Light-Sweep Shimmer & Clean Corporate Emerald Brand Chord (Eadd9: E4, B4, F#5, G#5, B5, E6)
    chord_notes = [
        (0.87, 329.63, 0.20, 1.85, 0.00),  # E4 warm foundation
        (0.90, 493.88, 0.17, 1.95, -0.18), # B4 fifth
        (0.94, 739.99, 0.15, 2.15, 0.22),  # F#5 add9 modern sparkle
        (0.99, 830.61, 0.15, 2.25, -0.25), # G#5 major third brightness
        (1.04, 987.77, 0.13, 2.45, 0.28),  # B5 upper clarity
        (1.10, 1318.51, 0.11, 2.70, 0.06), # E6 sweep crown chime
    ]
    for nt_start, freq, amp, decay, pan in chord_notes:
        mn = t >= nt_start
        dn = t[mn] - nt_start
        mod = 0.75 * np.exp(-dn * 9.5) * np.sin(2.0 * math.pi * (freq * 2.0) * dn)
        tone_a = np.sin(2.0 * math.pi * freq * dn + mod)
        tone_b = np.sin(2.0 * math.pi * (freq * 1.0022) * dn) * 0.45
        atk = 1.0 - np.exp(-dn * 170.0)
        env = atk * np.exp(-dn * decay) * amp
        left[mn] += (tone_a + tone_b) * env * math.sqrt(0.5 * (1.0 - pan))
        right[mn] += (tone_a * 0.95 + tone_b * 1.05) * env * math.sqrt(0.5 * (1.0 + pan))

    # High airy sweep sheen (0.95s -> 1.72s matching diagonal glossy light sweep F26..F52)
    sos_hi = signal.butter(2, [4500.0 / (SR * 0.5), 12000.0 / (SR * 0.5)], btype="bandpass", output="sos")
    sheen_l = signal.sosfilt(sos_hi, noise_l)
    sheen_r = signal.sosfilt(sos_hi, noise_r)
    sheen_env = np.exp(-0.5 * ((t - 1.25) / 0.24) ** 2) * 0.075
    left += sheen_l * sheen_env
    right += sheen_r * sheen_env

    # Stereo subtle velvet room tail
    for delay_ms, gain in [(23.0, 0.18), (41.0, 0.12), (67.0, 0.08)]:
        d_samp = int(round(SR * delay_ms / 1000.0))
        if d_samp < N_SAMPLES:
            l_copy = left.copy()
            r_copy = right.copy()
            left[d_samp:] += r_copy[:-d_samp] * gain
            right[d_samp:] += l_copy[:-d_samp] * gain

    head_n = int(0.005 * SR)
    left[:head_n] *= np.linspace(0.0, 1.0, head_n)
    right[:head_n] *= np.linspace(0.0, 1.0, head_n)

    tail_n = int(0.26 * SR)
    tail_curve = 0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, tail_n)))
    left[-tail_n:] *= tail_curve
    right[-tail_n:] *= tail_curve

    stereo = np.stack([left, right], axis=1)
    stereo = np.tanh(stereo * 1.15)
    peak = float(np.max(np.abs(stereo)))
    if peak > 1e-6:
        stereo = stereo * (0.74989 / peak)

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
    print(f"Synthesized 48kHz/24bit optical silk sound logo: {wav_path} ({DURATION:.4f}s)")


def mux_videos_and_build_board(wav_path: Path) -> None:
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise RuntimeError("ffmpeg not found in PATH")

    white_pattern = str(PROJECT_DIR / "frames_white" / "frame_%04d.png")
    alpha_pattern = str(PROJECT_DIR / "frames_alpha" / "frame_%04d.png")

    mp4_out = PROJECT_DIR / "cvn_cm_logo_reveal_3s_white_2997fps.mp4"
    mov_alpha_out = PROJECT_DIR / "cvn_cm_logo_reveal_3s_alpha_overlay.mov"

    # 1. Broadcast White-Studio MP4 (29.97fps = 30000/1001, H.264 High Profile, yuv420p, AAC 320k)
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
    print("Muxed broadcast MP4:", mp4_out)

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
    print("Muxed transparent ProRes 4444 MOV:", mov_alpha_out)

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

    c1 = load_rgb_resized(PROJECT_DIR / "frames_white" / "frame_0008.png", (tw, th))
    c2 = load_rgb_resized(PROJECT_DIR / "frames_white" / "frame_0018.png", (tw, th))
    c4 = load_rgb_resized(PROJECT_DIR / "frames_white" / "frame_0075.png", (tw, th))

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

    s1 = load_rgb_resized(PROJECT_DIR / "frames_white" / "frame_0007.png", (960, 540))
    s2 = load_rgb_resized(PROJECT_DIR / "frames_white" / "frame_0016.png", (960, 540))
    s3 = load_rgb_resized(PROJECT_DIR / "frames_white" / "frame_0036.png", (960, 540))
    s4 = load_rgb_resized(PROJECT_DIR / "frames_white" / "frame_0075.png", (960, 540))
    if all(x is not None for x in (s1, s2, s3, s4)):
        grid_4 = np.vstack([np.hstack([s1, s2]), np.hstack([s3, s4])])
        Image.fromarray(grid_4).save(audit_dir / "cvn_4phase_storyboard.png")
        shutil.copy2(PROJECT_DIR / "frames_white" / "frame_0075.png", PROJECT_DIR / "cvn_cm_logo_reveal_hero_still.png")


def main() -> None:
    wav_path = PROJECT_DIR / "cvn_cm_3s_sound_logo_48k24b.wav"
    synthesize_sound_logo(wav_path)
    if (PROJECT_DIR / "frames_white" / "frame_0090.png").is_file():
        mux_videos_and_build_board(wav_path)


if __name__ == "__main__":
    main()
