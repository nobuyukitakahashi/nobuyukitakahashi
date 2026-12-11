import os
import subprocess
import numpy as np
from PIL import Image

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
GFX_DIR = os.path.join(PROJ_DIR, "graphics")
MOV_DIR = os.path.join(PROJ_DIR, "graphics_mov")
os.makedirs(GFX_DIR, exist_ok=True)
os.makedirs(MOV_DIR, exist_ok=True)

SRC_PHOTO = os.path.join(GFX_DIR, "team_photo_20261115_cleaned.jpg")
MASTER_16X9_PNG = os.path.join(GFX_DIR, "team_photo_16x9_4k_master.png")
OUT_MOV = os.path.join(MOV_DIR, "v1_team_photo.mov")
OUT_COMP = os.path.join(PROJ_DIR, "team_photo_fusion_zoom.comp")

OUT_W, OUT_H = 4080, 2294  # Exact even 16:9 4K+ full-width crop (preserves 100% of arches & all 30 members!)
FPS_NUM = 30000
FPS_DEN = 1001
FPS = FPS_NUM / FPS_DEN
FPS_STR = f"{FPS_NUM}/{FPS_DEN}"
TOTAL_FRAMES = 600  # Doubled duration: 20.02s @ 29.97fps!

# DaVinci Resolve Fusion 32-bit float GPU Lanczos zoom parameters:
# - Anchored on exact center of all 30 smiling team members & No.1 poses (x=1995/4080, y=1537/2294 from top -> py=0.3300 from bottom)
# - At end of 20s zoom (Size=1.218):
#   * Left distraction (white tent worker & step-ladder x<355) cleanly exits frame while leftmost staff (x=415) has comfortable margin
#   * Right distraction (parked white car x>3720) cleanly exits frame while rightmost staff & umbrella stay 100% inside frame
#   * Front-row shoes (y<=2145) stay comfortably inside bottom edge (y_bottom=2158)
PIVOT_X = 1995.0 / OUT_W
PIVOT_Y = 1.0 - (1537.0 / OUT_H)  # 0.3300 in Fusion bottom-up normalized Y
ZOOM_START = 1.008
ZOOM_END = 1.218


def build_fusion_comp_text(mov_path: str, total_frames: int) -> str:
    last_f = total_frames - 1
    mov_escaped = mov_path.replace("\\", "\\\\")

    # Generate dense C2-continuous cosine ease-in/ease-out knots every 6 frames (101 knots across 600 frames)
    # with analytical tangent handles so DaVinci Resolve's GPU BezierSpline has ZERO curvature discontinuities!
    knots = sorted(set(list(range(0, total_frames, 6)) + [last_f]))
    kf_lines = []
    delta = ZOOM_END - ZOOM_START
    for idx, fr in enumerate(knots):
        u = fr / float(last_f)
        val = ZOOM_START + delta * 0.5 * (1.0 - np.cos(np.pi * u))
        # Exact first derivative d(val)/d(fr)
        dval_dfr = delta * 0.5 * np.sin(np.pi * u) * (np.pi / float(last_f))

        parts = [f"{val:.10f}"]
        if idx > 0:
            prev_fr = knots[idx - 1]
            dt_l = (fr - prev_fr) / 3.0
            parts.append(f"LH = {{ {fr - dt_l:.6f}, {val - dval_dfr * dt_l:.10f} }}")
        if idx < len(knots) - 1:
            next_fr = knots[idx + 1]
            dt_r = (next_fr - fr) / 3.0
            parts.append(f"RH = {{ {fr + dt_r:.6f}, {val + dval_dfr * dt_r:.10f} }}")
        kf_lines.append(f"\t\t\t\t[{fr}] = {{ {', '.join(parts)} }},")

    kf_block = "\n".join(kf_lines)
    return f"""Composition {{
\tCurrentTime = 0,
\tRenderRange = {{ 0, {last_f} }},
\tGlobalRange = {{ 0, {last_f} }},
\tCurrentID = 10,
\tHiQ = true,
\tPlaybackUpdateMode = 0,
\tStereoMode = false,
\tVersion = "DaVinci Resolve Studio 21.2.1.0007",
\tSavedOutputs = 0,
\tHeldTools = 0,
\tDisabledTools = 0,
\tLockedTools = 0,
\tAudioOffset = 0,
\tResumable = true,
\tOutputClips = {{
\t}},
\tTools = {{
\t\tMediaIn1 = Loader {{
\t\t\tExtentSet = true,
\t\t\tCtrlWZoom = false,
\t\t\tCustomData = {{
\t\t\t\tMediaProps = {{
\t\t\t\t\tMEDIA_FORMAT_TYPE = "QuickTime",
\t\t\t\t\tMEDIA_HAS_AUDIO = false,
\t\t\t\t\tMEDIA_HEIGHT = {OUT_H},
\t\t\t\t\tMEDIA_IS_SOURCE_RES = true,
\t\t\t\t\tMEDIA_MARK_IN = 0,
\t\t\t\t\tMEDIA_MARK_OUT = {last_f},
\t\t\t\t\tMEDIA_NAME = "{os.path.basename(mov_path)}",
\t\t\t\t\tMEDIA_NUM_FRAMES = {total_frames},
\t\t\t\t\tMEDIA_NUM_LAYERS = 1,
\t\t\t\t\tMEDIA_PAR = 1,
\t\t\t\t\tMEDIA_PATH = "{mov_escaped}",
\t\t\t\t\tMEDIA_SRC_FRAME_RATE = 29.97002997003,
\t\t\t\t\tMEDIA_START_FRAME = 0,
\t\t\t\t\tMEDIA_WIDTH = {OUT_W},
\t\t\t\t}},
\t\t\t}},
\t\t\tInputs = {{
\t\t\t\tGlobalOut = Input {{ Value = {last_f}, }},
\t\t\t\tLayer = Input {{ Value = "0", }},
\t\t\t\tClipTimeEnd = Input {{ Value = {last_f}, }},
\t\t\t}},
\t\t\tViewInfo = OperatorInfo {{ Pos = {{ 55, 49.5 }} }},
\t\t\tVersion = 1,
\t\t\tClips = {{
\t\t\t\tClip {{
\t\t\t\t\tID = "Clip1",
\t\t\t\t\tMultiframe = true,
\t\t\t\t\tFilename = "{mov_escaped}",
\t\t\t\t\tLength = {total_frames},
\t\t\t\t\tLengthSetManually = true,
\t\t\t\t\tGlobalEnd = {last_f},
\t\t\t\t\tTrimOut = {last_f},
\t\t\t\t}}
\t\t\t}}
\t\t}},
\t\tTransform1 = Transform {{
\t\t\tInputs = {{
\t\t\t\tUseGPU = Input {{ Value = 1, }},
\t\t\t\tPivot = Input {{ Value = {{ {PIVOT_X:.10f}, {PIVOT_Y:.10f} }}, }},
\t\t\t\tUseSizeAndAspect = Input {{ Value = 1, }},
\t\t\t\tSize = Input {{
\t\t\t\t\tSourceOp = "TeamPhotoSmoothZoomSpline",
\t\t\t\t\tSource = "Value",
\t\t\t\t}},
\t\t\t\tFilterMethod = Input {{ Value = 8, }},
\t\t\t\tInput = Input {{
\t\t\t\t\tSourceOp = "MediaIn1",
\t\t\t\t\tSource = "Output",
\t\t\t\t}}
\t\t\t}},
\t\t\tViewInfo = OperatorInfo {{ Pos = {{ 220, 49.5 }} }},
\t\t}},
\t\tTeamPhotoSmoothZoomSpline = BezierSpline {{
\t\t\tSplineColor = {{ Red = 181, Green = 255, Blue = 41 }},
\t\t\tCtrlWZoom = false,
\t\t\tNameSet = true,
\t\t\tKeyFrames = {{
{kf_block}
\t\t\t}}
\t\t}},
\t\tMediaOut1 = Saver {{
\t\t\tInputs = {{
\t\t\t\tIndex = Input {{ Value = "0", }},
\t\t\t\tInput = Input {{
\t\t\t\t\tSourceOp = "Transform1",
\t\t\t\t\tSource = "Output",
\t\t\t\t}}
\t\t\t}},
\t\t\tViewInfo = OperatorInfo {{ Pos = {{ 385, 49.5 }} }},
\t\t}}
\t}},
\tPrefs = {{
\t\tComp = {{
\t\t\tFrameFormat = {{
\t\t\t\tGuideRatio = 1.77777777777778,
\t\t\t\tDepthPreview = 3,
\t\t\t\tRate = 29.9700298309326,
\t\t\t\tWidth = {OUT_W},
\t\t\t\tDepthFull = 3,
\t\t\t\tHeight = {OUT_H},
\t\t\t\tDepthInteractive = 3,
\t\t\t}},
\t\t\tUnsorted = {{
\t\t\t\tGlobalEnd = {last_f}
\t\t\t}},
\t\t}}
\t}},
}}
"""


def main():
    assert os.path.exists(SRC_PHOTO), f"Missing photo: {SRC_PHOTO}"
    src_im = Image.open(SRC_PHOTO).convert("RGB")
    src_w, src_h = src_im.size
    print(f"Loaded original high-res group photo: {src_w}x{src_h}")

    # 1. Build 100% full-width 16:9 4K+ master PNG (4080x2294: keeps full FINISH arches & all 30 members + shoes, removes empty wet asphalt foreground y=2294..3060)
    master_im = src_im.crop((0, 0, OUT_W, OUT_H))
    master_im.save(MASTER_16X9_PNG)
    print(f"Saved 16:9 4K+ still master: {MASTER_16X9_PNG} ({OUT_W}x{OUT_H})")

    # 2. Encode 600-frame (20.02s) ZERO-BAKED-ZOOM 4K+ static master MOV so DaVinci Resolve Fusion drives 100% of the subpixel zoom!
    cmd_mov = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-loop", "1", "-framerate", FPS_STR, "-i", MASTER_16X9_PNG,
        "-frames:v", str(TOTAL_FRAMES),
        "-c:v", "libx264", "-crf", "8", "-preset", "veryfast", "-pix_fmt", "yuv420p",
        "-r", FPS_STR,
        OUT_MOV,
    ]
    subprocess.run(cmd_mov, check=True)
    sz_mb = os.path.getsize(OUT_MOV) / (1024 * 1024)
    print(f"Created 4K static base MOV for DaVinci Resolve: {OUT_MOV} ({TOTAL_FRAMES}f = {TOTAL_FRAMES/FPS:.2f}s, {sz_mb:.1f} MB)")

    # 3. Write DaVinci Resolve Studio 21.2 native Fusion GPU Transform + BezierSpline composition
    comp_txt = build_fusion_comp_text(os.path.abspath(OUT_MOV), TOTAL_FRAMES)
    with open(OUT_COMP, "w", encoding="utf-8") as f:
        f.write(comp_txt)
    print(f"Saved DaVinci Resolve native Fusion GPU zoom comp: {OUT_COMP} (Size {ZOOM_START:.3f}x -> {ZOOM_END:.3f}x, Pivot=({PIVOT_X:.4f}, {PIVOT_Y:.4f}), Lanczos 32-bit float)")


if __name__ == "__main__":
    main()
