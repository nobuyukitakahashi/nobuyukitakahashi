# -*- coding: utf-8 -*-
"""Build high-resolution (1920x1080) Start/End watercolor keyframes for Dreamina v2 (Cuts 2-6).
Uses same-image watercolor paper patches so paper grain stays seamless and zero drift occurs.
"""
import os
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SRC = r"G:\マイドライブ\git\antigravity\iiden.co.jp\for_agent\storyboard_assets"
OUT = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_wc30_dreamina_v2\keyframes"
os.makedirs(OUT, exist_ok=True)


def load_1080(name: str) -> Image.Image:
    return Image.open(os.path.join(SRC, name)).convert("RGB").resize((1920, 1080), Image.Resampling.LANCZOS)


def sample_paper_patch(img: Image.Image, w: int, h: int, src_box=(1480, 120, 1860, 480)) -> Image.Image:
    """Tile a clean blank watercolor paper region seamlessly to size (w, h)."""
    tile = img.crop(src_box)
    tw, th = tile.size
    out = Image.new("RGB", (w, h))
    for y in range(0, h, th):
        for x in range(0, w, tw):
            out.paste(tile, (x, y))
    return out


def feather_mask(size, poly_or_rect, blur=8, is_ellipse=False):
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    if is_ellipse:
        d.ellipse(poly_or_rect, fill=255)
    elif isinstance(poly_or_rect[0], tuple):
        d.polygon(poly_or_rect, fill=255)
    else:
        d.rectangle(poly_or_rect, fill=255)
    if blur > 0:
        m = m.filter(ImageFilter.GaussianBlur(blur))
    return m


def make_cut2():
    # Existing pair already has strong diff (5.60%): gray complex cluster shatters & vanishes, green cube drops to floor
    st = load_1080("plan1_cut02_wc_c.png")
    en = load_1080("plan1_cut02_wc_d.png")
    st.save(os.path.join(OUT, "cut2_start_1920x1080.png"))
    en.save(os.path.join(OUT, "cut2_end_1920x1080.png"))
    return st, en


def make_cut3():
    # Start: all 3 bulbs unlit (soft neutral gray glass, zero yellow halo/sparkles), green step bar retracted to short left edge
    # End: original wc_d (all 3 bulbs glowing brightly with warm golden halos + full green bar)
    st_src = load_1080("plan1_cut03_wc_c.png")
    en = load_1080("plan1_cut03_wc_d.png")
    st = st_src.copy()

    # 1. Remove yellow glow halos & sparkles around bulbs while keeping dark sepia outlines and bulbs themselves
    arr = np.array(st, dtype=np.float32)
    paper = np.array(sample_paper_patch(st_src, 1920, 1080, (1480, 120, 1860, 480)), dtype=np.float32)

    # Region containing bulbs, halos, and sparkles
    x0, y0, x1, y1 = 960, 240, 1410, 468
    sub = arr[y0:y1, x0:x1]
    psub = paper[y0:y1, x0:x1]

    # Luminance & saturation-like yellowness
    r, g, b = sub[:, :, 0], sub[:, :, 1], sub[:, :, 2]
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    yellow = ((r + g) * 0.5 - b)

    # Erase faint halos/sparkles (brighter pixels that are yellowish) -> replace with paper
    halo_mask = (lum > 180) & (yellow > 12)
    # Also identify the bulb interior glass (inside the three bulb centers) vs outside halos
    yy, xx = np.mgrid[y0:y1, x0:x1]
    bulb_centers = [(1068, 368), (1178, 368), (1288, 368)]
    in_bulb = np.zeros_like(halo_mask)
    for cx, cy in bulb_centers:
        in_bulb |= ((xx - cx) ** 2 / 40.0 ** 2 + (yy - cy) ** 2 / 42.0 ** 2) <= 1.0

    # Replace outer halo & sparkles with clean watercolor paper
    outer_halo = halo_mask & (~in_bulb)
    # Smooth alpha for outer halo removal
    outer_alpha = Image.fromarray((outer_halo.astype(np.uint8) * 255)).filter(ImageFilter.GaussianBlur(2))
    outer_a = (np.array(outer_alpha, dtype=np.float32) / 255.0)[:, :, None]
    sub = sub * (1.0 - outer_a) + psub * outer_a

    # Also softly erase the tiny golden sparkle lines/stars outside bulbs
    sparkle_mask = (yellow > 16) & (~in_bulb) & (lum > 155)
    sp_alpha = Image.fromarray((sparkle_mask.astype(np.uint8) * 255)).filter(ImageFilter.GaussianBlur(1.5))
    sp_a = (np.array(sp_alpha, dtype=np.float32) / 255.0)[:, :, None]
    sub = sub * (1.0 - sp_a) + psub * sp_a

    # Inside the 3 bulbs: desaturate bright yellow glass to soft pale cool-gray (clearly OFF/unlit)
    # Preserve dark sepia outlines (lum < 150)
    r2, g2, b2 = sub[:, :, 0], sub[:, :, 1], sub[:, :, 2]
    lum2 = 0.299 * r2 + 0.587 * g2 + 0.114 * b2
    glass_mask = in_bulb & (lum2 > 145)
    g_alpha = Image.fromarray((glass_mask.astype(np.uint8) * 255)).filter(ImageFilter.GaussianBlur(1.0))
    ga = (np.array(g_alpha, dtype=np.float32) / 255.0)
    off_r = np.clip(lum2 * 0.90 - 4, 0, 255)
    off_g = np.clip(lum2 * 0.90 - 2, 0, 255)
    off_b = np.clip(lum2 * 0.91 + 2, 0, 255)
    sub[:, :, 0] = r2 * (1 - ga) + off_r * ga
    sub[:, :, 1] = g2 * (1 - ga) + off_g * ga
    sub[:, :, 2] = b2 * (1 - ga) + off_b * ga

    # Erase little radial light-ray ticks around bulbs (high yellow, narrow)
    # Broadly blend anything in ring outside bulb outlines that isn't the metal base (y > 410)
    non_base = (yy < 405) & (~in_bulb)
    ray_mask = non_base & (lum2 < 245) & ((r2 - b2) > 10)
    ray_a = (np.array(Image.fromarray((ray_mask.astype(np.uint8) * 255)).filter(ImageFilter.GaussianBlur(2)), dtype=np.float32) / 255.0)[:, :, None]
    sub = sub * (1 - ray_a) + psub * ray_a

    # Also clear the standalone sparkles left/top-right of bulbs
    arr[y0:y1, x0:x1] = np.clip(sub, 0, 255)

    # Extra clean-up of outer sparkle boxes with pure paper
    st = Image.fromarray(arr.astype(np.uint8))
    clean_patch = sample_paper_patch(st_src, 1920, 1080, (1480, 120, 1860, 480))
    for box in [(960, 250, 1030, 330), (1180, 235, 1270, 290), (1325, 250, 1410, 330), (960, 370, 1015, 435)]:
        m = feather_mask((1920, 1080), box, blur=6)
        st = Image.composite(clean_patch, st, m)

    # 2. Retract the green horizontal bar on top of the stairs so it grows left->right in End
    # Keep the gray stair profile on the left (x < 1010) and erase only the green extension right of x=1015
    arr2 = np.array(st, dtype=np.float32)
    gx0, gy0, gx1, gy1 = 995, 468, 1345, 540
    gsub = arr2[gy0:gy1, gx0:gx1]
    gpsub = paper[gy0:gy1, gx0:gx1]
    # Fade out green bar softly beyond x=1025
    green_mask = Image.new("L", (1920, 1080), 0)
    gd = ImageDraw.Draw(green_mask)
    gd.rectangle((1030, 465, 1350, 548), fill=255)
    green_mask = green_mask.filter(ImageFilter.GaussianBlur(4))
    st = Image.composite(clean_patch, st, green_mask)

    # Draw a subtle short green cap at the end of the retracted bar (x=1010..1034, y=474..526)
    cap_d = ImageDraw.Draw(st, "RGBA")
    cap_d.line([(1032, 474), (1032, 524)], fill=(96, 140, 74, 170), width=2)

    st.save(os.path.join(OUT, "cut3_start_1920x1080.png"))
    en.save(os.path.join(OUT, "cut3_end_1920x1080.png"))
    return st, en


def make_cut4():
    # Reversed order for stronger storytelling:
    # Start: wc_d (grounded, preparing to jump/high-five) + meter needle pointing LOW (bottom-left), subtle halo
    # End:   wc_c (mid-air jump + energetic high-five!) + meter needle pointing HIGH (top-right), bright halo & sparkles
    st_src = load_1080("plan1_cut04_wc_d.png")
    en = load_1080("plan1_cut04_wc_c.png")
    st = st_src.copy()

    # Clear the outer aqua sparkles around meter slightly so they bloom in End
    paper = sample_paper_patch(st_src, 1920, 1080, (1480, 120, 1860, 480))
    for box in [(280, 265, 340, 355), (295, 480, 345, 550)]:
        st = Image.composite(paper, st, feather_mask((1920, 1080), box, blur=5))

    # Repaint meter needle from top-right (~-45 deg) to bottom-left (~-140 deg)
    # Center of dial in 1920x1080 (from grid_cut4_meter.png): approx (232, 417)
    cx, cy = 232, 417
    d = ImageDraw.Draw(st, "RGBA")
    # Paint over old needle inside the cream dial face (without covering tick marks or bottom window)
    d.polygon([(cx - 4, cy - 8), (cx + 38, cy - 42), (cx + 46, cy - 34), (cx + 8, cy + 4)], fill=(239, 240, 232, 255))
    # Draw soft watercolor needle pointing down-left (low starting level)
    ang = math.radians(150)  # screen coords: +x right, +y down -> 150 deg = lower-left
    tip_x = cx + math.cos(ang) * 44
    tip_y = cy + math.sin(ang) * 44
    left_x = cx + math.cos(ang - 1.57) * 5
    left_y = cy + math.sin(ang - 1.57) * 5
    right_x = cx + math.cos(ang + 1.57) * 5
    right_y = cy + math.sin(ang + 1.57) * 5
    d.polygon([(tip_x, tip_y), (left_x, left_y), (right_x, right_y)], fill=(128, 146, 142, 235), outline=(85, 92, 88, 255))
    # Re-draw center pivot dot
    d.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), fill=(128, 146, 142, 255), outline=(85, 92, 88, 255))
    d.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=(215, 222, 218, 255))

    st.save(os.path.join(OUT, "cut4_start_1920x1080.png"))
    en.save(os.path.join(OUT, "cut4_end_1920x1080.png"))
    return st, en


def make_cut5():
    # Start: green checkmark badge shrunk to 35% & softer opacity, zero golden sparkles around it
    # End:   original wc_d (full bold green checkmark badge + radiating golden sparkles)
    st_src = load_1080("plan1_cut05_wc_c.png")
    en = load_1080("plan1_cut05_wc_d.png")
    st = st_src.copy()

    # Crop exact badge circle before clearing (from grid_cut5_check_full.png)
    # Badge body fits in (695, 192, 868, 365)
    badge_crop = st_src.crop((695, 192, 868, 365)).convert("RGBA")
    bw, bh = badge_crop.size
    # Build soft circular alpha to cut only the badge without background square edge
    b_arr = np.array(badge_crop, dtype=np.float32)
    br, bg, bb = b_arr[:, :, 0], b_arr[:, :, 1], b_arr[:, :, 2]
    # Paper is around (251, 250, 245). Compute distance from paper outside center
    dist_paper = np.sqrt((br - 250) ** 2 + (bg - 249) ** 2 + (bb - 244) ** 2)
    yy, xx = np.mgrid[0:bh, 0:bw]
    rad = np.sqrt((xx - bw / 2.0) ** 2 + (yy - bh / 2.0) ** 2)
    # Keep inside r<=65 fully (white center of checkmark badge), fade outside where pixel matches paper
    alpha = np.where(rad < 62, 255, np.clip((dist_paper - 12) * 14, 0, 255))
    alpha = np.where(rad > 88, 0, alpha)
    b_arr[:, :, 3] = (alpha * 0.60).astype(np.uint8)  # subtle translucent start state
    small_badge = Image.fromarray(b_arr.astype(np.uint8), "RGBA")
    sw, sh = int(bw * 0.36), int(bh * 0.36)
    small_badge = small_badge.resize((sw, sh), Image.Resampling.LANCZOS)

    # Erase full badge + all sparkles using seamless paper patch
    paper = sample_paper_patch(st_src, 1920, 1080, (1480, 120, 1860, 480))
    erase_mask = feather_mask((1920, 1080), (638, 126, 940, 396), blur=6)
    st = Image.composite(paper, st, erase_mask)

    # Paste small translucent badge at center (782, 278)
    st_rgba = st.convert("RGBA")
    st_rgba.alpha_composite(small_badge, (782 - sw // 2, 278 - sh // 2))
    st = st_rgba.convert("RGB")

    st.save(os.path.join(OUT, "cut5_start_1920x1080.png"))
    en.save(os.path.join(OUT, "cut5_end_1920x1080.png"))
    return st, en


def make_cut6():
    # Clean 1920x1080 watercolor originals; right side completely clean for official logo overlay
    st = load_1080("plan1_cut06_wc_a.png")
    en = load_1080("plan1_cut06_wc_b.png")
    st.save(os.path.join(OUT, "cut6_start_1920x1080.png"))
    en.save(os.path.join(OUT, "cut6_end_1920x1080.png"))
    return st, en


def main():
    pairs = [
        ("Cut 2 (5s)", *make_cut2()),
        ("Cut 3 (6s)", *make_cut3()),
        ("Cut 4 (5s)", *make_cut4()),
        ("Cut 5 (4s)", *make_cut5()),
        ("Cut 6 (5s)", *make_cut6()),
    ]
    tw, th = 640, 360
    pad, lh = 12, 28
    W = pad + (tw + pad) * 2
    H = pad + (lh + th + pad) * len(pairs)
    sheet = Image.new("RGB", (W, H), (240, 238, 232))
    draw = ImageDraw.Draw(sheet)
    for r, (label, st, en) in enumerate(pairs):
        y0 = pad + r * (lh + th + pad)
        for c, (sub, im) in enumerate([("START", st), ("END", en)]):
            x0 = pad + c * (tw + pad)
            draw.text((x0 + 4, y0 + 6), f"{label} - {sub}", fill=(25, 25, 25))
            sheet.paste(im.resize((tw, th), Image.Resampling.LANCZOS), (x0, y0 + lh))
        # Print quantitative diff
        a = np.array(st, dtype=np.float32)
        b = np.array(en, dtype=np.float32)
        d = np.abs(a - b).mean(axis=2)
        print(f"{label}: mean_diff={d.mean():.2f}, pct>15={(d>15).mean()*100:.2f}%")
    sheet_path = os.path.join(OUT, "keyframes_v2_sheet.png")
    sheet.save(sheet_path)
    print("Saved sheet:", sheet_path)


if __name__ == "__main__":
    main()
