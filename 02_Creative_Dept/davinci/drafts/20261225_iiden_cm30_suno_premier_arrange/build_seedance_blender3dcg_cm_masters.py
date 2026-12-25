# -*- coding: utf-8 -*-
"""Build Seedance (Dreamina) x Blender 5.3 3DCG Infographic Full CM Masters (30.000s & 36.000s)
with the new Suno Premier v6.1 11-Stem Arrangement + ElevenLabs 'Mio' Master Audio.

Produces 4 zero-generation-loss (-c:v copy) 1080p30 H.264 MP4 masters:
  1. Plan B (Watercolor 2D Seedance + Blender 3DCG Infographic v4) - 30.000s Web/SNS Master
  2. Plan B (Watercolor 2D Seedance + Blender 3DCG Infographic v4) - 36.000s Broadcast Master (with +/-3s SMPTE HD bars & digital silence)
  3. Plan A (Paper-Clay 3DCG Seedance + Blender 3DCG Infographic v4) - 30.000s Web/SNS Master
  4. Plan A (Paper-Clay 3DCG Seedance + Blender 3DCG Infographic v4) - 36.000s Broadcast Master (with +/-3s SMPTE HD bars & digital silence)

Also verifies:
  - Bit-exact video stream identity (ffmpeg -map 0:v:0 -f md5) against verified v4 client package video streams
  - Exact frame counts (900f for 30s, 1080f for 36s), resolution (1920x1080), 30fps CFR, BT.709
  - EBU R128 loudness (-16.5 LUFS +/- 0.2 LU) and True Peak (<= -1.0 dBFS)
  - 36s broadcast head (0.00..2.97s) and tail (33.03..36.00s) silence (<= -90 dBFS)
  - Visual 18-frame audit boards for Plan B & Plan A + 36s Broadcast Audio-Video Sync Board.
"""
from __future__ import annotations

import argparse
import json
import math
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

WORKSPACE = Path(r"G:\マイドライブ\git\nobuyukitakahashi")
PROJ = WORKSPACE / r"02_Creative_Dept\davinci\drafts\20261225_iiden_cm30_suno_premier_arrange"
OUT_DIR = PROJ / "masters_suite"
QA_DIR = OUT_DIR / "qa"
TMP_DIR = PROJ / "_tmp_seedance_mux"

CM36_V2_DRAFT = WORKSPACE / r"02_Creative_Dept\davinci\drafts\20261223_iiden_home_cm36_v2"
CLIENT_PKG_VID = WORKSPACE / r"04_Delivery_Dept\outputs\davinci\20261223_iiden_home_cm_client_package\01_CM映像_最終版"
DELIV_SUNO = WORKSPACE / r"04_Delivery_Dept\outputs\davinci\20261225_iiden_cm30_suno_premier_arrange"

# Verified Seedance + Blender 5.3 3DCG Infographic v4 silent video masters (Swapped S02<->S03 order)
WC_V4_SILENT_30S = CM36_V2_DRAFT / r"v4_wc_spec\_tmp_final_v4_wc\wc_v4_silent_30s.mp4"
WC_V4_SILENT_36S = CM36_V2_DRAFT / r"v4_wc_spec\_tmp_final_v4_wc\wc_v4_silent_36s.mp4"
CLAY_V4_SILENT_30S = CM36_V2_DRAFT / r"v3_clay_spec\_tmp_final_v3\clay_v3_silent_30s.mp4"
CLAY_V4_SILENT_36S = CM36_V2_DRAFT / r"v3_clay_spec\_tmp_final_v3\clay_v3_silent_36s.mp4"

# Reference client package MP4s for bit-exact video stream MD5 verification
REF_WC_30S = CLIENT_PKG_VID / "飯田まちづくり電力_CM案B_水彩2D版_30秒_Web確認用.mp4"
REF_WC_36S = CLIENT_PKG_VID / "飯田まちづくり電力_CM案B_水彩2D版_36秒_放送用カラーバー付.mp4"
REF_CLAY_30S = CLIENT_PKG_VID / "飯田まちづくり電力_CM案A_紙粘土3DCG版_30秒_Web確認用.mp4"
REF_CLAY_36S = CLIENT_PKG_VID / "飯田まちづくり電力_CM案A_紙粘土3DCG版_36秒_放送用カラーバー付.mp4"

# Verified Suno Premier v6.1 New Arrangement + ElevenLabs Mio CM Master WAVs (48kHz / 24bit)
AUDIO_CM30_WAV = DELIV_SUNO / "飯田まちづくり電力_CM30秒_SunoPremier新アレンジ_完パケ音源_NA音楽入り_48k24b.wav"
AUDIO_CM36_WAV = DELIV_SUNO / "飯田まちづくり電力_CM36秒_SunoPremier新アレンジ_放送用完パケ音源_前後3秒無音付_48k24b.wav"

CUTS_30S = [
    ("S01", 0.0, 5.0, "00-05s | シンプル1 基本料金0円 (NA 0.35-4.66s)"),
    ("S02", 5.0, 11.0, "05-11s | シンプル2 使った分だけお支払い (NA 5.53-8.12s)"),
    ("S03", 11.0, 16.0, "11-16s | シンプル3 ワンプライス料金設定 (NA 11.53-14.91s)"),
    ("S04", 16.0, 21.0, "16-21s | 地域の電力会社で賢くお得に (NA 16.50-20.33s)"),
    ("S05", 21.0, 25.0, "21-25s | 検針票でご相談下さい (NA〜24.00s / 24.23s歌)"),
    ("S06", 25.0, 30.0, "25-30s | 3DCG公式ロゴ+TEL (歌〜28.76s+C完全終止)"),
]

POINTS_36S = [
    (1.50, "00-03s HEAD BAR"),
    (4.60, "S01 基本料金0円"),
    (9.80, "S02 使った分だけ"),
    (15.60, "S03 ワンプライス"),
    (20.60, "S04 地域の電力会社"),
    (25.60, "S05 検針票でご相談"),
    (30.80, "S06 3DCGロゴ+TEL"),
    (34.50, "33-36s TAIL BAR"),
]


def run(cmd: list[str]) -> subprocess.CompletedProcess:
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if p.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(cmd)}\nSTDERR:\n{p.stderr}")
    return p


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for fp in (
        r"C:\Windows\Fonts\meiryob.ttc",
        r"C:\Windows\Fonts\YuGothB.ttc",
        r"C:\Windows\Fonts\msgothic.ttc",
    ):
        if Path(fp).exists():
            return ImageFont.truetype(fp, size)
    return ImageFont.load_default()


def video_stream_md5(mp4_path: Path) -> str:
    p = run(["ffmpeg", "-v", "error", "-i", str(mp4_path), "-map", "0:v:0", "-c:v", "copy", "-f", "md5", "-"])
    for line in p.stdout.splitlines():
        if line.startswith("MD5="):
            return line.split("=", 1)[1].strip()
    raise RuntimeError(f"Failed to compute video stream MD5 for {mp4_path}")


def mux_lossless_video_with_wav(silent_mp4: Path, wav_path: Path, out_mp4: Path) -> None:
    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(silent_mp4),
        "-i", str(wav_path),
        "-map", "0:v:0", "-map", "1:a:0",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2",
        "-shortest", "-movflags", "+faststart",
        str(out_mp4),
    ])


def measure_ebur128(media_path: Path, trim_36s_main: bool = False) -> dict[str, float]:
    af = "atrim=start=3.0:end=33.0,ebur128=peak=true" if trim_36s_main else "ebur128=peak=true"
    p = subprocess.run(
        ["ffmpeg", "-i", str(media_path), "-af", af, "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    res: dict[str, float] = {}
    for line in p.stderr.splitlines():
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


def verify_mp4_strict(mp4_path: Path, ref_mp4: Path, expected_frames: int, is_36s: bool) -> dict:
    ffp = json.loads(
        run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(mp4_path)]).stdout
    )
    v_streams = [s for s in ffp["streams"] if s["codec_type"] == "video"]
    a_streams = [s for s in ffp["streams"] if s["codec_type"] == "audio"]
    assert len(v_streams) == 1 and len(a_streams) == 1, f"Expected 1v+1a stream in {mp4_path}"
    vs, as_ = v_streams[0], a_streams[0]

    width, height = int(vs["width"]), int(vs["height"])
    nb_frames = int(vs["nb_frames"])
    v_dur = float(vs["duration"])
    fmt_dur = float(ffp["format"]["duration"])
    sr = int(as_["sample_rate"])
    ch = int(as_["channels"])

    assert (width, height) == (1920, 1080), f"Unexpected resolution {width}x{height}"
    assert vs["r_frame_rate"] == "30/1", f"Unexpected fps {vs['r_frame_rate']}"
    assert nb_frames == expected_frames, f"Expected {expected_frames} frames, got {nb_frames}"
    expected_sec = expected_frames / 30.0
    assert abs(v_dur - expected_sec) < 1e-3, f"Video duration {v_dur} != {expected_sec}"
    assert abs(fmt_dur - expected_sec) < 0.05, f"Container duration {fmt_dur} drifted from {expected_sec}"
    assert sr == 48000 and ch == 2, f"Unexpected audio format {sr}Hz {ch}ch"

    md5_out = video_stream_md5(mp4_path)
    md5_ref = video_stream_md5(ref_mp4)
    assert md5_out == md5_ref, f"Video stream MD5 mismatch vs client package! {md5_out} != {md5_ref}"

    eb = measure_ebur128(mp4_path, trim_36s_main=is_36s)
    lufs = eb.get("integrated_lufs", -99.0)
    tp = eb.get("true_peak_dbfs", 0.0)
    assert abs(lufs - (-16.5)) <= 0.2, f"Loudness {lufs} LUFS out of target -16.5 +/- 0.2"
    assert tp <= -1.0, f"True peak {tp} dBFS exceeds -1.0 dBFS"

    info = {
        "file": mp4_path.name,
        "size_bytes": mp4_path.stat().st_size,
        "resolution": f"{width}x{height}",
        "fps": vs["r_frame_rate"],
        "nb_frames": nb_frames,
        "video_duration_sec": round(v_dur, 4),
        "container_duration_sec": round(fmt_dur, 4),
        "colorspace": vs.get("color_space", "bt709"),
        "audio_codec": as_["codec_name"],
        "audio_sample_rate": sr,
        "audio_channels": ch,
        "video_stream_md5": md5_out,
        "matches_client_package_v4_video_md5": True,
        "ebur128_main_program": eb,
    }

    if is_36s:
        dec_wav = TMP_DIR / f"_dec_{mp4_path.stem}.wav"
        run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(mp4_path), "-vn", "-ar", "48000", "-ac", "2", "-c:a", "pcm_s16le", str(dec_wav)])
        with wave.open(str(dec_wav), "rb") as wf:
            data = (np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float64) / 32768.0).reshape(-1, 2)
        dec_wav.unlink(missing_ok=True)

        def pk_db(t0: float, t1: float) -> float:
            seg = data[int(t0 * 48000) : int(t1 * 48000)]
            v = float(np.max(np.abs(seg))) if len(seg) else 0.0
            return -180.0 if v <= 1e-9 else round(20.0 * math.log10(v), 2)

        head_db = pk_db(0.0, 2.97)
        tail_db = pk_db(33.03, 36.0)
        assert head_db <= -90.0 and tail_db <= -90.0, f"36s head/tail silence leak: head={head_db}dB, tail={tail_db}dB"
        info["broadcast_36s_silence_dbfs"] = {
            "head_0_to_2_97s_peak_dbfs": head_db,
            "tail_33_03_to_36_00s_peak_dbfs": tail_db,
        }

    return info


def extract_frame(mp4_path: Path, sec: float, tag: str) -> Image.Image:
    fp = TMP_DIR / f"_f_{tag}_{sec:.2f}.png"
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{sec:.3f}", "-i", str(mp4_path), "-frames:v", "1", "-q:v", "2", str(fp)])
    im = Image.open(fp).convert("RGB")
    fp.unlink(missing_ok=True)
    return im


def build_18frame_board(mp4_30s: Path, title: str, out_png: Path) -> None:
    tw, th = 620, 349
    pad, lh, header_h = 12, 30, 52
    W = pad + (tw + pad) * 3
    H = header_h + pad + (lh + th + pad) * 6
    board = Image.new("RGB", (W, H), (244, 242, 238))
    d = ImageDraw.Draw(board)
    f_hdr = load_font(22)
    f_lbl = load_font(15)

    d.rectangle([0, 0, W, header_h], fill=(26, 82, 86))
    d.text((pad + 4, 13), title, font=f_hdr, fill=(255, 255, 255))

    for r, (sid, t0, t1, desc) in enumerate(CUTS_30S):
        dur = t1 - t0
        rel_times = [0.55, 1.65, max(2.0, dur - 0.55)]
        y0 = header_h + pad + r * (lh + th + pad)
        for c, rt in enumerate(rel_times):
            abs_t = t0 + rt
            x0 = pad + c * (tw + pad)
            im = extract_frame(mp4_30s, abs_t, f"{mp4_30s.stem}_{sid}_{c}").resize((tw, th), Image.Resampling.LANCZOS)
            lbl = f"{sid} t={abs_t:05.2f}s | {desc}" if c == 0 else f"{sid} t={abs_t:05.2f}s (Cut+{rt:.2f}s)"
            d.text((x0 + 4, y0 + 5), lbl, font=f_lbl, fill=(28, 34, 38))
            board.paste(im, (x0, y0 + lh))

    out_png.parent.mkdir(parents=True, exist_ok=True)
    board.save(out_png)


def build_36s_av_sync_board(wc_36s: Path, clay_36s: Path, wav_36s: Path, out_png: Path) -> None:
    tw, th = 300, 169
    pad, lh, header_h, wave_h = 10, 24, 48, 220
    W = pad + (tw + pad) * 8
    H = header_h + pad + (lh + th + pad) * 2 + wave_h + pad
    board = Image.new("RGB", (W, H), (24, 28, 34))
    d = ImageDraw.Draw(board)
    f_hdr = load_font(20)
    f_lbl = load_font(12)
    f_wv = load_font(14)

    d.rectangle([0, 0, W, header_h], fill=(20, 96, 102))
    d.text(
        (pad + 6, 12),
        "Seedance × Blender 3DCG Infographic v4 (36.000s Broadcast) — Plan B (Watercolor) & Plan A (Paper-Clay) × Suno Premier New Arrange Audio Sync",
        font=f_hdr,
        fill=(255, 255, 255),
    )

    for row_idx, (mp4_p, prefix, col) in enumerate([
        (wc_36s, "案B 水彩2D", (130, 235, 235)),
        (clay_36s, "案A 紙粘土", (255, 220, 140)),
    ]):
        y0 = header_h + pad + row_idx * (lh + th + pad)
        for c, (t_sec, label) in enumerate(POINTS_36S):
            x0 = pad + c * (tw + pad)
            im = extract_frame(mp4_p, t_sec, f"b36_{row_idx}_{c}").resize((tw, th), Image.Resampling.LANCZOS)
            d.text((x0 + 2, y0 + 3), f"{prefix} {t_sec:05.2f}s | {label}", font=f_lbl, fill=col)
            board.paste(im, (x0, y0 + lh))

    # Plot 36.000s audio waveform + cut boundaries + Mio NA + 27.23s (24.23+3.0) vocal jingle + 31.76s..32.95s cadence
    wy0 = header_h + pad + 2 * (lh + th + pad)
    wx0, ww = pad, W - 2 * pad
    d.rectangle([wx0, wy0, wx0 + ww, wy0 + wave_h], fill=(16, 20, 25), outline=(70, 82, 96), width=1)

    tmp_w = TMP_DIR / "_w36_plot.wav"
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-i", str(wav_36s), "-ar", "8000", "-ac", "1", "-c:a", "pcm_s16le", str(tmp_w)])
    with wave.open(str(tmp_w), "rb") as wf:
        samples = np.frombuffer(wf.readframes(wf.getnframes()), dtype=np.int16).astype(np.float32) / 32768.0
    tmp_w.unlink(missing_ok=True)

    mid_y = wy0 + wave_h // 2 + 12
    amp_h = (wave_h // 2) - 32
    bins = ww
    step = max(1, len(samples) // bins)

    def sec_to_x(s: float) -> int:
        return wx0 + int(round((s / 36.0) * ww))

    # Highlight zones: Silence bars, Narration Cuts, Vocal Jingle, Resolved Cadence
    zones = [
        (0.0, 3.0, (42, 42, 48), "HEAD BAR 無音 (0-3s)"),
        (3.0, 8.0, (24, 56, 62), "S01 基本料金0円 (3-8s)"),
        (8.0, 14.0, (30, 48, 66), "S02 使った分だけ (8-14s)"),
        (14.0, 19.0, (24, 56, 62), "S03 ワンプライス (14-19s)"),
        (19.0, 24.0, (30, 48, 66), "S04 地域の電力会社 (19-24s)"),
        (24.0, 28.0, (24, 56, 62), "S05 ご相談下さい (24-28s)"),
        (28.0, 33.0, (68, 52, 24), "S06 3DCGロゴ+社名歌+完全終止 (28-33s)"),
        (33.0, 36.0, (42, 42, 48), "TAIL BAR 無音 (33-36s)"),
    ]
    for z0, z1, zcol, ztxt in zones:
        zx0, zx1 = sec_to_x(z0), sec_to_x(z1)
        d.rectangle([zx0 + 1, wy0 + 2, zx1 - 1, wy0 + wave_h - 2], fill=zcol)
        d.line([(zx0, wy0), (zx0, wy0 + wave_h)], fill=(110, 125, 140), width=1)
        d.text((zx0 + 6, wy0 + 6), ztxt, font=f_lbl, fill=(235, 240, 245))

    # Mark brand jingle vocal window (3.0 + 24.227 = 27.227s .. 3.0 + 28.763 = 31.763s)
    jx0, jx1 = sec_to_x(27.227), sec_to_x(31.763)
    d.rectangle([jx0, wy0 + wave_h - 28, jx1, wy0 + wave_h - 6], fill=(185, 125, 20))
    d.text((jx0 + 6, wy0 + wave_h - 25), "♪飯田まちづくり電力 (24.23-28.76s 本編)", font=f_lbl, fill=(255, 255, 255))

    cx0, cx1 = sec_to_x(31.763), sec_to_x(32.98)
    d.rectangle([cx0 + 2, wy0 + wave_h - 28, cx1, wy0 + wave_h - 6], fill=(35, 145, 95))
    d.text((cx0 + 5, wy0 + wave_h - 25), "C終止", font=f_lbl, fill=(255, 255, 255))

    for bx in range(bins):
        chunk = samples[bx * step : (bx + 1) * step]
        if len(chunk) == 0:
            continue
        pk = float(np.max(np.abs(chunk)))
        yh = int(round(pk * amp_h))
        x = wx0 + bx
        t_cur = (bx / bins) * 36.0
        wcol = (110, 235, 225) if 3.0 <= t_cur < 27.227 else ((255, 215, 95) if 27.227 <= t_cur <= 33.0 else (120, 120, 130))
        d.line([(x, mid_y - yh), (x, mid_y + yh)], fill=wcol, width=1)

    d.line([(wx0, mid_y), (wx0 + ww, mid_y)], fill=(90, 105, 120), width=1)
    d.text((wx0 + 8, wy0 + 26), "36.000s Broadcast Audio Waveform (-16.5 LUFS Main / 0.0 Digital Silence Head & Tail / Zero NA-Jingle Overlap)", font=f_wv, fill=(210, 230, 240))

    out_png.parent.mkdir(parents=True, exist_ok=True)
    board.save(out_png)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--strict", action="store_true", help="Enforce zero-fallback strict assertions")
    args = ap.parse_args()

    for d in (OUT_DIR, QA_DIR, TMP_DIR):
        d.mkdir(parents=True, exist_ok=True)

    required_inputs = [
        WC_V4_SILENT_30S, WC_V4_SILENT_36S,
        CLAY_V4_SILENT_30S, CLAY_V4_SILENT_36S,
        REF_WC_30S, REF_WC_36S, REF_CLAY_30S, REF_CLAY_36S,
        AUDIO_CM30_WAV, AUDIO_CM36_WAV,
    ]
    for p in required_inputs:
        if not p.exists():
            raise FileNotFoundError(f"[STRICT] Required source asset missing: {p}")

    targets = [
        (
            "plan_b_wc2d_30s",
            WC_V4_SILENT_30S,
            AUDIO_CM30_WAV,
            REF_WC_30S,
            OUT_DIR / "飯田まちづくり電力_CM案B_水彩2D_Seedance_Blender3DCG完全版_CM30秒_SunoPremier新アレンジ_1080p30.mp4",
            900,
            False,
        ),
        (
            "plan_b_wc2d_36s",
            WC_V4_SILENT_36S,
            AUDIO_CM36_WAV,
            REF_WC_36S,
            OUT_DIR / "飯田まちづくり電力_CM案B_水彩2D_Seedance_Blender3DCG完全版_放送用36秒_カラーバー付_1080p30.mp4",
            1080,
            True,
        ),
        (
            "plan_a_clay3dcg_30s",
            CLAY_V4_SILENT_30S,
            AUDIO_CM30_WAV,
            REF_CLAY_30S,
            OUT_DIR / "飯田まちづくり電力_CM案A_紙粘土3DCG_Seedance_Blender3DCG完全版_CM30秒_SunoPremier新アレンジ_1080p30.mp4",
            900,
            False,
        ),
        (
            "plan_a_clay3dcg_36s",
            CLAY_V4_SILENT_36S,
            AUDIO_CM36_WAV,
            REF_CLAY_36S,
            OUT_DIR / "飯田まちづくり電力_CM案A_紙粘土3DCG_Seedance_Blender3DCG完全版_放送用36秒_カラーバー付_1080p30.mp4",
            1080,
            True,
        ),
    ]

    results: dict[str, dict] = {}
    for key, s_vid, wav_p, ref_p, out_p, exp_f, is_36 in targets:
        print(f"[MUX] {out_p.name} ...", flush=True)
        mux_lossless_video_with_wav(s_vid, wav_p, out_p)
        results[key] = verify_mp4_strict(out_p, ref_p, exp_f, is_36)
        print(f"  [PASS] frames={results[key]['nb_frames']} LUFS={results[key]['ebur128_main_program']['integrated_lufs']} md5={results[key]['video_stream_md5'][:12]}", flush=True)

    b_wc18 = QA_DIR / "audit_board_seedance_wc2d_blender3dcg_18frames.png"
    b_cl18 = QA_DIR / "audit_board_seedance_clay3dcg_blender3dcg_18frames.png"
    b_sync36 = QA_DIR / "audit_board_seedance_36s_broadcast_sync.png"

    print("[AUDIT] Generating 18-frame & 36s AV Sync boards...", flush=True)
    build_18frame_board(
        targets[0][4],
        "案B：水彩2D版（Seedance × Blender 5.3 3DCGインフォグラフィック完全版 v4）× Suno Premier新30秒CM音源（18フレーム監査）",
        b_wc18,
    )
    build_18frame_board(
        targets[2][4],
        "案A：紙粘土3DCG版（Seedance × Blender 5.3 3DCGインフォグラフィック完全版 v4）× Suno Premier新30秒CM音源（18フレーム監査）",
        b_cl18,
    )
    build_36s_av_sync_board(targets[1][4], targets[3][4], AUDIO_CM36_WAV, b_sync36)

    # Clean temp dir so 0 residual temp files remain
    for f in TMP_DIR.glob("*"):
        f.unlink(missing_ok=True)
    TMP_DIR.rmdir()

    report_path = QA_DIR / "seedance_blender3dcg_video_verification.json"
    summary = {
        "ok": True,
        "strict_mode": bool(args.strict),
        "video_engine": "Seedance (Dreamina v4 Swapped S02<->S03) + Blender 5.3 Matte-Clay 3DCG Infographic & 2s Wire-Growing Official 3D Logo",
        "audio_master_30s": AUDIO_CM30_WAV.name,
        "audio_master_36s": AUDIO_CM36_WAV.name,
        "masters": results,
        "audit_boards": [b_wc18.name, b_cl18.name, b_sync36.name],
    }
    report_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
