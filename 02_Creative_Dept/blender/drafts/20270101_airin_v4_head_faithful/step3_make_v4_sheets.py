# -*- coding: utf-8 -*-
"""Step 3 (v4): Build crisp visual comparison & showcase sheets:
1. Airin_v2_vs_v4_Comparison_Sheet.jpg (v2 BEFORE vs v4 AFTER: Faithful Symmetric Head + 3D Costume/Metal + Girly Mary Jane Shoes!)
2. Airin_v4_Showcase_Sheet.jpg (4-angle turnaround + 4 live dance frames + shoe 3/4 & back detail insets)
"""
import os
from PIL import Image, ImageDraw, ImageFont

V2_DIR = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\blender\drafts\20270101_airin_material_mesh_upgrade\diag_after"
V4_DIR = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\blender\drafts\20270101_airin_v4_head_faithful\diag_final"
CLIENT_ANIM = r"C:\Users\nobuy\OneDrive\My Documents\クライアント別\飯田ケーブルテレビ_ICTV_cvn\logo_data\あいりんの教えてあげる⤴\3d\airin_dance_v1\04_animation"
WORK_DIR = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\blender\drafts\20270101_airin_v4_head_faithful"


def load_font(size):
    for fp in [
        r"C:\Windows\Fonts\meiryob.ttc",
        r"C:\Windows\Fonts\YuGothB.ttc",
        r"C:\Windows\Fonts\arialbd.ttf",
    ]:
        if os.path.exists(fp):
            try:
                return ImageFont.truetype(fp, size)
            except Exception:
                pass
    return ImageFont.load_default()


def open_on_bg(path, target_size, bg_rgb=(172, 172, 176)):
    im = Image.open(path).convert("RGBA")
    bg = Image.new("RGBA", im.size, (*bg_rgb, 255))
    comp = Image.alpha_composite(bg, im).convert("RGB")
    tw, th = target_size
    sw, sh = comp.size
    scale = min(tw / sw, th / sh)
    nw, nh = int(round(sw * scale)), int(round(sh * scale))
    resized = comp.resize((nw, nh), Image.Resampling.LANCZOS)
    out = Image.new("RGB", (tw, th), bg_rgb)
    out.paste(resized, ((tw - nw) // 2, (th - nh) // 2))
    return out


def make_comparison_sheet():
    cell = 600
    hdr = 42
    pad = 12
    title_h = 66
    cols, rows = 4, 3
    W = cols * cell + (cols + 1) * pad
    H = title_h + rows * (cell + hdr) + (rows + 1) * pad
    canvas = Image.new("RGB", (W, H), (26, 28, 34))
    draw = ImageDraw.Draw(canvas)
    f_title = load_font(26)
    f_lbl = load_font(20)

    draw.text((22, 18), "3D Airin v4: v2-Faithful Symmetric Head + Cute Pink Spats + 3D Mary Jane Shoes (v2 vs v4)",
              fill=(255, 255, 255), font=f_title)

    pairs = [
        ("Full Front",     os.path.join(V2_DIR, "01_full_front_after.png"),      os.path.join(V4_DIR, "01_full_front_v4.png")),
        ("Full Back",      os.path.join(V2_DIR, "02_full_back_after.png"),       os.path.join(V4_DIR, "02_full_back_v4.png")),
        ("Face & Tiara",   os.path.join(V2_DIR, "05_face_crown_after.png"),      os.path.join(V4_DIR, "05_face_crown_v4.png")),
        ("Torso & Wrists", os.path.join(V2_DIR, "06_torso_arms_after.png"),      os.path.join(V4_DIR, "06_torso_arms_v4.png")),
        ("Legs & Shoes",   os.path.join(V2_DIR, "07_legs_shoes_after.png"),      os.path.join(V4_DIR, "07_legs_shoes_v4.png")),
        ("Back Ribbon",    os.path.join(V2_DIR, "08_back_hair_dress_after.png"), os.path.join(V4_DIR, "08_back_hair_dress_v4.png")),
    ]

    for idx, (label, p_v2, p_v4) in enumerate(pairs):
        r = idx // 2
        c0 = (idx % 2) * 2
        for sub, (tag, pth, bar_col) in enumerate([
            (f"BEFORE (v2) - {label}", p_v2, (98, 56, 64)),
            (f"AFTER (v4) - {label}",  p_v4, (36, 118, 86)),
        ]):
            c = c0 + sub
            x = pad + c * (cell + pad)
            y = title_h + pad + r * (cell + hdr + pad)
            draw.rectangle([x, y, x + cell, y + hdr], fill=bar_col)
            draw.text((x + 12, y + 9), tag, fill=(255, 255, 255), font=f_lbl)
            im = open_on_bg(pth, (cell, cell))
            canvas.paste(im, (x, y + hdr))

    for out_p in [
        os.path.join(WORK_DIR, "Airin_v2_vs_v4_Comparison_Sheet.jpg"),
        os.path.join(CLIENT_ANIM, "Airin_v2_vs_v4_Comparison_Sheet.jpg"),
    ]:
        canvas.save(out_p, quality=94)
        print("WROTE:", out_p)


def make_showcase_sheet():
    cw = 560
    ch1 = 560
    ch2 = 340
    hdr = 38
    pad = 14
    title_h = 64
    W = 4 * cw + 5 * pad
    H = title_h + (ch1 + hdr) + (ch2 + hdr) + 3 * pad
    canvas = Image.new("RGB", (W, H), (26, 28, 34))
    draw = ImageDraw.Draw(canvas)
    f_title = load_font(26)
    f_lbl = load_font(18)

    draw.text((22, 18), "3D Airin v4 - v2-Faithful Head, Girly Pink Spats, 3D Mary Jane Shoes & Live Dance Compatibility",
              fill=(255, 255, 255), font=f_title)

    row1 = [
        ("Front (v2-Faithful Head 0.000mm)", os.path.join(V4_DIR, "01_full_front_v4.png")),
        ("Cute Pink Spats & Lace Frills",    os.path.join(V4_DIR, "11_spats_front_v4.png")),
        ("Mary Jane Shoes 3/4 Detail",       os.path.join(V4_DIR, "09_shoes_side_34_v4.png")),
        ("Mary Jane Shoes Back & Heel",      os.path.join(V4_DIR, "10_shoes_back_v4.png")),
    ]
    for c, (lbl, pth) in enumerate(row1):
        x = pad + c * (cw + pad)
        y = title_h + pad
        draw.rectangle([x, y, x + cw, y + hdr], fill=(48, 86, 126))
        draw.text((x + 12, y + 8), lbl, fill=(255, 255, 255), font=f_lbl)
        canvas.paste(open_on_bg(pth, (cw, ch1)), (x, y + hdr))

    row2 = [
        ("Dance f001 - Intro Wave",         os.path.join(V4_DIR, "dance_v4_f001_wave.png")),
        ("Dance f073 - Wink + Wand Shine",  os.path.join(V4_DIR, "dance_v4_f073_wink.png")),
        ("Dance f187 - Jump + Full Smile",  os.path.join(V4_DIR, "dance_v4_f187_jump_smile.png")),
        ("Dance f331 - 360 Back Spin",      os.path.join(V4_DIR, "dance_v4_f331_back_spin.png")),
    ]
    y2 = title_h + pad + ch1 + hdr + pad
    for c, (lbl, pth) in enumerate(row2):
        x = pad + c * (cw + pad)
        draw.rectangle([x, y2, x + cw, y2 + hdr], fill=(42, 112, 84))
        draw.text((x + 12, y2 + 8), lbl, fill=(255, 255, 255), font=f_lbl)
        canvas.paste(open_on_bg(pth, (cw, ch2), bg_rgb=(215, 218, 224)), (x, y2 + hdr))

    for out_p in [
        os.path.join(WORK_DIR, "Airin_v4_Showcase_Sheet.jpg"),
        os.path.join(CLIENT_ANIM, "Airin_v4_Showcase_Sheet.jpg"),
    ]:
        canvas.save(out_p, quality=94)
        print("WROTE:", out_p)


if __name__ == "__main__":
    make_comparison_sheet()
    make_showcase_sheet()
