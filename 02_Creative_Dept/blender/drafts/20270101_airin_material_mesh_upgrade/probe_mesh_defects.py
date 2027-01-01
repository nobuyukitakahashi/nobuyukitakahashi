import bpy
import bmesh
import json
import math
import os
import numpy as np
from mathutils import Vector

BLEND_PATH = r"C:\Users\nobuy\OneDrive\My Documents\クライアント別\飯田ケーブルテレビ_ICTV_cvn\logo_data\あいりんの教えてあげる⤴\3d\airin_dance_v1\04_animation\airin_dance_bunbunbun_v1.blend"
WORK_DIR = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\blender\drafts\20270101_airin_material_mesh_upgrade"
OUT_DIR = os.path.join(WORK_DIR, "step2_mesh_check")
os.makedirs(OUT_DIR, exist_ok=True)

bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
obj = bpy.data.objects["Airin_Body_Quad"]
mesh = obj.data

# Inspect basecolor pixel per vertex (average of loop UVs) to identify skin vs non-skin precisely!
img_bc = bpy.data.images["Airin_BaseColor_Refined"]
W, H = img_bc.size
px = np.empty(W * H * 4, dtype=np.float32)
img_bc.pixels.foreach_get(px)
px = px.reshape((H, W, 4))

img_orm = bpy.data.images["Image_1"]
orm = np.empty(W * H * 4, dtype=np.float32)
img_orm.pixels.foreach_get(orm)
orm = orm.reshape((H, W, 4))

uv_layer = mesh.uv_layers.active.data
n_verts = len(mesh.vertices)
v_rgb = np.zeros((n_verts, 3), dtype=np.float32)
v_met = np.zeros(n_verts, dtype=np.float32)
v_cnt = np.zeros(n_verts, dtype=np.int32)

for poly in mesh.polygons:
    for li in poly.loop_indices:
        vi = mesh.loops[li].vertex_index
        uv = uv_layer[li].uv
        ux = int(np.clip(uv.x * W, 0, W - 1))
        uy = int(np.clip(uv.y * H, 0, H - 1))
        v_rgb[vi] += px[uy, ux, :3]
        v_met[vi] += orm[uy, ux, 2]
        v_cnt[vi] += 1

v_cnt = np.maximum(v_cnt, 1)
v_rgb /= v_cnt[:, None]
v_met /= v_cnt

# Get vertex groups dictionary
vg_names = {vg.index: vg.name for vg in obj.vertex_groups}
def get_vg_weights(v):
    return {vg_names[g.group]: g.weight for g in v.groups if g.group in vg_names and g.weight > 0.05}

# Collect shape key protected vertices (any vertex that moves in ANY non-Basis shape key!)
sk_protected = np.zeros(n_verts, dtype=bool)
if mesh.shape_keys:
    basis = mesh.shape_keys.key_blocks["Basis"]
    b_cos = np.array([v.co[:] for v in basis.data], dtype=np.float32)
    for kb in mesh.shape_keys.key_blocks:
        if kb.name == "Basis":
            continue
        k_cos = np.array([v.co[:] for v in kb.data], dtype=np.float32)
        diff = np.linalg.norm(k_cos - b_cos, axis=1)
        sk_protected |= (diff > 1e-5)
print(f"ShapeKey protected verts: {int(sk_protected.sum())} / {n_verts}")

# Build adjacency & edge dihedral angles in bmesh
bm = bmesh.new()
bm.from_mesh(mesh)
bm.verts.ensure_lookup_table()
bm.edges.ensure_lookup_table()
bm.faces.ensure_lookup_table()

# Find spiky vertices on right knee / legs / arms for diagnostic report
knee_spikes = []
for v in bm.verts:
    co = v.co
    if 0.16 <= co.z <= 0.34 and abs(co.x) <= 0.12:
        if len(v.link_edges) >= 3:
            avg = sum((e.other_vert(v).co for e in v.link_edges), Vector((0,0,0))) / len(v.link_edges)
            disp = (co - avg).length
            avg_e = sum(e.calc_length() for e in v.link_edges) / len(v.link_edges)
            if avg_e > 1e-6 and disp / avg_e > 0.35:
                knee_spikes.append((round(co.x,4), round(co.y,4), round(co.z,4), round(disp/avg_e, 3), v.index))
knee_spikes.sort(key=lambda t: -t[3])
print(f"Leg/knee spikes (>0.35): {len(knee_spikes)}, top 10:", knee_spikes[:10])

# Also check right knee outer protrusion specifically (x < -0.065, z in [0.18, 0.27])
r_knee_outer = [v for v in bm.verts if v.co.x < -0.065 and 0.185 <= v.co.z <= 0.265 and v.co.y < -0.02]
l_knee_outer = [v for v in bm.verts if v.co.x > 0.065 and 0.185 <= v.co.z <= 0.265 and v.co.y < -0.02]
print(f"Right knee outer (x<-0.065): {len(r_knee_outer)}, min_x={min([v.co.x for v in r_knee_outer], default=0):.4f}")
print(f"Left  knee outer (x> 0.065): {len(l_knee_outer)}, max_x={max([v.co.x for v in l_knee_outer], default=0):.4f}")

# Print detailed profile of left vs right leg X extent by Z slice (0.17 to 0.33)
for z0 in np.linspace(0.17, 0.32, 16):
    z1 = z0 + 0.01
    r_xs = [v.co.x for v in bm.verts if z0 <= v.co.z < z1 and -0.11 < v.co.x < -0.005 and -0.12 < v.co.y < 0.02]
    l_xs = [v.co.x for v in bm.verts if z0 <= v.co.z < z1 and 0.005 < v.co.x < 0.11 and -0.12 < v.co.y < 0.02]
    r_min = min(r_xs) if r_xs else 0
    l_max = max(l_xs) if l_xs else 0
    print(f"Z=[{z0:.2f},{z1:.2f}]: R_outer={r_min:+.4f} vs L_outer={l_max:+.4f} (asym={abs(r_min)-abs(l_max):+.4f})")

bm.free()
