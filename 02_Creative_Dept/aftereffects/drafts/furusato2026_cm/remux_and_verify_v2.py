import json
import math
import os
import subprocess
import wave
from array import array

BASE_DIR = r"g:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\aftereffects\drafts\furusato2026_cm"
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
WORK_DIR = os.path.join(BASE_DIR, "ma_v2_work")
AUDIT_DIR = os.path.join(BASE_DIR, "audit_v2")
FINAL_DIR = r"g:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\aftereffects\final_outputs\furusato2026_cm"

os.makedirs(AUDIT_DIR, exist_ok=True)
os.makedirs(WORK_DIR, exist_ok=True)

SR = 48000
STD_MP4 = os.path.join(FINAL_DIR, "2026-12-27_ふるさと合同企業説明会2026_CM_36sec.mp4")
HIGH_MP4 = os.path.join(FINAL_DIR, "2026-12-27_ふるさと合同企業説明会2026_CM_36sec_ハイテンションMC版.mp4")
BGM_MP4 = os.path.join(FINAL_DIR, "2026-12-27_ふるさと合同企業説明会2026_CM_36sec_BGMのみ.mp4")


def run_cmd(cmd, binary=False):
    p = subprocess.run(cmd, capture_output=True, text=not binary)
    if p.returncode != 0:
        err = p.stderr.decode("utf-8", "replace") if binary else p.stderr
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\n{err}")
    return p.stdout


def pad_30s_to_36s(wav30, wav36):
    with wave.open(wav30, "rb") as wf:
        assert wf.getnchannels() == 2 and wf.getframerate() == SR and wf.getsampwidth() == 2
        raw = wf.readframes(wf.getnframes())
    arr30 = array("h")
    arr30.frombytes(raw)
    pad3 = array("h", [0] * (SR * 3 * 2))
    out = array("h")
    out.extend(pad3)
    out.extend(arr30[:SR * 30 * 2])
    out.extend(pad3)
    with wave.open(wav36, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(out.tobytes())


def remux_variant(src_video_mp4, wav30_path, out_mp4, tag):
    wav36 = os.path.join(WORK_DIR, f"{tag}_36s.wav")
    pad_30s_to_36s(wav30_path, wav36)
    run_cmd([
        "ffmpeg", "-y", "-v", "error",
        "-i", src_video_mp4,
        "-i", wav36,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "320k", "-ar", "48000", "-ac", "2",
        "-movflags", "+faststart",
        "-shortest",
        out_mp4
    ])
    print(f"REMUX OK [{tag}]: {out_mp4} ({os.path.getsize(out_mp4)} bytes)")


def probe_video(mp4_path):
    out = run_cmd([
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration,size:stream=codec_type,codec_name,width,height,r_frame_rate,nb_frames,sample_rate,channels",
        "-of", "json", mp4_path
    ])
    return json.loads(out)


def verify_audio_of_mp4(tag, mp4_path):
    dec_wav = os.path.join(AUDIT_DIR, f"{tag}_decoded.wav")
    run_cmd([
        "ffmpeg", "-y", "-v", "error",
        "-i", mp4_path,
        "-vn", "-ar", str(SR), "-ac", "2", "-c:a", "pcm_s16le",
        dec_wav
    ])
    with wave.open(dec_wav, "rb") as wf:
        nf = wf.getnframes()
        raw = wf.readframes(nf)
    arr = array("h")
    arr.frombytes(raw)

    def window_peak_db(t0, t1):
        i0 = max(0, int(round(t0 * SR)))
        i1 = min(nf, int(round(t1 * SR)))
        pk = 0
        for i in range(i0 * 2, i1 * 2):
            v = abs(arr[i])
            if v > pk:
                pk = v
        return -120.0 if pk == 0 else 20.0 * math.log10(pk / 32767.0)

    head_bar_db = window_peak_db(0.000, 3.000)
    head_blank_db = window_peak_db(3.000, 3.315)
    start_11f_db = window_peak_db(3.333, 3.550)
    pre_end_db = window_peak_db(31.400, 31.850)
    tail_hold_db = window_peak_db(32.000, 33.000)
    tail_bar_db = window_peak_db(33.000, 36.000)

    p_ln = subprocess.run([
        "ffmpeg", "-y", "-ss", "3.333", "-to", "32.000", "-i", dec_wav,
        "-af", "loudnorm=I=-18:TP=-1.5:LRA=7:print_format=json",
        "-f", "null", "-"
    ], capture_output=True, text=True)
    ln_txt = p_ln.stderr
    ln_i = "N/A"; ln_tp = "N/A"
    idx = ln_txt.rfind("{")
    if idx != -1:
        try:
            d = json.loads(ln_txt[idx:ln_txt.rfind("}") + 1])
            ln_i = d.get("input_i", "N/A")
            ln_tp = d.get("input_tp", "N/A")
        except Exception:
            pass

    res = {
        "tag": tag,
        "decoded_dur_s": round(nf / float(SR), 4),
        "head_bar_0_3s_db": round(head_bar_db, 1),
        "head_blank_10F_3_3.315s_db": round(head_blank_db, 1),
        "start_11F_3.333_3.55s_db": round(start_11f_db, 1),
        "pre_end_31.4_31.85s_db": round(pre_end_db, 1),
        "tail_hold_32_33s_db": round(tail_hold_db, 1),
        "tail_bar_33_36s_db": round(tail_bar_db, 1),
        "active_LUFS": ln_i,
        "active_TruePeak_dBTP": ln_tp,
    }
    print("AUDIO AUDIT:", json.dumps(res, ensure_ascii=False))
    assert head_bar_db < -65.0, f"{tag} head bar not silent: {head_bar_db}"
    assert head_blank_db < -55.0, f"{tag} head 10F blank not silent: {head_blank_db}"
    assert start_11f_db > -25.0, f"{tag} 11F audio did not start: {start_11f_db}"
    assert tail_hold_db < -60.0, f"{tag} tail 29..30s hold not silent: {tail_hold_db}"
    assert tail_bar_db < -65.0, f"{tag} tail bar not silent: {tail_bar_db}"
    return res


def read_ppm_rgb(path):
    with open(path, "rb") as f:
        data = f.read()
    # Parse P6 header: P6\nW H\n255\n<bytes>
    parts = []
    pos = 0
    while len(parts) < 4:
        while data[pos] in b" \t\r\n":
            pos += 1
        if data[pos:pos+1] == b"#":
            pos = data.index(b"\n", pos) + 1
            continue
        end = pos
        while end < len(data) and data[end] not in b" \t\r\n":
            end += 1
        parts.append(data[pos:end])
        pos = end
    # single whitespace byte after maxval
    pos += 1
    return data[pos:]


def mean_abs_diff(b1, b2):
    step = 12
    s = 0
    cnt = 0
    for i in range(0, min(len(b1), len(b2)), step):
        s += abs(b1[i] - b2[i])
        cnt += 1
    return s / float(cnt)


def verify_frames_and_build_boards(mp4_path):
    rng_dir = os.path.join(AUDIT_DIR, "frames_ppm")
    os.makedirs(rng_dir, exist_ok=True)
    for fn in os.listdir(rng_dir):
        os.remove(os.path.join(rng_dir, fn))

    # Convert reference SMPTE bars to 320x180 ppm for super-fast exact comparison
    bar_ref_ppm = os.path.join(AUDIT_DIR, "bar_ref.ppm")
    run_cmd([
        "ffmpeg", "-y", "-v", "error",
        "-i", os.path.join(ASSETS_DIR, "smpte_hd_bars_1920x1080.png"),
        "-vf", "scale=320:180",
        bar_ref_ppm
    ])
    bar_ref = read_ppm_rgb(bar_ref_ppm)

    # Extract exact boundary frames at 320x180 PPM
    expected_indices = [0] + list(range(89, 102)) + list(range(958, 992)) + [1079]
    expr = "eq(n,0)+between(n,89,101)+between(n,958,991)+eq(n,1079)"
    run_cmd([
        "ffmpeg", "-y", "-v", "error",
        "-i", mp4_path,
        "-vf", f"select='{expr}',scale=320:180",
        "-fps_mode", "passthrough",
        os.path.join(rng_dir, "seq_%04d.ppm")
    ])
    extracted_files = sorted(os.listdir(rng_dir))
    assert len(extracted_files) == len(expected_indices), f"Expected {len(expected_indices)} frames, got {len(extracted_files)}"
    frames = {}
    for idx, fn in zip(expected_indices, extracted_files):
        frames[idx] = read_ppm_rgb(os.path.join(rng_dir, fn))

    # 1. Verify color bars at 0, 89, 990, 1079
    for idx in [0, 89, 990, 1079]:
        mad = mean_abs_diff(frames[idx], bar_ref)
        print(f"FRAME {idx:4d} (color bar check): MAD vs SMPTE ref = {mad:.2f}")
        assert mad < 10.0, f"Frame {idx} is NOT color bars! MAD={mad}"

    # 2. Verify pure white blank on frames 90..99 (exact 10 frames = main F1..F10)
    for idx in range(90, 100):
        px = frames[idx]
        sample = px[::9]
        min_v = min(sample)
        avg_v = sum(sample) / float(len(sample))
        print(f"FRAME {idx:4d} (main F{idx-90+1:02d} white blank): minRGB={min_v}, avgRGB={avg_v:.2f}")
        assert avg_v > 252.0 and min_v > 245, f"Frame {idx} is NOT pure white! avg={avg_v}, min={min_v}"

    # 3. Verify frame 100 (main 11th frame = 3.333s) is NOT white (main CM S1 started!)
    sample100 = frames[100][::9]
    avg100 = sum(sample100) / float(len(sample100))
    print(f"FRAME 100 (main F11 start): avgRGB={avg100:.2f} (must be < 220)")
    assert avg100 < 220.0, f"Frame 100 still looks white! avg={avg100}"

    # 4. Verify static final frame hold on frames 960..989 (main 29.000s..29.967s = 30 frames = 1.000s)
    ref_hold = frames[960]
    max_hold_mad = 0.0
    for idx in range(960, 990):
        mad = mean_abs_diff(frames[idx], ref_hold)
        if mad > max_hold_mad:
            max_hold_mad = mad
        assert mad < 0.8, f"Frame {idx} moved during 29..30s hold! MAD={mad}"
    mad_hold_bar = mean_abs_diff(ref_hold, bar_ref)
    print(f"FRAMES 960..989 (29.000s..30.000s 30F static hold): max_MAD_vs_960={max_hold_mad:.4f}, MAD_vs_bars={mad_hold_bar:.2f}")
    assert mad_hold_bar > 30.0, "Frame 960 unexpectedly matches color bars!"

    # 5. Build visual boundary audit board (2x4 grid via ffmpeg tile)
    b_frames = [89, 90, 99, 100, 959, 960, 989, 990]
    b_expr = "+".join(f"eq(n,{f})" for f in b_frames)
    boundary_png = os.path.join(AUDIT_DIR, "boundary_audit_board.png")
    run_cmd([
        "ffmpeg", "-y", "-v", "error",
        "-i", mp4_path,
        "-vf", f"select='{b_expr}',scale=480:270,tile=4x2:padding=4:margin=4:color=0x141820",
        "-fps_mode", "passthrough",
        "-frames:v", "1",
        boundary_png
    ])
    print("SAVED BOUNDARY BOARD:", boundary_png)

    # 6. Build full 36s contact sheet (4x3 grid via ffmpeg tile)
    c_frames = [45, 95, 135, 225, 315, 435, 585, 645, 765, 885, 975, 1035]
    c_expr = "+".join(f"eq(n,{f})" for f in c_frames)
    contact_png = os.path.join(FINAL_DIR, "preview_contact_36s.png")
    run_cmd([
        "ffmpeg", "-y", "-v", "error",
        "-i", mp4_path,
        "-vf", f"select='{c_expr}',scale=480:270,tile=4x3:padding=4:margin=4:color=0x141820",
        "-fps_mode", "passthrough",
        "-frames:v", "1",
        contact_png
    ])
    print("SAVED CONTACT SHEET:", contact_png)


def main():
    remux_variant(STD_MP4, os.path.join(ASSETS_DIR, "ma_30sec_prod_bgm_google_tts_high_energy.wav"), HIGH_MP4, "high_energy")
    remux_variant(STD_MP4, os.path.join(ASSETS_DIR, "prod_bgm_30sec.wav"), BGM_MP4, "bgm_only")

    for tag, p in [("STD", STD_MP4), ("HIGH", HIGH_MP4), ("BGM", BGM_MP4)]:
        info = probe_video(p)
        v = [s for s in info["streams"] if s["codec_type"] == "video"][0]
        a = [s for s in info["streams"] if s["codec_type"] == "audio"][0]
        dur = float(info["format"]["duration"])
        print(f"PROBE [{tag}]: {v['width']}x{v['height']} fps={v['r_frame_rate']} nb_frames={v.get('nb_frames')} dur={dur:.4f}s | audio={a['codec_name']} {a['sample_rate']}Hz {a['channels']}ch")
        assert v["width"] == 1920 and v["height"] == 1080
        assert abs(dur - 36.0) < 0.05
        verify_audio_of_mp4(tag, p)

    verify_frames_and_build_boards(STD_MP4)
    print("\nALL 3 MP4 VARIANTS & PIXEL/AUDIO BOUNDARIES VERIFIED 100% PASS!")


if __name__ == "__main__":
    main()
