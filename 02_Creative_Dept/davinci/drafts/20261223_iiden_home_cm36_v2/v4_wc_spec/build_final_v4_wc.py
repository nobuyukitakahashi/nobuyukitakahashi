# -*- coding: utf-8 -*-
"""Final v4 Watercolor Edition Compositor, Muxer & Verifier:
  - Swapped order (CUT02 <-> CUT03):
      S01 (WC Raw 01 / 5s / 150f)
      S02 (WC Raw 03 / 6s / 180f)
      S03 (WC Raw 02 / 5s / 150f)
      S04 (WC Raw 04 / 5s / 150f)
      S05 (WC Raw 05 / 4s / 120f)
      S06 (WC Raw 06 / 5s / 150f)
  - 3DCG Text Overlay: v4_wc_spec/blender_v4_wc/seq/s01..s06 (same matte clay 3DCG text as Paper-Clay v4,
    calibrated for ZERO character/prop overlap on Watercolor 2D scenes)
  - Audio: Exact same v4 master audio as Paper-Clay v4 (`v4_clay_narration/audio/master_mix_clay_36s_v4.wav`)
  - Outputs:
      - 20261223_iiden_home_wc_2d_30s_v4_master.mp4 (30.000s / 900f)
      - 20261223_iiden_home_wc_2d_36s_v4_master.mp4 (36.000s / 1080f with 3s SMPTE HD bars & digital silence)
      - 8-frame & 18-frame audit boards + ffprobe/ebur128/silence verification JSON
"""
from __future__ import annotations

import json
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

WORK = Path(r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_home_cm36_v2")
V4_WC = WORK / "v4_wc_spec"
SEQ = V4_WC / "blender_v4_wc" / "seq"
AUD_36 = WORK / "v4_clay_narration" / "audio" / "master_mix_clay_36s_v4.wav"

CFR_DIR = V4_WC / "cfr_v4_wc"
OUT_DIR = V4_WC / "masters_v4_wc"
AUDIT_DIR = V4_WC / "audit_v4_wc"
TMP_DIR = V4_WC / "_tmp_final_v4_wc"
for d in (CFR_DIR, OUT_DIR, AUDIT_DIR, TMP_DIR):
    d.mkdir(parents=True, exist_ok=True)

# EXACT SWAPPED ORDER: S02 uses WC Raw 03 (6s/180f), S03 uses WC Raw 02 (5s/150f)
SCENES_SPEC = [
    ("s01", 5.0, 150, r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_cut1_proto\dreamina_cut1_v2_1080p_30fps_silent.mp4"),
    ("s02", 6.0, 180, r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\clips\dreamina_cut3_v2_raw.mp4"),
    ("s03", 5.0, 150, r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\clips\dreamina_cut2_v2_raw.mp4"),
    ("s04", 5.0, 150, r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\clips\dreamina_cut4_v2_raw.mp4"),
    ("s05", 4.0, 120, r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\clips\dreamina_cut5_v2_raw.mp4"),
    ("s06", 5.0, 150, r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\clips\dreamina_cut6_v2_raw.mp4"),
]

BOARD_POINTS_36S = [
    (1.50, "HEAD COLOR BAR (00.00-03.00 / SILENT)"),
    (5.50, "S01 (03.00-08.00 / WC Raw01) A04 + A03"),
    (11.00, "S02 (08.00-14.00 / WC Raw03 SWAPPED) A05 + A03"),
    (16.50, "S03 (14.00-19.00 / WC Raw02 SWAPPED) A06 + A03"),
    (21.80, "S04 (19.00-24.00 / WC Raw04) A01+A02 + A03"),
    (26.40, "S05 (24.00-28.00 / WC Raw05) CTA + A03"),
    (30.80, "S06 (28.00-33.00 / WC Raw06) LOGO+TEL + A03"),
    (34.50, "TAIL COLOR BAR (33.00-36.00 / SILENT)"),
]


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\nSTDERR:\n{p.stderr}")
    return p


def build_colorbar_3s(out_path: Path) -> None:
    run([
        "ffmpeg", "-y",
        "-f", "lavfi", "-i", "smptehdbars=size=1920x1080:rate=30:duration=3.0",
        "-vf", "trim=end_frame=90,setpts=PTS-STARTPTS,format=yuv420p",
        "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "16",
        "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-r", "30", "-video_track_timescale", "30000", str(out_path),
    ])


def render_wc_scene(sid: str, frames: int, raw_mp4: str) -> Path:
    seq_pat = str(SEQ / sid / "f_%04d.png")
    out = CFR_DIR / f"wc_v4_{sid}.mp4"
    run([
        "ffmpeg", "-y",
        "-i", raw_mp4,
        "-framerate", "30", "-start_number", "1", "-i", seq_pat,
        "-filter_complex",
        f"[0:v]scale=1920:1080:flags=lanczos,fps=30,tpad=stop_mode=clone:stop_duration=0.5,trim=end_frame={frames},setpts=PTS-STARTPTS,format=rgba[bg];"
        f"[1:v]trim=end_frame={frames},setpts=PTS-STARTPTS,format=rgba[cg];"
        f"[bg][cg]overlay=0:0:eof_action=repeat,format=yuv420p[v]",
        "-map", "[v]", "-an",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
        "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
        "-r", "30", "-video_track_timescale", "30000", str(out),
    ])
    print(f"Composited Watercolor v4 {sid} ({frames}f)", flush=True)
    return out


def measure_audio_segments(mp4_path: Path, tmp_wav: Path) -> dict:
    run(["ffmpeg", "-y", "-i", str(mp4_path), "-vn", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(tmp_wav)])
    with wave.open(str(tmp_wav), "rb") as wf:
        sr, nch = wf.getframerate(), wf.getnchannels()
        data = (np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0).reshape(-1, nch)

    def pk(s0, s1):
        seg = data[int(s0 * sr):int(s1 * sr)]
        v = float(np.max(np.abs(seg))) if len(seg) else 0.0
        return -180.0 if v <= 1e-9 else round(20.0 * np.log10(v), 2)

    return {
        "decoded_audio_duration_sec": round(len(data) / sr, 4),
        "head_0_to_2_98s_peak_dbfs": pk(0.0, 2.98),
        "tail_33_02_to_36s_peak_dbfs": pk(33.02, 36.0),
        "cut06_logo_27_70_to_33s_peak_dbfs": pk(27.70, 33.0),
    }


def parse_ebur128(stderr_text: str) -> dict:
    res = {}
    for line in stderr_text.splitlines():
        s = line.strip()
        if s.startswith("I:") and "LUFS" in s:
            try:
                res["integrated_lufs"] = float(s.split()[1])
            except Exception:
                pass
        elif s.startswith("Peak:") and "dBFS" in s:
            try:
                res["true_peak_dbfs"] = float(s.split()[1])
            except Exception:
                pass
    return res


def build_audit_boards(mp4_36s: Path, cut_files: list[Path]) -> tuple[Path, Path]:
    tw, th, pad, lh, header = 640, 360, 12, 26, 44
    board = Image.new("RGB", (pad + (tw + pad) * 2, header + pad + (lh + th + pad) * 4), (24, 27, 32))
    d = ImageDraw.Draw(board)
    d.text((pad, 14), "36.000s FINAL v4 Watercolor CM Audit Board (CUT02<->03 Swapped / Same Clay v4 3DCG Text & Audio)", fill=(242, 242, 242))
    for i, (t, title) in enumerate(BOARD_POINTS_36S):
        r, c = divmod(i, 2)
        x0, y0 = pad + c * (tw + pad), header + pad + r * (lh + th + pad)
        fp = TMP_DIR / f"v4_wc_f{i}.png"
        run(["ffmpeg", "-y", "-ss", f"{t:.3f}", "-i", str(mp4_36s), "-frames:v", "1", "-q:v", "2", str(fp)])
        im = Image.open(fp).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        d.text((x0 + 4, y0 + 5), f"t={t:05.2f}s | {title}", fill=(230, 234, 238))
        board.paste(im, (x0, y0 + lh))
    out_8 = AUDIT_DIR / "audit_board_wc_v4_36s_8frames.png"
    board.save(out_8)

    tw2, th2, pad2, lh2 = 640, 360, 10, 26
    b18 = Image.new("RGB", (pad2 + (tw2 + pad2) * 3, pad2 + (lh2 + th2 + pad2) * 6), (242, 240, 236))
    d2 = ImageDraw.Draw(b18)
    for r, (cf, (sid, dur, _, _)) in enumerate(zip(cut_files, SCENES_SPEC)):
        times = [0.55, 1.50, max(1.8, dur - 0.7)]
        y0 = pad2 + r * (lh2 + th2 + pad2)
        for c, t in enumerate(times):
            x0 = pad2 + c * (tw2 + pad2)
            fp = TMP_DIR / f"v4_wc_{sid}_f{c}.png"
            run(["ffmpeg", "-y", "-ss", f"{t:.3f}", "-i", str(cf), "-frames:v", "1", "-q:v", "2", str(fp)])
            im = Image.open(fp).convert("RGB").resize((tw2, th2), Image.Resampling.LANCZOS)
            d2.text((x0 + 4, y0 + 5), f"Watercolor v4 {sid.upper()} ({dur:.0f}s) - t={t:.2f}s", fill=(25, 25, 25))
            b18.paste(im, (x0, y0 + lh2))
    out_18 = AUDIT_DIR / "audit_board_wc_v4_18frames.png"
    b18.save(out_18)
    return out_8, out_18


def main():
    if not AUD_36.exists():
        raise FileNotFoundError(f"Missing v4 master audio: {AUD_36}")

    cb = TMP_DIR / "smptehdbars_3s_1080p30.mp4"
    build_colorbar_3s(cb)

    cut_files = [render_wc_scene(sid, frames, raw) for sid, _, frames, raw in SCENES_SPEC]

    l30 = TMP_DIR / "wc_v4_30.txt"
    l30.write_text("\n".join(f"file '{str(p)}'" for p in cut_files) + "\n", encoding="utf-8")
    s30 = TMP_DIR / "wc_v4_silent_30s.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(l30), "-c", "copy", "-an", str(s30)])

    l36 = TMP_DIR / "wc_v4_36.txt"
    l36.write_text("\n".join(f"file '{str(p)}'" for p in (cb, s30, cb)) + "\n", encoding="utf-8")
    s36 = TMP_DIR / "wc_v4_silent_36s.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(l36), "-c", "copy", "-an", str(s36)])

    aud_30 = TMP_DIR / "master_mix_wc_30s_v4.wav"
    run(["ffmpeg", "-y", "-ss", "3.0", "-t", "30.0", "-i", str(AUD_36), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(aud_30)])

    mp4_30 = OUT_DIR / "20261223_iiden_home_wc_2d_30s_v4_master.mp4"
    mp4_36 = OUT_DIR / "20261223_iiden_home_wc_2d_36s_v4_master.mp4"
    for vid, aud, out_mp4 in ((s30, aud_30, mp4_30), (s36, AUD_36, mp4_36)):
        run([
            "ffmpeg", "-y", "-i", str(vid), "-i", str(aud),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-shortest", "-movflags", "+faststart", str(out_mp4),
        ])
        print(f"Muxed FINAL v4 WC: {out_mp4.name}", flush=True)

    b8, b18 = build_audit_boards(mp4_36, cut_files)
    ffp36 = json.loads(run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(mp4_36)]).stdout)
    ffp30 = json.loads(run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(mp4_30)]).stdout)
    eb36 = parse_ebur128(run(["ffmpeg", "-i", str(mp4_36), "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr)
    eb30 = parse_ebur128(run(["ffmpeg", "-i", str(mp4_30), "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr)
    seg36 = measure_audio_segments(mp4_36, TMP_DIR / "wc_v4_dec36.wav")

    summary = {
        "variant": "wc_2d_v4_clay3dcg_text_swapped",
        "master_36s_mp4": str(mp4_36),
        "master_30s_mp4": str(mp4_30),
        "audit_board_8frames": str(b8),
        "audit_board_18frames": str(b18),
        "duration_36s": ffp36["format"]["duration"],
        "nb_frames_36s": ffp36["streams"][0].get("nb_frames"),
        "video_codec_36s": ffp36["streams"][0].get("codec_name"),
        "audio_codec_36s": ffp36["streams"][1].get("codec_name"),
        "audio_sr_36s": ffp36["streams"][1].get("sample_rate"),
        "duration_30s": ffp30["format"]["duration"],
        "nb_frames_30s": ffp30["streams"][0].get("nb_frames"),
        "ebur128_36s": eb36,
        "ebur128_30s": eb30,
        "audio_segments_36s": seg36,
    }
    sum_p = AUDIT_DIR / "verify_final_v4_wc_summary.json"
    sum_p.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n=== FINAL v4 WATERCOLOR MASTERS COMPLETE ===", flush=True)
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
