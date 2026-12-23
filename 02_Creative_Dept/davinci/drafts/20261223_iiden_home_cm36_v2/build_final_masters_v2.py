# -*- coding: utf-8 -*-
"""Step 4: Build ALL Final v2 Masters (ZERO-BOX, 100% Transparent RGBA, Ultra-Subtracted):
  1. Standalone Wire-Growing 3DCG Official Logo Animation (2.5s / 75f):
     - logo_wire_3dcg_2s_transparent.mov (ProRes 4444 RGBA 100% transparent)
     - logo_wire_3dcg_2s_preview_checker.mp4 (checkerboard preview)
  2. Paper-Clay 3DCG CM (36.000s broadcast with SMPTE HD bars & 30.000s Web/SNS):
     - All 6 cuts composited from Blender 5.3 high-impact 3D electric RGBA sequences
     - Unified single-session 1.00x narration + unchanged 36s CM master audio (Cut 06 official jingle)
  3. Watercolor 2D CM (36.000s broadcast & 30.000s Web/SNS):
     - ZERO boxes/cards! Client `.ai` high-res pure transparent overlays + 2s Wire-Growing Logo on Cut 06!
     - Unified single-session 1.00x narration + unchanged 36s CM master audio
  4. Full 8-frame & 18-frame visual audit boards + ffprobe/ebur128/silence verification JSON!
"""
from __future__ import annotations

import json
import subprocess
import wave
from pathlib import Path

import numpy as np
import pypdfium2 as pdfium
from PIL import Image, ImageDraw, ImageFont

WORK = Path(r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_home_cm36_v2")
SEQ = WORK / "blender_v2" / "seq"
AUDIO_DIR = WORK / "audio"
SVG_MANIFEST = WORK / "assets_svg" / "manifest_ai_svg.json"
PDF_AI = WORK / "inspect" / "machizukuri_logo_all.pdf"

WC_OV = WORK / "wc_overlays_v2"
CFR_DIR = WORK / "cfr_v2"
OUT_DIR = WORK / "masters_v2"
AUDIT_DIR = WORK / "audit_v2"
TMP_DIR = WORK / "_tmp_final_v2"
for d in (WC_OV, CFR_DIR, OUT_DIR, AUDIT_DIR, TMP_DIR):
    d.mkdir(parents=True, exist_ok=True)

CLAY_RAW = {
    1: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_cut1_proto\clips\dreamina_clay_cut1_v1_raw.mp4",
    2: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\clips\dreamina_clay_cut2_v1_raw.mp4",
    3: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\clips\dreamina_clay_cut3_v2_raw.mp4",
    4: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\clips\dreamina_clay_cut4_v1_raw.mp4",
    5: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\clips\dreamina_clay_cut5_v1_raw.mp4",
    6: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_clay30_master\clips\dreamina_clay_cut6_v1_raw.mp4",
}

WC_RAW = {
    1: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_cut1_proto\dreamina_cut1_v2_1080p_30fps_silent.mp4",
    2: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\clips\dreamina_cut2_v2_raw.mp4",
    3: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\clips\dreamina_cut3_v2_raw.mp4",
    4: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\clips\dreamina_cut4_v2_raw.mp4",
    5: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\clips\dreamina_cut5_v2_raw.mp4",
    6: r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\clips\dreamina_cut6_v2_raw.mp4",
}

CUT_DUR_FRAMES = {1: (5.0, 150), 2: (5.0, 150), 3: (6.0, 180), 4: (5.0, 150), 5: (4.0, 120), 6: (5.0, 150)}

BOARD_POINTS_36S = [
    (1.50, "HEAD COLOR BAR (00.00-03.00 / SILENT)"),
    (5.50, "CUT 01 (03.00-08.00) SIMPLE PLAN"),
    (10.80, "CUT 02 (08.00-13.00) BASIC FEE 0 YEN"),
    (16.20, "CUT 03 (13.00-19.00) ONE PRICE / PAY AS USED"),
    (21.80, "CUT 04 (19.00-24.00) NO CONSTRUCTION / LOCAL"),
    (26.40, "CUT 05 (24.00-28.00) CONTACT US"),
    (30.80, "CUT 06 (28.00-33.00) 2s WIRE LOGO & TEL"),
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


def extract_pure_transparent_ai_crops() -> dict[str, Image.Image]:
    """Render client AI PDF at high resolution (4x) and convert pure white background
    to lossless anti-aliased RGBA alpha (ZERO white box, exact client brush/woodblock art!)."""
    manifest = json.loads(SVG_MANIFEST.read_text(encoding="utf-8"))
    doc = pdfium.PdfDocument(str(PDF_AI))
    page = doc[0]
    W_pt, H_pt = page.get_size()
    scale = 4.0
    im_rgb = page.render(scale=scale).to_pil().convert("RGB")
    arr = np.array(im_rgb, dtype=np.float32)
    sx, sy = arr.shape[1] / W_pt, arr.shape[0] / H_pt

    crops: dict[str, Image.Image] = {}
    for key in ("simple_plan", "simple1_main", "simple2_main", "simple3_main", "kouji_fuyo", "chisan_chisho"):
        x0, y0, x1, y1 = manifest[key]["page_bbox"]
        px0 = max(0, int(x0 * sx) - 8)
        py0 = max(0, int(y0 * sy) - 8)
        px1 = min(arr.shape[1], int(x1 * sx) + 8)
        py1 = min(arr.shape[0], int(y1 * sy) + 8)
        sub = arr[py0:py1, px0:px1]  # HxWx3 in [0..255]
        # Pure un-premultiplication against white (255,255,255):
        # alpha = max channel distance from 255 normalized cleanly
        dist = 255.0 - np.min(sub, axis=2)
        alpha = np.clip(dist / 220.0, 0.0, 1.0)
        # Boost solid core alpha smoothly so vibrant brand colors stay 100% opaque while edges stay crisp
        alpha = np.clip((alpha - 0.04) / 0.55, 0.0, 1.0)
        # Recover true foreground RGB from white matte: C_fg = (C_obs - 255*(1-a)) / a
        a3 = np.maximum(alpha[:, :, None], 1e-4)
        fg = np.clip((sub - 255.0 * (1.0 - a3)) / a3, 0.0, 255.0)
        rgba = np.dstack([fg.astype(np.uint8), (alpha * 255.0).astype(np.uint8)])
        crops[key] = Image.fromarray(rgba, mode="RGBA")
    return crops


def build_wc_transparent_overlays() -> dict[int, Path]:
    """Build ZERO-BOX, 100% transparent 1920x1080 overlays for Watercolor Cut 01-05
    strictly placed in verified open washi-paper negative space (ZERO overlap with characters!)."""
    crops = extract_pure_transparent_ai_crops()
    out_paths: dict[int, Path] = {}

    def paste_fit(canvas: Image.Image, im: Image.Image, cx: int, cy: int, target_w: int):
        w, h = im.size
        th = max(1, int(round(h * (target_w / w))))
        res = im.resize((target_w, th), Image.Resampling.LANCZOS)
        canvas.alpha_composite(res, (cx - target_w // 2, cy - th // 2))

    # Cut 01: Right half open washi space (x=1080..1820) -> HUGE 'シンプルプラン'
    c1 = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    paste_fit(c1, crops["simple_plan"], cx=1430, cy=560, target_w=760)
    out_paths[1] = WC_OV / "wc_v2_cut01.png"
    c1.save(out_paths[1])

    # Cut 02: Upper right open washi space above Daughter (x=880..1820, y=90..370) -> HUGE '基本料金 0円'
    c2 = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    paste_fit(c2, crops["simple1_main"], cx=1350, cy=230, target_w=820)
    out_paths[2] = WC_OV / "wc_v2_cut02.png"
    c2.save(out_paths[2])

    # Cut 03: Upper right (above bulbs) + Lower right (below stairs) -> ZERO overlap!
    c3 = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    paste_fit(c3, crops["simple3_main"], cx=1320, cy=215, target_w=540)
    paste_fit(c3, crops["simple2_main"], cx=1340, cy=855, target_w=580)
    out_paths[3] = WC_OV / "wc_v2_cut03.png"
    c3.save(out_paths[3])

    # Cut 04: Upper right clear washi margin well above jumping Daughter's hair!
    c4 = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    paste_fit(c4, crops["kouji_fuyo"], cx=1490, cy=112, target_w=540)
    paste_fit(c4, crops["chisan_chisho"], cx=1490, cy=212, target_w=600)
    out_paths[4] = WC_OV / "wc_v2_cut04.png"
    c4.save(out_paths[4])

    # Cut 05: Right half open washi space (x=1160..1820) -> warm bold 'まずは / お問い合わせ / ください' (ZERO box!)
    c5 = Image.new("RGBA", (1920, 1080), (0, 0, 0, 0))
    d5 = ImageDraw.Draw(c5)
    f_big = ImageFont.truetype(r"C:\Windows\Fonts\DFPOP1-W9.ttf", 104)
    f_med = ImageFont.truetype(r"C:\Windows\Fonts\DFPOP1-W9.ttf", 92)
    lines = [("まずは", f_big, 340), ("お問い合わせ", f_med, 490), ("ください", f_med, 625)]
    for txt, fnt, yy in lines:
        bb = d5.textbbox((0, 0), txt, font=fnt)
        tw = bb[2] - bb[0]
        tx = 1480 - tw // 2
        # Soft tactile drop depth matching watercolor warmth
        d5.text((tx + 5, yy + 6), txt, font=fnt, fill=(32, 102, 102, 150))
        d5.text((tx, yy), txt, font=fnt, fill=(55, 176, 176, 255))
    out_paths[5] = WC_OV / "wc_v2_cut05.png"
    c5.save(out_paths[5])

    print("Built all 5 ZERO-BOX transparent Watercolor overlays.", flush=True)
    return out_paths


def render_clay_3dcg_cut(cut: int) -> Path:
    _, frames = CUT_DUR_FRAMES[cut]
    seq_pat = str(SEQ / f"cut{cut:02d}" / "f_%04d.png")
    out = CFR_DIR / f"clay3d_v2_cut{cut:02d}.mp4"
    run([
        "ffmpeg", "-y",
        "-i", CLAY_RAW[cut],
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
    print(f"Composited Paper-Clay 3DCG Cut {cut:02d}", flush=True)
    return out


def render_wc_2d_cut(cut: int, wc_ov_map: dict[int, Path]) -> Path:
    _, frames = CUT_DUR_FRAMES[cut]
    out = CFR_DIR / f"wc2d_v2_cut{cut:02d}.mp4"
    if cut == 6:
        # Use the exact 2.0-second Wire-Growing Logo + Tel transparent RGBA sequence on Watercolor Cut 06 too!
        seq_pat = str(SEQ / "cut06" / "f_%04d.png")
        run([
            "ffmpeg", "-y",
            "-i", WC_RAW[6],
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
    else:
        ov = wc_ov_map[cut]
        # Crisp elastic drop-in from above (dy=-70 -> 0 with smooth fade-in!)
        st, fd = 0.28, 0.36
        y_expr = f"if(lt(t,{st:.3f}),-70,if(lt(t,{st+fd:.3f}),-70*(1-(t-{st:.3f})/{fd:.3f})*(1-(t-{st:.3f})/{fd:.3f}),0))"
        run([
            "ffmpeg", "-y",
            "-i", WC_RAW[cut],
            "-i", str(ov),
            "-filter_complex",
            f"[0:v]scale=1920:1080:flags=lanczos,fps=30,tpad=stop_mode=clone:stop_duration=0.5,trim=end_frame={frames},setpts=PTS-STARTPTS,format=rgba[bg];"
            f"[1:v]format=rgba,loop=loop={frames-1}:size=1:start=0,setpts=N/30/TB,fade=t=in:st={st:.3f}:d={fd:.3f}:alpha=1[ov];"
            f"[bg][ov]overlay=x=0:y='{y_expr}':eof_action=repeat,format=yuv420p[v]",
            "-map", "[v]", "-an",
            "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
            "-r", "30", "-video_track_timescale", "30000", str(out),
        ])
    print(f"Composited Watercolor v2 Cut {cut:02d}", flush=True)
    return out


def encode_standalone_logo_2s() -> dict[str, str]:
    """Encode the 2.5s (2.0s animation + 0.5s hold) standalone Wire-Growing 3DCG Logo."""
    logo_pat = str(SEQ / "logo_solo" / "f_%04d.png")
    mov_out = OUT_DIR / "20261223_iiden_wire_logo_3dcg_2s_transparent.mov"
    run([
        "ffmpeg", "-y",
        "-framerate", "30", "-start_number", "1", "-i", logo_pat,
        "-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le",
        "-r", "30", str(mov_out),
    ])

    chk_png = TMP_DIR / "checker_1080p.png"
    im = Image.new("RGB", (1920, 1080), (34, 38, 44))
    d = ImageDraw.Draw(im)
    for y in range(0, 1080, 32):
        for x in range(0, 1920, 32):
            if ((x // 32) + (y // 32)) % 2 == 0:
                d.rectangle([x, y, x + 31, y + 31], fill=(48, 53, 60))
    im.save(chk_png)

    chk_mp4 = OUT_DIR / "20261223_iiden_wire_logo_3dcg_2s_preview.mp4"
    run([
        "ffmpeg", "-y",
        "-i", str(chk_png),
        "-framerate", "30", "-start_number", "1", "-i", logo_pat,
        "-filter_complex", "[0:v]format=rgba,loop=loop=74:size=1:start=0,setpts=N/30/TB[bg];[1:v]trim=end_frame=75,setpts=PTS-STARTPTS,format=rgba[fg];[bg][fg]overlay=0:0,format=yuv420p[v]",
        "-map", "[v]", "-an",
        "-c:v", "libx264", "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p",
        "-r", "30", "-movflags", "+faststart", str(chk_mp4),
    ])
    print("Encoded standalone 2s transparent logo MOV + preview MP4.", flush=True)
    return {"transparent_mov": str(mov_out), "preview_mp4": str(chk_mp4)}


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


def build_audit_boards(tag: str, label: str, mp4_36s: Path, cut_files: list[Path]) -> tuple[Path, Path]:
    tw, th, pad, lh, header = 640, 360, 12, 26, 44
    board = Image.new("RGB", (pad + (tw + pad) * 2, header + pad + (lh + th + pad) * 4), (24, 27, 32))
    d = ImageDraw.Draw(board)
    d.text((pad, 14), f"36.000s FINAL v2 Audit Board - {label} (ZERO-BOX / 100% RGBA / 1.00x Audio)", fill=(242, 242, 242))
    for i, (t, title) in enumerate(BOARD_POINTS_36S):
        r, c = divmod(i, 2)
        x0, y0 = pad + c * (tw + pad), header + pad + r * (lh + th + pad)
        fp = TMP_DIR / f"{tag}_f{i}.png"
        run(["ffmpeg", "-y", "-ss", f"{t:.3f}", "-i", str(mp4_36s), "-frames:v", "1", "-q:v", "2", str(fp)])
        im = Image.open(fp).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        d.text((x0 + 4, y0 + 5), f"t={t:05.2f}s | {title}", fill=(230, 234, 238))
        board.paste(im, (x0, y0 + lh))
    out_8 = AUDIT_DIR / f"audit_board_{tag}_36s_8frames.png"
    board.save(out_8)

    tw2, th2, pad2, lh2 = 640, 360, 10, 26
    b18 = Image.new("RGB", (pad2 + (tw2 + pad2) * 3, pad2 + (lh2 + th2 + pad2) * 6), (242, 240, 236))
    d2 = ImageDraw.Draw(b18)
    for r, cf in enumerate(cut_files):
        cut = r + 1
        dur, _ = CUT_DUR_FRAMES[cut]
        times = [0.60, 1.50, max(1.8, dur - 0.8)]
        y0 = pad2 + r * (lh2 + th2 + pad2)
        for c, t in enumerate(times):
            x0 = pad2 + c * (tw2 + pad2)
            fp = TMP_DIR / f"{tag}_c{cut}_f{c}.png"
            run(["ffmpeg", "-y", "-ss", f"{t:.3f}", "-i", str(cf), "-frames:v", "1", "-q:v", "2", str(fp)])
            im = Image.open(fp).convert("RGB").resize((tw2, th2), Image.Resampling.LANCZOS)
            d2.text((x0 + 4, y0 + 5), f"{label} Cut {cut:02d} ({dur:.0f}s) - t={t:.2f}s", fill=(25, 25, 25))
            b18.paste(im, (x0, y0 + lh2))
    out_18 = AUDIT_DIR / f"audit_board_{tag}_18frames.png"
    b18.save(out_18)
    return out_8, out_18


def finish_variant(tag: str, audio_key: str, label: str, cut_files: list[Path], colorbar_3s: Path) -> dict:
    l30 = TMP_DIR / f"{tag}_30.txt"
    l30.write_text("\n".join(f"file '{str(p)}'" for p in cut_files) + "\n", encoding="utf-8")
    s30 = TMP_DIR / f"{tag}_silent_30s.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(l30), "-c", "copy", "-an", str(s30)])

    l36 = TMP_DIR / f"{tag}_36.txt"
    l36.write_text("\n".join(f"file '{str(p)}'" for p in (colorbar_3s, s30, colorbar_3s)) + "\n", encoding="utf-8")
    s36 = TMP_DIR / f"{tag}_silent_36s.mp4"
    run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(l36), "-c", "copy", "-an", str(s36)])

    aud_36 = AUDIO_DIR / f"master_mix_{audio_key}_36s_v2.wav"
    aud_30 = TMP_DIR / f"master_mix_{audio_key}_30s_v2.wav"
    run(["ffmpeg", "-y", "-ss", "3.0", "-t", "30.0", "-i", str(aud_36), "-ar", "48000", "-ac", "2", "-c:a", "pcm_s24le", str(aud_30)])

    mp4_30 = OUT_DIR / f"20261223_iiden_home_{tag}_30s_master.mp4"
    mp4_36 = OUT_DIR / f"20261223_iiden_home_{tag}_36s_master.mp4"
    for vid, aud, out_mp4 in ((s30, aud_30, mp4_30), (s36, aud_36, mp4_36)):
        run([
            "ffmpeg", "-y", "-i", str(vid), "-i", str(aud),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            "-shortest", "-movflags", "+faststart", str(out_mp4),
        ])
        print(f"Muxed FINAL v2: {out_mp4.name}", flush=True)

    b8, b18 = build_audit_boards(tag, label, mp4_36, cut_files)
    ffp = json.loads(run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(mp4_36)]).stdout)
    ffp30 = json.loads(run(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", str(mp4_30)]).stdout)
    eb = parse_ebur128(run(["ffmpeg", "-i", str(mp4_36), "-af", "ebur128=peak=true", "-f", "null", "-"]).stderr)
    seg = measure_audio_segments(mp4_36, TMP_DIR / f"{tag}_dec36.wav")

    return {
        "tag": tag,
        "label": label,
        "master_36s_mp4": str(mp4_36),
        "master_30s_mp4": str(mp4_30),
        "audit_board_8frames": str(b8),
        "audit_board_18frames": str(b18),
        "duration_36s": ffp["format"]["duration"],
        "nb_frames_36s": ffp["streams"][0].get("nb_frames"),
        "duration_30s": ffp30["format"]["duration"],
        "nb_frames_30s": ffp30["streams"][0].get("nb_frames"),
        "ebur128_36s": eb,
        "audio_segments_36s": seg,
    }


def main():
    cb = TMP_DIR / "smptehdbars_3s_1080p30.mp4"
    build_colorbar_3s(cb)

    logo_meta = encode_standalone_logo_2s()
    wc_ov_map = build_wc_transparent_overlays()

    clay_cuts = [render_clay_3dcg_cut(c) for c in range(1, 7)]
    res_clay = finish_variant("clay_3dcg", "clay", "Paper-Clay 3DCG v2 (Blender 5.3)", clay_cuts, cb)

    wc_cuts = [render_wc_2d_cut(c, wc_ov_map) for c in range(1, 7)]
    res_wc = finish_variant("wc_2d", "wc", "Watercolor 2D v2 (Zero-Box + 2s Wire Logo)", wc_cuts, cb)

    summary = {"standalone_logo_2s": logo_meta, "clay_3dcg": res_clay, "wc_2d": res_wc}
    (AUDIT_DIR / "verify_final_v2_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print("\n=== ALL FINAL v2 MASTERS COMPLETE ===", flush=True)


if __name__ == "__main__":
    main()
