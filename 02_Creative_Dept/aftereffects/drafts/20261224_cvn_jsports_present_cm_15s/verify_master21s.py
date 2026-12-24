# -*- coding: utf-8 -*-
"""
Verify 21.000s Broadcast Master MP4 (630 frames @ 30fps CFR, Pre/Post 3s Color Bars + 10f Holds):
- ffprobe: 1920x1080, 30/1 fps CFR, 630 frames, 21.0s, AAC 48kHz Stereo
- Audio silence assertions:
  * Pre leader  0.00s..2.98s (89f): STRICT SILENCE
  * Body tail  17.02s..18.00s (CM 14s..15s): STRICT SILENCE
  * Post leader 18.00s..21.00s (90f): STRICT SILENCE
- Frame-exact 10-boundary leader audit board (audit_board_21s_leaders.png):
  f0, f79, f80, f89, f90, f539, f540, f549, f550, f629
- Hold MAE checks: f80 vs f89 vs f90, and f539 vs f540 vs f549
- QR code decode check on Post Hold frame (f545) and CUT3 frame (f366 = 12.20s)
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
MP4 = FINAL / "CVN_JSports_Present_CM_15s_Master21s.mp4"
LDIR = BASE / "audit_frames_leaders"
LDIR.mkdir(parents=True, exist_ok=True)
TARGET_URL = "https://jsports-present.castvision.net/"

BOUNDARIES = [
    (0,   "f000 | Pre Bars Start (0.00s)"),
    (79,  "f079 | Pre Bars End (2.63s)"),
    (80,  "f080 | Pre 10f Hold Start"),
    (89,  "f089 | Pre 10f Hold End"),
    (90,  "f090 | CM Body Frame 0 (3.00s)"),
    (539, "f539 | CM Body Last Frame (17.97s)"),
    (540, "f540 | Post 10f Hold Start"),
    (549, "f549 | Post 10f Hold End"),
    (550, "f550 | Post Bars Start (18.33s)"),
    (629, "f629 | Post Bars End (20.97s)"),
]


def run(cmd):
    p = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(f"Failed: {' '.join(cmd)}\n{p.stderr}")
    return p.stdout, p.stderr


def extract_frame(fidx, out_png):
    run([
        "ffmpeg", "-y", "-i", str(MP4),
        "-vf", f"select=eq(n\\,{fidx})", "-vframes", "1", "-q:v", "1", str(out_png)
    ])


def main():
    if not MP4.exists():
        raise FileNotFoundError(f"Missing Master21s MP4: {MP4}")

    out, _ = run(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(MP4)])
    probe = json.loads(out)
    v = next(s for s in probe["streams"] if s["codec_type"] == "video")
    a = next(s for s in probe["streams"] if s["codec_type"] == "audio")

    # Decode full PCM to measure exact silence spans
    p_pcm = subprocess.run(
        ["ffmpeg", "-y", "-i", str(MP4), "-ar", "48000", "-ac", "2", "-f", "f32le", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE
    )
    pcm = np.frombuffer(p_pcm.stdout, dtype=np.float32).reshape(-1, 2)
    sr = 48000

    def span_db(t0, t1):
        sl = pcm[int(t0 * sr):int(t1 * sr)]
        pk = float(np.max(np.abs(sl))) if len(sl) else 0.0
        return pk, round(float(20.0 * np.log10(max(pk, 1e-9))), 2)

    pre_pk, pre_db = span_db(0.00, 2.97)
    body_pk, body_db = span_db(3.00, 16.95)
    cm_tail_pk, cm_tail_db = span_db(17.02, 18.00)
    post_pk, post_db = span_db(18.00, 21.00)

    # Loudness on body 3.0s..18.0s
    _, err_ln = run([
        "ffmpeg", "-y", "-ss", "3.0", "-t", "15.0", "-i", str(MP4),
        "-af", "loudnorm=I=-16.0:TP=-1.5:LRA=7.0:print_format=json", "-f", "null", "-"
    ])
    m_ln = re.search(r"\{[^{}]*\"input_i\"[^{}]*\}", err_ln, re.DOTALL)
    ln = json.loads(m_ln.group(0)) if m_ln else {}

    # Black frames inside body (3s..18s)
    _, err_bd = run([
        "ffmpeg", "-y", "-ss", "3.0", "-t", "15.0", "-i", str(MP4),
        "-vf", "blackdetect=d=0.04:pix_th=0.10", "-an", "-f", "null", "-"
    ])
    black_hits = re.findall(r"black_start:([0-9.]+)\s+black_end:([0-9.]+)", err_bd)

    # Extract 10 exact boundary frames + build 5x2 audit board
    COLS, ROWS = 5, 2
    TW, TH = 480, 270
    PAD, HDR = 14, 28
    board = Image.new("RGB", (COLS * TW + (COLS + 1) * PAD, ROWS * (TH + HDR) + (ROWS + 1) * PAD), (16, 22, 38))
    draw = ImageDraw.Draw(board)
    frame_arrays = {}

    for idx, (fidx, label) in enumerate(BOUNDARIES):
        p = LDIR / f"f{fidx:03d}.png"
        extract_frame(fidx, p)
        im_full = Image.open(p).convert("RGB")
        frame_arrays[fidx] = np.array(im_full, dtype=np.float32)
        im_s = im_full.resize((TW, TH), Image.Resampling.LANCZOS)
        c, r = idx % COLS, idx // COLS
        x0 = PAD + c * (TW + PAD)
        y0 = PAD + r * (TH + HDR + PAD)
        draw.text((x0 + 4, y0 + 6), label, fill=(225, 238, 255))
        board.paste(im_s, (x0, y0 + HDR))

    out_board = BASE / "audit_board_21s_leaders.png"
    board.save(out_board, "PNG")

    def mae(a_idx, b_idx):
        return round(float(np.mean(np.abs(frame_arrays[a_idx] - frame_arrays[b_idx]))), 4)

    # QR decode check on post-hold f540 and CM CUT3 (f366 = 12.20s = CM 9.20s)
    p_cut3 = LDIR / "f366_cut3.png"
    extract_frame(366, p_cut3)
    det = cv2.QRCodeDetector()
    qr_res = {}
    for k, path_im in [("f366_cut3", p_cut3), ("f540_post_hold", LDIR / "f540.png")]:
        buf = np.fromfile(str(path_im), dtype=np.uint8)
        cv_im = cv2.imdecode(buf, cv2.IMREAD_COLOR)
        data, _, _ = det.detectAndDecode(cv_im)
        qr_res[k] = {"decoded": data, "ok": bool(data == TARGET_URL)}

    report = {
        "mp4_path": str(MP4),
        "size_mb": round(MP4.stat().st_size / (1024 * 1024), 2),
        "video": {
            "width": v.get("width"),
            "height": v.get("height"),
            "r_frame_rate": v.get("r_frame_rate"),
            "avg_frame_rate": v.get("avg_frame_rate"),
            "nb_frames": v.get("nb_frames"),
            "duration": float(v.get("duration", probe["format"]["duration"])),
            "codec": v.get("codec_name"),
        },
        "audio": {
            "codec": a.get("codec_name"),
            "sample_rate": a.get("sample_rate"),
            "channels": a.get("channels"),
            "body_loudness_i": ln.get("input_i"),
            "body_loudness_tp": ln.get("input_tp"),
            "pre_leader_0_to_3s_dbfs": pre_db,
            "body_active_peak_dbfs": body_db,
            "cm_tail_14s_to_15s_dbfs": cm_tail_db,
            "post_leader_18s_to_21s_dbfs": post_db,
            "all_silence_zones_pass": bool(pre_db <= -60.0 and cm_tail_db <= -60.0 and post_db <= -60.0),
        },
        "body_black_frames": len(black_hits),
        "hold_mae": {
            "pre_bars_f0_f79": mae(0, 79),
            "pre_hold_f80_f89": mae(80, 89),
            "pre_hold_to_body_f89_f90": mae(89, 90),
            "body_end_to_post_hold_f539_f540": mae(539, 540),
            "post_hold_f540_f549": mae(540, 549),
            "post_bars_f550_f629": mae(550, 629),
        },
        "qr_checks": qr_res,
        "qr_all_pass": bool(all(x["ok"] for x in qr_res.values())),
        "leader_audit_board": str(out_board),
    }
    (BASE / "mp4_master21s_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
