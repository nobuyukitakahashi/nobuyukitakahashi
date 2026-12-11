import os
import shutil
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
GFX_DIR = os.path.join(PROJ_DIR, "graphics")
MOV_DIR = os.path.join(PROJ_DIR, "graphics_mov")
os.makedirs(GFX_DIR, exist_ok=True)
os.makedirs(MOV_DIR, exist_ok=True)

SRC_PHOTO = os.path.join(GFX_DIR, "team_photo_20261115_cleaned.jpg")
OUT_MOV = os.path.join(MOV_DIR, "v1_team_photo.mov")
PREVIEW_BOARD = os.path.join(PROJ_DIR, "team_photo_preview_board.jpg")

W, H = 1920, 1080
FPS_NUM = 30000
FPS_DEN = 1001
FPS = FPS_NUM / FPS_DEN
FPS_STR = f"{FPS_NUM}/{FPS_DEN}"
TOTAL_FRAMES = 300  # 10.01s @ 29.97fps
FADE_IN_F = 20
FADE_OUT_F = 24


def build_background(src_im: Image.Image) -> np.ndarray:
    """Create a rich 16:9 blurred dark-cinema backdrop from the 4:3 original photo."""
    src_w, src_h = src_im.size
    # Cover 1920x1080 symmetrically from center
    target_h_src = int(round(src_w * H / W))
    y0 = (src_h - target_h_src) // 2
    bg_crop = src_im.crop((0, y0, src_w, y0 + target_h_src)).resize((W, H), Image.Resampling.LANCZOS)
    bg_blur = bg_crop.filter(ImageFilter.GaussianBlur(radius=34))

    arr = np.asarray(bg_blur, dtype=np.float32)
    # Darken & add subtle warm navy vignette matching OP/End Roll theme
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W * 0.5) / (W * 0.58)
    ny = (yy - H * 0.5) / (H * 0.58)
    vig = np.clip(1.0 - 0.38 * (nx * nx + ny * ny), 0.35, 1.0)[:, :, None]

    arr = arr * 0.34 * vig
    arr[:, :, 0] += 6.0
    arr[:, :, 1] += 8.0
    arr[:, :, 2] += 15.0
    return np.clip(arr, 0, 255).astype(np.uint8)


def main():
    assert os.path.exists(SRC_PHOTO), f"Missing photo: {SRC_PHOTO}"
    src_im = Image.open(SRC_PHOTO).convert("RGB")
    src_w, src_h = src_im.size
    aspect = src_w / float(src_h)
    print(f"Loaded high-res group photo: {src_w}x{src_h} (aspect={aspect:.4f})")

    bg_base = build_background(src_im)

    # Precompute shadow template and render 300 frames with smooth symmetric floating zoom
    # Zero cropping of the original 4:3 photo (100% of pixels preserved on every frame, symmetric margins!)
    h_start = 964.0
    h_end = 1016.0

    cmd_out = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", FPS_STR, "-i", "pipe:0",
        "-c:v", "prores_ks", "-profile:v", "3", "-pix_fmt", "yuv422p10le",
        "-r", FPS_STR,
        OUT_MOV,
    ]
    proc = subprocess.Popen(cmd_out, stdin=subprocess.PIPE)

    sample_indices = [0, 25, 100, 175, 250, 276, 290, 299]
    samples = {}

    for i in range(TOTAL_FRAMES):
        t = i / float(TOTAL_FRAMES - 1)
        # Smooth cosine ease
        ease = 0.5 * (1.0 - np.cos(np.pi * t))
        fh = int(round(h_start + (h_end - h_start) * ease))
        fh = fh - (fh % 2)
        fw = int(round(fh * aspect))
        fw = fw - (fw % 2)

        x0 = (W - fw) // 2
        y0 = (H - fh) // 2

        canvas = Image.fromarray(bg_base.copy(), mode="RGB").convert("RGBA")

        # Soft drop shadow
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sh)
        sd.rounded_rectangle([x0 - 6, y0 - 4, x0 + fw + 6, y0 + fh + 10], radius=8, fill=(0, 0, 0, 175))
        sh = sh.filter(ImageFilter.GaussianBlur(radius=14))
        canvas = Image.alpha_composite(canvas, sh)

        # Paste 100% uncropped original photo
        fg = src_im.resize((fw, fh), Image.Resampling.LANCZOS).convert("RGBA")
        canvas.paste(fg, (x0, y0))

        # Crisp 2px champagne-gold memorial border
        cd = ImageDraw.Draw(canvas)
        cd.rectangle([x0 - 2, y0 - 2, x0 + fw + 1, y0 + fh + 1], outline=(242, 206, 122, 235), width=2)

        rgb = np.asarray(canvas.convert("RGB"), dtype=np.float32)

        # Gentle photo reveal over first 12 frames while keeping cinema backdrop lit (ZERO black frames!)
        if i < 12:
            alpha_fg = 0.25 + 0.75 * ((i + 1) / 12.0)
            bg_rgb = bg_base.astype(np.float32)
            rgb = bg_rgb * (1.0 - alpha_fg) + rgb * alpha_fg

        out_u8 = np.clip(rgb, 0, 255).astype(np.uint8)
        proc.stdin.write(out_u8.tobytes())
        if i in sample_indices:
            samples[i] = out_u8.copy()

    proc.stdin.close()
    ret = proc.wait()
    assert ret == 0, f"ffmpeg failed with {ret}"
    sz_mb = os.path.getsize(OUT_MOV) / (1024 * 1024)
    print(f"Created {OUT_MOV} ({TOTAL_FRAMES}f, {sz_mb:.1f} MB)")

    # Build 4x2 visual preview board
    tw, th = 440, 248
    board = Image.new("RGB", (4 * tw, 2 * th), (16, 20, 28))
    bd = ImageDraw.Draw(board)
    for k, idx in enumerate(sample_indices):
        tile = Image.fromarray(samples[idx]).resize((tw, th), Image.Resampling.LANCZOS)
        bx, by = (k % 4) * tw, (k // 4) * th
        board.paste(tile, (bx, by))
        bd.rectangle([bx, by, bx + 180, by + 22], fill=(0, 0, 0))
        bd.text((bx + 6, by + 4), f"F#{idx:03d} ({idx/FPS:.2f}s)", fill=(255, 225, 80))
    board.save(PREVIEW_BOARD, quality=92)
    print(f"Saved preview board: {PREVIEW_BOARD}")


if __name__ == "__main__":
    main()
