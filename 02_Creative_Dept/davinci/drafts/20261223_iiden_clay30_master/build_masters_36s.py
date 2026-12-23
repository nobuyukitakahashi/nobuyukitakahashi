# -*- coding: utf-8 -*-
"""Build 36.000s broadcast masters (Head 3s SMPTE HD colorbar + 30s main + Tail 3s SMPTE HD colorbar)
for both Watercolor (v2) and Paper-Clay Dreamina 30s CMs, using the existing 36s Suno Pro WAV
(0-3s silent, 3-33s main program, 33-36s silent).
Also generates 8-frame audit boards and runs ffprobe + ebur128 + head/tail silence verification.
"""
import json
import os
import subprocess
import wave
import numpy as np
from PIL import Image, ImageDraw

AUDIO_36S = r"G:\マイドライブ\git\antigravity\iiden.co.jp\outputs\2026-12-14_GoogleFlow_CM本編36s_前後カラーバー音楽付\audio\飯田まちづくり電力_CM用音楽_30s本編_前後3s無音付_36s_master.wav"

TARGETS = [
    {
        "id": "watercolor",
        "label": "WaterColor (v2) 36s Master",
        "src_silent_30s": r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\20261223_iiden_wc30_dreamina_v2_silent_30s.mp4",
        "out_dir": r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2",
        "out_mp4": r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\20261223_iiden_wc30_dreamina_v2_master_36s.mp4",
        "out_board": r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\audit_board_wc30_36s.png",
        "out_meta": r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\verify_wc30_36s.json",
    },
    {
        "id": "clay",
        "label": "Paper-Clay 36s Master",
        "src_silent_30s": r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\20261223_iiden_clay30_dreamina_silent_30s.mp4",
        "out_dir": r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master",
        "out_mp4": r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\20261223_iiden_clay30_dreamina_master_36s.mp4",
        "out_board": r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\audit_board_clay30_36s.png",
        "out_meta": r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\verify_clay30_36s.json",
    },
]

# 8 sample points across 36s (head bar, cuts 1-6, tail bar)
BOARD_POINTS = [
    (1.50, "HEAD COLOR BAR (00.00-03.00 / SILENT)"),
    (5.50, "CUT 01 (03.00-08.00)"),
    (10.50, "CUT 02 (08.00-13.00)"),
    (16.00, "CUT 03 (13.00-19.00)"),
    (21.50, "CUT 04 (19.00-24.00)"),
    (26.00, "CUT 05 (24.00-28.00)"),
    (30.50, "CUT 06 (28.00-33.00) + LOGO"),
    (34.50, "TAIL COLOR BAR (33.00-36.00 / SILENT)"),
]


def run(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\nSTDERR:\n{p.stderr}")
    return p


def build_colorbar_3s(out_path):
    """Generate a 3.000s / 90-frame / 1920x1080 / 30fps / bt709 SMPTE HD colorbar clip."""
    cmd = [
        "ffmpeg", "-y",
        "-f", "lavfi",
        "-i", "smptehdbars=size=1920x1080:rate=30:duration=3.0",
        "-vf", "trim=end_frame=90,setpts=PTS-STARTPTS,format=yuv420p",
        "-an",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16",
        "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-r", "30", "-video_track_timescale", "30000",
        out_path,
    ]
    run(cmd)


def measure_audio_segments(mp4_path, tmp_wav):
    """Decode audio from final MP4 and verify head/tail silence and main RMS."""
    run([
        "ffmpeg", "-y", "-i", mp4_path,
        "-vn", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le",
        tmp_wav,
    ])
    with wave.open(tmp_wav, "rb") as wf:
        sr = wf.getframerate()
        nch = wf.getnchannels()
        raw = wf.readframes(wf.getnframes())
    data = np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0
    data = data.reshape(-1, nch)
    dur = len(data) / sr

    def peak_dbfs(s0, s1):
        seg = data[int(s0 * sr):int(s1 * sr)]
        pk = float(np.max(np.abs(seg))) if len(seg) else 0.0
        return -180.0 if pk <= 1e-9 else round(20.0 * np.log10(pk), 2)

    def rms_dbfs(s0, s1):
        seg = data[int(s0 * sr):int(s1 * sr)]
        rms = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0
        return -180.0 if rms <= 1e-9 else round(20.0 * np.log10(rms), 2)

    return {
        "decoded_audio_duration_sec": round(dur, 4),
        "head_0_to_2_98s_peak_dbfs": peak_dbfs(0.0, 2.98),
        "tail_33_02_to_36s_peak_dbfs": peak_dbfs(33.02, 36.0),
        "main_3_to_33s_rms_dbfs": rms_dbfs(3.0, 33.0),
    }


def parse_ebur128(stderr_text):
    res = {}
    for line in stderr_text.splitlines():
        s = line.strip()
        if s.startswith("I:") and "LUFS" in s:
            try:
                res["integrated_lufs"] = float(s.split()[1])
            except Exception:
                pass
        elif s.startswith("LRA:") and "LU" in s:
            try:
                res["lra_lu"] = float(s.split()[1])
            except Exception:
                pass
        elif s.startswith("Peak:") and "dBFS" in s:
            try:
                res["true_peak_dbfs"] = float(s.split()[1])
            except Exception:
                pass
    return res


def build_audit_board(mp4_path, label, out_board, tmp_dir):
    tw, th = 640, 360
    pad, lh, header = 12, 26, 44
    cols, rows = 2, 4
    w = pad + (tw + pad) * cols
    h = header + pad + (lh + th + pad) * rows
    board = Image.new("RGB", (w, h), (28, 30, 34))
    d = ImageDraw.Draw(board)
    d.text((pad, 14), f"36.000s Broadcast Master Audit Board - {label} (1920x1080 / 30fps / 1080f)", fill=(240, 240, 240))
    for i, (t, title) in enumerate(BOARD_POINTS):
        r, c = divmod(i, cols)
        x0 = pad + c * (tw + pad)
        y0 = header + pad + r * (lh + th + pad)
        fp = os.path.join(tmp_dir, f"frame_{i}.png")
        run(["ffmpeg", "-y", "-ss", f"{t:.3f}", "-i", mp4_path, "-frames:v", "1", "-q:v", "2", fp])
        im = Image.open(fp).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        d.text((x0 + 4, y0 + 5), f"t={t:05.2f}s | {title}", fill=(230, 230, 230))
        board.paste(im, (x0, y0 + lh))
    board.save(out_board)
    print(f"Saved audit board: {out_board}")


def build_one(cfg, shared_bar):
    print(f"\n=== Building {cfg['label']} ===")
    if not os.path.exists(cfg["src_silent_30s"]):
        raise FileNotFoundError(cfg["src_silent_30s"])
    if not os.path.exists(AUDIO_36S):
        raise FileNotFoundError(AUDIO_36S)

    tmp_dir = os.path.join(cfg["out_dir"], "_tmp_36s")
    os.makedirs(tmp_dir, exist_ok=True)
    concat_txt = os.path.join(tmp_dir, "concat_36s.txt")
    silent_36s = os.path.join(tmp_dir, "silent_36s.mp4")

    with open(concat_txt, "w", encoding="utf-8") as f:
        for p in (shared_bar, cfg["src_silent_30s"], shared_bar):
            f.write("file '" + p.replace("'", "'\\''") + "'\n")

    # Concat head (90f) + main (900f) + tail (90f) = 1080f (36.000s) lossless stream copy
    run([
        "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", concat_txt,
        "-c", "copy", "-an", silent_36s,
    ])

    # Mux with 36s master WAV (AAC 192k 48kHz 2ch)
    run([
        "ffmpeg", "-y", "-i", silent_36s, "-i", AUDIO_36S,
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
        "-shortest", "-movflags", "+faststart",
        cfg["out_mp4"],
    ])
    print(f"Saved 36s master: {cfg['out_mp4']}")

    # Audit board
    build_audit_board(cfg["out_mp4"], cfg["label"], cfg["out_board"], tmp_dir)

    # Probe + ebur128 + silence check
    probe_raw = run([
        "ffmpeg", "-v", "error", "-i", cfg["out_mp4"], "-f", "null", "-"
    ]) if False else None
    ffp = run([
        "ffprobe", "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", cfg["out_mp4"],
    ])
    meta = json.loads(ffp.stdout)
    eb = run([
        "ffmpeg", "-i", cfg["out_mp4"], "-af", "ebur128=peak=true", "-f", "null", "-",
    ])
    eb_info = parse_ebur128(eb.stderr)
    tmp_wav = os.path.join(tmp_dir, "decoded_check.wav")
    seg_info = measure_audio_segments(cfg["out_mp4"], tmp_wav)

    summary = {
        "id": cfg["id"],
        "label": cfg["label"],
        "output_mp4": cfg["out_mp4"],
        "audit_board": cfg["out_board"],
        "duration": meta["format"]["duration"],
        "size_bytes": int(meta["format"]["size"]),
        "bit_rate": int(meta["format"]["bit_rate"]),
        "streams": [
            {k: s.get(k) for k in ("codec_type", "codec_name", "profile", "width", "height", "pix_fmt", "color_space", "color_primaries", "color_transfer", "r_frame_rate", "avg_frame_rate", "nb_frames", "sample_rate", "channels")}
            for s in meta["streams"]
        ],
        "ebur128": eb_info,
        "audio_segments": seg_info,
    }
    with open(cfg["out_meta"], "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)
    print(json.dumps(summary, ensure_ascii=False, indent=2))


def main():
    shared_bar = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\_tmp_36s\smptehdbars_3s_1080p30.mp4"
    os.makedirs(os.path.dirname(shared_bar), exist_ok=True)
    build_colorbar_3s(shared_bar)
    print(f"Built shared 3s colorbar: {shared_bar}")
    for cfg in TARGETS:
        build_one(cfg, shared_bar)


if __name__ == "__main__":
    main()
