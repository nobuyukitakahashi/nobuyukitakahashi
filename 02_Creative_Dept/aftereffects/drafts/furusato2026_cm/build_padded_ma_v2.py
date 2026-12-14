import math
import os
import shutil
import subprocess
import wave
from array import array

BASE_DIR = r"g:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\aftereffects\drafts\furusato2026_cm"
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
BACKUP_DIR = os.path.join(ASSETS_DIR, "orig_30sec_backup")
WORK_DIR = os.path.join(BASE_DIR, "ma_v2_work")
DELIV_DIR = r"g:\マイドライブ\git\nobuyukitakahashi\04_Delivery_Dept\outputs\aftereffects\2026-12-27_furusato_cm"

os.makedirs(BACKUP_DIR, exist_ok=True)
os.makedirs(WORK_DIR, exist_ok=True)

SR = 48000
FPS = 30.0
HEAD_FRAMES = 10
HEAD_START_S = HEAD_FRAMES / FPS  # 0.333333...s (frame 10 = 11th frame, 16000 samples)
HEAD_SAMPLES = int(round(HEAD_START_S * SR))  # exactly 16000
END_AUDIO_S = 28.970  # 30ms safety margin before 29.000s for AAC codec priming
END_HARD_S = 29.000   # frame 870 = 1,392,000 samples
TOTAL_DUR_S = 30.000
TOTAL_SAMPLES = int(round(TOTAL_DUR_S * SR))  # 1,440,000
ACTIVE_BGM_DUR_S = END_AUDIO_S - HEAD_START_S  # 28.636667s


def run_ffmpeg(args):
    p = subprocess.run(["ffmpeg", "-y", "-v", "error"] + args, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(f"ffmpeg failed: {p.stderr}")


def ensure_backups():
    files = [
        ("prod_bgm_30sec.wav", os.path.join(DELIV_DIR, "prod_bgm_30sec.wav")),
        ("google_tts_narration_only_30sec.wav", os.path.join(DELIV_DIR, "google_tts_narration_only_30sec.wav")),
        ("google_tts_narration_only_30sec_high_energy.wav", os.path.join(DELIV_DIR, "google_tts_narration_only_30sec_high_energy.wav")),
    ]
    paths = {}
    for name, src in files:
        dst = os.path.join(BACKUP_DIR, name)
        if not os.path.exists(dst):
            if not os.path.exists(src):
                raise FileNotFoundError(f"Missing original audio source: {src}")
            shutil.copy2(src, dst)
        paths[name] = dst
    return paths


def read_stereo_pcm(path):
    with wave.open(path, "rb") as wf:
        assert wf.getnchannels() == 2 and wf.getframerate() == SR and wf.getsampwidth() == 2
        raw = wf.readframes(wf.getnframes())
    arr = array("h")
    arr.frombytes(raw)
    return arr


def write_stereo_pcm(path, arr):
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(arr.tobytes())


def enforce_strict_window(in_wav, out_wav, fade_in_s=0.025, fade_out_s=0.250):
    """Apply strict zero silence on [0 .. HEAD_SAMPLES) and [end_samples .. TOTAL_SAMPLES) with clean fades."""
    arr = read_stereo_pcm(in_wav)
    n_frames = len(arr) // 2
    out = array("h", [0] * (TOTAL_SAMPLES * 2))

    end_audio_samples = int(round(END_AUDIO_S * SR))
    fade_in_n = int(round(fade_in_s * SR))
    fade_out_n = int(round(fade_out_s * SR))
    fade_out_start = end_audio_samples - fade_out_n

    copy_end = min(n_frames, end_audio_samples)
    for i in range(HEAD_SAMPLES, copy_end):
        g = 1.0
        if i < HEAD_SAMPLES + fade_in_n:
            g = (i - HEAD_SAMPLES) / float(fade_in_n)
        elif i >= fade_out_start:
            g = max(0.0, (end_audio_samples - i) / float(fade_out_n))
        l = int(round(arr[2 * i] * g))
        r = int(round(arr[2 * i + 1] * g))
        out[2 * i] = max(-32767, min(32767, l))
        out[2 * i + 1] = max(-32767, min(32767, r))

    write_stereo_pcm(out_wav, out)


def build_bgm(orig_bgm_wav):
    """Stretch original 29.90s active BGM cleanly into [0.3333s .. 28.970s] with pitch preserved."""
    orig_active_s = 29.900
    tempo_ratio = orig_active_s / ACTIVE_BGM_DUR_S
    bgm_stretched = os.path.join(WORK_DIR, "bgm_stretched.wav")
    run_ffmpeg([
        "-i", orig_bgm_wav,
        "-t", f"{orig_active_s:.4f}",
        "-af", f"rubberband=tempo={tempo_ratio:.6f}:pitch=1.0:transients=crisp,afade=t=in:st=0:d=0.025,afade=t=out:st={ACTIVE_BGM_DUR_S - 0.250:.4f}:d=0.250",
        "-t", f"{ACTIVE_BGM_DUR_S:.6f}",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le",
        bgm_stretched
    ])

    arr_s = read_stereo_pcm(bgm_stretched)
    n_s = len(arr_s) // 2
    out = array("h", [0] * (TOTAL_SAMPLES * 2))
    max_copy = min(n_s, int(round(END_AUDIO_S * SR)) - HEAD_SAMPLES)
    for i in range(max_copy):
        dst_i = HEAD_SAMPLES + i
        out[2 * dst_i] = arr_s[2 * i]
        out[2 * dst_i + 1] = arr_s[2 * i + 1]

    raw_bgm_30 = os.path.join(WORK_DIR, "prod_bgm_30sec_raw_padded.wav")
    write_stereo_pcm(raw_bgm_30, out)

    # Loudness-normalized standalone BGM master (for BGM-only deliverable) + raw padded stem for MA mixing
    bgm_master_tmp = os.path.join(WORK_DIR, "prod_bgm_30sec_norm_tmp.wav")
    run_ffmpeg([
        "-i", raw_bgm_30,
        "-af", "loudnorm=I=-18:TP=-1.5:LRA=7",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le",
        bgm_master_tmp
    ])
    bgm_final = os.path.join(ASSETS_DIR, "prod_bgm_30sec.wav")
    enforce_strict_window(bgm_master_tmp, bgm_final, fade_in_s=0.025, fade_out_s=0.250)
    return raw_bgm_30, bgm_final


def build_narration_and_ma(tag, orig_narr_wav, scene_map, raw_bgm_padded_wav, out_narr_wav, out_ma_wav):
    """Reposition existing narration scenes into new 28.667s active window, duck BGM, and normalize."""
    narr_buf = [0.0] * TOTAL_SAMPLES
    activity = [0.0] * TOTAL_SAMPLES

    print(f"=== Building {tag} ===")
    for sid, src_in, src_out, dst_start, tempo in scene_map:
        clip_wav = os.path.join(WORK_DIR, f"{tag}_{sid}.wav")
        af = "silenceremove=start_periods=1:start_silence=0.015:start_threshold=-44dB,areverse,silenceremove=start_periods=1:start_silence=0.02:start_threshold=-44dB,areverse"
        if abs(tempo - 1.0) > 1e-4:
            af = f"{af},rubberband=tempo={tempo:.5f}:pitch=1.0:transients=crisp"
        run_ffmpeg([
            "-ss", f"{src_in:.3f}",
            "-to", f"{src_out:.3f}",
            "-i", orig_narr_wav,
            "-af", af,
            "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le",
            clip_wav
        ])
        with wave.open(clip_wav, "rb") as wf:
            raw = wf.readframes(wf.getnframes())
        samples = array("h")
        samples.frombytes(raw)
        dur = len(samples) / float(SR)
        end_s = dst_start + dur
        assert dst_start >= HEAD_START_S, f"{tag} {sid} starts before 11th frame: {dst_start}"
        assert end_s <= END_AUDIO_S - 0.30, f"{tag} {sid} ends too late: {end_s:.3f}s"
        print(f"  {sid}: src=[{src_in:.2f}..{src_out:.2f}] tempo={tempo:.3f} -> dst=[{dst_start:.3f}..{end_s:.3f}] (dur={dur:.3f}s)")

        i0 = int(round(dst_start * SR))
        for k, s_val in enumerate(samples):
            idx = i0 + k
            if HEAD_SAMPLES <= idx < int(round(END_AUDIO_S * SR)):
                v = s_val / 32767.0
                narr_buf[idx] += v
                if abs(v) > 0.012:
                    activity[idx] = 1.0

    # Save standalone narration track (strictly silent outside [HEAD_START_S, END_AUDIO_S])
    narr_pcm = array("h")
    for x in narr_buf:
        v = int(max(-32767, min(32767, round(x * 32767.0))))
        narr_pcm.append(v)
        narr_pcm.append(v)
    write_stereo_pcm(out_narr_wav, narr_pcm)

    # Smooth ducking envelope (10ms blocks)
    hop = 480
    n_blocks = (TOTAL_SAMPLES + hop - 1) // hop
    blk_act = [0.0] * n_blocks
    for b in range(n_blocks):
        s0 = b * hop
        s1 = min(TOTAL_SAMPLES, s0 + hop)
        if any(activity[i] > 0.5 for i in range(s0, s1)):
            blk_act[b] = 1.0

    padded = [0.0] * n_blocks
    for b in range(n_blocks):
        if blk_act[b] > 0.5:
            for j in range(max(0, b - 7), min(n_blocks, b + 15)):
                padded[j] = 1.0

    smooth = [0.0] * n_blocks
    win = 12
    acc = 0.0
    for b in range(n_blocks):
        acc += padded[b]
        if b >= win:
            acc -= padded[b - win]
        smooth[b] = acc / min(b + 1, win)

    # EQ carve on BGM for narration clarity
    bgm_eq_path = os.path.join(WORK_DIR, f"{tag}_bgm_eq.wav")
    run_ffmpeg([
        "-i", raw_bgm_padded_wav,
        "-af", "equalizer=f=2500:t=q:w=1.2:g=-2.5",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le",
        bgm_eq_path
    ])
    bgm_arr = read_stereo_pcm(bgm_eq_path)
    n_bgm = len(bgm_arr) // 2

    mix_raw_path = os.path.join(WORK_DIR, f"{tag}_mix_raw.wav")
    mix_pcm = array("h")
    for i in range(TOTAL_SAMPLES):
        b = i // hop
        duck = smooth[b] if b < n_blocks else 0.0
        bgm_gain = 0.74 * (1.0 - duck) + 0.25 * duck
        bl = (bgm_arr[2 * i] / 32767.0) * bgm_gain if i < n_bgm else 0.0
        br = (bgm_arr[2 * i + 1] / 32767.0) * bgm_gain if i < n_bgm else 0.0
        nv = narr_buf[i] * 0.96
        ol = max(-0.98, min(0.98, bl + nv))
        or_ = max(-0.98, min(0.98, br + nv))
        mix_pcm.append(int(round(ol * 32767.0)))
        mix_pcm.append(int(round(or_ * 32767.0)))
    write_stereo_pcm(mix_raw_path, mix_pcm)

    # Loudness normalize, then strictly enforce zero silence in head 10F and tail 1s
    norm_tmp = os.path.join(WORK_DIR, f"{tag}_norm_tmp.wav")
    run_ffmpeg([
        "-i", mix_raw_path,
        "-af", "loudnorm=I=-18:TP=-1.5:LRA=7",
        "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le",
        norm_tmp
    ])
    enforce_strict_window(norm_tmp, out_ma_wav, fade_in_s=0.025, fade_out_s=0.250)


def verify_wav(label, path):
    arr = read_stereo_pcm(path)
    n = len(arr) // 2
    assert n == TOTAL_SAMPLES, f"{label} wrong sample count: {n}"
    head_max = max(abs(arr[i]) for i in range(0, HEAD_SAMPLES * 2))
    # First 0.2s after 11th frame
    start_max = max(abs(arr[i]) for i in range(HEAD_SAMPLES * 2, int((HEAD_START_S + 0.20) * SR) * 2))
    # Tail from 29.000s to 30.000s
    tail_start = int(END_HARD_S * SR) * 2
    tail_max = max(abs(arr[i]) for i in range(tail_start, TOTAL_SAMPLES * 2))
    print(f"VERIFY [{label}]: dur={n/SR:.4f}s | head_0_10F_max={head_max} | start_11F_max={start_max} | tail_29_30s_max={tail_max}")
    assert head_max == 0, f"{label} head not silent: {head_max}"
    assert start_max > 1000, f"{label} 11F start too quiet: {start_max}"
    assert tail_max == 0, f"{label} tail (29..30s) not silent: {tail_max}"


def main():
    orig = ensure_backups()
    raw_bgm_padded, bgm_final = build_bgm(orig["prod_bgm_30sec.wav"])

    # Standard narration: ALL 6 scenes at 1.000x original speed!
    std_scenes = [
        ("s1", 0.02, 2.18, 0.38, 1.000),
        ("s2", 2.34, 4.45, 2.62, 1.000),
        ("s3", 6.15, 13.05, 6.22, 1.000),
        ("s4", 13.90, 19.48, 13.72, 1.000),
        ("s5", 20.32, 23.88, 19.84, 1.000),
        ("s6", 24.92, 29.25, 24.42, 1.000),
    ]
    out_narr_std = os.path.join(ASSETS_DIR, "google_tts_narration_only_30sec.wav")
    out_ma_std = os.path.join(ASSETS_DIR, "ma_30sec_prod_bgm_google_tts.wav")
    build_narration_and_ma(
        "standard",
        orig["google_tts_narration_only_30sec.wav"],
        std_scenes,
        raw_bgm_padded,
        out_narr_std,
        out_ma_std,
    )

    # High-energy MC narration: S2..S6 at 1.000x original speed, S1 gently fitted (1.14x -> 2.09s)
    high_scenes = [
        ("s1", 0.02, 2.48, 0.36, 1.140),
        ("s2", 2.56, 4.98, 2.64, 1.000),
        ("s3", 6.12, 12.82, 6.22, 1.000),
        ("s4", 13.90, 19.60, 13.72, 1.000),
        ("s5", 20.32, 23.92, 19.84, 1.000),
        ("s6", 25.00, 29.25, 24.42, 1.000),
    ]
    out_narr_high = os.path.join(ASSETS_DIR, "google_tts_narration_only_30sec_high_energy.wav")
    out_ma_high = os.path.join(ASSETS_DIR, "ma_30sec_prod_bgm_google_tts_high_energy.wav")
    build_narration_and_ma(
        "high_energy",
        orig["google_tts_narration_only_30sec_high_energy.wav"],
        high_scenes,
        raw_bgm_padded,
        out_narr_high,
        out_ma_high,
    )

    print("\n=== STRICT AUDIO WINDOW VERIFICATION ===")
    verify_wav("BGM_ONLY", bgm_final)
    verify_wav("MA_STD", out_ma_std)
    verify_wav("MA_HIGH", out_ma_high)
    print("ALL AUDIO ASSETS BUILT & VERIFIED OK!")


if __name__ == "__main__":
    main()
