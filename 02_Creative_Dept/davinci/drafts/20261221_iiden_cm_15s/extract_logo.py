from PIL import Image
import numpy as np

src = r"g:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\illustrator\drafts\iiden_simpleplan_printpack\after_front.png"
dst = r"g:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261221_iiden_cm_15s\assets\official_logo_transparent.png"

im = Image.open(src).convert("RGBA")
w, h = im.size
# Generous crop covering full house-plug mark, full 飯田まちづくり電力株式会社, and AM9:00 / 飯田電力検索 bar (above TEL line)
crop = im.crop((int(w * 0.175), int(h * 0.763), int(w * 0.850), int(h * 0.863)))
arr = np.array(crop, dtype=np.float32)

# Remove any stray dark-black top text if present in top 6px, none expected at 0.763
r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
dist_white = np.sqrt((255.0 - r) ** 2 + (255.0 - g) ** 2 + (255.0 - b) ** 2)
alpha = np.clip((dist_white - 18.0) / (55.0 - 18.0), 0.0, 1.0) * 255.0

out = arr.copy()
out[:, :, 3] = alpha
out_img = Image.fromarray(out.astype(np.uint8), "RGBA")
bbox = out_img.getbbox()
if bbox:
    # Add 8px clean transparent padding on all 4 sides so zero edge clipping
    pad = 8
    x0, y0, x1, y1 = bbox
    cropped = out_img.crop((x0, y0, x1, y1))
    padded = Image.new("RGBA", (cropped.width + pad * 2, cropped.height + pad * 2), (0, 0, 0, 0))
    padded.paste(cropped, (pad, pad))
    out_img = padded
out_img.save(dst)
print("Saved official_logo_transparent.png:", out_img.size)
