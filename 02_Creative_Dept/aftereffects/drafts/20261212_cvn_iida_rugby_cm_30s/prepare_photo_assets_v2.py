# -*- coding: utf-8 -*-
"""
Prepare v2 Multi-Layer Broadcast Photographic Assets for CVN Iida High School Rugby 30s CM.
Strictly non-destructive to player faces & uniforms (pixel-accurate cutout + color-grade variants).
Inputs (from Photoshop 2027 AI Select Subject + Content-Aware Fill):
  - assets/photo_closeup_iida_1920.png         (1920x1080 RGB)
  - assets/photo_fg_players_1920.png           (1920x1080 RGBA)
  - assets/photo_bg_stadium_clean_1920.png     (1920x1080 RGB)
Outputs:
  - assets/photo_bg_stadium_soft_1920.png      (1920x1080 RGB - optical telephoto DOF background)
  - assets/photo_spot_green_1920.png           (1920x1080 RGB - high-contrast navy-mono + vivid Iida emerald jerseys)
  - assets/photo_fg_echo_emerald_1920.png      (1920x1080 RGBA - translucent emerald rim/duotone echo for 2.5D motion trails)
  - assets/photo_fg_echo_crimson_1920.png      (1920x1080 RGBA - translucent crimson rim/duotone echo)
  - assets/photo_v2_layers_audit.png           (1920x1080 RGB - 2x3 visual inspection board)
"""
import os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\aftereffects\drafts\20261212_cvn_iida_rugby_cm_30s"
ASSETS_DIR = os.path.join(BASE_DIR, "assets")


def imread_u(path, flags=cv2.IMREAD_UNCHANGED):
    arr = np.fromfile(path, dtype=np.uint8)
    img = cv2.imdecode(arr, flags)
    if img is None:
        raise RuntimeError(f"Failed to load image: {path}")
    return img


def imwrite_u(path, img):
    ok, buf = cv2.imencode(".png", img)
    if not ok:
        raise RuntimeError(f"Failed to encode PNG: {path}")
    buf.tofile(path)


def make_soft_bg(bg_bgr):
    """Telephoto shallow-DOF stadium background plate (eliminates any CAF seam & boosts 2.5D subject pop)."""
    clean = bg_bgr.copy()
    # Smooth horizontal concrete wall band (y=265..555) to eliminate minor vertical CAF repeat marks on right side
    wall = clean[260:565, :, :].copy()
    wall_hblur = cv2.GaussianBlur(wall, (0, 0), sigmaX=42.0, sigmaY=2.5)
    # Blend smoothly into wall zone using vertical ramp mask
    bh = wall.shape[0]
    ramp = np.ones((bh, 1, 1), dtype=np.float32)
    fade = 28
    ramp[:fade, 0, 0] = np.linspace(0.0, 1.0, fade)
    ramp[-fade:, 0, 0] = np.linspace(1.0, 0.0, fade)
    # Apply stronger horizontal clean on right half (x > 950) where CAF cloned vertical posts
    xramp = np.clip((np.arange(clean.shape[1], dtype=np.float32) - 820.0) / 220.0, 0.25, 0.92)[None, :, None]
    wmask = ramp * xramp
    clean[260:565, :, :] = np.clip(wall * (1.0 - wmask) + wall_hblur * wmask, 0, 255).astype(np.uint8)

    blur = cv2.GaussianBlur(clean, (0, 0), 5.5)
    # Subtle broadcast grade: slightly cooler/deeper so foreground players & sandwiched giant 'IIDA' pop hard
    rgb = cv2.cvtColor(blur, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    rgb = np.clip((rgb - 0.5) * 1.08 + 0.47, 0.0, 1.0)
    h, w = rgb.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rad = np.sqrt(((xx / w - 0.5) * 1.8) ** 2 + ((yy / h - 0.5) * 1.8) ** 2)
    vig = 1.0 - 0.32 * np.clip((rad - 0.45) / 0.85, 0.0, 1.0) ** 1.6
    rgb = np.clip(rgb * vig[:, :, None], 0.0, 1.0)
    return cv2.cvtColor((rgb * 255).astype(np.uint8), cv2.COLOR_RGB2BGR)


def make_spot_green(full_bgr, fg_bgra):
    """
    J SPORTS / sports promo spot-color look:
    - Dramatic high-contrast deep-navy monochrome base
    - Keeps Iida High School's emerald-green jerseys (and subtle stadium red hint? No, pure emerald punch!) vivid!
    """
    rgb = cv2.cvtColor(full_bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    hsv = cv2.cvtColor(full_bgr, cv2.COLOR_BGR2HSV).astype(np.float32)
    H = hsv[:, :, 0]  # 0..179 in OpenCV
    S = hsv[:, :, 1] / 255.0
    V = hsv[:, :, 2] / 255.0

    # High-contrast navy-tinted monochrome
    luma = 0.25 * rgb[:, :, 0] + 0.60 * rgb[:, :, 1] + 0.15 * rgb[:, :, 2]
    luma_hc = np.clip((luma - 0.45) * 1.42 + 0.44, 0.0, 1.0)
    mono = np.stack([
        luma_hc * 0.84,
        luma_hc * 0.90,
        np.clip(luma_hc * 1.08 + 0.04, 0.0, 1.0)
    ], axis=-1)

    # Detect Iida emerald green (OpenCV hue ~ 50..98) inside player mask & upper turf
    fg_a = (fg_bgra[:, :, 3].astype(np.float32) / 255.0)
    green_h = np.clip(1.0 - np.abs(H - 76.0) / 28.0, 0.0, 1.0)
    green_s = np.clip((S - 0.18) / 0.25, 0.0, 1.0)
    green_v = np.clip((V - 0.12) / 0.20, 0.0, 1.0)
    # Stronger green pop on players' jerseys, softer tint on turf
    green_mask = green_h * green_s * green_v * (0.28 + 0.72 * fg_a)
    green_mask = cv2.GaussianBlur(green_mask, (0, 0), 1.2)

    # Boost emerald saturation slightly where green_mask is active
    vivid = rgb.copy()
    vivid[:, :, 0] = np.clip(vivid[:, :, 0] * 0.80, 0.0, 1.0)
    vivid[:, :, 1] = np.clip(vivid[:, :, 1] * 1.24 + 0.03, 0.0, 1.0)
    vivid[:, :, 2] = np.clip(vivid[:, :, 2] * 0.98, 0.0, 1.0)

    out = mono * (1.0 - green_mask[:, :, None]) + vivid * green_mask[:, :, None]
    # Add crisp highlight pop on players so Iida white stripes/headgear read sharply
    out = np.clip(out * (0.86 + 0.18 * fg_a[:, :, None]), 0.0, 1.0)
    return cv2.cvtColor((out * 255).astype(np.uint8), cv2.COLOR_RGB2BGR)


def make_fg_echo(fg_bgra, tint_rgb):
    """
    Create J SPORTS NBA-style stylized translucent echo / rim-energy silhouette of the extracted players
    (keeps internal jersey contrast + luminous rim edge for dramatic motion trails behind real players).
    """
    bgr = fg_bgra[:, :, :3]
    alpha = fg_bgra[:, :, 3].astype(np.float32) / 255.0
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    luma = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    luma_c = np.clip((luma - 0.35) * 1.55 + 0.45, 0.0, 1.0)

    # Edge glow from alpha gradient + internal jersey Canny/Sobel
    gx = cv2.Sobel(alpha, cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(alpha, cv2.CV_32F, 0, 1, ksize=3)
    rim = np.clip(np.sqrt(gx * gx + gy * gy) * 2.5, 0.0, 1.0)
    rim = cv2.GaussianBlur(rim, (0, 0), 2.5)

    tint = np.array(tint_rgb, dtype=np.float32)[None, None, :]
    col = tint * (0.45 + 0.65 * luma_c[:, :, None]) + np.array([1.0, 1.0, 1.0], dtype=np.float32)[None, None, :] * (rim[:, :, None] * 0.45)
    col = np.clip(col, 0.0, 1.0)

    out_a = np.clip(alpha * (0.62 + 0.38 * rim), 0.0, 1.0)
    out_bgr = cv2.cvtColor((col * 255).astype(np.uint8), cv2.COLOR_RGB2BGR)
    out_bgra = np.dstack([out_bgr, (out_a * 255).astype(np.uint8)])
    return out_bgra


def draw_checker(w, h, sq=24):
    yy, xx = np.mgrid[0:h, 0:w]
    c = ((xx // sq) + (yy // sq)) % 2
    img = np.where(c[:, :, None] == 0, 42, 66).astype(np.uint8)
    return np.repeat(img, 3, axis=2)


def composite_rgba_on_rgb(rgba_bgra, bg_rgb):
    fg_rgb = cv2.cvtColor(rgba_bgra[:, :, :3], cv2.COLOR_BGR2RGB).astype(np.float32)
    a = rgba_bgra[:, :, 3].astype(np.float32)[:, :, None] / 255.0
    comp = fg_rgb * a + bg_rgb.astype(np.float32) * (1.0 - a)
    return np.clip(comp, 0, 255).astype(np.uint8)


def main():
    full_bgr = imread_u(os.path.join(ASSETS_DIR, "photo_closeup_iida_1920.png"), cv2.IMREAD_COLOR)
    fg_bgra  = imread_u(os.path.join(ASSETS_DIR, "photo_fg_players_1920.png"), cv2.IMREAD_UNCHANGED)
    bg_bgr   = imread_u(os.path.join(ASSETS_DIR, "photo_bg_stadium_clean_1920.png"), cv2.IMREAD_COLOR)

    if fg_bgra.shape[2] != 4:
        raise RuntimeError(f"Expected RGBA for fg_bgra, got shape {fg_bgra.shape}")

    fg_cov = float(np.mean(fg_bgra[:, :, 3] > 128)) * 100.0
    print(f"Loaded FG RGBA: {fg_bgra.shape}, opaque coverage={fg_cov:.1f}%")

    bg_soft = make_soft_bg(bg_bgr)
    spot_green = make_spot_green(full_bgr, fg_bgra)
    echo_em = make_fg_echo(fg_bgra, [0.00, 0.85, 0.52])
    echo_cr = make_fg_echo(fg_bgra, [0.96, 0.08, 0.18])

    p_bg_soft = os.path.join(ASSETS_DIR, "photo_bg_stadium_soft_1920.png")
    p_spot    = os.path.join(ASSETS_DIR, "photo_spot_green_1920.png")
    p_echo_em = os.path.join(ASSETS_DIR, "photo_fg_echo_emerald_1920.png")
    p_echo_cr = os.path.join(ASSETS_DIR, "photo_fg_echo_crimson_1920.png")

    imwrite_u(p_bg_soft, bg_soft)
    imwrite_u(p_spot, spot_green)
    imwrite_u(p_echo_em, echo_em)
    imwrite_u(p_echo_cr, echo_cr)

    # Build 2x3 Visual Audit Board (1920x1080)
    checker = draw_checker(1920, 1080, 28)
    fg_on_chk = composite_rgba_on_rgb(fg_bgra, checker)
    # Also synthesize a quick preview of 3-layer sandwich (BG soft + giant "IIDA" text + FG cutout)!
    sandwich = Image.fromarray(cv2.cvtColor(bg_soft, cv2.COLOR_BGR2RGB))
    sdraw = ImageDraw.Draw(sandwich)
    try:
        bigf = ImageFont.truetype("C:/Windows/Fonts/impact.ttf", 520)
    except Exception:
        bigf = ImageFont.load_default()
    sdraw.text((220, 110), "IIDA", fill=(255, 255, 255), font=bigf)
    sandwich_arr = composite_rgba_on_rgb(fg_bgra, np.asarray(sandwich))

    panels = [
        (Image.fromarray(fg_on_chk), f"1. FG PLAYERS CUTOUT ({fg_cov:.1f}% alpha)"),
        (Image.fromarray(cv2.cvtColor(bg_bgr, cv2.COLOR_BGR2RGB)), "2. CLEAN BG (Photoshop CAF)"),
        (Image.fromarray(cv2.cvtColor(bg_soft, cv2.COLOR_BGR2RGB)), "3. SOFT TELEPHOTO BG PLATE"),
        (Image.fromarray(sandwich_arr), "4. 3-LAYER SANDWICH TEST (BG + IIDA + FG)"),
        (Image.fromarray(cv2.cvtColor(spot_green, cv2.COLOR_BGR2RGB)), "5. SPOT-GREEN HIGH-CONTRAST PLATE"),
        (Image.fromarray(composite_rgba_on_rgb(echo_em, np.full((1080, 1920, 3), 16, dtype=np.uint8))), "6. EMERALD ECHO TRAIL LAYER"),
    ]

    board = Image.new("RGB", (1920, 1080), (14, 18, 28))
    draw = ImageDraw.Draw(board)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 20)
    except Exception:
        font = ImageFont.load_default()

    cols, rows = 3, 2
    tw, th = 610, 344
    pad_x, pad_y, hdr = 22, 60, 34
    for idx, (im, label) in enumerate(panels):
        r, c = idx // cols, idx % cols
        x0 = pad_x + c * (tw + pad_x)
        y0 = 40 + r * (th + hdr + pad_y)
        im_r = im.resize((tw, th), Image.Resampling.LANCZOS)
        board.paste(im_r, (x0, y0 + hdr))
        draw.rectangle([x0 - 1, y0 + hdr - 1, x0 + tw, y0 + hdr + th], outline=(85, 100, 128), width=1)
        draw.text((x0 + 4, y0 + 6), label, fill=(240, 246, 255), font=font)

    audit_path = os.path.join(ASSETS_DIR, "photo_v2_layers_audit.png")
    board.save(audit_path)
    print("SAVED:")
    for p in [p_bg_soft, p_spot, p_echo_em, p_echo_cr, audit_path]:
        print(" ", p, os.path.getsize(p))


if __name__ == "__main__":
    main()
