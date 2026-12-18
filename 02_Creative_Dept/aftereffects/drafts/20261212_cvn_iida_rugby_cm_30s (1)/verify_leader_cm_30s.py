# -*- coding: utf-8 -*-
"""
Frame-accurate & audio verification + 12-shot CM visual audit board extraction
for CVN Iida Rugby 30s Photo Hybrid CM with 3s pre/post leader frames.
Expected timeline (29.97fps = 30000/1001, total 1080 frames = 00:00:36:00 NDF):
  - Frames    0..79   (80f): Pre HD Color Bars (silent)
  - Frames   80..89   (10f): Pre CM Body First Frame (f90) Hold (silent)
  - Frames   90..989 (900f): CM Main Body 30s00f (master audio synced)
  - Frames  990..999  (10f): Post CUT5 Logo + FreeAccess Hold (silent)
  - Frames 1000..1079 (80f): Post HD Color Bars (silent)
"""
import json
import os
import subprocess
import sys
import tempfile
import wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\aftereffects\drafts\20261212_cvn_iida_rugby_cm_30s"
DEFAULT_MP4 = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\aftereffects\final_outputs\20261212_cvn_iida_rugby_cm_30s\CVN_Iida_Rugby_CM_30s.mp4"
REF_BARS = os.path.join(BASE_DIR, "assets", "smpte_hd_colorbars_1920x1080.png")
REF_WAV  = os.path.join(BASE_DIR, "masters", "cm_master_audio_30s_48k24b.wav")
OUT_DIR  = os.path.join(BASE_DIR, "audit_frames_leaders")
BODY_DIR = os.path.join(BASE_DIR, "audit_frames")


def run_json(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\n{p.stderr}")
    return json.loads(p.stdout)


def extract_frames(mp4_path, frame_indices, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    sorted_idx = sorted(set(frame_indices))
    expr = "+".join([f"eq(n\\,{idx})" for idx in sorted_idx])
    tmp_pat = os.path.join(out_dir, "_sel_%04d.png")
    for fn in os.listdir(out_dir):
        if fn.startswith("_sel_") and fn.endswith(".png"):
            os.remove(os.path.join(out_dir, fn))
    cmd = ["ffmpeg", "-y", "-i", mp4_path, "-vf", f"select='{expr}'", "-vsync", "0", tmp_pat]
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(f"ffmpeg select failed: {p.stderr}")
    mapping = {}
    for i, fidx in enumerate(sorted_idx, start=1):
        src = os.path.join(out_dir, f"_sel_{i:04d}.png")
        dst = os.path.join(out_dir, f"frame_{fidx:04d}.png")
        if not os.path.exists(src):
            raise RuntimeError(f"Missing extracted frame for index {fidx}")
        if os.path.exists(dst):
            os.remove(dst)
        os.replace(src, dst)
        mapping[fidx] = dst
    return mapping


def img_arr(path):
    return np.asarray(Image.open(path).convert("RGB"), dtype=np.float32)


def mae(a, b):
    return float(np.mean(np.abs(a - b)))


def tc_ndf(fidx):
    ff = fidx % 30
    total_s = fidx // 30
    ss = total_s % 60
    mm = (total_s // 60) % 60
    return f"00:{mm:02d}:{ss:02d}:{ff:02d}"


def build_leader_board(frame_map, board_path):
    shots = [
        (0,    "Pre Bars Start (f0 / 80f)"),
        (79,   "Pre Bars End (f79)"),
        (80,   "Pre CM 1st-Frame Hold Start (f80 / 10f)"),
        (89,   "Pre CM 1st-Frame Hold End (f89)"),
        (90,   "CM Body Start CUT1 (f90)"),
        (989,  "CM Body End CUT5 (f989)"),
        (990,  "Post CUT5 Hold Start (f990 / 10f)"),
        (999,  "Post CUT5 Hold End (f999)"),
        (1000, "Post Bars Start (f1000 / 80f)"),
        (1079, "Post Bars End (f1079)"),
    ]
    tw, th = 640, 360
    pad, hdr = 16, 38
    cols, rows = 2, 5
    board = Image.new("RGB", (cols * tw + (cols + 1) * pad, rows * (th + hdr) + (rows + 1) * pad), (20, 24, 32))
    draw = ImageDraw.Draw(board)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 20)
    except Exception:
        font = ImageFont.load_default()
    for idx, (fnum, label) in enumerate(shots):
        r, c = idx // cols, idx % cols
        x0 = pad + c * (tw + pad)
        y0 = pad + r * (th + hdr + pad)
        im = Image.open(frame_map[fnum]).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        draw.rectangle([x0 - 1, y0 + hdr - 1, x0 + tw, y0 + hdr + th], outline=(90, 100, 120), width=1)
        board.paste(im, (x0, y0 + hdr))
        draw.text((x0 + 4, y0 + 8), f"[{tc_ndf(fnum)}] {label}", fill=(240, 245, 255), font=font)
    board.save(board_path)
    return board_path


def build_body_audit_board(frame_map, board_path):
    # 16 key frames covering every v2 dynamic visual beat (4x4 board, relative to CM Body Start f90)
    shots = [
        (90 + 0,   "00.00s | CUT1 Typo-Portal IIDA (Pre-10f)"),
        (90 + 18,  "00.60s | CUT1 5-Slice Assembly Flying"),
        (90 + 30,  "01.00s | CUT1 Lock-In + Color Explode"),
        (90 + 84,  "02.80s | CUT1 3-Layer Sandwich + IIDA"),
        (90 + 192, "06.40s | CUT2 3-Cam Slant Split Slide"),
        (90 + 228, "07.60s | CUT2 Multi-Cam + Scrum Copy"),
        (90 + 276, "09.20s | CUT2 2.5D Cutout + Echo + Ticker"),
        (90 + 318, "10.60s | CUT2 Echo + Local Cheer Ribbon"),
        (90 + 357, "11.90s | CUT3 Strobe 1 (Round 1)"),
        (90 + 362, "12.07s | CUT3 Strobe 2 (Iida HS)"),
        (90 + 369, "12.30s | CUT3 Strobe 3 (VS)"),
        (90 + 408, "13.60s | CUT3 Center Cutout + Matchup"),
        (90 + 516, "17.20s | CUT3 3D Origami Lower-Third"),
        (90 + 654, "21.80s | CUT4 Full-Wide Photo + Center CTA"),
        (90 + 744, "24.80s | CUT4 Phone 0800 + TV Cheer"),
        (90 + 855, "28.50s | CUT5 Pure White Hold (Post-10f)"),
    ]
    tw, th = 560, 315
    pad, hdr = 12, 32
    cols, rows = 4, 4
    board = Image.new("RGB", (cols * tw + (cols + 1) * pad, rows * (th + hdr) + (rows + 1) * pad), (18, 22, 32))
    draw = ImageDraw.Draw(board)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 16)
    except Exception:
        font = ImageFont.load_default()
    for idx, (fnum, label) in enumerate(shots):
        r, c = idx // cols, idx % cols
        x0 = pad + c * (tw + pad)
        y0 = pad + r * (th + hdr + pad)
        im = Image.open(frame_map[fnum]).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        board.paste(im, (x0, y0 + hdr))
        # 90% title-safe cyan guide
        sx0, sy0 = x0 + int(tw * 0.05), y0 + hdr + int(th * 0.05)
        sx1, sy1 = x0 + int(tw * 0.95), y0 + hdr + int(th * 0.95)
        draw.rectangle([sx0, sy0, sx1, sy1], outline=(0, 210, 255), width=1)
        draw.rectangle([x0 - 1, y0 + hdr - 1, x0 + tw, y0 + hdr + th], outline=(80, 92, 115), width=1)
        draw.text((x0 + 4, y0 + 7), label, fill=(240, 246, 255), font=font)
    board.save(board_path)
    return board_path


def check_audio(mp4_path):
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tf:
        wav_path = tf.name
    try:
        p = subprocess.run(["ffmpeg", "-y", "-i", mp4_path, "-vn", "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", wav_path], capture_output=True, text=True, encoding="utf-8", errors="replace")
        if p.returncode != 0:
            raise RuntimeError(f"Audio extract failed: {p.stderr}")
        with wave.open(wav_path, "rb") as w:
            sr = w.getframerate(); ch = w.getnchannels(); nf = w.getnframes()
            x = np.frombuffer(w.readframes(nf), dtype=np.int16).astype(np.float64).reshape(-1, ch) / 32768.0
        with wave.open(REF_WAV, "rb") as w:
            rch = w.getnchannels(); rnf = w.getnframes()
            raw = w.readframes(rnf)
        arr = np.frombuffer(raw, dtype=np.uint8).reshape(-1, 3)
        s24 = (arr[:, 0].astype(np.int32) | (arr[:, 1].astype(np.int32) << 8) | (arr[:, 2].astype(np.int32) << 16))
        s24 = np.where(s24 >= 0x800000, s24 - 0x1000000, s24).astype(np.float64) / 8388608.0
        ref = s24.reshape(-1, rch)

        fd = 1001.0 / 30000.0
        t_body_start = 90 * fd
        t_body_end   = 990 * fd

        pre_seg  = x[:int((t_body_start - 0.02) * sr)]
        post_seg = x[int((t_body_end + 0.02) * sr):]
        pre_peak  = float(np.max(np.abs(pre_seg))) if len(pre_seg) else 0.0
        post_peak = float(np.max(np.abs(post_seg))) if len(post_seg) else 0.0

        s0 = int(t_body_start * sr)
        n_cmp = min(len(ref), len(x) - s0 - 3000)
        ref_m = ref[:n_cmp, 0]
        ref_norm = np.linalg.norm(ref_m)
        best_corr, best_lag = -1.0, 0
        for lag in range(-2400, 2401, 40):
            st = max(0, s0 + lag)
            seg = x[st:st + n_cmp, 0]
            if len(seg) == n_cmp:
                c = float(np.dot(ref_m, seg) / (ref_norm * np.linalg.norm(seg) + 1e-12))
                if c > best_corr:
                    best_corr, best_lag = c, lag
        for lag in range(best_lag - 40, best_lag + 41):
            st = max(0, s0 + lag)
            seg = x[st:st + n_cmp, 0]
            if len(seg) == n_cmp:
                c = float(np.dot(ref_m, seg) / (ref_norm * np.linalg.norm(seg) + 1e-12))
                if c > best_corr:
                    best_corr, best_lag = c, lag

        eb = subprocess.run([
            "ffmpeg", "-ss", f"{t_body_start:.4f}", "-t", "30.0", "-i", mp4_path,
            "-af", "ebur128=peak=true", "-f", "null", "-"
        ], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
        lufs_line = [ln.strip() for ln in eb.splitlines() if "I:" in ln and "LUFS" in ln]
        tp_line   = [ln.strip() for ln in eb.splitlines() if "Peak:" in ln and "dBFS" in ln]
        return {
            "sample_rate": sr,
            "channels": ch,
            "duration_s": round(nf / sr, 4),
            "pre_leader_peak_linear": pre_peak,
            "post_leader_peak_linear": post_peak,
            "pre_leader_silent_ok": pre_peak < 0.001,
            "post_leader_silent_ok": post_peak < 0.001,
            "body_corr_with_master": round(best_corr, 5),
            "body_aac_lag_samples": best_lag,
            "body_ebur128_I": lufs_line[-1] if lufs_line else "",
            "body_ebur128_TP": tp_line[-1] if tp_line else "",
        }
    finally:
        if os.path.exists(wav_path):
            os.remove(wav_path)


def main():
    mp4 = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_MP4
    probe = run_json([
        "ffprobe", "-v", "error", "-count_packets",
        "-show_entries", "stream=codec_type,codec_name,width,height,r_frame_rate,avg_frame_rate,nb_read_packets,duration,bit_rate,sample_rate,channels,pix_fmt",
        "-show_entries", "format=duration,size,bit_rate",
        "-of", "json", mp4
    ])
    v_stream = [s for s in probe["streams"] if s["codec_type"] == "video"][0]
    a_stream = [s for s in probe["streams"] if s["codec_type"] == "audio"][0]

    body_shots = [90 + off for off in [0, 18, 30, 84, 192, 228, 276, 318, 357, 362, 369, 408, 516, 654, 744, 855]]
    indices = (
        [0, 40, 79]
        + list(range(80, 90))
        + [90, 95, 100, 989]
        + body_shots
        + list(range(990, 1000))
        + [1000, 1040, 1079]
    )
    fmap = extract_frames(mp4, indices, OUT_DIR)
    ref_bars = img_arr(REF_BARS)
    f79, f90, f100, f989 = img_arr(fmap[79]), img_arr(fmap[90]), img_arr(fmap[100]), img_arr(fmap[989])

    pre_bars_mae  = {k: round(mae(img_arr(fmap[k]), ref_bars), 3) for k in [0, 40, 79]}
    pre_hold_mae  = {k: round(mae(img_arr(fmap[k]), f90), 4) for k in range(80, 90)}
    pre_hold_vs_b = {k: round(mae(img_arr(fmap[k]), f79), 3) for k in [80, 89]}
    post_hold_mae = {k: round(mae(img_arr(fmap[k]), f989), 4) for k in range(990, 1000)}
    post_bars_mae = {k: round(mae(img_arr(fmap[k]), ref_bars), 3) for k in [1000, 1040, 1079]}

    body_motion_f100 = round(mae(f100, f90), 3)
    bd = subprocess.run(["ffmpeg", "-i", mp4, "-vf", "blackdetect=d=0.03:pix_th=0.05", "-f", "null", "-"], capture_output=True, text=True, encoding="utf-8", errors="replace").stderr
    black_hits = [ln.strip() for ln in bd.splitlines() if "blackdetect" in ln and "black_start" in ln]

    leader_board = os.path.join(OUT_DIR, "audit_board_30s_leaders.png")
    body_board   = os.path.join(BASE_DIR, "audit_board_30s.png")
    build_leader_board(fmap, leader_board)
    build_body_audit_board(fmap, body_board)
    audio_res = check_audio(mp4)

    all_checks = {
        "total_frames_1080": int(v_stream["nb_read_packets"]) == 1080,
        "resolution_1920x1080": (v_stream["width"] == 1920 and v_stream["height"] == 1080),
        "fps_30000_1001": v_stream["r_frame_rate"] == "30000/1001",
        "pre_bars_match": all(v < 4.0 for v in pre_bars_mae.values()),
        "pre_hold_all_10f_match_cm_first_frame_f90": all(v < 1.0 for v in pre_hold_mae.values()),
        "pre_hold_distinct_from_bars": all(v > 20.0 for v in pre_hold_vs_b.values()),
        "cm_body_animates_after_f90": body_motion_f100 > 5.0,
        "post_hold_all_10f_match_cut5": all(v < 1.0 for v in post_hold_mae.values()),
        "post_bars_match": all(v < 4.0 for v in post_bars_mae.values()),
        "zero_black_frames": len(black_hits) == 0,
        "audio_pre_silent": audio_res["pre_leader_silent_ok"],
        "audio_post_silent": audio_res["post_leader_silent_ok"],
        "audio_body_synced": audio_res["body_corr_with_master"] > 0.99,
    }
    report = {
        "mp4": mp4,
        "overall_pass": all(all_checks.values()),
        "checks": all_checks,
        "video": v_stream,
        "audio_stream": a_stream,
        "pre_bars_mae_vs_ref": pre_bars_mae,
        "pre_hold_10f_mae_vs_f90": pre_hold_mae,
        "cm_body_motion_mae_f100_vs_f90": body_motion_f100,
        "post_hold_10f_mae_vs_f989": post_hold_mae,
        "post_bars_mae_vs_ref": post_bars_mae,
        "black_frame_hits": black_hits,
        "audio_verification": audio_res,
        "leader_board_png": leader_board,
        "body_board_png": body_board,
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))
    if not report["overall_pass"]:
        sys.exit(2)


if __name__ == "__main__":
    main()
