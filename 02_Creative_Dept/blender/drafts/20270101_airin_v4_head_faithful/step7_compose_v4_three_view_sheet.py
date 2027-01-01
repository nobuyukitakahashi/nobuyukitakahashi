# -*- coding: utf-8 -*-
"""Step 7 (v4): Compose 4K 3-view character reference sheet PNGs from orthographic transparent renders.
Generates:
  - Airin_v4_3View_Sheet.png             (3840x2160 crisp studio sheet w/ subtle alignment guides & labels)
  - Airin_v4_3View_Sheet_Transparent.png (3840x1860 clean RGBA transparent 3-view strip)
"""
import json
import os
from PIL import Image, ImageDraw, ImageFont

WORK_DIR = os.path.dirname(os.path.abspath(__file__))
META_PATH = os.path.join(WORK_DIR, "three_view_v4_meta.json")
OUT_DIR = r"C:\Users\nobuy\OneDrive\My Documents\クライアント別\飯田ケーブルテレビ_ICTV_cvn\logo_data\あいりんの教えてあげる⤴\3d\airin_dance_v1\03_rig\three_view_v4"


def load_font(size, bold=True):
    candidates = (
        [
            r"C:\Windows\Fonts\YuGothB.ttc",
            r"C:\Windows\Fonts\meiryob.ttc",
            r"C:\Windows\Fonts\arialbd.ttf",
        ]
        if bold
        else [
            r"C:\Windows\Fonts\YuGothM.ttc",
            r"C:\Windows\Fonts\meiryo.ttc",
            r"C:\Windows\Fonts\arial.ttf",
        ]
    )
    for fp in candidates:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def draw_dashed_hline(draw, x0, x1, y, color, dash=14, gap=10, width=2):
    x = x0
    while x < x1:
        xe = min(x + dash, x1)
        draw.line([(x, y), (xe, y)], fill=color, width=width)
        x += dash + gap


def compose_sheets():
    with open(META_PATH, "r", encoding="utf-8") as f:
        meta = json.load(f)

    res_x = meta["res_x"]
    res_y = meta["res_y"]
    ortho_scale = meta["ortho_scale"]
    cz = meta["cz"]
    z_min = meta["bounds"]["all"]["z_min"]
    z_max = meta["bounds"]["all"]["z_max"]

    im_front = Image.open(meta["rendered"]["01_Front"]).convert("RGBA")
    im_side = Image.open(meta["rendered"]["02_Side"]).convert("RGBA")
    im_back = Image.open(meta["rendered"]["03_Back"]).convert("RGBA")

    # =========================================================================
    # 1. Studio 4K 3-View Sheet PNG (3840 x 2160)
    # =========================================================================
    W, H = 3840, 2160
    bg_color = (241, 243, 247, 255)
    canvas = Image.new("RGBA", (W, H), bg_color)
    draw = ImageDraw.Draw(canvas)

    # Top header bar
    hdr_h = 128
    draw.rectangle([0, 0, W, hdr_h], fill=(34, 38, 48, 255))
    # Subtle rose-gold accent rule under header
    draw.rectangle([0, hdr_h, W, hdr_h + 6], fill=(235, 134, 174, 255))

    f_title = load_font(44, bold=True)
    f_sub = load_font(26, bold=False)
    f_col = load_font(34, bold=True)
    f_guide = load_font(20, bold=False)
    f_foot = load_font(22, bold=False)

    draw.text((72, 36), "3Dキャラクター『あいりん』v4  三面図", fill=(255, 255, 255, 255), font=f_title)
    sub_text = "Orthographic（正投影・等倍）  |  FRONT / SIDE / BACK"
    sb = draw.textbbox((0, 0), sub_text, font=f_sub)
    draw.text((W - 72 - (sb[2] - sb[0]), 48), sub_text, fill=(210, 216, 228, 255), font=f_sub)

    # Layout 3 equal columns inside safe studio area
    margin_x = 120
    col_gap = 48
    area_top = hdr_h + 44
    area_bottom = H - 120
    slot_h = area_bottom - area_top - 64  # reserve 64px below each view for label
    slot_w = (W - 2 * margin_x - 2 * col_gap) // 3

    # Compute uniform resize factor so all 3 views preserve exact identical pixel-per-meter scale
    scale = min(slot_w / res_x, slot_h / res_y)
    nw = int(round(res_x * scale))
    nh = int(round(res_y * scale))
    paste_y = area_top + (slot_h - nh) // 2

    # Helper: convert world Z (meters) to exact canvas Y pixel coordinate
    def world_z_to_y(z_val):
        y_src = (res_y * 0.5) - ((z_val - cz) / ortho_scale) * res_y
        return int(round(paste_y + y_src * scale))

    # Subtle vertical center cards for visual polish (clean light tint)
    col_xs = [margin_x + i * (slot_w + col_gap) for i in range(3)]
    for cx0 in col_xs:
        draw.rounded_rectangle(
            [cx0, area_top - 12, cx0 + slot_w, area_bottom + 4],
            radius=20,
            fill=(248, 249, 252, 255),
            outline=(220, 224, 232, 255),
            width=2,
        )

    # Draw precision orthographic horizontal alignment lines BEHIND the character sprites
    line_x0 = margin_x + 16
    line_x1 = W - margin_x - 16
    y_top = world_z_to_y(z_max)
    y_gnd = world_z_to_y(z_min)

    # Intermediate subtle alignment ticks (Eye, Neck, Waist)
    for z_mid, lbl in [
        (0.745, "EYE"),
        (0.550, "NECK"),
        (0.415, "WAIST"),
    ]:
        ym = world_z_to_y(z_mid)
        draw_dashed_hline(draw, line_x0, line_x1, ym, (206, 212, 224, 255), dash=12, gap=12, width=2)
        draw.text((line_x0 + 6, ym - 24), lbl, fill=(156, 164, 180, 255), font=f_guide)

    # Tiara top & Ground (Z=0) crisp reference lines
    draw_dashed_hline(draw, line_x0, line_x1, y_top, (222, 166, 190, 255), dash=16, gap=10, width=2)
    draw.text((line_x0 + 6, y_top - 26), f"TOP ({z_max:.3f}m)", fill=(192, 120, 150, 255), font=f_guide)

    draw.line([(line_x0, y_gnd), (line_x1, y_gnd)], fill=(150, 158, 174, 255), width=3)
    draw.text((line_x0 + 6, y_gnd + 8), "GROUND (Z = 0.000m)", fill=(120, 128, 144, 255), font=f_guide)

    # Alpha-composite the 3 orthographic views centered in each column
    views = [
        ("FRONT（正面）",      im_front),
        ("SIDE（側面・左）",    im_side),
        ("BACK（背面）",       im_back),
    ]
    for i, (lbl, im) in enumerate(views):
        resized = im.resize((nw, nh), Image.Resampling.LANCZOS)
        px = col_xs[i] + (slot_w - nw) // 2
        canvas.alpha_composite(resized, (px, paste_y))

        # Column caption centered at bottom of card
        lb = draw.textbbox((0, 0), lbl, font=f_col)
        lw = lb[2] - lb[0]
        lx = col_xs[i] + (slot_w - lw) // 2
        ly = area_bottom - 52
        draw.text((lx, ly), lbl, fill=(44, 50, 64, 255), font=f_col)

    # Footer
    foot_l = "飯田ケーブルテレビ『あいりん』3Dモデル v4"
    foot_r = "Blender 5.3 Cycles / Standard Color / airin_rig_v4.blend"
    draw.text((72, H - 68), foot_l, fill=(104, 112, 128, 255), font=f_foot)
    frb = draw.textbbox((0, 0), foot_r, font=f_foot)
    draw.text((W - 72 - (frb[2] - frb[0]), H - 68), foot_r, fill=(126, 134, 150, 255), font=f_foot)

    out_sheet = os.path.join(OUT_DIR, "Airin_v4_3View_Sheet.png")
    canvas.convert("RGB").save(out_sheet, format="PNG", optimize=True)
    print("WROTE_SHEET:", out_sheet)

    # =========================================================================
    # 2. Clean Transparent 3-View Strip PNG (RGBA, zero bg/text)
    # =========================================================================
    tw_cell = 1280
    th_cell = int(round(res_y * (tw_cell / res_x)))  # 1600
    t_pad_x = 60
    t_pad_y = 60
    TW = 3 * tw_cell + 2 * t_pad_x
    TH = th_cell + 2 * t_pad_y
    t_canvas = Image.new("RGBA", (TW, TH), (0, 0, 0, 0))
    for i, (_, im) in enumerate(views):
        r_im = im.resize((tw_cell, th_cell), Image.Resampling.LANCZOS)
        t_canvas.alpha_composite(r_im, (t_pad_x + i * tw_cell, t_pad_y))

    out_trans = os.path.join(OUT_DIR, "Airin_v4_3View_Sheet_Transparent.png")
    t_canvas.save(out_trans, format="PNG", optimize=True)
    print("WROTE_TRANSPARENT_SHEET:", out_trans)


if __name__ == "__main__":
    compose_sheets()
