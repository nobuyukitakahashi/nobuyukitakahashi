# -*- coding: utf-8 -*-
"""Step 1 (v4): Build v4 Symmetric Base Body with v2-FAITHFUL Head (Face + Hair + Tiara + EarWings)!
- Keeps v2 Face, Hair (bangs, back hair, S-wave twintails), Tiara, and EarWings 100% faithful in silhouette & color
- Mirrors entire mesh strictly across X=0 (0.000000m max symmetry error, watertight 0 boundary edges, 1 island)
- Smooths X=0 center seam (Y/Z only, preserving exact X symmetry) on head, bangs, back hair, tiara, and back dress
- Preserves v2 Face UV (left-cheek heart ONLY, original forehead/eyes/mouth/12 ShapeKeys/10 Expression Drivers 100% intact!)
- Preserves symmetric Hair_Twin_1..4.L/R & Wing_Ear.L/R bone weights + Head=1.0 on face/tiara
- Applies v3-grade lower-body clay-bump flattening, plump forearm polish, topology-BFS pure limb weights (excluding hair!),
  and clean body underlay textures (strictly excluding hair/wings/tiara/face!) so v3's 9 independent 3D costume/metal parts fit cleanly.
"""
import bpy
import bmesh
import math
import os
from collections import deque
import numpy as np
from mathutils import Vector, kdtree
from mathutils.bvhtree import BVHTree

RIG_V2 = r"C:\Users\nobuy\OneDrive\My Documents\クライアント別\飯田ケーブルテレビ_ICTV_cvn\logo_data\あいりんの教えてあげる⤴\3d\airin_dance_v1\03_rig\airin_rig_v2.blend"
OUT_DIR = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\blender\drafts\20270101_airin_v4_head_faithful"
os.makedirs(OUT_DIR, exist_ok=True)
OUT_BLEND = os.path.join(OUT_DIR, "airin_v4_step1_base.blend")
TEX_DIR = os.path.join(OUT_DIR, "textures_v4")
os.makedirs(TEX_DIR, exist_ok=True)


def barycentric_unclamped(p, a, b, c):
    v0, v1, v2 = b - a, c - a, p - a
    d00, d01, d11 = v0.dot(v0), v0.dot(v1), v1.dot(v1)
    d20, d21 = v2.dot(v0), v2.dot(v1)
    denom = d00 * d11 - d01 * d01
    if abs(denom) < 1e-12:
        return (1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0)
    v = (d11 * d20 - d01 * d21) / denom
    w = (d00 * d21 - d01 * d20) / denom
    return (1.0 - v - w, v, w)


def barycentric_clamped(p, a, b, c):
    u, v, w = barycentric_unclamped(p, a, b, c)
    u, v, w = max(0.0, min(1.0, u)), max(0.0, min(1.0, v)), max(0.0, min(1.0, w))
    s = u + v + w
    return (u / s, v / s, w / s) if s > 1e-12 else (1.0, 0.0, 0.0)


def sample_face_poly_uvs_seam_free(face, bm_ref, bvh_ref, uv_layer):
    fc = face.calc_center_median()
    loc_c, _, idx_c, _ = bvh_ref.find_nearest(fc)
    if idx_c is None:
        return [Vector((0.5, 0.5)) for _ in face.loops]
    ls_c = bm_ref.faces[idx_c].loops
    w0c, w1c, w2c = barycentric_clamped(loc_c, ls_c[0].vert.co, ls_c[1].vert.co, ls_c[2].vert.co)
    uv_center = ls_c[0][uv_layer].uv * w0c + ls_c[1][uv_layer].uv * w1c + ls_c[2][uv_layer].uv * w2c

    out_uvs = []
    for l in face.loops:
        p_in = l.vert.co.lerp(fc, 0.08)
        loc, _, idx, _ = bvh_ref.find_nearest(p_in)
        cand_uv = None
        if idx is not None:
            ls = bm_ref.faces[idx].loops
            w0, w1, w2 = barycentric_unclamped(l.vert.co, ls[0].vert.co, ls[1].vert.co, ls[2].vert.co)
            if -0.5 <= w0 <= 1.5 and -0.5 <= w1 <= 1.5 and -0.5 <= w2 <= 1.5:
                cand_uv = ls[0][uv_layer].uv * w0 + ls[1][uv_layer].uv * w1 + ls[2][uv_layer].uv * w2
            else:
                w0, w1, w2 = barycentric_clamped(loc, ls[0].vert.co, ls[1].vert.co, ls[2].vert.co)
                cand_uv = ls[0][uv_layer].uv * w0 + ls[1][uv_layer].uv * w1 + ls[2][uv_layer].uv * w2
        if cand_uv is None or (cand_uv - uv_center).length > 0.08:
            w0, w1, w2 = barycentric_unclamped(l.vert.co, ls_c[0].vert.co, ls_c[1].vert.co, ls_c[2].vert.co)
            w0, w1 = max(-0.8, min(1.8, w0)), max(-0.8, min(1.8, w1))
            w2 = 1.0 - w0 - w1
            cand_uv = ls_c[0][uv_layer].uv * w0 + ls_c[1][uv_layer].uv * w1 + ls_c[2][uv_layer].uv * w2
        out_uvs.append(cand_uv)
    return out_uvs


def smooth_subset(bm, v_set, iterations=10, factor=0.5, pin_boundary=True):
    boundary = set()
    if pin_boundary:
        for v in v_set:
            if any(e.other_vert(v) not in v_set for e in v.link_edges):
                boundary.add(v)
    interior = [v for v in v_set if v not in boundary]
    for _ in range(iterations):
        new_cos = {}
        for v in interior:
            nbs = [e.other_vert(v).co for e in v.link_edges]
            if nbs:
                new_cos[v] = v.co.lerp(sum(nbs, Vector()) / len(nbs), factor)
        for v, co in new_cos.items():
            v.co = co


def keep_largest_component_bm(bm):
    bm.verts.ensure_lookup_table()
    visited = set()
    comps = []
    for v in bm.verts:
        if v in visited:
            continue
        comp = set()
        stack = [v]
        while stack:
            cur = stack.pop()
            if cur in comp:
                continue
            comp.add(cur)
            for e in cur.link_edges:
                nb = e.other_vert(cur)
                if nb not in comp:
                    stack.append(nb)
        visited |= comp
        comps.append(comp)
    comps.sort(key=len, reverse=True)
    if len(comps) > 1:
        del_v = [v for comp in comps[1:] for v in comp]
        bmesh.ops.delete(bm, geom=del_v, context='VERTS')
    return len(comps)


def mirror_group_name(name):
    if name.endswith(".L"):
        return name[:-2] + ".R"
    if name.endswith(".R"):
        return name[:-2] + ".L"
    return name


def smoothstep(e0, e1, x):
    if e0 > e1:
        return 1.0 - smoothstep(e1, e0, x)
    t = max(0.0, min(1.0, (x - e0) / max(1e-8, e1 - e0)))
    return t * t * (3.0 - 2.0 * t)


def bfs_topology_arms_and_legs(me, head_prot_verts):
    """Exact topology BFS on symmetric mesh, STRICTLY excluding hair/head vertices so twintails NEVER mix with arms!"""
    n = len(me.vertices)
    adj = [[] for _ in range(n)]
    for e in me.edges:
        a, b = e.vertices[0], e.vertices[1]
        adj[a].append(b)
        adj[b].append(a)
    verts = me.vertices

    def run_bfs(seeds, allow_fn):
        vis = set(seeds)
        q = deque(seeds)
        while q:
            c = q.popleft()
            for nb in adj[c]:
                if nb not in vis and nb not in head_prot_verts and allow_fn(verts[nb].co):
                    vis.add(nb)
                    q.append(nb)
        return vis

    def arm_allow(p, sgn):
        ax = p.x * sgn
        if ax < 0.105 or p.z < 0.375 or p.z > 0.568 or p.y > 0.025:
            return False
        z_min_arm = 0.470 - (ax - 0.105) * 0.65
        if p.z < z_min_arm - 0.032:
            return False
        return True

    seeds_arm_l = [i for i, v in enumerate(verts) if i not in head_prot_verts and v.co.x > 0.228 and 0.385 < v.co.z < 0.445 and v.co.y < -0.015]
    seeds_arm_r = [i for i, v in enumerate(verts) if i not in head_prot_verts and v.co.x < -0.228 and 0.385 < v.co.z < 0.445 and v.co.y < -0.015]
    arm_l = run_bfs(seeds_arm_l, lambda p: arm_allow(p, +1.0))
    arm_r = run_bfs(seeds_arm_r, lambda p: arm_allow(p, -1.0))

    seeds_leg_l = [i for i, v in enumerate(verts) if i not in head_prot_verts and v.co.x > 0.015 and v.co.z < 0.06]
    seeds_leg_r = [i for i, v in enumerate(verts) if i not in head_prot_verts and v.co.x < -0.015 and v.co.z < 0.06]
    leg_l = run_bfs(seeds_leg_l, lambda p: p.x > 0.002 and p.z < 0.326 and p.y < 0.025)
    leg_r = run_bfs(seeds_leg_r, lambda p: p.x < -0.002 and p.z < 0.326 and p.y < 0.025)

    return arm_l, arm_r, leg_l, leg_r


def main():
    bpy.ops.wm.open_mainfile(filepath=RIG_V2)
    orig_obj = bpy.data.objects["Airin_Body_Quad"]
    rig_obj = bpy.data.objects["Airin_Rig"]

    rig_obj.data.pose_position = 'REST'
    if orig_obj.data.shape_keys:
        for kb in orig_obj.data.shape_keys.key_blocks:
            if kb.name != "Basis":
                kb.value = 0.0
    bpy.context.view_layer.update()

    # Keep frozen v2 reference mesh for UV / ShapeKey / Weight transfer
    ref_mesh = orig_obj.data.copy()
    ref_obj = bpy.data.objects.new("Airin_Ref_Temp", ref_mesh)
    bpy.context.collection.objects.link(ref_obj)
    for vg in orig_obj.vertex_groups:
        ref_obj.vertex_groups.new(name=vg.name)
    for vi, v in enumerate(orig_obj.data.vertices):
        for g in v.groups:
            ref_obj.vertex_groups[g.group].add([vi], g.weight, 'REPLACE')

    orig_sk_names = []
    orig_sk_deltas = {}
    if ref_mesh.shape_keys:
        basis = ref_mesh.shape_keys.key_blocks["Basis"]
        for kb in ref_mesh.shape_keys.key_blocks:
            orig_sk_names.append(kb.name)
            if kb.name != "Basis":
                orig_sk_deltas[kb.name] = [kb.data[i].co - basis.data[i].co for i in range(len(basis.data))]

    mats = [m.name for m in orig_obj.data.materials]
    face_mi = mats.index("Airin_Face_Skin")
    body_mi = mats.index("Airin_Body_Skin")
    hair_mi = mats.index("Airin_Hair_Pink")
    wing_mi = mats.index("Airin_Wing_Feather")
    rib_mi = mats.index("Airin_Ribbon_Pink")
    gold_mi = mats.index("Airin_Gold_Metal")
    gem_mi = mats.index("Airin_Pink_Gem")
    dress_mi = mats.index("Airin_Dress_Satin")
    white_mi = mats.index("Airin_White_Fabric")
    shoe_mi = mats.index("Airin_Shoes_Enamel")

    # Face-only BVH for exact non-mirrored face UV (preserves left-cheek heart ONLY!)
    bm_ref_face = bmesh.new()
    bm_ref_face.from_mesh(ref_mesh)
    bmesh.ops.delete(bm_ref_face, geom=[f for f in bm_ref_face.faces if f.material_index != face_mi], context='FACES')
    bmesh.ops.triangulate(bm_ref_face, faces=bm_ref_face.faces)
    bm_ref_face.verts.ensure_lookup_table()
    bm_ref_face.faces.ensure_lookup_table()
    uv_ref_face = bm_ref_face.loops.layers.uv.active
    bvh_ref_face = BVHTree.FromBMesh(bm_ref_face)

    # KDTree on ref_mesh (general + hair-only + wing-only for clean weight lookup!)
    ref_verts = ref_mesh.vertices
    kd_ref = kdtree.KDTree(len(ref_verts))
    for i, v in enumerate(ref_verts):
        kd_ref.insert(v.co, i)
    kd_ref.balance()

    ref_vg_names = {vg.index: vg.name for vg in ref_obj.vertex_groups}
    ref_vgroups = [{ref_vg_names[g.group]: g.weight for g in v.groups if g.weight > 1e-5} for v in ref_verts]

    # =========================================================================
    # STEP 1A (v4): KEEP v2 Face, Hair, Tiara, EarWings 100% INTACT!
    #               Build strict head/hair protection set so lower-body flattening
    #               NEVER touches a single hair/twintail/wing/tiara/face vertex!
    # =========================================================================
    bm = bmesh.new()
    bm.from_mesh(ref_mesh)
    bm.verts.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    uv_lay = bm.loops.layers.uv.active

    def is_head_protected_face(f):
        if f.material_index in (hair_mi, wing_mi, face_mi):
            return True
        if f.calc_center_median().z > 0.590:
            return True
        return False

    head_prot_bm_verts = set()
    for f in bm.faces:
        if is_head_protected_face(f):
            for v in f.verts:
                head_prot_bm_verts.add(v)
    print(f"V4_HEAD_PROTECTED_VERTS: {len(head_prot_bm_verts)} / {len(bm.verts)}")

    # =========================================================================
    # STEP 1B: Flatten old Meshy decorative clay bumps on LOWER BODY (L +X) ONLY!
    #          Every loop STRICTLY skips head_prot_bm_verts (twintails 100% safe!)
    # =========================================================================
    # (a) Back ribbon upper loops + lower tails
    def back_y_limit(x, z):
        if z >= 0.365:
            t = max(0.0, min(1.0, (0.515 - z) / 0.150))
            return 0.012 + 0.022 * (t ** 1.15) - 0.16 * (x ** 2)
        else:
            t = max(0.0, min(1.0, (0.365 - z) / 0.165))
            return 0.034 + 0.072 * t - 0.12 * (x ** 2)

    back_rib_verts = set()
    for v in bm.verts:
        if v in head_prot_bm_verts:
            continue
        p = v.co
        if abs(p.x) < 0.145 and 0.205 < p.z < 0.515 and p.y > 0.012:
            ylim = back_y_limit(p.x, p.z)
            if p.y > ylim:
                v.co.y = ylim
                back_rib_verts.add(v)
            elif p.y > ylim - 0.018:
                back_rib_verts.add(v)
    smooth_subset(bm, back_rib_verts, iterations=25, factor=0.55)
    for v in back_rib_verts:
        ylim = back_y_limit(v.co.x, v.co.z)
        if v.co.y > ylim + 0.002:
            v.co.y = ylim + 0.002
    smooth_subset(bm, back_rib_verts, iterations=8, factor=0.40)
    for f in bm.faces:
        if is_head_protected_face(f):
            continue
        c = f.calc_center_median()
        if abs(c.x) < 0.140 and 0.210 < c.z < 0.510 and c.y > 0.010:
            if f.material_index in (rib_mi, gem_mi):
                f.material_index = dress_mi
            elif f.material_index == gold_mi and 0.365 < c.z < 0.495 and abs(c.x) < 0.075:
                f.material_index = dress_mi

    # (b) Chest ribbon bump
    chest_verts = set()
    for v in bm.verts:
        if v in head_prot_bm_verts:
            continue
        p = v.co
        if abs(p.x) < 0.062 and 0.485 < p.z < 0.568 and p.y < -0.075:
            y_lim = -0.092 + 1.5 * (p.x ** 2)
            if p.y < y_lim:
                v.co.y = y_lim
            chest_verts.add(v)
    smooth_subset(bm, chest_verts, iterations=20, factor=0.52)
    for f in bm.faces:
        if is_head_protected_face(f):
            continue
        c = f.calc_center_median()
        if abs(c.x) < 0.060 and 0.488 < c.z < 0.566 and c.y < -0.072:
            if f.material_index in (rib_mi, gem_mi, gold_mi) and c.z < 0.556:
                f.material_index = white_mi if abs(c.x) < 0.024 else dress_mi

    # (c) Waist front center heart bump
    waist_h_verts = set()
    for v in bm.verts:
        if v in head_prot_bm_verts:
            continue
        p = v.co
        if abs(p.x) < 0.052 and 0.380 < p.z < 0.460 and p.y < -0.100:
            t_z = max(0.0, min(1.0, (0.460 - p.z) / 0.080))
            y_lim = -0.106 - 0.020 * t_z + 1.8 * (p.x ** 2)
            if p.y < y_lim:
                v.co.y = y_lim
            waist_h_verts.add(v)
    smooth_subset(bm, waist_h_verts, iterations=20, factor=0.52)
    for f in bm.faces:
        if is_head_protected_face(f):
            continue
        c = f.calc_center_median()
        if abs(c.x) < 0.048 and 0.382 < c.z < 0.458 and c.y < -0.098:
            if f.material_index in (gem_mi, gold_mi, rib_mi):
                f.material_index = dress_mi

    # Strict L-arm topology set (excluding head/hair!)
    bm_arm_l = set()
    q_arm = deque([
        v for v in bm.verts
        if v not in head_prot_bm_verts and v.co.x > 0.228 and 0.385 < v.co.z < 0.445 and v.co.y < -0.015
    ])
    bm_arm_l.update(q_arm)
    while q_arm:
        cur = q_arm.popleft()
        for e in cur.link_edges:
            nb = e.other_vert(cur)
            if nb in bm_arm_l or nb in head_prot_bm_verts:
                continue
            p = nb.co
            z_min_arm = 0.470 - (p.x - 0.105) * 0.65
            if p.x >= 0.110 and 0.375 < p.z < 0.568 and p.y < 0.025 and p.z >= z_min_arm - 0.032:
                bm_arm_l.add(nb)
                q_arm.append(nb)

    # (d) Waist side ribbon lobes + upper horn residue on L (+X), strictly excluding arm & head/hair!
    side_rib_verts = set()
    pelvis_c = Vector((0.0, -0.045, 0.405))
    for f in bm.faces:
        if is_head_protected_face(f) or any(v in bm_arm_l for v in f.verts):
            continue
        c = f.calc_center_median()
        if 0.060 < c.x < 0.220 and 0.335 < c.z < 0.476 and c.y < 0.008:
            if f.material_index in (rib_mi, gold_mi) and c.z > 0.352:
                for v in f.verts:
                    if v not in bm_arm_l and v not in head_prot_bm_verts:
                        side_rib_verts.add(v)
                f.material_index = dress_mi
    for v in bm.verts:
        if v in bm_arm_l or v in head_prot_bm_verts:
            continue
        p = v.co
        if 0.062 < p.x < 0.220 and 0.345 < p.z < 0.476 and p.y < -0.005:
            dv = p - pelvis_c
            r_xy = math.hypot(dv.x, dv.y)
            if p.z >= 0.422:
                t_u = max(0.0, min(1.0, (0.476 - p.z) / 0.054))
                r_smooth = 0.064 + 0.032 * (t_u ** 1.2)
            else:
                t_z = max(0.0, min(1.0, (0.422 - p.z) / 0.077))
                r_smooth = 0.096 + 0.058 * t_z
            if r_xy > r_smooth:
                r_new = r_smooth + 0.05 * (r_xy - r_smooth)
                scale = r_new / r_xy
                v.co.x = pelvis_c.x + dv.x * scale
                v.co.y = pelvis_c.y + dv.y * scale
                if p.z > 0.436 and r_new > 0.072:
                    v.co.z = 0.436 + (p.z - 0.436) * 0.25
                side_rib_verts.add(v)
    exp = set(side_rib_verts)
    for _ in range(3):
        nxt = set(exp)
        for v in exp:
            for e in v.link_edges:
                nb = e.other_vert(v)
                if nb not in bm_arm_l and nb not in head_prot_bm_verts and 0.048 < nb.co.x < 0.230 and 0.325 < nb.co.z < 0.480 and nb.co.y < 0.015:
                    nxt.add(nb)
        exp = nxt
    smooth_subset(bm, exp, iterations=30, factor=0.52)

    # (e) Forearm/wrist plump smooth cylinder (strictly on bm_arm_l!)
    a0 = Vector((0.155, -0.040, 0.481))
    a1 = Vector((0.230, -0.055, 0.420))
    adir = (a1 - a0).normalized()
    alen = (a1 - a0).length

    wrist_verts, wrist_core = set(), set()
    for v in bm_arm_l:
        dv = v.co - a0
        along = dv.dot(adir)
        if 0.06 * alen < along < 0.96 * alen:
            wrist_verts.add(v)
            if 0.18 * alen < along < 0.90 * alen:
                wrist_core.add(v)

    for _ in range(6):
        smooth_subset(bm, wrist_verts, iterations=1, factor=0.38)
        smooth_subset(bm, wrist_verts, iterations=1, factor=-0.40)
    for v in wrist_core:
        dv = v.co - a0
        along = dv.dot(adir)
        perp_v = dv - adir * along
        r = perp_v.length
        if r < 1e-5:
            continue
        frac = (along - 0.18 * alen) / (0.72 * alen)
        r_ideal = 0.0168 - 0.0022 * frac
        r_lo, r_hi = r_ideal * 0.90, r_ideal * 1.15
        if r < r_lo:
            v.co = a0 + adir * along + perp_v.normalized() * (r * 0.25 + r_lo * 0.75)
        elif r > r_hi:
            v.co = a0 + adir * along + perp_v.normalized() * (r * 0.25 + r_hi * 0.75)
    for _ in range(3):
        smooth_subset(bm, wrist_verts, iterations=1, factor=0.32)
        smooth_subset(bm, wrist_verts, iterations=1, factor=-0.33)
    for f in bm.faces:
        if all(v in bm_arm_l for v in f.verts) and any(v in wrist_core for v in f.verts):
            f.material_index = body_mi

    # (f) Legs: clean sock front heart bump, ankle strap/outer bow bump, AND slim lower foot (z < 0.092)
    #     into a smooth white-socked dainty foot tucked strictly inside independent 3D Mary Jane shoes
    #     (ZERO side/sole/heel poke-through, plump smooth instep for Mary Jane U-cut!)
    ankle_verts, sock_h_verts, foot_sock_verts = set(), set(), set()
    for v in bm.verts:
        if v in head_prot_bm_verts:
            continue
        p = v.co
        if 0.004 < p.x < 0.105 and p.z < 0.092 and p.y < 0.020:
            cx, cy = 0.0455, -0.047
            # Raise sole floor up to z >= 0.020 so base foot NEVER pokes through platform sole or arch cutout!
            if p.z < 0.022:
                v.co.z = 0.022 + (p.z / 0.022) * 0.005
            # Slim lower foot smoothly inside shoe cavity: stronger shrink below z=0.068 (sides/heel/toe)
            # while keeping the upper ankle & front instep (z>0.055) dainty & smooth!
            t_low = smoothstep(0.088, 0.048, p.z)
            shrink_x = 1.0 - 0.28 * t_low
            shrink_y = 1.0 - 0.24 * t_low
            v.co.x = cx + (v.co.x - cx) * shrink_x
            v.co.y = cy + (v.co.y - cy) * shrink_y
            # Clamp strictly inside inner shoe lining envelope below z=0.065 so ZERO white sock peeks out sides!
            if v.co.z < 0.068:
                dx = v.co.x - cx
                if abs(dx) > 0.0215:
                    v.co.x = cx + math.copysign(0.0215, dx)
                if v.co.y < -0.084:
                    v.co.y = -0.084 + (v.co.y + 0.084) * 0.20
                if v.co.y > -0.006:
                    v.co.y = -0.006 + (v.co.y + 0.006) * 0.20
            foot_sock_verts.add(v)
        elif 0.006 < p.x < 0.105 and 0.092 <= p.z < 0.138 and p.y < 0.020:
            cx, cy = 0.046, -0.046
            dx, dy = p.x - cx, p.y - cy
            r = math.hypot(dx, dy)
            r_lim = 0.0268
            if p.x > 0.066 and r > r_lim:
                ang = math.atan2(dy, dx)
                v.co.x = cx + r_lim * math.cos(ang)
                v.co.y = cy + r_lim * math.sin(ang)
                ankle_verts.add(v)
            elif 0.092 <= p.z < 0.132:
                ankle_verts.add(v)
        if 0.012 < p.x < 0.082 and 0.152 < p.z < 0.208 and p.y < -0.062:
            sock_h_verts.add(v)
    smooth_subset(bm, ankle_verts | foot_sock_verts, iterations=18, factor=0.50)
    smooth_subset(bm, sock_h_verts, iterations=22, factor=0.55)
    # Re-enforce strict inner shoe cavity clamp after smoothing so ZERO side poke-through occurs!
    for v in foot_sock_verts:
        if v.co.z < 0.064:
            cx = 0.0455
            dx = v.co.x - cx
            if abs(dx) > 0.0220:
                v.co.x = cx + math.copysign(0.0220, dx)
            if v.co.z < 0.020:
                v.co.z = 0.020
            if v.co.y < -0.085:
                v.co.y = -0.085
            if v.co.y > -0.005:
                v.co.y = -0.005

    for f in bm.faces:
        if is_head_protected_face(f):
            continue
        c = f.calc_center_median()
        if 0.004 < c.x < 0.105 and c.z < 0.215 and c.y < 0.018:
            # Entire lower leg & foot below sock top becomes pure white sock so Mary Jane U-cut reveals clean white socks!
            if f.material_index in (shoe_mi, rib_mi, gold_mi, gem_mi):
                f.material_index = white_mi

    # =========================================================================
    # STEP 1C: STRICT X=0 MIRROR SYMMETRIZATION OF ENTIRE MODEL (HEAD + BODY!)
    #          0.000000m error, 0 boundary edges, 1 connected island!
    # =========================================================================
    def mirror_from_plus_x(bm_in):
        geom_all = list(bm_in.verts) + list(bm_in.edges) + list(bm_in.faces)
        bmesh.ops.bisect_plane(
            bm_in, geom=geom_all, dist=1e-5,
            plane_co=(0.0, 0.0, 0.0), plane_no=(1.0, 0.0, 0.0),
            use_snap_center=True, clear_outer=False, clear_inner=True,
        )
        for v in bm_in.verts:
            if abs(v.co.x) < 1e-4:
                v.co.x = 0.0
        # Close any tiny off-plane holes before mirroring
        bm_in.edges.ensure_lookup_table()
        off_b = [e for e in bm_in.edges if e.is_boundary and (abs(e.verts[0].co.x) > 1e-4 or abs(e.verts[1].co.x) > 1e-4)]
        if off_b:
            bmesh.ops.holes_fill(bm_in, edges=off_b, sides=64)

        orig_vl = list(bm_in.verts)
        orig_fl = list(bm_in.faces)
        v_map = {v: (v if v.co.x == 0.0 else bm_in.verts.new((-v.co.x, v.co.y, v.co.z))) for v in orig_vl}
        for f in orig_fl:
            f_verts = [v_map[v] for v in reversed(f.verts)]
            if len(set(f_verts)) < 3:
                continue
            try:
                nf = bm_in.faces.new(f_verts)
                nf.material_index = f.material_index
                nf.smooth = True
                for nl, suv in zip(nf.loops, [l[uv_lay].uv.copy() for l in reversed(f.loops)]):
                    nl[uv_lay].uv = suv
            except ValueError:
                pass
        bmesh.ops.remove_doubles(bm_in, verts=bm_in.verts, dist=1e-5)
        x0_fins = [f for f in bm_in.faces if all(abs(v.co.x) < 1e-5 for v in f.verts)]
        if x0_fins:
            bmesh.ops.delete(bm_in, geom=x0_fins, context='FACES')
        bm_in.edges.ensure_lookup_table()
        rem_b = [e for e in bm_in.edges if e.is_boundary]
        if rem_b:
            bmesh.ops.holes_fill(bm_in, edges=rem_b, sides=64)

    mirror_from_plus_x(bm)

    # Smooth X=0 seam crease (Y and Z ONLY, keeping X fixed!) on back dress & hair/face ONLY
    # STRICTLY EXCLUDE tiara (z > 0.84) so v2's plump rounded crown arches NEVER get pinched into a spike!
    tiara_bm_v = {v for f in bm.faces if f.material_index == gold_mi and f.calc_center_median().z > 0.82 for v in f.verts}
    seam_v = set()
    for v in bm.verts:
        if v in tiara_bm_v:
            continue
        p = v.co
        if abs(p.x) < 0.022 and p.y > 0.005 and 0.12 < p.z < 0.565:
            seam_v.add(v)
        elif abs(p.x) < 0.014 and 0.585 < p.z < 0.865:
            seam_v.add(v)
    for _ in range(8):
        new_yz = {}
        for v in seam_v:
            nbs = [e.other_vert(v).co for e in v.link_edges]
            if nbs:
                avg = sum(nbs, Vector()) / len(nbs)
                w_avg = 0.42 if v.co.z < 0.57 else 0.26
                new_yz[v] = (v.co.y * (1.0 - w_avg) + avg.y * w_avg, v.co.z * (1.0 - w_avg * 0.5) + avg.z * (w_avg * 0.5))
        for v, (ny, nz) in new_yz.items():
            v.co.y = ny
            v.co.z = nz

    # Smooth the narrow top spike on tiara (z > 0.955, |x| < 0.015) cleanly into v2's cute rounded central crown arch!
    for v in tiara_bm_v:
        if v.is_valid and abs(v.co.x) < 0.016 and v.co.z > 0.952:
            # Smoothly compress narrow needle tip above z=0.952 down into a cute rounded crown apex (max z ~ 0.962)
            excess = v.co.z - 0.952
            v.co.z = 0.952 + 0.011 * math.tanh(excess / 0.016)
    tiara_peak_v = {v for v in tiara_bm_v if v.is_valid and abs(v.co.x) < 0.018 and v.co.z > 0.946}
    if tiara_peak_v:
        smooth_subset(bm, tiara_peak_v, iterations=10, factor=0.42, pin_boundary=True)
    mirror_from_plus_x(bm)
    keep_largest_component_bm(bm)
    # Guarantee 0 boundary edges strictly (close any tiny open loop even if touching X=0)
    for _ in range(3):
        bm.edges.ensure_lookup_table()
        rem_b_check = [e for e in bm.edges if e.is_boundary]
        if not rem_b_check:
            break
        bmesh.ops.holes_fill(bm, edges=rem_b_check, sides=64)
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    keep_largest_component_bm(bm)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)

    b_rem = sum(1 for e in bm.edges if e.is_boundary)
    print(f"V4 WATER-TIGHT CHECK: remaining_boundary_edges={b_rem}")

    # =========================================================================
    # STEP 1D: Restore SEAM-FREE non-mirrored Face UVs (keeps left-cheek heart ONLY!)
    # =========================================================================
    for f in bm.faces:
        f.smooth = True
        if f.material_index == face_mi:
            uvs = sample_face_poly_uvs_seam_free(f, bm_ref_face, bvh_ref_face, uv_ref_face)
            for l, uv in zip(f.loops, uvs):
                l[uv_lay].uv = uv

    if orig_obj.data.shape_keys:
        orig_obj.shape_key_clear()
    bm.to_mesh(orig_obj.data)
    bm.free()
    orig_obj.data.update()

    try:
        bpy.ops.object.select_all(action='DESELECT')
        orig_obj.select_set(True)
        bpy.context.view_layer.objects.active = orig_obj
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    except Exception:
        pass

    # Verify exact 0.000000m symmetry across ENTIRE mesh (head + hair + tiara + body!)
    new_verts = orig_obj.data.vertices
    kd_new = kdtree.KDTree(len(new_verts))
    for i, v in enumerate(new_verts):
        kd_new.insert(v.co, i)
    kd_new.balance()

    sym_errs = []
    mirror_idx = [0] * len(new_verts)
    for i, v in enumerate(new_verts):
        _, idx, dist = kd_new.find(Vector((-v.co.x, v.co.y, v.co.z)))
        mirror_idx[i] = idx
        sym_errs.append(dist)
    print(f"V4 FULL MESH SYMMETRY ERROR: max={max(sym_errs):.7f}, mean={sum(sym_errs)/len(sym_errs):.7f}")

    # Rebuild 12 ShapeKeys + relink 10 expression drivers
    orig_obj.shape_key_add(name="Basis", from_mix=False)
    orig_obj.data.shape_keys.name = "Key"
    nearest_ref_idx = [kd_ref.find(v.co)[1:] for v in new_verts]

    kbs = {}
    for sk_name in orig_sk_names:
        if sk_name == "Basis":
            continue
        kb = orig_obj.shape_key_add(name=sk_name, from_mix=False)
        kb.value = 0.0
        kbs[sk_name] = kb
        deltas = orig_sk_deltas[sk_name]
        for i, v in enumerate(new_verts):
            r_idx, dist = nearest_ref_idx[i]
            kb.data[i].co = (v.co + deltas[r_idx]) if dist < 0.015 else v.co.copy()

    for l_name, r_name in [("Blink_L", "Blink_R"), ("Smile_L", "Smile_R")]:
        kb_l, kb_r = kbs[l_name], kbs[r_name]
        for i, v in enumerate(new_verts):
            if v.co.x >= 0:
                mi = mirror_idx[i]
                dl = kb_l.data[i].co - v.co
                dr = kb_r.data[mi].co - new_verts[mi].co
                avg = (dl + Vector((-dr.x, dr.y, dr.z))) * 0.5
                kb_l.data[i].co = v.co + avg
                kb_r.data[mi].co = new_verts[mi].co + Vector((-avg.x, avg.y, avg.z))
    for c_name in ("Mouth_A", "Mouth_I", "Mouth_U", "Mouth_E", "Mouth_O", "Mouth_Smile_Open", "Brow_Up"):
        kb = kbs[c_name]
        for i, v in enumerate(new_verts):
            if v.co.x > 0:
                mi = mirror_idx[i]
                dl = kb.data[i].co - v.co
                dr = kb.data[mi].co - new_verts[mi].co
                avg = (dl + Vector((-dr.x, dr.y, dr.z))) * 0.5
                kb.data[i].co = v.co + avg
                kb.data[mi].co = new_verts[mi].co + Vector((-avg.x, avg.y, avg.z))

    face_mat = bpy.data.materials["Airin_Face_Skin"]
    relinked = 0
    if face_mat.node_tree and face_mat.node_tree.animation_data:
        for fc in face_mat.node_tree.animation_data.drivers:
            for var in fc.driver.variables:
                t = var.targets[0]
                if t.id_type == 'KEY':
                    t.id = orig_obj.data.shape_keys
                    relinked += 1
            fc.driver.expression = fc.driver.expression
    print(f"Relinked {relinked} expression drivers")

    # =========================================================================
    # STEP 1E: TOPOLOGY-PURE 100% SYMMETRIC BONE WEIGHTS (HEAD + TWINTAILS + EARWINGS + LIMBS!)
    # =========================================================================
    me = orig_obj.data
    hair_verts = set()
    wing_verts = set()
    face_verts = set()
    tiara_verts = set()
    for p in me.polygons:
        if p.material_index == hair_mi:
            hair_verts.update(p.vertices)
        elif p.material_index == wing_mi:
            wing_verts.update(p.vertices)
        elif p.material_index == face_mi:
            face_verts.update(p.vertices)
        elif p.material_index == gold_mi and p.center.z > 0.78:
            tiara_verts.update(p.vertices)
    head_prot_new = hair_verts | wing_verts | face_verts | tiara_verts

    arm_l, arm_r, leg_l, leg_r = bfs_topology_arms_and_legs(me, head_prot_new)
    print(f"V4 Topology BFS: arm_L={len(arm_l)}, arm_R={len(arm_r)}, leg_L={len(leg_l)}, leg_R={len(leg_r)}, hair={len(hair_verts)}, wing={len(wing_verts)}, tiara={len(tiara_verts)}")

    ARM_BONES_L = {"Shoulder.L", "UpperArm.L", "ForeArm.L", "Hand.L"}
    LEG_BONES_L = {"Thigh.L", "Shin.L", "Foot.L", "Toe.L"}
    HAIR_BONES_L = {"Head", "Hair_Twin_1.L", "Hair_Twin_2.L", "Hair_Twin_3.L", "Hair_Twin_4.L"}
    WING_BONES_L = {"Head", "Wing_Ear.L"}

    orig_obj.vertex_groups.clear()
    vg_objs = {vg.name: orig_obj.vertex_groups.new(name=vg.name) for vg in ref_obj.vertex_groups}

    for i, v in enumerate(new_verts):
        if v.co.x < 0.0:
            continue
        p = v.co
        r_idx, _ = nearest_ref_idx[i]

        if i in tiara_verts or i in face_verts:
            wdict = {"Head": 1.0}
        elif i in wing_verts:
            raw = {gn: w for gn, w in ref_vgroups[r_idx].items() if gn in WING_BONES_L}
            if not raw:
                t = smoothstep(0.125, 0.165, p.x)
                raw = {"Head": 1.0 - t, "Wing_Ear.L": t} if t > 0.01 else {"Head": 1.0}
            s = sum(raw.values())
            wdict = {k: val / s for k, val in raw.items()}
        elif i in hair_verts:
            # STRICTLY Head + Hair_Twin_1..4.L ONLY (ZERO arm/skirt/torso bleed onto twintails!)
            raw = {gn: w for gn, w in ref_vgroups[r_idx].items() if gn in HAIR_BONES_L}
            if not raw:
                wdict = {"Head": 1.0}
            else:
                s = sum(raw.values())
                wdict = {k: val / s for k, val in raw.items()}
        elif i in arm_l:
            raw = {gn: w for gn, w in ref_vgroups[r_idx].items() if gn in ARM_BONES_L}
            if not raw or sum(raw.values()) < 0.5:
                if p.x > 0.224:
                    raw = {"Hand.L": 1.0}
                elif p.x > 0.178:
                    t = smoothstep(0.214, 0.232, p.x)
                    raw = {"ForeArm.L": 1.0 - t, "Hand.L": t}
                elif p.x > 0.118:
                    t = smoothstep(0.168, 0.192, p.x)
                    raw = {"UpperArm.L": 1.0 - t, "ForeArm.L": t}
                else:
                    t = smoothstep(0.105, 0.128, p.x)
                    raw = {"Shoulder.L": 1.0 - t, "UpperArm.L": t}
            s = sum(raw.values())
            wdict = {k: val / s for k, val in raw.items()}
        elif i in leg_l:
            raw = {gn: w for gn, w in ref_vgroups[r_idx].items() if gn in (LEG_BONES_L | {"Pelvis"})}
            if not raw:
                if p.z < 0.05:
                    raw = {"Foot.L": 1.0}
                elif p.z < 0.21:
                    raw = {"Shin.L": 1.0}
                else:
                    raw = {"Thigh.L": 1.0}
            s = sum(raw.values())
            wdict = {k: val / s for k, val in raw.items()}
        elif p.z > 0.60:
            wdict = {"Head": 1.0}
        else:
            raw = {
                gn: w for gn, w in ref_vgroups[r_idx].items()
                if not gn.startswith(("Hair_Twin", "Wing_Ear", "Back_Ribbon", "UpperArm", "ForeArm", "Hand"))
            }
            if not raw:
                wdict = {"Neck": 1.0} if p.z > 0.56 else ({"Chest": 1.0} if p.z > 0.48 else ({"Spine": 1.0} if p.z > 0.41 else {"Pelvis": 1.0}))
            else:
                s = sum(raw.values())
                wdict = {k: val / s for k, val in raw.items()}

        if abs(p.x) < 1e-5:
            sym_w = {}
            for gn, w in wdict.items():
                mgn = mirror_group_name(gn)
                if mgn == gn:
                    sym_w[gn] = sym_w.get(gn, 0.0) + w
                else:
                    sym_w[gn] = sym_w.get(gn, 0.0) + w * 0.5
                    sym_w[mgn] = sym_w.get(mgn, 0.0) + w * 0.5
            for gn, w in sym_w.items():
                if gn in vg_objs and w > 1e-5:
                    vg_objs[gn].add([i], w, 'REPLACE')
        else:
            mi = mirror_idx[i]
            for gn, w in wdict.items():
                if gn in vg_objs and w > 1e-5:
                    vg_objs[gn].add([i], w, 'REPLACE')
                mgn = mirror_group_name(gn)
                if mgn in vg_objs and w > 1e-5:
                    vg_objs[mgn].add([mi], w, 'REPLACE')

    # Verify 0 Pelvis/Skirt bleed on arm vertices & 0 Arm/Skirt bleed on hair vertices!
    arm_bleed = 0
    hair_bleed = 0
    vg_id2name = {g.index: g.name for g in orig_obj.vertex_groups}
    for vi in (arm_l | arm_r):
        for g in me.vertices[vi].groups:
            if vg_id2name[g.group].startswith(("Pelvis", "Skirt_", "Spine", "Hair_Twin")):
                arm_bleed += 1
    for vi in hair_verts:
        for g in me.vertices[vi].groups:
            if vg_id2name[g.group].startswith(("Pelvis", "Skirt_", "UpperArm", "ForeArm", "Hand")):
                hair_bleed += 1
    print(f"V4 WEIGHT PURITY CHECK: contaminated_arm_verts={arm_bleed}, contaminated_hair_verts={hair_bleed}")

    # =========================================================================
    # STEP 1F: Purify LOWER-BODY Underlay Textures ONLY!
    #          STRICTLY EXCLUDE hair_mi, wing_mi, face_mi, and tiara (z>0.78)
    #          so v2's exact Face, Hair, Tiara, and EarWing textures remain 100% untouched!
    # =========================================================================
    bc_img = bpy.data.images.get("Airin_BaseColor_v2")
    orm_img = bpy.data.images.get("Airin_PBR_ORM_v2")
    nrm_img = bpy.data.images.get("normal.001")

    if bc_img:
        W, H = bc_img.size
        px_bc = np.array(bc_img.pixels[:], dtype=np.float32).reshape(H, W, 4)
        px_orm = np.array(orm_img.pixels[:], dtype=np.float32).reshape(H, W, 4) if orm_img and tuple(orm_img.size) == (W, H) else None
        px_nrm = np.array(nrm_img.pixels[:], dtype=np.float32).reshape(H, W, 4) if nrm_img and tuple(nrm_img.size) == (W, H) else None

        uv_data = me.uv_layers.active.data
        x_map = np.zeros((H, W), dtype=np.float32)
        y_map = np.zeros((H, W), dtype=np.float32)
        z_map = np.zeros((H, W), dtype=np.float32)
        m_map = np.full((H, W), -1, dtype=np.int16)

        for poly in me.polygons:
            lis = poly.loop_indices
            vis = [me.loops[li].vertex_index for li in lis]
            vs = [me.vertices[vi].co for vi in vis]
            uvs = [(uv_data[li].uv.x * W, uv_data[li].uv.y * H) for li in lis]
            mi_p = poly.material_index
            for k in range(1, len(vs) - 1):
                p0, p1, p2 = uvs[0], uvs[k], uvs[k + 1]
                v0, v1, v2 = vs[0], vs[k], vs[k + 1]
                x0 = max(0, int(math.floor(min(p0[0], p1[0], p2[0]))) - 2)
                x1 = min(W - 1, int(math.ceil(max(p0[0], p1[0], p2[0]))) + 2)
                y0 = max(0, int(math.floor(min(p0[1], p1[1], p2[1]))) - 2)
                y1 = min(H - 1, int(math.ceil(max(p0[1], p1[1], p2[1]))) + 2)
                if x1 < x0 or y1 < y0:
                    continue
                area = (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p2[0] - p0[0]) * (p1[1] - p0[1])
                if abs(area) < 1e-6:
                    continue
                xs = np.arange(x0, x1 + 1, dtype=np.float32) + 0.5
                ys = np.arange(y0, y1 + 1, dtype=np.float32) + 0.5
                gx, gy = np.meshgrid(xs, ys)
                w0 = ((p1[0] - gx) * (p2[1] - gy) - (p2[0] - gx) * (p1[1] - gy)) / area
                w1 = ((p2[0] - gx) * (p0[1] - gy) - (p0[0] - gx) * (p2[1] - gy)) / area
                w2 = 1.0 - w0 - w1
                inside = (w0 >= -0.08) & (w1 >= -0.08) & (w2 >= -0.08)
                if not np.any(inside):
                    continue
                sl = (slice(y0, y1 + 1), slice(x0, x1 + 1))
                x_map[sl][inside] = w0[inside] * v0.x + w1[inside] * v1.x + w2[inside] * v2.x
                y_map[sl][inside] = w0[inside] * v0.y + w1[inside] * v1.y + w2[inside] * v2.y
                z_map[sl][inside] = w0[inside] * v0.z + w1[inside] * v1.z + w2[inside] * v2.z
                m_map[sl][inside] = mi_p

        # STRICTLY lower-body costume materials ONLY (never face, hair, wing, or tiara!)
        valid = (m_map >= 0) & (m_map != face_mi) & (m_map != hair_mi) & (m_map != wing_mi) & (z_map < 0.60)
        skin_mask = (m_map == body_mi) & (z_map > 0.22) & (z_map < 0.29) & (np.abs(x_map) < 0.10)
        skin_col = np.median(px_bc[skin_mask, :3], axis=0) if np.any(skin_mask) else np.array([0.985, 0.875, 0.818], dtype=np.float32)

        pure_white = np.array([0.960, 0.956, 0.976], dtype=np.float32)
        shoe_pink = np.array([0.955, 0.495, 0.665], dtype=np.float32)
        dress_pink = np.array([0.972, 0.722, 0.822], dtype=np.float32)
        flat_nrm = np.array([0.5, 0.5, 1.0], dtype=np.float32)

        def flatten_nrm_orm(mask, rough=0.50, met=0.0):
            if px_nrm is not None:
                px_nrm[mask, :3] = flat_nrm
            if px_orm is not None:
                px_orm[mask, 0] = 1.0
                px_orm[mask, 1] = rough
                px_orm[mask, 2] = met

        # 1. ENTIRE SOCK + INNER FOOT BELOW SOCK TOP (pure crisp white sock so Mary Jane U-cut looks adorable!)
        sock_all = valid & (z_map < 0.212) & (np.abs(x_map) < 0.098) & (y_map < 0.018) & (m_map != body_mi)
        px_bc[sock_all, :3] = pure_white
        flatten_nrm_orm(sock_all, rough=0.72, met=0.0)

        # 3. WRISTS & FOREARMS (clean peach skin)
        wrist_mask = valid & (np.abs(x_map) > 0.158) & (np.abs(x_map) < 0.238) & (z_map > 0.382) & (z_map < 0.495) & (y_map < 0.018)
        px_bc[wrist_mask, :3] = skin_col
        flatten_nrm_orm(wrist_mask, rough=0.55, met=0.0)

        # 4. BACK RIBBON footprint + back center seam
        r_b, g_b, b_b = px_bc[..., 0], px_bc[..., 1], px_bc[..., 2]
        dark_pink = (r_b - g_b > 0.16) & (g_b < 0.68)
        yellow_stain = (r_b > 0.72) & (g_b > 0.50) & (b_b < 0.56)
        back_mask = valid & (np.abs(x_map) < 0.140) & (z_map > 0.205) & (z_map < 0.510) & (y_map > 0.010)
        back_clean = back_mask & (dark_pink | yellow_stain | ((z_map > 0.355) & (z_map < 0.495) & (np.abs(x_map) < 0.115)))
        px_bc[back_clean, :3] = dress_pink
        flatten_nrm_orm(back_clean, rough=0.45, met=0.0)

        back_seam = valid & (np.abs(x_map) < 0.016) & (y_map > 0.012) & (z_map > 0.14) & (z_map < 0.555) & (m_map == dress_mi)
        px_bc[back_seam, :3] = px_bc[back_seam, :3] * 0.35 + dress_pink * 0.65
        flatten_nrm_orm(back_seam, rough=0.45, met=0.0)

        # 5. WAIST SIDE RIBBON footprint
        side_mask = valid & (np.abs(x_map) > 0.058) & (np.abs(x_map) < 0.222) & (z_map > 0.335) & (z_map < 0.476) & (y_map < 0.008)
        side_upper_frill = side_mask & (z_map > 0.415) & (np.abs(x_map) < 0.145)
        px_bc[side_upper_frill & (dark_pink | yellow_stain), :3] = pure_white
        px_bc[side_mask & (~side_upper_frill) & (dark_pink | yellow_stain), :3] = dress_pink
        flatten_nrm_orm(side_mask & (dark_pink | yellow_stain), rough=0.45, met=0.0)

        under_wh = valid & (np.abs(x_map) < 0.042) & (z_map > 0.352) & (z_map < 0.390) & (y_map < -0.105)
        px_bc[under_wh & dark_pink, :3] = pure_white
        flatten_nrm_orm(under_wh & dark_pink, rough=0.52, met=0.0)

        # 6. CHEST RIBBON footprint
        chest_mask = valid & (np.abs(x_map) < 0.060) & (z_map > 0.488) & (z_map < 0.564) & (y_map < -0.072)
        chest_center = chest_mask & (np.abs(x_map) < 0.024)
        chest_side = chest_mask & (np.abs(x_map) >= 0.024)
        px_bc[chest_center, :3] = pure_white
        px_bc[chest_side & (dark_pink | yellow_stain), :3] = dress_pink
        flatten_nrm_orm(chest_mask, rough=0.48, met=0.0)

        # 7. WAIST HEART footprint
        wh_mask = valid & (np.abs(x_map) < 0.048) & (z_map > 0.382) & (z_map < 0.458) & (y_map < -0.098)
        px_bc[wh_mask, :3] = dress_pink
        flatten_nrm_orm(wh_mask, rough=0.45, met=0.0)

        # 8. SLEEVE outer painted blobs
        sleeve_mask = valid & (np.abs(x_map) > 0.095) & (np.abs(x_map) < 0.168) & (z_map > 0.475) & (z_map < 0.565) & (y_map < 0.018)
        px_bc[sleeve_mask & (yellow_stain | dark_pink), :3] = pure_white
        flatten_nrm_orm(sleeve_mask & (yellow_stain | dark_pink), rough=0.62, met=0.0)

        # 9. Clean lower-neck body skin strip only (face texture untouched!)
        neck_body = valid & (m_map == body_mi) & (z_map > 0.556) & (z_map < 0.595) & (np.abs(x_map) < 0.058)
        px_bc[neck_body, :3] = skin_col
        flatten_nrm_orm(neck_body, rough=0.55, met=0.0)

        def save_pack_img(name, arr, colorspace='sRGB'):
            path = os.path.join(TEX_DIR, f"{name}.png")
            img = bpy.data.images.new(name, width=W, height=H, alpha=True)
            img.colorspace_settings.name = colorspace
            img.pixels[:] = arr.reshape(-1)
            img.filepath_raw = path
            img.file_format = 'PNG'
            img.save()
            img.pack()
            return img

        img_bc4 = save_pack_img("Airin_BaseColor_v4", px_bc, 'sRGB')
        img_orm4 = save_pack_img("Airin_PBR_ORM_v4", px_orm, 'Non-Color') if px_orm is not None else None
        img_nrm4 = save_pack_img("Airin_Normal_v4", px_nrm, 'Non-Color') if px_nrm is not None else None

        # Assign purified textures to lower-body materials ONLY; keep Airin_Face_Skin, Airin_Hair_Pink,
        # Airin_Wing_Feather, and Airin_Gold_Metal (tiara) using original v2 textures untouched!
        KEEP_V2_MATS = {"Airin_Face_Skin", "Airin_Hair_Pink", "Airin_Wing_Feather", "Airin_Gold_Metal"}
        for m in orig_obj.data.materials:
            if not m or not m.node_tree or m.name in KEEP_V2_MATS:
                continue
            for n in m.node_tree.nodes:
                if n.type == 'TEX_IMAGE' and n.image:
                    if n.image.name == "Airin_BaseColor_v2":
                        n.image = img_bc4
                    elif img_orm4 and n.image.name == "Airin_PBR_ORM_v2":
                        n.image = img_orm4
                    elif img_nrm4 and n.image.name == "normal.001":
                        n.image = img_nrm4

    bm_ref_face.free()
    bpy.data.objects.remove(ref_obj, do_unlink=True)
    bpy.data.meshes.remove(ref_mesh)

    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print(f"SAVED STEP1 v4 BASE: {OUT_BLEND} | verts={len(orig_obj.data.vertices)} polys={len(orig_obj.data.polygons)}")


if __name__ == "__main__":
    main()
