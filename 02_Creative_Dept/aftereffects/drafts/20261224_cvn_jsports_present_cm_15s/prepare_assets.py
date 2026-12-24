# -*- coding: utf-8 -*-
"""
Prepare all visual assets for J SPORTS x cvn Present 15s CM (1920x1080 / 30fps):
- Copies official logo originals (jsports.ai, cvn_logo_ver8.ai)
- Creates clean transparent tight-cropped J SPORTS logo PNG (from jsports.png with alpha)
- Extracts exact SVG clipPaths (prize-clip-01..05) from special-sites/jsports-present/index.html
  and produces 2x supersampled anti-aliased transparent PNG cutouts for all 5 prizes
- Generates high-contrast QR code PNG (ERROR_CORRECT_H, 1000x1000, pure white quiet zone)
  for https://jsports-present.castvision.net/
- Builds 1920x1080 hero stadium backdrop & high-key soft backdrop for CUT 3
- Produces a visual audit sheet (assets/assets_audit_sheet.png) for immediate visual verification
"""
import os
import re
import shutil
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageOps
import qrcode

SITE_DIR = Path(r"G:\マイドライブ\git\antigravity\castvision.net\special-sites\jsports-present")
JSPORTS_LOGO_DIR = Path(r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\illustrator\drafts\j-sports-logo\jsports")
RUGBY_ASSETS_DIR = Path(r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\aftereffects\drafts\20261212_cvn_iida_rugby_cm_15s\assets")

BASE_DIR = Path(r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\aftereffects\drafts\20261224_cvn_jsports_present_cm_15s")
ASSETS_DIR = BASE_DIR / "assets"
ASSETS_DIR.mkdir(parents=True, exist_ok=True)

TARGET_URL = "https://jsports-present.castvision.net/"

PRIZE_FILES = [
    ("01", "prize-01-canterbury-bag.webp", "prize_01_canterbury_bag.png"),
    ("02", "prize-02-narifuri-hipbag.webp", "prize_02_narifuri_hipbag.png"),
    ("03", "prize-03-potari-frontbag.webp", "prize_03_potari_frontbag.png"),
    ("04", "prize-04-carp-hotsand.webp", "prize_04_carp_hotsand.png"),
    ("05", "prize-05-tdf-tshirt.webp", "prize_05_tdf_tshirt.png"),
]


def parse_svg_clip_paths(html_path: Path):
    text = html_path.read_text(encoding="utf-8")
    clips = {}
    for pid in ["01", "02", "03", "04", "05"]:
        m = re.search(rf'id="prize-clip-{pid}"[^>]*>.*?d="([^"]+)"', text, re.DOTALL)
        if not m:
            raise RuntimeError(f"Missing prize-clip-{pid} in {html_path}")
        d_str = m.group(1)
        # Split subpaths by M
        subpaths = []
        for seg in re.split(r'[Mm]', d_str):
            seg = seg.strip()
            if not seg:
                continue
            pts = re.findall(r'([0-9.]+)\s*,\s*([0-9.]+)', seg)
            if len(pts) >= 3:
                subpaths.append([(float(x), float(y)) for x, y in pts])
        clips[pid] = subpaths
    return clips


def rasterize_evenodd_mask(subpaths, w, h, supersample=3):
    """Rasterize even-odd polygon mask with supersampling and subtle anti-alias."""
    sw, sh = w * supersample, h * supersample
    parity = np.zeros((sh, sw), dtype=np.uint8)
    for poly in subpaths:
        layer = Image.new("L", (sw, sh), 0)
        draw = ImageDraw.Draw(layer)
        scaled = [(x * sw, y * sh) for x, y in poly]
        draw.polygon(scaled, fill=1)
        parity ^= np.array(layer, dtype=np.uint8)
    mask_hi = Image.fromarray((parity * 255).astype(np.uint8), mode="L")
    # Slight shrink/feather to eliminate white halo fringe on edges
    mask_hi = mask_hi.filter(ImageFilter.MinFilter(3))
    mask_hi = mask_hi.filter(ImageFilter.GaussianBlur(radius=1.0))
    mask = mask_hi.resize((w, h), Image.Resampling.LANCZOS)
    return mask


def prepare_prizes():
    clips = parse_svg_clip_paths(SITE_DIR / "index.html")
    out_paths = []
    for pid, src_name, dst_name in PRIZE_FILES:
        src = SITE_DIR / "assets" / "img" / "prizes" / src_name
        im = Image.open(src).convert("RGBA")
        # Upscale to 1000x1000 cleanly before masking for sharp Full HD compositing
        im_hi = im.resize((1000, 1000), Image.Resampling.LANCZOS)
        mask = rasterize_evenodd_mask(clips[pid], 1000, 1000, supersample=3)
        im_hi.putalpha(mask)
        # Tight crop with 24px transparent padding
        bbox = im_hi.getbbox()
        if bbox:
            pad = 24
            x0 = max(0, bbox[0] - pad)
            y0 = max(0, bbox[1] - pad)
            x1 = min(1000, bbox[2] + pad)
            y1 = min(1000, bbox[3] + pad)
            im_hi = im_hi.crop((x0, y0, x1, y1))
        # Subtle punchy contrast/color boost for broadcast clarity
        rgb = im_hi.convert("RGB")
        rgb = ImageEnhance.Contrast(rgb).enhance(1.06)
        rgb = ImageEnhance.Color(rgb).enhance(1.06)
        r, g, b = rgb.split()
        a = im_hi.split()[3]
        final = Image.merge("RGBA", (r, g, b, a))
        out_p = ASSETS_DIR / dst_name
        final.save(out_p, "PNG")
        out_paths.append(out_p)
        print(f"PRIZE {pid}: {final.size} -> {out_p.name}")
    return out_paths


def prepare_logos():
    shutil.copy2(JSPORTS_LOGO_DIR / "jsports.ai", ASSETS_DIR / "jsports.ai")
    shutil.copy2(RUGBY_ASSETS_DIR / "cvn_logo_ver8.ai", ASSETS_DIR / "cvn_logo_ver8.ai")
    shutil.copy2(SITE_DIR / "assets" / "img" / "cvn-logo-horizontal.svg", ASSETS_DIR / "cvn-logo-horizontal.svg")

    # Preserve native alpha channel of jsports.png (it already has clean transparency + white outline)
    js_src = Image.open(JSPORTS_LOGO_DIR / "jsports.png").convert("RGBA")
    arr = np.array(js_src, dtype=np.uint8)
    # Only if image has no transparency at all, flood-fill white background
    if arr[:, :, 3].min() == 255:
        h, w, _ = arr.shape
        is_bg = (arr[:, :, 0] > 242) & (arr[:, :, 1] > 242) & (arr[:, :, 2] > 242)
        visited = np.zeros((h, w), dtype=bool)
        stack = []
        for x in range(w):
            if is_bg[0, x]: stack.append((0, x))
            if is_bg[h - 1, x]: stack.append((h - 1, x))
        for y in range(h):
            if is_bg[y, 0]: stack.append((y, 0))
            if is_bg[y, w - 1]: stack.append((y, w - 1))
        while stack:
            cy, cx = stack.pop()
            if visited[cy, cx]: continue
            visited[cy, cx] = True
            for ny, nx in ((cy-1, cx), (cy+1, cx), (cy, cx-1), (cy, cx+1)):
                if 0 <= ny < h and 0 <= nx < w and is_bg[ny, nx] and not visited[ny, nx]:
                    stack.append((ny, nx))
        arr[:, :, 3] = np.where(visited, 0, 255).astype(np.uint8)
    js_rgba = Image.fromarray(arr, mode="RGBA")
    w, h = js_rgba.size
    bbox = js_rgba.getbbox()
    if bbox:
        pad = 24
        js_rgba = js_rgba.crop((max(0, bbox[0] - pad), max(0, bbox[1] - pad), min(w, bbox[2] + pad), min(h, bbox[3] + pad)))
    js_out = ASSETS_DIR / "jsports_logo_alpha.png"
    js_rgba.save(js_out, "PNG")
    print(f"JSPORTS LOGO ALPHA: {js_rgba.size} (min_alpha={arr[:,:,3].min()}) -> {js_out.name}")


def prepare_qr():
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=24,
        border=4,
    )
    qr.add_data(TARGET_URL)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#000000", back_color="#FFFFFF").convert("RGB")
    # Resize strictly via NEAREST to exact 1000x1000 for razor-sharp module edges
    img_sharp = img.resize((1000, 1000), Image.Resampling.NEAREST)
    qr_out = ASSETS_DIR / "qr_jsports_present.png"
    img_sharp.save(qr_out, "PNG")
    print(f"QR CODE: {img_sharp.size} (EC=H, border=4) -> {qr_out.name}")
    return qr_out


def prepare_backgrounds():
    # 1. Dark Stadium Hero (1920x1080)
    hero_src = Image.open(SITE_DIR / "assets" / "img" / "hero-visual.jpg").convert("RGB")
    hero_1920 = ImageOps.fit(hero_src, (1920, 1080), method=Image.Resampling.LANCZOS)
    # Tint slightly toward broadcast deep navy to unify with J SPORTS navy/red palette
    arr = np.array(hero_1920, dtype=np.float32)
    navy_lift = np.array([8.0, 16.0, 42.0], dtype=np.float32)
    arr = np.clip(arr * 0.94 + navy_lift * 0.35, 0, 255).astype(np.uint8)
    hero_tinted = Image.fromarray(arr, mode="RGB")
    hero_tinted.save(ASSETS_DIR / "hero_stadium_1920.png", "PNG")

    # 2. CUT 3 High-Key Luminous Soft Stadium BG (clean white-studio sports atmosphere)
    hi = ImageEnhance.Brightness(hero_1920).enhance(1.65)
    hi = hi.filter(ImageFilter.GaussianBlur(radius=14))
    hi_arr = np.array(hi, dtype=np.float32)
    white_mix = 0.78
    hi_arr = hi_arr * (1.0 - white_mix) + 255.0 * white_mix
    hi_img = Image.fromarray(np.clip(hi_arr, 0, 255).astype(np.uint8), mode="RGB")
    hi_img.save(ASSETS_DIR / "hero_stadium_highkey_1920.png", "PNG")

    # 3. CUT 2 Clean Studio Stadium Deep Navy Backdrop (seamless single hero base + radial spotlight, zero mosaic seams)
    duo_base = hero_1920.filter(ImageFilter.GaussianBlur(radius=22))
    c_arr = np.array(duo_base, dtype=np.float32)
    lum = 0.299 * c_arr[:, :, 0] + 0.587 * c_arr[:, :, 1] + 0.114 * c_arr[:, :, 2]
    norm = np.clip(lum / 255.0, 0, 1)[:, :, None]
    # Add clean studio center radial spotlight so all 5 prize cutouts pop cleanly in 3D space
    yy, xx = np.mgrid[0:1080, 0:1920].astype(np.float32)
    dx = (xx - 960.0) / 880.0
    dy = (yy - 600.0) / 520.0
    spot = np.exp(-(dx * dx + dy * dy) * 1.4)[:, :, None]
    deep = np.array([10.0, 18.0, 48.0], dtype=np.float32)
    mid = np.array([28.0, 52.0, 128.0], dtype=np.float32)
    glow = np.array([56.0, 92.0, 185.0], dtype=np.float32)
    duotone = deep * (1.0 - norm * 0.6) + mid * (norm * 0.6) + glow * (spot * 0.35)
    Image.fromarray(np.clip(duotone, 0, 255).astype(np.uint8), mode="RGB").save(
        ASSETS_DIR / "cut2_sports_duotone_1920.png", "PNG"
    )
    print("BACKGROUNDS READY: hero_stadium_1920.png, hero_stadium_highkey_1920.png, cut2_sports_duotone_1920.png")


def build_audit_sheet():
    sheet = Image.new("RGB", (1800, 900), (24, 30, 48))
    draw = ImageDraw.Draw(sheet)

    # Row 1: 5 cutout prizes on checkerboard/navy to verify clean alpha!
    for i, (_, _, fname) in enumerate(PRIZE_FILES):
        im = Image.open(ASSETS_DIR / fname).convert("RGBA")
        im.thumbnail((320, 320), Image.Resampling.LANCZOS)
        # Checker tile box
        bx, by = 30 + i * 350, 40
        draw.rectangle([bx, by, bx + 330, by + 330], fill=(230, 236, 245))
        draw.rectangle([bx + 165, by, bx + 330, by + 165], fill=(205, 214, 228))
        draw.rectangle([bx, by + 165, bx + 165, by + 330], fill=(205, 214, 228))
        px = bx + (330 - im.width) // 2
        py = by + (330 - im.height) // 2
        sheet.paste(im, (px, py), im)

    # Row 2: J SPORTS alpha logo (on dark & on white), QR code, hero bg
    js = Image.open(ASSETS_DIR / "jsports_logo_alpha.png").convert("RGBA")
    js_s = js.copy()
    js_s.thumbnail((420, 220), Image.Resampling.LANCZOS)
    draw.rectangle([30, 430, 490, 680], fill=(11, 20, 56))
    sheet.paste(js_s, (30 + (460 - js_s.width) // 2, 430 + (250 - js_s.height) // 2), js_s)

    draw.rectangle([520, 430, 980, 680], fill=(255, 255, 255))
    sheet.paste(js_s, (520 + (460 - js_s.width) // 2, 430 + (250 - js_s.height) // 2), js_s)

    qr = Image.open(ASSETS_DIR / "qr_jsports_present.png").resize((360, 360), Image.Resampling.NEAREST)
    sheet.paste(qr, (1030, 430))

    hero = Image.open(ASSETS_DIR / "hero_stadium_1920.png").resize((340, 191), Image.Resampling.LANCZOS)
    sheet.paste(hero, (1425, 430))
    duo = Image.open(ASSETS_DIR / "cut2_sports_duotone_1920.png").resize((340, 191), Image.Resampling.LANCZOS)
    sheet.paste(duo, (1425, 645))

    out_audit = ASSETS_DIR / "assets_audit_sheet.png"
    sheet.save(out_audit, "PNG")
    print(f"AUDIT SHEET SAVED: {out_audit}")


if __name__ == "__main__":
    prepare_prizes()
    prepare_logos()
    prepare_qr()
    prepare_backgrounds()
    build_audit_sheet()
    print("ALL_ASSETS_PREPARED")
