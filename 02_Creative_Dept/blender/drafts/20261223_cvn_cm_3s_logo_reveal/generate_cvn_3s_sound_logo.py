#!/usr/bin/env python3
"""
CVN 3-Second Broadcast CM Sound Logo & Master Video Muxer
==========================================================
Synthesizes a 48kHz / 24-bit stereo broadcast sound logo synchronized frame-for-frame
with the 90-frame (29.97fps = 3.003s) Blender 5.3 3D Logo Reveal:
  - 0.00s..0.88s (F01..F26): High-speed stereo optical whoosh + crystalline shard grains
  - 0.88s..1.15s (F26..F34): Tight sub-bass & glass lock snap impact at Expo-Out assembly
  - 0.90s..2.92s (F27..F87): Clean corporate emerald chime chord (Eadd9 shimmer sweep)
  - 2.75s..3.003s          : Zero-crossing cosine tail fade-out (0 clicks/pops)

Also multiplexes rendered 90 PNG frames + 48kHz/24bit WAV into:
  1. Broadcast White-Studio MP4 (1920x1080, 29.97fps, H.264 yuv420p, AAC 320kbps + WAV master)
  2. Transparent Overlay MOV (1920x1080, 29.97fps, Apple ProRes 4444 yuva444p10le + PCM 24-bit)
  3. Side-by-side Benchmark vs CVN Comparison Audit Board PNG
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
    rng = np.random.default_rng(20261223)

    left = np.zeros(N_SAMPLES, dtype=np.float64)
    right = np.zeros(N_SAMPLES, dtype=np.float64)

    # 1. High-Speed Stereo Optical Whoosh (0.00s -> 1.05s, peak at 0.78s)
    noise_l = rng.standard_normal(N_SAMPLES)
    noise_r = rng.standard_normal(N_SAMPLES)
    # Time-varying swept bandpass via overlapping frequency bands for crisp Doppler rush
    bands = [
        (0.18, 0.22, 220, 650, -0.35),
        (0.38, 0.20, 500, 1600, -0.15),
        (0.58, 0.18, 1100, 3600, 0.15),
        (0.76, 0.14, 2200, 7200, 0.35),
    ]
    for center_t, width_t, f_lo, f_hi, pan in bands:
        sos = signal.butter(3, [f_lo / (SR * 0.5), f_hi / (SR * 0.5)], btype="bandpass", output="sos")
        bl = signal.sosfilt(sos, noise_l)
        br = signal.sosfilt(sos, noise_r)
        env = np.exp(-0.5 * ((t - center_t) / width_t) ** 2) * 0.24
        gl = math.sqrt(0.5 * (1.0 - pan))
        gr = math.sqrt(0.5 * (1.0 + pan))
        left += bl * env * gl
        right += br * env * gr

    # Subtle rising turbine pitch sweep (110Hz -> 660Hz into snap at 0.88s)
    mask_rise = t < 0.92
    tr = t[mask_rise]
    phase_rise = 2.0 * math.pi * (110.0 * tr + 310.0 * (tr ** 2.6))
    env_rise = np.sin(np.clip(tr / 0.92, 0.0, 1.0) * math.pi) ** 1.4 * 0.11
    left[mask_rise] += np.sin(phase_rise) * env_rise
    right[mask_rise] += np.sin(phase_rise + 0.35) * env_rise

    # 2. Crystalline Shard Fly-In Micro-Grains (14 rapid sparkles 0.08s..0.84s)
    grain_freqs = [1318.5, 1480.0, 1760.0, 1975.5, 2349.3, 2637.0, 2960.0, 3520.0]
    for idx in range(14):
        gt = 0.07 + idx * 0.054
        gf = grain_freqs[idx % len(grain_freqs)]
        g_pan = -0.55 + (idx / 13.0) * 1.10
        g_mask = (t >= gt) & (t < gt + 0.16)
        dt = t[g_mask] - gt
        g_sig = np.sin(2.0 * math.pi * gf * dt + 0.6 * np.sin(2.0 * math.pi * gf * 2.0 * dt))
        g_env = (1.0 - np.exp(-dt * 450.0)) * np.exp(-dt * 28.0) * 0.065
        left[g_mask] += g_sig * g_env * math.sqrt(0.5 * (1.0 - g_pan))
        right[g_mask] += g_sig * g_env * math.sqrt(0.5 * (1.0 + g_pan))

    # 3. Expo-Out Snap Lock Impact at t = 0.88s (Frame ~26..34)
    t_hit = 0.88
    m_hit = t >= t_hit
    dh = t[m_hit] - t_hit
    # Tight sub-bass punch (135Hz -> 52Hz fast pitch drop) + crisp transient click
    sub_phase = 2.0 * math.pi * (52.0 * dh + 3.2 * (1.0 - np.exp(-dh * 38.0)))
    sub_sig = np.sin(sub_phase) * np.exp(-dh * 8.5) * 0.42
    click_sig = np.sin(2.0 * math.pi * 1650.0 * dh) * np.exp(-dh * 140.0) * 0.18
    left[m_hit] += sub_sig + click_sig
    right[m_hit] += sub_sig + click_sig

    # 4. Light-Sweep Shimmer & Clean Corporate Emerald Brand Chord (Eadd9: E4, B4, F#5, G#5, B5, E6)
    chord_notes = [
        (0.88, 329.63, 0.20, 1.9, 0.00),   # E4 warm foundation
        (0.91, 493.88, 0.17, 2.0, -0.18),  # B4 fifth
        (0.95, 739.99, 0.15, 2.2, 0.22),   # F#5 add9 modern sparkle
        (1.00, 830.61, 0.15, 2.3, -0.25),  # G#5 major third brightness
        (1.05, 987.77, 0.13, 2.5, 0.28),   # B5 upper clarity
        (1.11, 1318.51, 0.11, 2.8, 0.05),  # E6 sweep crown chime
    ]
    for nt_start, freq, amp, decay, pan in chord_notes:
        mn = t >= nt_start
        dn = t[mn] - nt_start
        # Clean FM glass-bell synthesis + warm chorus detune
        mod = 0.85 * np.exp(-dn * 9.0) * np.sin(2.0 * math.pi * (freq * 2.0) * dn)
        tone_a = np.sin(2.0 * math.pi * freq * dn + mod)
        tone_b = np.sin(2.0 * math.pi * (freq * 1.0025) * dn) * 0.45
        atk = 1.0 - np.exp(-dn * 180.0)
        env = atk * np.exp(-dn * decay) * amp
        left[mn] += (tone_a + tone_b) * env * math.sqrt(0.5 * (1.0 - pan))
        right[mn] += (tone_a * 0.95 + tone_b * 1.05) * env * math.sqrt(0.5 * (1.0 + pan))

    # High airy sweep sheen (0.92s -> 1.65s matching diagonal glossy light sweep F24..F48)
    sos_hi = signal.butter(2, [4200.0 / (SR * 0.5), 11500.0 / (SR * 0.5)], btype="bandpass", output="sos")
    sheen_l = signal.sosfilt(sos_hi, noise_l)
    sheen_r = signal.sosfilt(sos_hi, noise_r)
    sheen_env = np.exp(-0.5 * ((t - 1.18) / 0.22) ** 2) * 0.085
    left += sheen_l * sheen_env
    right += sheen_r * sheen_env

    # Stereo subtle room tail (short feedback velvet delays)
    for delay_ms, gain in [(23.0, 0.18), (41.0, 0.12), (67.0, 0.08)]:
        d_samp = int(round(SR * delay_ms / 1000.0))
        if d_samp < N_SAMPLES:
            l_copy = left.copy()
            r_copy = right.copy()
            left[d_samp:] += r_copy[:-d_samp] * gain
            right[d_samp:] += l_copy[:-d_samp] * gain

    # Zero-click head (5ms) & smooth tail fade-out (last 0.24s)
    head_n = int(0.005 * SR)
    left[:head_n] *= np.linspace(0.0, 1.0, head_n)
    right[:head_n] *= np.linspace(0.0, 1.0, head_n)

    tail_n = int(0.26 * SR)
    tail_curve = 0.5 * (1.0 + np.cos(np.linspace(0.0, math.pi, tail_n)))
    left[-tail_n:] *= tail_curve
    right[-tail_n:] *= tail_curve

    # Soft limiter & peak normalization to -2.5 dBFS (~0.75 peak, broadcast-clean loudness)
    stereo = np.stack([left, right], axis=1)
    stereo = np.tanh(stereo * 1.15)
    peak = float(np.max(np.abs(stereo)))
    if peak > 1e-6:
        stereo = stereo * (0.74989 / peak)

    # Pack 24-bit PCM WAV (little-endian signed 3-byte samples)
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
    print(f"Synthesized 48kHz/24bit sound logo: {wav_path} ({DURATION:.4f}s)")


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

    # 3. Build Side-by-Side Benchmark vs CVN Comparison Board (Unicode-safe PIL)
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

    c1 = load_rgb_resized(PROJECT_DIR / "frames_white" / "frame_0007.png", (tw, th))
    c2 = load_rgb_resized(PROJECT_DIR / "frames_white" / "frame_0014.png", (tw, th))
    c3 = load_rgb_resized(PROJECT_DIR / "frames_white" / "frame_0030.png", (tw, th))
    c4 = load_rgb_resized(PROJECT_DIR / "frames_white" / "frame_0075.png", (tw, th))

    if all(x is not None for x in (b1, b2, b3, c1, c2, c4)):
        comp_board = np.vstack([
            np.hstack([b1, b2, b3]),
            np.hstack([c1, c2, c4]),
        ])
        board_path = PROJECT_DIR / "audit_stills" / "benchmark_vs_cvn_comparison_board.png"
        Image.fromarray(comp_board).save(board_path)
        print("Saved side-by-side benchmark comparison board:", board_path)

    s1 = load_rgb_resized(PROJECT_DIR / "frames_white" / "frame_0007.png", (960, 540))
    s2 = load_rgb_resized(PROJECT_DIR / "frames_white" / "frame_0014.png", (960, 540))
    s3 = load_rgb_resized(PROJECT_DIR / "frames_white" / "frame_0030.png", (960, 540))
    s4 = load_rgb_resized(PROJECT_DIR / "frames_white" / "frame_0075.png", (960, 540))
    if all(x is not None for x in (s1, s2, s3, s4)):
        grid_4 = np.vstack([np.hstack([s1, s2]), np.hstack([s3, s4])])
        Image.fromarray(grid_4).save(PROJECT_DIR / "audit_stills" / "cvn_4phase_storyboard.png")
        shutil.copy2(PROJECT_DIR / "frames_white" / "frame_0075.png", PROJECT_DIR / "cvn_cm_logo_reveal_hero_still.png")


def main() -> None:
    wav_path = PROJECT_DIR / "cvn_cm_3s_sound_logo_48k24b.wav"
    synthesize_sound_logo(wav_path)
    if (PROJECT_DIR / "frames_white" / "frame_0090.png").is_file():
        mux_videos_and_build_board(wav_path)


if __name__ == "__main__":
    main()
