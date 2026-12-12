# -*- coding: utf-8 -*-
"""
Prepare high-resolution broadcast-grade photographic assets from user's rugby scrum photo.
Strictly non-destructive grading & optical-quality upscaling (NO AI hallucination / NO altering faces or uniforms).
Outputs:
  1. assets/photo_hero_1920.png            (1920x1279 RGB) - Broadcast sports rich-contrast grade
  2. assets/photo_closeup_iida_1920.png    (1920x1080 RGB) - Cinematic 16:9 composition framing Iida players & scrum
  3. assets/photo_indigo_duotone_1920.png  (1920x1080 RGB) - Deep Indigo broadcast duotone for matchup backdrop
  4. assets/photo_preview_grid.png         (1920x1080 RGB) - 2x2 visual audit board comparing original vs graded plates
"""
import os
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\aftereffects\drafts\20261212_cvn_iida_rugby_cm_30s"
ASSETS_DIR = os.path.join(BASE_DIR, "assets")
SRC_PATH = os.path.join(ASSETS_DIR, "iida_rugby_scrum_orig.jpg")


def s_curve(x, strength=0.18):
    """Smooth broadcast filmic S-curve on [0, 1]."""
    return np.clip(x + strength * np.sin(2.0 * np.pi * (x - 0.5)) * (-1.0) * 0.25, 0.0, 1.0)


def enhance_resolution(bgr_img, target_w=1920):
    """High-quality multi-step Lanczos upscale + gentle edge-preserving denoise + broadcast detail sharpening."""
    h, w = bgr_img.shape[:2]
    scale = target_w / float(w)
    target_h = int(round(h * scale))

    # Gentle chroma/luma denoise before upscaling to suppress JPEG blocks
    denoised = cv2.fastNlMeansDenoisingColored(bgr_img, None, 3.0, 4.0, 7, 15)
    up = cv2.resize(denoised, (target_w, target_h), interpolation=cv2.INTER_LANCZOS4)

    # Multi-radius unsharp mask (micro-contrast + crisp jersey/face edges without halo)
    blur_fine = cv2.GaussianBlur(up, (0, 0), 1.2)
    sharp = cv2.addWeighted(up, 1.48, blur_fine, -0.48, 0)
    blur_mid = cv2.GaussianBlur(sharp, (0, 0), 5.0)
    local_c = cv2.addWeighted(sharp, 1.12, blur_mid, -0.12, 0)
    return np.clip(local_c, 0, 255).astype(np.uint8)


def grade_sports_broadcast(bgr_img):
    """
    J SPORTS broadcast sports grade:
    - Crisp deep-navy-tinted shadows (not muddy black)
    - Clean bright whites on Iida jerseys & headgear
    - Rich stadium crimson & turf emerald vibrancy
    - Subtle cinematic edge vignette focusing viewer's eye on the scrum
    """
    rgb = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0

    # Gentle CLAHE on L channel in LAB for crisp jersey/face definition under stadium light
    lab = cv2.cvtColor(bgr_img, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=1.5, tileGridSize=(8, 8))
    l_eq = clahe.apply(l)
    lab_eq = cv2.merge([cv2.addWeighted(l, 0.55, l_eq, 0.45, 0), a, b])
    rgb = cv2.cvtColor(cv2.cvtColor(lab_eq, cv2.COLOR_LAB2BGR), cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0

    # Filmic S-curve contrast + subtle navy shadow split-tone
    luma = 0.2126 * rgb[:, :, 0] + 0.7152 * rgb[:, :, 1] + 0.0722 * rgb[:, :, 2]
    rgb = np.clip((rgb - 0.5) * 1.10 + 0.505, 0.0, 1.0)
    shadow_w = np.clip((0.42 - luma) / 0.42, 0.0, 1.0)[:, :, None]
    # Cool deep-navy shadow tint matching J SPORTS palette
    rgb[:, :, 0] = np.clip(rgb[:, :, 0] - shadow_w[:, :, 0] * 0.030, 0.0, 1.0)
    rgb[:, :, 1] = np.clip(rgb[:, :, 1] - shadow_w[:, :, 0] * 0.015, 0.0, 1.0)
    rgb[:, :, 2] = np.clip(rgb[:, :, 2] + shadow_w[:, :, 0] * 0.032, 0.0, 1.0)

    # Vibrance boost (boosts muted colors more than already-saturated red seats)
    hsv = cv2.cvtColor((rgb * 255).astype(np.uint8), cv2.COLOR_RGB2HSV).astype(np.float32)
    sat = hsv[:, :, 1] / 255.0
    sat_boost = sat + (1.0 - sat) * sat * 0.22
    hsv[:, :, 1] = np.clip(sat_boost * 255.0, 0, 255)
    rgb = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB).astype(np.float32) / 255.0

    # Subtle directional vignette (keeps center scrum & Iida players bright and luminous)
    h, w = rgb.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / w - 0.53) * 1.85
    ny = (yy / h - 0.48) * 1.90
    rad = np.sqrt(nx * nx + ny * ny)
    vig = 1.0 - 0.28 * np.clip((rad - 0.48) / 0.85, 0.0, 1.0) ** 1.7
    rgb = np.clip(rgb * vig[:, :, None], 0.0, 1.0)

    return cv2.cvtColor((rgb * 255.0).astype(np.uint8), cv2.COLOR_RGB2BGR)


def make_16x9_crop(bgr_img, y_center_frac=0.47, target_w=1920, target_h=1080):
    h, w = bgr_img.shape[:2]
    crop_h = int(round(w * target_h / float(target_w)))
    yc = int(round(h * y_center_frac))
    y0 = max(0, min(h - crop_h, yc - crop_h // 2))
    cropped = bgr_img[y0:y0 + crop_h, 0:w]
    return cv2.resize(cropped, (target_w, target_h), interpolation=cv2.INTER_LANCZOS4)


def make_indigo_duotone(bgr_16x9):
    """
    Deep J SPORTS Indigo duotone plate for Cut 3 Matchup left backdrop:
    High-contrast dramatic rugby texture in #0E1844 -> #2B459E with subtle crimson edge spark.
    """
    rgb = cv2.cvtColor(bgr_16x9, cv2.COLOR_BGR2RGB).astype(np.float32) / 255.0
    luma = 0.28 * rgb[:, :, 0] + 0.57 * rgb[:, :, 1] + 0.15 * rgb[:, :, 2]
    # Boost contrast on luma so jerseys & headgear read clearly as dramatic texture
    luma = np.clip((luma - 0.46) * 1.38 + 0.46, 0.0, 1.0)

    # Map shadows -> Deep Broadcast Navy (#091130), mid -> Royal Indigo (#1C2D74), hi -> Ice Blue (#7A98DC)
    c_dark = np.array([0.035, 0.065, 0.190], dtype=np.float32)
    c_mid  = np.array([0.110, 0.185, 0.460], dtype=np.float32)
    c_hi   = np.array([0.520, 0.650, 0.920], dtype=np.float32)

    low_t  = np.clip(luma / 0.55, 0.0, 1.0)[:, :, None]
    hi_t   = np.clip((luma - 0.55) / 0.45, 0.0, 1.0)[:, :, None]
    duo = np.where(luma[:, :, None] < 0.55,
                   c_dark * (1.0 - low_t) + c_mid * low_t,
                   c_mid * (1.0 - hi_t) + c_hi * hi_t)

    # Slight darkening vignette so white foreground typography pops with >= 10:1 contrast
    h, w = luma.shape
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx = (xx / w - 0.45) * 1.8
    ny = (yy / h - 0.48) * 1.8
    vig = 1.0 - 0.35 * np.clip(np.sqrt(nx * nx + ny * ny) - 0.35, 0.0, 1.0)
    duo = np.clip(duo * vig[:, :, None] * 0.72, 0.0, 1.0)
    return cv2.cvtColor((duo * 255.0).astype(np.uint8), cv2.COLOR_RGB2BGR)


def main():
    orig_bgr = cv2.imdecode(np.fromfile(SRC_PATH, dtype=np.uint8), cv2.IMREAD_COLOR)
    if orig_bgr is None:
        raise RuntimeError(f"Failed to read {SRC_PATH}")
    print(f"Loaded original: {orig_bgr.shape[1]}x{orig_bgr.shape[0]}")

    up_bgr = enhance_resolution(orig_bgr, target_w=1920)
    hero_bgr = grade_sports_broadcast(up_bgr)

    # 16:9 dramatic crop framing the red stadium stands, Iida green/white players, and green turf cleanly
    closeup_16x9 = make_16x9_crop(hero_bgr, y_center_frac=0.49, target_w=1920, target_h=1080)
    indigo_16x9  = make_indigo_duotone(closeup_16x9)

    p_hero    = os.path.join(ASSETS_DIR, "photo_hero_1920.png")
    p_closeup = os.path.join(ASSETS_DIR, "photo_closeup_iida_1920.png")
    p_indigo  = os.path.join(ASSETS_DIR, "photo_indigo_duotone_1920.png")

    cv2.imencode(".png", hero_bgr)[1].tofile(p_hero)
    cv2.imencode(".png", closeup_16x9)[1].tofile(p_closeup)
    cv2.imencode(".png", indigo_16x9)[1].tofile(p_indigo)

    # Build 2x2 preview grid for visual inspection
    board = Image.new("RGB", (1920, 1080), (16, 20, 30))
    draw = ImageDraw.Draw(board)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/consolab.ttf", 22)
    except Exception:
        font = ImageFont.load_default()

    panels = [
        (Image.fromarray(cv2.cvtColor(orig_bgr, cv2.COLOR_BGR2RGB)), "1. ORIGINAL (1024x682)"),
        (Image.fromarray(cv2.cvtColor(hero_bgr, cv2.COLOR_BGR2RGB)), "2. HERO 2x UPSCALE + BROADCAST GRADE (1920x1279)"),
        (Image.fromarray(cv2.cvtColor(closeup_16x9, cv2.COLOR_BGR2RGB)), "3. 16:9 CINEMATIC SPORTS PLATE (1920x1080)"),
        (Image.fromarray(cv2.cvtColor(indigo_16x9, cv2.COLOR_BGR2RGB)), "4. DEEP INDIGO MATCHUP BACKDROP (1920x1080)"),
    ]
    tw, th = 920, 480
    positions = [(24, 48), (976, 48), (24, 576), (976, 576)]
    for (im, label), (x0, y0) in zip(panels, positions):
        im_fit = im.copy()
        im_fit.thumbnail((tw, th), Image.Resampling.LANCZOS)
        ox = x0 + (tw - im_fit.width) // 2
        oy = y0 + (th - im_fit.height) // 2
        board.paste(im_fit, (ox, oy))
        draw.text((x0 + 4, y0 - 30), label, fill=(240, 246, 255), font=font)

    grid_path = os.path.join(ASSETS_DIR, "photo_preview_grid.png")
    board.save(grid_path)
    print("SAVED:")
    for p in [p_hero, p_closeup, p_indigo, grid_path]:
        print(" ", p, os.path.getsize(p))


if __name__ == "__main__":
    main()
