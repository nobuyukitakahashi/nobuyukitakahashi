# -*- coding: utf-8 -*-
"""
Full mechanical & visual audit directly against the rendered MP4:
1. ffprobe check: 1920x1080, 30fps CFR, duration ~15.00s (450 frames), AAC 48kHz Stereo
2. Audio check on rendered MP4: active loudness, peak, AND strict silence check on 14.00s..15.00s!
3. Black frame check across entire 15.00s
4. Extract 12 representative Full HD PNGs from MP4, build 12-panel 90%-safe audit_board_15s.png
5. OpenCV QRCodeDetector verification directly on rendered MP4 frames (CUT 3 & CUT 4)
6. CUT 4 static hold verification (12.60s vs 14.40s MAE)
"""
import json
import re
import subprocess
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw

BASE = Path(r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\aftereffects\drafts\20261224_cvn_jsports_present_cm_15s")
FINAL = Path(r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\aftereffects\final_outputs\20261224_cvn_jsports_present_cm_15s")
MP4 = FINAL / "CVN_JSports_Present_CM_15s.mp4"
FRAMES_DIR = BASE / "audit_frames"
FRAMES_DIR.mkdir(parents=True, exist_ok=True)

TARGET_URL = "https://jsports-present.castvision.net/"

STAMPS = [
    ("01_cut1_open",       0.20, "00.20s | CUT1 Open Impact"),
    ("02_cut1_settled",    1.40, "01.40s | CUT1 Collab Lockup"),
    ("03_cut1_late",       2.80, "02.80s | CUT1 Hero Hold"),
    ("04_tr1_wipe",        3.20, "03.20s | TR1 3D Origami Wipe"),
    ("05_cut2_arrive",     3.55, "03.55s | CUT2 All-5 Pop-In"),
    ("06_cut2_all5_mid",   5.00, "05.00s | CUT2 All-5 Grouped Hero"),
    ("07_cut2_all5_late",  6.80, "06.80s | CUT2 All-5 Push-In"),
    ("08_tr2_wipe",        7.30, "07.30s | TR2 3D Origami Wipe"),
    ("09_cut3_qr_cta",     9.20, "09.20s | CUT3 Period + QR CTA"),
    ("10_tr3_wipe",       12.00, "12.00s | TR3 3D Origami Wipe"),
    ("11_cut4_end_early", 12.60, "12.60s | CUT4 LeftLogo + RightQR"),
    ("12_cut4_hold_14s",  14.40, "14.40s | CUT4 Hold (Silent 14-15s)"),
]


def run(cmd):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(f"Failed: {' '.join(cmd)}\n{p.stderr}")
    return p.stdout, p.stderr


def main():
    if not MP4.exists():
        raise FileNotFoundError(f"Rendered MP4 missing: {MP4}")

    # 1. ffprobe stream verification
    out, _ = run([
        "ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(MP4)
    ])
    probe = json.loads(out)
    vstream = next(s for s in probe["streams"] if s["codec_type"] == "video")
    astream = next(s for s in probe["streams"] if s["codec_type"] == "audio")

    # 2. Extract PCM from rendered MP4 to verify 14.00s..15.00s silence directly on encoded AAC!
    p_pcm = subprocess.run(
        ["ffmpeg", "-y", "-i", str(MP4), "-ar", "48000", "-ac", "2", "-f", "f32le", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )
    pcm = np.frombuffer(p_pcm.stdout, dtype=np.float32).reshape(-1, 2)
    sr = 48000
    tail_slice = pcm[int(14.02 * sr):]  # allow 20ms AAC frame overlap margin after 14.00s
    tail_rms = float(np.sqrt(np.mean(tail_slice ** 2))) if len(tail_slice) else 0.0
    tail_max = float(np.max(np.abs(tail_slice))) if len(tail_slice) else 0.0
    tail_db = 20.0 * np.log10(max(tail_max, 1e-9))

    # Loudness on rendered MP4
    _, err_ln = run([
        "ffmpeg", "-y", "-i", str(MP4),
        "-af", "loudnorm=I=-16.0:TP=-1.5:LRA=7.0:print_format=json",
        "-f", "null", "-"
    ])
    m_ln = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", err_ln, re.DOTALL)
    ln_stats = json.loads(m_ln.group(0)) if m_ln else {}

    # 3. Black frame detect
    _, err_bd = run([
        "ffmpeg", "-y", "-i", str(MP4),
        "-vf", "blackdetect=d=0.04:pix_th=0.10",
        "-an", "-f", "null", "-"
    ])
    black_hits = re.findall(r"black_start:([0-9.]+)\s+black_end:([0-9.]+)", err_bd)

    # 4. Extract 12 frames & test OpenCV QR decoding directly from rendered MP4 frames
    qr_detector = cv2.QRCodeDetector()
    qr_checks = {}
    COLS, ROWS = 4, 3
    TW, TH = 640, 360
    PAD, HDR = 18, 30
    board = Image.new("RGB", (COLS * TW + (COLS + 1) * PAD, ROWS * (TH + HDR) + (ROWS + 1) * PAD), (16, 22, 38))
    draw = ImageDraw.Draw(board)

    for idx, (fname, ts, label) in enumerate(STAMPS):
        out_png = FRAMES_DIR / f"{fname}.png"
        run([
            "ffmpeg", "-y", "-ss", f"{ts:.3f}", "-i", str(MP4),
            "-frames:v", "1", "-q:v", "1", str(out_png)
        ])
        if fname in ("09_cut3_qr_cta", "11_cut4_end_early", "12_cut4_hold_14s"):
            buf = np.fromfile(str(out_png), dtype=np.uint8)
            cv_im = cv2.imdecode(buf, cv2.IMREAD_COLOR)
            data, pts, _ = qr_detector.detectAndDecode(cv_im)
            qr_checks[fname] = {
                "decoded": data,
                "ok": (data == TARGET_URL),
            }

        im = Image.open(out_png).convert("RGB").resize((TW, TH), Image.Resampling.LANCZOS)
        d_im = ImageDraw.Draw(im)
        mx, my = int(TW * 0.05), int(TH * 0.05)
        d_im.rectangle([mx, my, TW - mx, TH - my], outline=(0, 210, 255), width=1)
        c, r = idx % COLS, idx // COLS
        x0 = PAD + c * (TW + PAD)
        y0 = PAD + r * (TH + HDR + PAD)
        draw.text((x0 + 4, y0 + 6), label, fill=(225, 238, 255))
        board.paste(im, (x0, y0 + HDR))

    out_board = BASE / "audit_board_15s.png"
    board.save(out_board, "PNG")

    # 5. CUT 4 static hold check (12.60s vs 14.40s)
    f1 = np.array(Image.open(FRAMES_DIR / "11_cut4_end_early.png").convert("RGB"), dtype=np.float32)
    f2 = np.array(Image.open(FRAMES_DIR / "12_cut4_hold_14s.png").convert("RGB"), dtype=np.float32)
    hold_mae = float(np.mean(np.abs(f1 - f2)))

    report = {
        "mp4_path": str(MP4),
        "size_mb": round(MP4.stat().st_size / (1024 * 1024), 2),
        "video": {
            "width": vstream.get("width"),
            "height": vstream.get("height"),
            "r_frame_rate": vstream.get("r_frame_rate"),
            "avg_frame_rate": vstream.get("avg_frame_rate"),
            "nb_frames": vstream.get("nb_frames"),
            "duration": float(vstream.get("duration", probe["format"]["duration"])),
            "codec": vstream.get("codec_name"),
        },
        "audio": {
            "codec": astream.get("codec_name"),
            "sample_rate": astream.get("sample_rate"),
            "channels": astream.get("channels"),
            "loudness_i": ln_stats.get("input_i"),
            "loudness_tp": ln_stats.get("input_tp"),
            "tail_14s_to_15s_max_abs": round(tail_max, 6),
            "tail_14s_to_15s_max_dbfs": round(float(tail_db), 2),
            "tail_silence_pass": bool(tail_db <= -60.0),
        },
        "black_frame_count": len(black_hits),
        "qr_decode_checks": qr_checks,
        "qr_all_pass": all(v["ok"] for v in qr_checks.values()),
        "cut4_static_hold_mae": round(hold_mae, 4),
        "cut4_static_hold_pass": (hold_mae < 0.5),
        "audit_board": str(out_board),
    }
    rep_p = BASE / "mp4_verification_report.json"
    rep_p.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
