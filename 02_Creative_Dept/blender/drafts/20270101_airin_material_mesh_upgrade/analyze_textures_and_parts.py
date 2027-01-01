import bpy
import os
import json
import numpy as np

BLEND_PATH = r"C:\Users\nobuy\OneDrive\My Documents\クライアント別\飯田ケーブルテレビ_ICTV_cvn\logo_data\あいりんの教えてあげる⤴\3d\airin_dance_v1\04_animation\airin_dance_bunbunbun_v1.blend"
RIG_PATH = r"C:\Users\nobuy\OneDrive\My Documents\クライアント別\飯田ケーブルテレビ_ICTV_cvn\logo_data\あいりんの教えてあげる⤴\3d\airin_dance_v1\03_rig\airin_rig_v1.blend"
OUT_DIR = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\blender\drafts\20270101_airin_material_mesh_upgrade\tex_audit"
os.makedirs(OUT_DIR, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)

def save_rgba_array(arr_bu, filepath):
    h, w, _ = arr_bu.shape
    tmp = bpy.data.images.new("TMP_SAVE", width=w, height=h, alpha=True)
    tmp.pixels.foreach_set(arr_bu.astype(np.float32).ravel())
    tmp.filepath_raw = filepath
    tmp.file_format = 'PNG'
    tmp.save()
    bpy.data.images.remove(tmp)

def dump_img(img_name, out_png):
    img = bpy.data.images.get(img_name)
    if not img:
        print("Missing image:", img_name)
        return None
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape((h, w, 4))
    save_rgba_array(px, out_png)
    return px

bc = dump_img("Airin_BaseColor_Refined", os.path.join(OUT_DIR, "basecolor.png"))
orm = dump_img("Image_1", os.path.join(OUT_DIR, "image_1_orm.png"))
nrm = dump_img("normal", os.path.join(OUT_DIR, "normal.png"))

orm_stats = {}
if orm is not None:
    for idx, ch_name in enumerate(["R_ao", "G_roughness", "B_metallic"]):
        ch = orm[:, :, idx]
        rgba = np.stack([ch, ch, ch, np.ones_like(ch)], axis=-1)
        save_rgba_array(rgba, os.path.join(OUT_DIR, f"orm_{ch_name}.png"))
        orm_stats[ch_name] = {
            "min": round(float(ch.min()), 4),
            "p10": round(float(np.percentile(ch, 10)), 4),
            "p50": round(float(np.percentile(ch, 50)), 4),
            "p90": round(float(np.percentile(ch, 90)), 4),
            "max": round(float(ch.max()), 4),
            "gt_0.5_pct": round(float((ch > 0.5).mean() * 100.0), 2),
        }

expr_stats = {}
for img in bpy.data.images:
    if img.name.startswith("Expr_"):
        w, h = img.size
        px = np.empty(w * h * 4, dtype=np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape((h, w, 4))
        alpha = px[:, :, 3]
        ys, xs = np.where(alpha > 0.01)
        if len(xs) > 0:
            rgb = px[ys, xs, :3]
            bright_mask = (rgb[:, 0] > 0.85) & (rgb[:, 1] > 0.80) & (rgb[:, 2] > 0.78)
            skin_med = np.median(rgb[bright_mask], axis=0).tolist() if bright_mask.any() else None
            expr_stats[img.name] = {
                "size": [w, h],
                "alpha_pixels": int(len(xs)),
                "bbox_bu": [int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())],
                "skin_median_rgb01": [round(float(c), 4) for c in skin_med] if skin_med else None,
            }

mat = bpy.data.materials.get("Material_0")
drivers_info = []
if mat and mat.node_tree and mat.node_tree.animation_data:
    for fc in mat.node_tree.animation_data.drivers:
        drv = fc.driver
        drivers_info.append({
            "data_path": fc.data_path,
            "expression": drv.expression,
            "vars": [
                {
                    "name": v.name,
                    "targets": [
                        {"id_type": t.id_type, "id": t.id.name if t.id else None, "data_path": t.data_path}
                        for t in v.targets
                    ],
                }
                for v in drv.variables
            ],
        })

# Check body vertex count in dance vs rig
body_dance = bpy.data.objects.get("Airin_Body_Quad")
dance_verts = len(body_dance.data.vertices) if body_dance else -1
dance_polys = len(body_dance.data.polygons) if body_dance else -1

bpy.ops.wm.open_mainfile(filepath=RIG_PATH)
body_rig = bpy.data.objects.get("Airin_Body_Quad")
rig_verts = len(body_rig.data.vertices) if body_rig else -1
rig_polys = len(body_rig.data.polygons) if body_rig else -1

out = {
    "orm_stats": orm_stats,
    "expr_stats": expr_stats,
    "material_drivers_count": len(drivers_info),
    "material_drivers_sample": drivers_info[:3],
    "mesh_match": {
        "dance_verts": dance_verts,
        "dance_polys": dance_polys,
        "rig_verts": rig_verts,
        "rig_polys": rig_polys,
        "identical_counts": (dance_verts == rig_verts and dance_polys == rig_polys),
    },
}
with open(os.path.join(OUT_DIR, "tex_and_drivers.json"), "w", encoding="utf-8") as f:
    json.dump(out, f, indent=2, ensure_ascii=False)
print("TEX AUDIT DONE:", json.dumps(out["mesh_match"]), json.dumps(orm_stats))
