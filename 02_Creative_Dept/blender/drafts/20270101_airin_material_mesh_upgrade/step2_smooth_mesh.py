import bpy
import bmesh
import json
import math
import os
import numpy as np
from mathutils import Vector

BLEND_IN = r"C:\Users\nobuy\OneDrive\My Documents\クライアント別\飯田ケーブルテレビ_ICTV_cvn\logo_data\あいりんの教えてあげる⤴\3d\airin_dance_v1\04_animation\airin_dance_bunbunbun_v1.blend"
WORK_DIR = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\blender\drafts\20270101_airin_material_mesh_upgrade"
OUT_BLEND = os.path.join(WORK_DIR, "airin_step2_smoothed.blend")
OUT_DIR = os.path.join(WORK_DIR, "step2_mesh_check")
os.makedirs(OUT_DIR, exist_ok=True)


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / max(1e-8, (e1 - e0)), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def apply_mesh_smoothing(obj):
    mesh = obj.data
    n_verts = len(mesh.vertices)

    # Read BaseColor per vertex for region awareness
    img_bc = bpy.data.images["Airin_BaseColor_Refined"]
    W, H = img_bc.size
    px = np.empty(W * H * 4, dtype=np.float32)
    img_bc.pixels.foreach_get(px)
    px = px.reshape((H, W, 4))

    uv_layer = mesh.uv_layers.active.data
    v_rgb = np.zeros((n_verts, 3), dtype=np.float32)
    v_cnt = np.zeros(n_verts, dtype=np.int32)
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vi = mesh.loops[li].vertex_index
            uv = uv_layer[li].uv
            ux = int(np.clip(uv.x * W, 0, W - 1))
            uy = int(np.clip(uv.y * H, 0, H - 1))
            v_rgb[vi] += px[uy, ux, :3]
            v_cnt[vi] += 1
    v_rgb /= np.maximum(v_cnt, 1)[:, None]

    # Basis coordinates & shape key protection
    has_sk = mesh.shape_keys is not None
    if has_sk:
        basis = mesh.shape_keys.key_blocks["Basis"]
        coords = np.array([v.co[:] for v in basis.data], dtype=np.float64)
        sk_deltas = {}
        sk_protected = np.zeros(n_verts, dtype=bool)
        for kb in mesh.shape_keys.key_blocks:
            if kb.name == "Basis":
                continue
            k_cos = np.array([v.co[:] for v in kb.data], dtype=np.float64)
            delta = k_cos - coords
            sk_deltas[kb.name] = delta
            sk_protected |= (np.linalg.norm(delta, axis=1) > 1e-5)
    else:
        coords = np.array([v.co[:] for v in mesh.vertices], dtype=np.float64)
        sk_protected = np.zeros(n_verts, dtype=bool)

    orig_coords = coords.copy()

    # Vertex group weights map
    vg_names = {vg.index: vg.name for vg in obj.vertex_groups}
    def vg_w(v, prefixes):
        s = 0.0
        for g in v.groups:
            nm = vg_names.get(g.group, "")
            if any(nm.startswith(p) for p in prefixes):
                s += g.weight
        return min(1.0, s)

    w_arm = np.array([vg_w(v, ("UpperArm", "ForeArm")) for v in mesh.vertices], dtype=np.float64)
    w_hand = np.array([vg_w(v, ("Hand",)) for v in mesh.vertices], dtype=np.float64)
    w_leg = np.array([vg_w(v, ("Thigh", "Shin")) for v in mesh.vertices], dtype=np.float64)
    w_foot = np.array([vg_w(v, ("Foot", "Toe")) for v in mesh.vertices], dtype=np.float64)
    w_neck = np.array([vg_w(v, ("Neck",)) for v in mesh.vertices], dtype=np.float64)
    w_head = np.array([vg_w(v, ("Head",)) for v in mesh.vertices], dtype=np.float64)
    w_hair = np.array([vg_w(v, ("Hair_Twin",)) for v in mesh.vertices], dtype=np.float64)
    w_wing = np.array([vg_w(v, ("Wing_Ear",)) for v in mesh.vertices], dtype=np.float64)
    w_skirt = np.array([vg_w(v, ("Skirt_", "Back_Ribbon")) for v in mesh.vertices], dtype=np.float64)

    # Build adjacency & dihedral angle feature mask via bmesh
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()

    adj = [[] for _ in range(n_verts)]
    max_dihedral = np.zeros(n_verts, dtype=np.float64)
    for e in bm.edges:
        a, b = e.verts[0].index, e.verts[1].index
        adj[a].append(b)
        adj[b].append(a)
        if len(e.link_faces) == 2:
            ang = e.calc_face_angle(0.0)
            if ang > max_dihedral[a]:
                max_dihedral[a] = ang
            if ang > max_dihedral[b]:
                max_dihedral[b] = ang
    bm.free()

    # Color helpers
    r, g, b = v_rgb[:, 0], v_rgb[:, 1], v_rgb[:, 2]
    cmax = np.maximum(np.maximum(r, g), b)
    cmin = np.minimum(np.minimum(r, g), b)
    sat = (cmax - cmin) / np.maximum(cmax, 1e-6)
    is_gold_col = ((r - b) > 0.22) & ((g - b) > 0.12) & (r > 0.55)
    is_pink_col = ((r - g) > 0.13) & (b > 0.35)
    is_skin_like = (r > 0.72) & (g > 0.65) & (b > 0.62) & (~is_gold_col) & (~is_pink_col)

    x, y, z = coords[:, 0], coords[:, 1], coords[:, 2]

    # --- A. Surgical Spike Removal on Right Knee Outer Protrusion ---
    # Observed spike in clay render: right leg outer edge around x in [-0.088, -0.068], z in [0.198, 0.232], y in [-0.095, -0.035]
    # Also check symmetric left knee spikes
    knee_spike_mask = (
        (z >= 0.196) & (z <= 0.238) &
        (y >= -0.105) & (y <= -0.015) &
        ((x < -0.064) | (x > 0.064)) &
        (w_leg > 0.2)
    )
    # Iteratively pull outward-protruding knee spike vertices toward smooth neighbor curve
    for _ in range(28):
        new_c = coords.copy()
        for i in np.where(knee_spike_mask)[0]:
            nbs = adj[i]
            if not nbs:
                continue
            avg = coords[nbs].mean(axis=0)
            # Only pull inward/smooth if vertex sticks out or deviates sharply from neighbors
            new_c[i] = coords[i] * 0.45 + avg * 0.55
            # Clamp right outer X strictly inside smooth cylinder boundary (~ -0.0775)
            if new_c[i, 0] < -0.0775 and 0.200 <= new_c[i, 2] <= 0.232:
                new_c[i, 0] = new_c[i, 0] * 0.5 + (-0.0765) * 0.5
        coords = new_c

    # --- B. Build Per-Vertex Regional Smooth Weights ---
    # 1) Both arms (upper arm + forearm, avoiding sleeve puff |x|<0.132 and wrist gold bangle)
    arm_skin_zone = (
        (w_arm > 0.25) &
        (np.abs(x) >= 0.128) & (np.abs(x) <= 0.228) &
        (z >= 0.405) & (z <= 0.535) &
        (~is_gold_col) & (~is_pink_col)
    )
    w_smooth_arm = np.where(arm_skin_zone, 1.0, 0.0)
    # Soft feather at edges of arm skin
    arm_hand_zone = (w_hand > 0.25) & (np.abs(x) >= 0.228) & (~is_gold_col) & (max_dihedral < math.radians(42))
    w_smooth_hand = np.where(arm_hand_zone, 0.45, 0.0)

    # 2) Both thighs & knees (z in [0.218, 0.360], skin area above socks frill)
    thigh_skin_zone = (
        (w_leg > 0.25) &
        (np.abs(x) <= 0.095) &
        (y >= -0.115) & (y <= 0.025) &
        (z >= 0.216) & (z <= 0.362) &
        (~is_gold_col) & (~is_pink_col)
    )
    # Feather near sock cuff (z=0.216..0.228) so cuff edge stays crisp
    sock_feather = smoothstep(0.214, 0.226, z)
    w_smooth_leg = np.where(thigh_skin_zone, 0.85 * sock_feather + 0.25 * (1.0 - sock_feather), 0.0)
    # Extra smooth on knee bumps (z in 0.200..0.255)
    knee_bump_zone = (w_leg > 0.25) & (np.abs(x) <= 0.090) & (y >= -0.110) & (y <= -0.015) & (z >= 0.200) & (z <= 0.255) & (~is_gold_col)
    w_smooth_leg = np.maximum(w_smooth_leg, np.where(knee_bump_zone, 0.80, 0.0))

    # 3) Neck (smooth slight faceting)
    neck_zone = (w_neck > 0.2) & (z >= 0.550) & (z <= 0.598) & (np.abs(x) <= 0.055) & (~is_gold_col)
    w_smooth_neck = np.where(neck_zone, 0.70, 0.0)

    # 4) Face skin (cheeks, chin, subtle nose center seam) -- STRICTLY outside sk_protected & eyes/mouth!
    face_skin_zone = (
        (w_head > 0.3) & (~sk_protected) &
        (z >= 0.592) & (z <= 0.752) &
        (y < -0.085) & (np.abs(x) <= 0.138) &
        is_skin_like &
        (max_dihedral < math.radians(24))
    )
    # Nose center seam specifically (|x|<0.014, z in [0.648, 0.695], y < -0.145)
    nose_seam_zone = (
        (~sk_protected) &
        (np.abs(x) <= 0.015) & (z >= 0.648) & (z <= 0.695) & (y < -0.142) &
        is_skin_like
    )
    w_smooth_face = np.where(face_skin_zone, 0.35, 0.0)
    w_smooth_face = np.maximum(w_smooth_face, np.where(nose_seam_zone, 0.65, 0.0))

    # 5) Shoes smooth surface (protect sharp strap/heart/sole creases via dihedral angle < 30 deg)
    shoe_zone = (
        (w_foot > 0.15) & (z >= 0.008) & (z <= 0.115) &
        (max_dihedral < math.radians(28))
    )
    w_smooth_shoe = np.where(shoe_zone, 0.55, 0.0)

    # 6) Hair & Dress gentle noise polish (strictly protect crisp edges/frills/crown via dihedral < 22 deg)
    hair_zone = (
        ((w_hair > 0.2) | ((w_head > 0.3) & is_pink_col)) &
        (z <= 0.90) & (max_dihedral < math.radians(22)) & (~sk_protected)
    )
    w_smooth_hair = np.where(hair_zone, 0.35, 0.0)

    dress_zone = (
        ((w_skirt > 0.15) | ((z >= 0.10) & (z <= 0.56) & (~arm_skin_zone) & (~thigh_skin_zone))) &
        (max_dihedral < math.radians(20)) & (~is_gold_col) & (~sk_protected) & (w_wing < 0.2)
    )
    w_smooth_dress = np.where(dress_zone, 0.25, 0.0)

    # --- C. Volume-Preserving Taubin Smooth Passes ---
    def taubin_pass(c, weights, iters, lam=0.48, mu=-0.50, max_disp=0.008):
        active = np.where(weights > 1e-4)[0]
        if len(active) == 0:
            return c
        c_start = c.copy()
        for _ in range(iters):
            # Shrink step (lambda > 0)
            c1 = c.copy()
            for i in active:
                nbs = adj[i]
                if not nbs:
                    continue
                avg = c[nbs].mean(axis=0)
                c1[i] = c[i] + (lam * weights[i]) * (avg - c[i])
            # Inflate step (mu < 0) to preserve exact volume!
            c2 = c1.copy()
            for i in active:
                nbs = adj[i]
                if not nbs:
                    continue
                avg = c1[nbs].mean(axis=0)
                c2[i] = c1[i] + (mu * weights[i]) * (avg - c1[i])
            c = c2
        # Safety clamp max displacement from start of pass
        diff = c - c_start
        dist = np.linalg.norm(diff, axis=1)
        over = dist > max_disp
        if over.any():
            c[over] = c_start[over] + diff[over] * (max_disp / dist[over])[:, None]
        return c

    # Apply targeted Taubin smoothing by zone
    coords = taubin_pass(coords, w_smooth_arm, iters=18, lam=0.48, mu=-0.50, max_disp=0.0055)
    coords = taubin_pass(coords, w_smooth_hand, iters=6, lam=0.40, mu=-0.42, max_disp=0.0025)
    coords = taubin_pass(coords, w_smooth_leg, iters=14, lam=0.46, mu=-0.48, max_disp=0.0055)
    coords = taubin_pass(coords, w_smooth_neck, iters=10, lam=0.45, mu=-0.47, max_disp=0.0035)
    coords = taubin_pass(coords, w_smooth_face, iters=8, lam=0.38, mu=-0.40, max_disp=0.0020)
    coords = taubin_pass(coords, w_smooth_shoe, iters=8, lam=0.42, mu=-0.44, max_disp=0.0030)
    coords = taubin_pass(coords, w_smooth_hair, iters=6, lam=0.36, mu=-0.38, max_disp=0.0025)
    coords = taubin_pass(coords, w_smooth_dress, iters=5, lam=0.34, mu=-0.36, max_disp=0.0020)

    # Guarantee sk_protected vertices NEVER moved by even 1e-9
    coords[sk_protected] = orig_coords[sk_protected]

    # Write back to Basis and propagate delta cleanly to all shape keys
    total_disp = np.linalg.norm(coords - orig_coords, axis=1)
    moved = int((total_disp > 1e-5).sum())
    print(f"Smoothed verts: {moved} / {n_verts}, max_disp={total_disp.max():.5f}m, p99={np.percentile(total_disp,99):.5f}m")

    if has_sk:
        basis = mesh.shape_keys.key_blocks["Basis"]
        for i in range(n_verts):
            basis.data[i].co = coords[i]
        for kb in mesh.shape_keys.key_blocks:
            if kb.name == "Basis":
                continue
            k_new = coords + sk_deltas[kb.name]
            for i in range(n_verts):
                kb.data[i].co = k_new[i]
    for i in range(n_verts):
        mesh.vertices[i].co = coords[i]

    # Clear distorted Meshy custom split normals so smooth vertex normals shine cleanly!
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    if mesh.has_custom_normals:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
        print("Cleared distorted custom split normals.")
    for p in mesh.polygons:
        p.use_smooth = True
    mesh.update()

    # Check post-smooth right vs left knee symmetry
    for z0 in [0.20, 0.21, 0.22, 0.23]:
        z1 = z0 + 0.01
        r_xs = [coords[i, 0] for i in range(n_verts) if z0 <= coords[i, 2] < z1 and -0.11 < coords[i, 0] < -0.005 and -0.12 < coords[i, 1] < 0.02]
        l_xs = [coords[i, 0] for i in range(n_verts) if z0 <= coords[i, 2] < z1 and 0.005 < coords[i, 0] < 0.11 and -0.12 < coords[i, 1] < 0.02]
        r_min = min(r_xs) if r_xs else 0
        l_max = max(l_xs) if l_xs else 0
        print(f"POST Z=[{z0:.2f},{z1:.2f}]: R_outer={r_min:+.4f} vs L_outer={l_max:+.4f} (asym={abs(r_min)-abs(l_max):+.4f})")


bpy.ops.wm.open_mainfile(filepath=BLEND_IN)
body = bpy.data.objects["Airin_Body_Quad"]
apply_mesh_smoothing(body)
bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)

# Render Clay comparison shots in REST pose
scene = bpy.context.scene
arm = bpy.data.objects.get("Airin_Rig")
if arm:
    arm.data.pose_position = 'REST'
bpy.context.view_layer.update()

clay_mat = bpy.data.materials.new("DiagClayAfter")
clay_mat.use_nodes = True
bsdf = next(n for n in clay_mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
bsdf.inputs["Base Color"].default_value = (0.72, 0.72, 0.74, 1.0)
bsdf.inputs["Roughness"].default_value = 0.35
bsdf.inputs["Metallic"].default_value = 0.0

for o in bpy.data.objects:
    if o.type == "MESH" and not o.hide_render:
        o.data.materials.clear()
        o.data.materials.append(clay_mat)

cam_data = bpy.data.cameras.new("ClayCam")
cam_obj = bpy.data.objects.new("ClayCam", cam_data)
scene.collection.objects.link(cam_obj)
scene.camera = cam_obj
scene.render.resolution_x = 1024
scene.render.resolution_y = 1024
scene.render.film_transparent = False
scene.render.image_settings.file_format = 'PNG'

def aim(loc, tgt, lens=65):
    cam_data.lens = lens
    cam_obj.location = Vector(loc)
    cam_obj.rotation_euler = (Vector(tgt) - cam_obj.location).to_track_quat('-Z', 'Y').to_euler()

cx, cy = -0.0492, 0.0
views = [
    ("05_face_crown_clay_after", (cx, cy - 0.95, 0.72), (cx, cy, 0.72), 65),
    ("06_torso_arms_clay_after", (cx, cy - 0.95, 0.42), (cx, cy, 0.42), 65),
    ("07_legs_shoes_clay_after", (cx, cy - 0.95, 0.17), (cx, cy, 0.17), 65),
    ("08_back_hair_dress_clay_after", (cx, cy + 1.15, 0.48), (cx, cy, 0.48), 60),
    ("arm_L_close_clay_after", (0.18, -0.42, 0.46), (0.18, -0.04, 0.46), 80),
]
for nm, loc, tgt, lens in views:
    aim(loc, tgt, lens)
    scene.render.filepath = os.path.join(OUT_DIR, f"{nm}.png")
    bpy.ops.render.render(write_still=True)

print("STEP 2 CLAY CHECK DONE")
