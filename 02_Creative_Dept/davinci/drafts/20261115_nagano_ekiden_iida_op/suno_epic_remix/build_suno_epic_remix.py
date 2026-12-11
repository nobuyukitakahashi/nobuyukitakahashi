#!/usr/bin/env python3
"""
Build v6 Suno Epic Orchestral Remix of the 75th Nagano Ekiden Iida-Shimoina Victory OP Movie.
- Keeps original v5 1080p 29.97fps H.264 video stream losslessly (`-c:v copy`)
- Preserves existing 5-stage DSP polished live commentary / cheers / VTR / interviews (`A1_live_voice_master.wav`)
- Aligns 3 Suno v6 mastered 48kHz/24bit orchestral movements (`Act1`, `Act2`, `Act3`) frame-accurately
  to the EDL landmarks (OP, Leg 1 start, Leg 7 overtake, Leg 14 anchor, Goal, Doage, Interviews,
  9x super-slow finish tape freeze at 07:57.04, End Roll, and "To the Next Road" resolution at 08:23.04)
- Applies smooth voice-intelligibility ducking + midrange carving during live voice/interviews
- Masters final stereo mix to EBU R128 -14.0 LUFS / -1.2 dBTP and renders separate v6 MP4 + QA audit board
"""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import wave
import numpy as np
from scipy.signal import butter, filtfilt

PROJ_DIR = Path(r"g:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261115_nagano_ekiden_iida_op")
REMIX_DIR = PROJ_DIR / "suno_epic_remix"
FINAL_OUT_DIR = Path(r"g:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\final_outputs\20261115_nagano_ekiden_iida_op")
DELIVERY_DIR = Path(r"g:\マイドライブ\git\nobuyukitakahashi\04_Delivery_Dept\outputs\davinci\20261115_nagano_ekiden_iida_op")
V5_MP4 = FINAL_OUT_DIR / "20261115_NaganoEkiden75_IidaShimoina_OP_7min_FHD.mp4"
A1_VOICE_WAV = PROJ_DIR / "audio" / "A1_live_voice_master.wav"
EDL_PATH = PROJ_DIR / "master_edl.json"
SUNO_CLI = Path(r"g:\マイドライブ\git\nobuyukitakahashi\.agents\skills\suno-music\scripts\suno_studio.py")

SR = 48000


def load_wav_f32_48k(path: Path) -> np.ndarray:
    tmp = REMIX_DIR / f"_tmp_{path.stem}.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(path), "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le", str(tmp),
        ],
        check=True,
    )
    with wave.open(str(tmp), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    tmp.unlink(missing_ok=True)
    return (np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0).reshape(-1, 2)


def write_wav_24bit(path: Path, arr: np.ndarray, sr: int = SR) -> None:
    arr = np.clip(arr, -0.9999, 0.9999)
    scaled = (arr * 8388607.0).astype(np.int32)
    raw = scaled.view(np.uint8).reshape(-1, 4)[:, :3].tobytes()
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(3)
        wf.setframerate(sr)
        wf.writeframes(raw)


def norm_rms(arr: np.ndarray, target_db: float) -> np.ndarray:
    rms = float(np.sqrt(np.mean(arr**2) + 1e-12))
    return arr * ((10.0 ** (target_db / 20.0)) / rms)


def place_segment(
    dst: np.ndarray,
    src: np.ndarray,
    dst_start_s: float,
    src_start_s: float,
    dur_s: float,
    fi_s: float = 2.0,
    fo_s: float = 3.0,
    gain: float = 1.0,
) -> None:
    ds = int(round(dst_start_s * SR))
    ss = max(0, int(round(src_start_s * SR)))
    n = int(round(dur_s * SR))
    n = min(n, len(dst) - ds, len(src) - ss)
    if n <= 0:
        return
    seg = src[ss : ss + n].copy() * gain
    fi = min(int(round(fi_s * SR)), n // 3)
    fo = min(int(round(fo_s * SR)), n // 3)
    if fi > 0:
        # Equal-power cosine fade-in
        curve_in = 0.5 * (1.0 - np.cos(np.pi * np.linspace(0.0, 1.0, fi, dtype=np.float32)))
        seg[:fi] *= curve_in[:, None]
    if fo > 0:
        # Equal-power cosine fade-out
        curve_out = 0.5 * (1.0 + np.cos(np.pi * np.linspace(0.0, 1.0, fo, dtype=np.float32)))
        seg[-fo:] *= curve_out[:, None]
    dst[ds : ds + n] += seg


def smooth_envelope(env: np.ndarray, win_sec: float = 0.85) -> np.ndarray:
    win = max(1, int(round(win_sec * SR)))
    pad_l = win // 2
    pad_r = win - pad_l
    cs = np.cumsum(np.pad(env.astype(np.float64), (pad_l, pad_r), mode="edge"))
    return ((cs[win:] - cs[:-win]) / win).astype(np.float32)


def main() -> int:
    edl = json.loads(EDL_PATH.read_text(encoding="utf-8"))
    clips = edl["clips"]
    total_sec = float(edl["total_sec"])

    a1 = load_wav_f32_48k(A1_VOICE_WAV)
    total_samples = len(a1)
    print(f"Loaded A1 live voice master: {total_samples} samples ({total_samples / SR:.2f}s) | EDL={total_sec:.2f}s")

    act1 = load_wav_f32_48k(REMIX_DIR / "act1" / "masters" / "Ekiden_Act1_Dawn_of_Tasuki_master_48k24b.wav")
    act2 = load_wav_f32_48k(REMIX_DIR / "act2" / "masters" / "Ekiden_Act2_Overtake_and_Storm_master_48k24b.wav")
    act3 = load_wav_f32_48k(REMIX_DIR / "act3" / "masters" / "Ekiden_Act3_Victory_Tape_Glory_master_48k24b.wav")

    # Progressive epic energy lift across the 3 acts
    act1 = norm_rms(act1, -16.2)
    act2 = norm_rms(act2, -15.3)
    act3 = norm_rms(act3, -14.8)

    # Extract exact timeline landmarks
    by_id = {c["id"]: c for c in clips}
    t_vtr_end = by_id["02_intro_vtr"]["rec_start_sec"] + by_id["02_intro_vtr"]["rec_dur_sec"]
    t_leg7 = by_id["10a_leg7_overtake"]["rec_start_sec"]
    t_leg14 = by_id["17a_leg14_cu"]["rec_start_sec"]
    t_goal = by_id["18_goal_tape"]["rec_start_sec"]
    t_finale_slow = by_id["21a_finale_tape"]["rec_start_sec"]
    t_team_photo = by_id["21ab_team_photo"]["rec_start_sec"]
    t_end_roll = by_id["21b_end_roll"]["rec_start_sec"]
    t_next_road = by_id["22_next_road"]["rec_start_sec"]
    t_bgm_end = by_id["22_next_road"]["rec_start_sec"] + by_id["22_next_road"]["rec_dur_sec"]
    t_thanks_cvn = by_id["23_thanks_cvn"]["rec_start_sec"]
    bgm_end_smp = min(total_samples, int(round(t_bgm_end * SR)))

    print(
        f"Landmarks: VTR_end={t_vtr_end:.2f}s | Leg7={t_leg7:.2f}s | Leg14={t_leg14:.2f}s | "
        f"Goal={t_goal:.2f}s | FinaleSlow={t_finale_slow:.2f}s | TeamPhoto={t_team_photo:.2f}s | "
        f"EndRoll={t_end_roll:.2f}s | NextRoad={t_next_road:.2f}s | BGM_end={t_bgm_end:.2f}s | ThanksCVN={t_thanks_cvn:.2f}s"
    )

    a2 = np.zeros((total_samples, 2), dtype=np.float32)

    # 1. OP Title (0.00s - 7.80s): Act 1 serene felt piano opening
    place_segment(a2, act1, dst_start_s=0.0, src_start_s=0.0, dur_s=7.8, fi_s=0.4, fo_s=1.8, gain=0.95)

    # 2. Act 1 (Leg 1 Start -> Leg 6 Finish: 60.76s -> 204.77s, dur=144.01s)
    #    Aligned to Act 1 [44.0s -> 188.0s] so Leg 5-6 builds directly into Act 1's climax (-16.2 dB at 186s)
    act1_dst = t_vtr_end - 1.5
    act1_dur = (t_leg7 + 2.5) - act1_dst
    place_segment(a2, act1, dst_start_s=act1_dst, src_start_s=44.0, dur_s=act1_dur, fi_s=2.0, fo_s=3.5, gain=1.0)

    # 3. Act 2 (Leg 7 Overtake -> Leg 13 / early Leg 14 Anchor transition)
    #    Uses full dramatic arc of Act 2 up to 167.60s and crossfades (~3.0s equal-power cosine) into Act 3
    act3_len_s = len(act3) / SR
    act3_dst = max(t_leg14 - 1.5, t_bgm_end - act3_len_s)
    act2_dst = t_leg7 - 1.5
    act2_target_end = max(t_leg14 + 2.5, act3_dst + 3.2)
    act2_dur = min(len(act2) / SR, act2_target_end - act2_dst)
    place_segment(a2, act2, dst_start_s=act2_dst, src_start_s=0.0, dur_s=act2_dur, fi_s=3.2, fo_s=3.4, gain=1.02)

    # 4. Act 3 (Leg 14 Anchor -> Goal -> Doage -> Interviews -> 9x Slow Tape Freeze -> 20s Team Photo -> End Roll -> To the Next Road)
    #    Anchored to exact end of "22_next_road" (t_bgm_end) so Act 3 resolves & fades completely to silence BEFORE the 3s white Thanks/CVN card!
    act3_sync_span = t_bgm_end - act3_dst
    act3_dur = (t_bgm_end - 0.12) - act3_dst
    act3_src_start = max(0.0, act3_len_s - act3_sync_span)
    place_segment(a2, act3, dst_start_s=act3_dst, src_start_s=act3_src_start, dur_s=act3_dur, fi_s=3.4, fo_s=3.2, gain=1.05)

    # Build intelligent ducking & climax swell envelope
    duck_env = np.ones(total_samples, dtype=np.float32)
    voice_carve_env = np.zeros(total_samples, dtype=np.float32)

    for c in clips:
        s_idx = int(round(c["rec_start_sec"] * SR))
        e_idx = min(total_samples, int(round((c["rec_start_sec"] + c["rec_dur_sec"]) * SR)))
        mode = c["audio"]
        if mode == "vtr":
            duck_env[s_idx : max(s_idx, e_idx - int(1.5 * SR))] = 0.0
        elif mode == "voice":
            duck_env[s_idx:e_idx] = np.minimum(duck_env[s_idx:e_idx], 0.21)
            voice_carve_env[s_idx:e_idx] = 1.0
        elif mode == "cheers":
            duck_env[s_idx:e_idx] = np.minimum(duck_env[s_idx:e_idx], 0.50)
            voice_carve_env[s_idx:e_idx] = 0.45

    # Climax emotional swell on 9x super-slow finish tape freeze + End Roll (470.54s -> 503.04s)
    f_start = int(round(t_finale_slow * SR))
    duck_env[f_start:] = np.maximum(duck_env[f_start:], 1.08)

    duck_smooth = smooth_envelope(duck_env, win_sec=0.85)
    carve_smooth = smooth_envelope(voice_carve_env, win_sec=0.60)

    # Subtle voice-band (1.2kHz - 3.8kHz) midrange carving on BGM only while commentary/interviews speak
    b_mid, a_mid = butter(2, [1200.0 / (SR / 2), 3800.0 / (SR / 2)], btype="band")
    a2_mid = np.zeros_like(a2)
    for ch in range(2):
        a2_mid[:, ch] = filtfilt(b_mid, a_mid, a2[:, ch])
    a2_carved = a2 - (0.28 * carve_smooth[:, None] * a2_mid)

    a2_final = a2_carved * duck_smooth[:, None] * 0.88
    a2_final = np.tanh(a2_final / 0.92) * 0.88

    # Enforce 100% pure digital silence across the final 3.0s white card (23_thanks_cvn)
    a1[bgm_end_smp:] = 0.0
    a2_final[bgm_end_smp:] = 0.0

    a2_wav = REMIX_DIR / "A2_bgm_suno_v6_epic_master_48k24b.wav"
    write_wav_24bit(a2_wav, a2_final, SR)

    # Combine A1 (live voice/cheers/VTR) + A2 (Suno v6 epic 3-act BGM)
    raw_mix = np.clip(a1 + a2_final, -0.99, 0.99)
    raw_mix[bgm_end_smp:] = 0.0
    raw_mix_wav = REMIX_DIR / "_raw_full_mix_48k24b.wav"
    write_wav_24bit(raw_mix_wav, raw_mix, SR)

    # Final 2-pass EBU R128 mastering (-14.0 LUFS / -1.2 dBTP, matching original v5's -14.4 LUFS theater level)
    final_mix_wav = REMIX_DIR / "FullMix_v6_SunoEpicRemix_48k24b.wav"
    meas_cmd = [
        "ffmpeg", "-hide_banner", "-i", str(raw_mix_wav),
        "-af", "loudnorm=I=-14.0:TP=-1.2:LRA=11.0:print_format=json",
        "-f", "null", "-",
    ]
    proc = subprocess.run(meas_cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    import re
    matches = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", proc.stderr, flags=re.DOTALL)
    if matches:
        m = json.loads(matches[-1])
        ln = (
            f"loudnorm=I=-14.0:TP=-1.2:LRA=11.0"
            f":measured_I={m['input_i']}:measured_TP={m['input_tp']}"
            f":measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}"
            f":offset={m['target_offset']}:linear=true"
        )
    else:
        ln = "loudnorm=I=-14.0:TP=-1.2:LRA=11.0"

    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(raw_mix_wav),
            "-af", ln, "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s24le",
            str(final_mix_wav),
        ],
        check=True,
    )
    # Guarantee exact sample count >= V5_MP4 video stream duration so `-c:v copy -shortest` preserves 100% of video packets (identical H.264 SHA256!)
    v_probe = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=nb_frames", "-of", "default=nw=1:nk=1", str(V5_MP4)],
        capture_output=True, text=True, check=True,
    )
    v_nb_frames = int(v_probe.stdout.strip())
    target_samples = max(total_samples, int(round(v_nb_frames * 1001.0 / 30000.0 * SR)) + 4800)
    fm_arr = load_wav_f32_48k(final_mix_wav)
    if len(fm_arr) < target_samples:
        fm_arr = np.pad(fm_arr, ((0, target_samples - len(fm_arr)), (0, 0)))
    else:
        fm_arr = fm_arr[:target_samples]
    fm_arr[bgm_end_smp:] = 0.0
    write_wav_24bit(final_mix_wav, fm_arr, SR)

    # Generate visual audio QA board for the full 8m23s remix master
    audit_png = REMIX_DIR / "v6_full_mix_audio_audit_board.png"
    audit_json = REMIX_DIR / "v6_full_mix_audio_audit.json"
    subprocess.run(
        [
            sys.executable, str(SUNO_CLI), "audit", str(final_mix_wav),
            "--out-png", str(audit_png),
            "--out-json", str(audit_json),
            "--profile", "mv_streaming",
        ],
        check=True,
    )

    # Mux losslessly with original v5 video stream (-c:v copy, AAC 320k 48kHz stereo, faststart)
    out_mp4 = REMIX_DIR / "20261115_NaganoEkiden75_IidaShimoina_OP_v6_SunoEpicRemix_FHD.mp4"
    subprocess.run(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(V5_MP4),
            "-i", str(final_mix_wav),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy",
            "-c:a", "aac", "-b:a", "320k", "-ar", str(SR), "-ac", "2",
            "-movflags", "+faststart",
            "-shortest",
            str(out_mp4),
        ],
        check=True,
    )

    # Save sync report JSON
    sync_report = {
        "video_source": str(V5_MP4),
        "output_mp4": str(out_mp4),
        "output_mp4_bytes": out_mp4.stat().st_size,
        "a2_suno_bgm_wav": str(a2_wav),
        "final_mix_wav": str(final_mix_wav),
        "audit_board_png": str(audit_png),
        "acts": {
            "op_title": {"dst_s": [0.0, 7.8], "src_act": "act1", "src_s": [0.0, 7.8]},
            "act1": {"dst_s": [round(act1_dst, 2), round(act1_dst + act1_dur, 2)], "src_act": "act1", "src_s": [44.0, round(44.0 + act1_dur, 2)]},
            "act2": {"dst_s": [round(act2_dst, 2), round(act2_dst + act2_dur, 2)], "src_act": "act2", "src_s": [0.0, round(act2_dur, 2)]},
            "act3": {"dst_s": [round(act3_dst, 2), round(t_bgm_end, 2)], "src_act": "act3", "src_s": [round(act3_src_start, 2), round(act3_src_start + act3_sync_span, 2)]},
            "thanks_cvn_silent_tail": {"dst_s": [round(t_thanks_cvn, 2), round(total_samples / SR, 2)], "audio": "silent (-inf dBFS)"},
        },
        "suno_tracks": {
            "act1": "https://suno.com/song/921d6077-8563-47bd-8445-bd18f512e49a",
            "act2": "https://suno.com/song/02a1f949-8e00-4e2f-aaa7-2fe87df0f33c",
            "act3": "https://suno.com/song/e4427fc6-9454-49e2-bbb5-cfb666f851e0",
        },
    }
    (REMIX_DIR / "v6_sync_report.json").write_text(json.dumps(sync_report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(sync_report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
