import os
from PIL import Image, ImageDraw, ImageFont

WORK_DIR = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\blender\drafts\20270101_airin_material_mesh_upgrade"
CLIENT_ANIM = r"C:\Users\nobuy\OneDrive\My Documents\クライアント別\飯田ケーブルテレビ_ICTV_cvn\logo_data\あいりんの教えてあげる⤴\3d\airin_dance_v1\04_animation"
BEFORE_DIR = os.path.join(WORK_DIR, "diag_before")
AFTER_DIR  = os.path.join(WORK_DIR, "diag_after")

pairs = [
    ("Full Front",     "01_full_front_orig.png",       "01_full_front_after.png"),
    ("Full Back",      "02_full_back_orig.png",        "02_full_back_after.png"),
    ("Face & Crown",   "05_face_crown_orig.png",       "05_face_crown_after.png"),
    ("Torso & Arms",   "06_torso_arms_orig.png",       "06_torso_arms_after.png"),
    ("Thighs & Shoes", "07_legs_shoes_orig.png",       "07_legs_shoes_after.png"),
    ("Back Hair/Dress","08_back_hair_dress_orig.png",  "08_back_hair_dress_after.png"),
]

TILE = 512
HEADER = 44
PAD = 12
cols = 4  # 2 pairs per row -> 3 rows of (Before | After | Before | After)
rows = 3
W = cols * TILE + (cols + 1) * PAD
H = rows * (TILE + HEADER) + (rows + 1) * PAD + 56

canvas = Image.new("RGB", (W, H), (28, 28, 34))
draw = ImageDraw.Draw(canvas)

try:
    font_title = ImageFont.truetype("C:/Windows/Fonts/meiryob.ttc", 26)
    font_lbl   = ImageFont.truetype("C:/Windows/Fonts/meiryob.ttc", 18)
except Exception:
    font_title = ImageFont.load_default()
    font_lbl   = ImageFont.load_default()

draw.text((PAD, 14), "3D Airin Full-Body Mesh & Material Upgrade (v1 BEFORE vs v2 AFTER)", fill=(255, 240, 248), font=font_title)

for idx, (label, f_b, f_a) in enumerate(pairs):
    r = idx // 2
    pair_c = (idx % 2) * 2
    y0 = 56 + PAD + r * (TILE + HEADER + PAD)
    for off, (tag, fpath, bg_col) in enumerate([
        (f"BEFORE (v1) - {label}", os.path.join(BEFORE_DIR, f_b), (90, 55, 65)),
        (f"AFTER  (v2) - {label}", os.path.join(AFTER_DIR, f_a),  (45, 110, 88)),
    ]):
        c = pair_c + off
        x0 = PAD + c * (TILE + PAD)
        draw.rectangle([x0, y0, x0 + TILE, y0 + HEADER], fill=bg_col)
        draw.text((x0 + 12, y0 + 10), tag, fill=(255, 255, 255), font=font_lbl)
        im = Image.open(fpath).convert("RGB").resize((TILE, TILE), Image.LANCZOS)
        canvas.paste(im, (x0, y0 + HEADER))

out_work = os.path.join(WORK_DIR, "qa_verify", "Airin_v1_vs_v2_Comparison_Sheet.jpg")
out_client = os.path.join(CLIENT_ANIM, "Airin_v1_vs_v2_Comparison_Sheet.jpg")
canvas.save(out_work, quality=94)
canvas.save(out_client, quality=94)
print("SAVED COMPARISON SHEETS:", out_work, out_client)
