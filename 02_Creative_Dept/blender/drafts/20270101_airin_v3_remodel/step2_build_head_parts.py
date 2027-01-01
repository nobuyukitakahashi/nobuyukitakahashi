# -*- coding: utf-8 -*-
"""Step 2 v2 (v3): High-craft anime PVC-figure grade symmetric 3D head parts:
- Flat wide ribbon-sheet sculpted bangs (4:1 width:thickness, seamlessly blended into smooth round crown dome, ZERO sausage-tube look!)
- Smooth sculpted back bob cap with gentle layered flat hair sheets
- Lush harmonious multi-strand S-curve twintails (100% X-mirrored, 0.0000mm error)
- Refined airin.png-faithful princess filigree Tiara (wider, fuller gold tubes, proportioned height + top cross)
- 2-layer 6-blade sculpted pearl Ear Wings (100% X-mirrored)
"""
import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix, kdtree

OUT_DIR = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\blender\drafts\20270101_airin_v3_remodel"
IN_BLEND = os.path.join(OUT_DIR, "airin_v3_step1_base.blend")
OUT_BLEND = os.path.join(OUT_DIR, "airin_v3_step2_head.blend")
DIAG_DIR = os.path.join(OUT_DIR, "diag_step2")
os.makedirs(DIAG_DIR, exist_ok=True)


def s2l(c):
    return tuple(((v / 12.92) if v <= 0.04045 else (((v + 0.055) / 1.055) ** 2.4)) for v in c)


def get_or_make_v3_materials():
    mats = {}

    def make_gold():
        name = "Airin_v3_Gold_Metal"
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (0.99, 0.82, 0.42, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.94
        bsdf.inputs["Roughness"].default_value = 0.15
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.42
            bsdf.inputs["Coat Roughness"].default_value = 0.05
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return mat

    def make_gem():
        name = "Airin_v3_Pink_Gem"
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.35
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = 'RGBA'
        mix.inputs["A"].default_value = (*s2l((1.00, 0.56, 0.76)), 1.0)
        mix.inputs["B"].default_value = (*s2l((0.97, 0.24, 0.50)), 1.0)
        nt.links.new(lw.outputs["Facing"], mix.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.04
        bsdf.inputs["Roughness"].default_value = 0.05
        if "IOR" in bsdf.inputs:
            bsdf.inputs["IOR"].default_value = 1.62
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 1.0
            bsdf.inputs["Coat Roughness"].default_value = 0.02
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*s2l((1.00, 0.44, 0.68)), 1.0)
            bsdf.inputs["Emission Strength"].default_value = 0.14
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return mat

    def make_hair():
        name = "Airin_v3_Hair_Pink"
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")

        geom = nt.nodes.new("ShaderNodeNewGeometry")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs["From Min"].default_value = 0.36
        mr.inputs["From Max"].default_value = 0.88
        mr.clamp = True

        mix_grad = nt.nodes.new("ShaderNodeMix")
        mix_grad.data_type = 'RGBA'
        # Soft dreamy sakura pastel matching airin.png!
        mix_grad.inputs["A"].default_value = (*s2l((1.00, 0.68, 0.82)), 1.0)
        mix_grad.inputs["B"].default_value = (*s2l((1.00, 0.81, 0.90)), 1.0)

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 16
        ao.inputs["Distance"].default_value = 0.042
        ao_ramp = nt.nodes.new("ShaderNodeMapRange")
        ao_ramp.inputs["From Min"].default_value = 0.20
        ao_ramp.inputs["From Max"].default_value = 0.95
        ao_ramp.clamp = True

        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = 'RGBA'
        # Gentle soft rose crevice (NOT harsh red!)
        mix_ao.inputs["A"].default_value = (*s2l((0.97, 0.56, 0.74)), 1.0)
        nt.links.new(geom.outputs["Position"], sep.inputs["Vector"])
        nt.links.new(sep.outputs["Z"], mr.inputs["Value"])
        nt.links.new(mr.outputs["Result"], mix_grad.inputs["Factor"])
        nt.links.new(ao.outputs["AO"], ao_ramp.inputs["Value"])
        nt.links.new(ao_ramp.outputs["Result"], mix_ao.inputs["Factor"])
        nt.links.new(mix_grad.outputs["Result"], mix_ao.inputs["B"])
        nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.36
        if "Anisotropic" in bsdf.inputs:
            bsdf.inputs["Anisotropic"].default_value = 0.30
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.18
            bsdf.inputs["Coat Roughness"].default_value = 0.20
        if "Sheen Weight" in bsdf.inputs:
            bsdf.inputs["Sheen Weight"].default_value = 0.30
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = 0.08
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return mat

    def make_wing():
        name = "Airin_v3_Wing_Pearl"
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 16
        ao.inputs["Distance"].default_value = 0.032
        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = 'RGBA'
        mix_ao.inputs["A"].default_value = (*s2l((0.86, 0.85, 0.94)), 1.0)
        mix_ao.inputs["B"].default_value = (*s2l((0.99, 0.985, 1.00)), 1.0)
        nt.links.new(ao.outputs["AO"], mix_ao.inputs["Factor"])
        nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.30
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.30
        if "Sheen Weight" in bsdf.inputs:
            bsdf.inputs["Sheen Weight"].default_value = 0.35
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return mat

    def make_ribbon():
        name = "Airin_v3_Ribbon_Pink"
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 16
        ao.inputs["Distance"].default_value = 0.038
        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = 'RGBA'
        mix_ao.inputs["A"].default_value = (*s2l((0.90, 0.34, 0.55)), 1.0)
        mix_ao.inputs["B"].default_value = (*s2l((1.00, 0.56, 0.74)), 1.0)
        nt.links.new(ao.outputs["AO"], mix_ao.inputs["Factor"])
        nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.34
        if "Sheen Weight" in bsdf.inputs:
            bsdf.inputs["Sheen Weight"].default_value = 0.45
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.14
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return mat

    def make_lace():
        name = "Airin_v3_White_Lace"
        mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
        mat.use_nodes = True
        nt = mat.node_tree
        nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 16
        ao.inputs["Distance"].default_value = 0.025
        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = 'RGBA'
        mix_ao.inputs["A"].default_value = (*s2l((0.88, 0.87, 0.94)), 1.0)
        mix_ao.inputs["B"].default_value = (*s2l((0.99, 0.99, 1.00)), 1.0)
        nt.links.new(ao.outputs["AO"], mix_ao.inputs["Factor"])
        nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.50
        if "Sheen Weight" in bsdf.inputs:
            bsdf.inputs["Sheen Weight"].default_value = 0.45
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        return mat

    mats["gold"] = make_gold()
    mats["gem"] = make_gem()
    mats["hair"] = make_hair()
    mats["wing"] = make_wing()
    mats["ribbon"] = make_ribbon()
    mats["lace"] = make_lace()
    return mats


def eval_catmull_rom(pts, samples_per_seg=8):
    n = len(pts)
    if n < 2:
        return pts
    p_ext = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, n):
        p0, rx0, ry0 = p_ext[i - 1]
        p1, rx1, ry1 = p_ext[i]
        p2, rx2, ry2 = p_ext[i + 1]
        p3, rx3, ry3 = p_ext[i + 2]
        steps = samples_per_seg if i < n - 1 else samples_per_seg + 1
        for s in range(steps):
            t = s / samples_per_seg
            t2, t3 = t * t, t * t * t
            pos = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            sm = 3 * t2 - 2 * t3
            rx = max(0.0004, rx1 + (rx2 - rx1) * sm)
            ry = max(0.0004, ry1 + (ry2 - ry1) * sm)
            out.append((pos, rx, ry))
    return out


def add_strand_to_bmesh(bm, ctrl_pts, profile="hair_sheet", segs=16, samples_per_seg=6,
                        up_hint=Vector((0.0, -1.0, 0.0)), cap_start=True, cap_end=True,
                        mat_index=0, twist_deg=0.0):
    sampled = eval_catmull_rom(ctrl_pts, samples_per_seg=samples_per_seg)
    m = len(sampled)
    if m < 2:
        return

    tangents = []
    for i in range(m):
        if i == 0:
            t = (sampled[1][0] - sampled[0][0]).normalized()
        elif i == m - 1:
            t = (sampled[-1][0] - sampled[-2][0]).normalized()
        else:
            t = (sampled[i + 1][0] - sampled[i - 1][0]).normalized()
        tangents.append(t)

    hint = up_hint.normalized()
    if abs(hint.dot(tangents[0])) > 0.92:
        hint = Vector((1.0, 0.0, 0.0)) if abs(tangents[0].x) < 0.8 else Vector((0.0, 0.0, 1.0))
    n_vec = (hint - tangents[0] * hint.dot(tangents[0])).normalized()
    b_vec = tangents[0].cross(n_vec).normalized()

    frames = [(n_vec, b_vec)]
    for i in range(1, m):
        t_prev, t_cur = tangents[i - 1], tangents[i]
        axis = t_prev.cross(t_cur)
        sin_a = axis.length
        cos_a = max(-1.0, min(1.0, t_prev.dot(t_cur)))
        if sin_a > 1e-6:
            rot = Matrix.Rotation(math.atan2(sin_a, cos_a), 3, axis.normalized())
            n_vec = (rot @ n_vec).normalized()
        n_vec = (n_vec - t_cur * n_vec.dot(t_cur)).normalized()
        b_vec = t_cur.cross(n_vec).normalized()
        frames.append((n_vec, b_vec))

    prof_pts = []
    for k in range(segs):
        ang = 2.0 * math.pi * k / segs
        ca, sa = math.cos(ang), math.sin(ang)
        if profile == "circle":
            prof_pts.append((ca, sa))
        elif profile == "hair_sheet":
            # Anime PVC figure flat curved hair sheet: wide gently curved arch outside, concave-flat inside, crisp tapered edges!
            u = ca
            arch = 0.28 * (1.0 - ca * ca)  # subtle dome curving around forehead
            if sa >= 0:
                v = (sa ** 0.75) + arch
            else:
                v = -((-sa) ** 1.35) * 0.45 + arch * 0.6
            prof_pts.append((u, v))
        elif profile == "hair_lens":
            u = ca
            v = (sa ** 0.85) if sa >= 0 else (-((-sa) ** 1.15) * 0.62)
            prof_pts.append((u, v))
        elif profile == "feather":
            u = ca
            ridge = 0.25 * math.exp(-((ca / 0.22) ** 2))
            v = sa * (0.75 + ridge)
            prof_pts.append((u, v))
        else:
            prof_pts.append((ca, sa))

    rings = []
    for i, (pos, rx, ry) in enumerate(sampled):
        n_v, b_v = frames[i]
        if abs(twist_deg) > 1e-4:
            tw = math.radians(twist_deg * (i / max(1, m - 1)))
            ct, st = math.cos(tw), math.sin(tw)
            n_v, b_v = n_v * ct + b_v * st, -n_v * st + b_v * ct
        ring = [bm.verts.new(pos + b_v * (u * rx) + n_v * (v * ry)) for u, v in prof_pts]
        rings.append(ring)

    for i in range(m - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            f.material_index = mat_index
            f.smooth = True

    if cap_start:
        p0, rx0, ry0 = sampled[0]
        vc = bm.verts.new(p0 - tangents[0] * min(rx0, ry0) * 0.40)
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm.faces.new((vc, rings[0][kn], rings[0][k]))
            f.material_index = mat_index
            f.smooth = True
    if cap_end:
        p1, rx1, ry1 = sampled[-1]
        vc = bm.verts.new(p1 + tangents[-1] * min(rx1, ry1) * 0.55)
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm.faces.new((vc, rings[-1][k], rings[-1][kn]))
            f.material_index = mat_index
            f.smooth = True


def enforce_exact_symmetry(bm):
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=(0, 0, 0), plane_no=(1, 0, 0),
                           use_snap_center=True, clear_outer=False, clear_inner=True)
    orig_v = list(bm.verts)
    orig_f = list(bm.faces)
    vmap = {}
    for v in orig_v:
        if abs(v.co.x) < 1e-5:
            v.co.x = 0.0
            vmap[v] = v
        else:
            vmap[v] = bm.verts.new((-v.co.x, v.co.y, v.co.z))
    for f in orig_f:
        fverts = [vmap[v] for v in reversed(f.verts)]
        if len(set(fverts)) < 3:
            continue
        try:
            nf = bm.faces.new(fverts)
            nf.material_index = f.material_index
            nf.smooth = f.smooth
        except ValueError:
            pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)


def mirror_bmesh_x(bm):
    orig_v = list(bm.verts)
    orig_f = list(bm.faces)
    vmap = {}
    for v in orig_v:
        if abs(v.co.x) < 1e-6:
            v.co.x = 0.0
            vmap[v] = v
        else:
            vmap[v] = bm.verts.new((-v.co.x, v.co.y, v.co.z))
    for f in orig_f:
        fverts = [vmap[v] for v in reversed(f.verts)]
        if len(set(fverts)) < 3:
            continue
        try:
            nf = bm.faces.new(fverts)
            nf.material_index = f.material_index
            nf.smooth = f.smooth
        except ValueError:
            pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)


def finish_part_object(name, bm, mat_list, rig_obj, subsurf_levels=1):
    old = bpy.data.objects.get(name)
    if old:
        bpy.data.objects.remove(old, do_unlink=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for f in bm.faces:
        f.smooth = True
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    for m in mat_list:
        mesh.materials.append(m)

    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    if subsurf_levels > 0:
        mod_s = obj.modifiers.new("Subsurf", 'SUBSURF')
        mod_s.levels = subsurf_levels
        mod_s.render_levels = subsurf_levels
        bpy.ops.object.select_all(action='DESELECT')
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod_s.name)
        for p in obj.data.polygons:
            p.use_smooth = True

    obj.parent = rig_obj
    mod_a = obj.modifiers.new("Armature", 'ARMATURE')
    mod_a.object = rig_obj
    return obj


# =============================================================================
# PART 1: Airin_Part_Tiara (airin.png faithful: fuller gold band, wider soft princess arches + cute top cross)
# =============================================================================
def build_tiara(rig_obj, mats):
    bm = bmesh.new()

    def tiara_pt(u, h, d_out=0.0):
        # Hugs crown dome smoothly around z=0.878 at center, curving gently downward on sides
        theta = u * math.radians(52.0)
        R_base = 0.148 + d_out
        x = R_base * math.sin(theta)
        y_base = -0.052 - R_base * 0.65 * math.cos(theta)
        z_base = 0.858 + 0.032 * math.cos(theta * 1.35)
        y = y_base + h * 0.28
        z = z_base + h * 0.960
        return Vector((x, y, z))

    # 1. Lush rounded lower base band (thicker, plush princess gold like airin.png!)
    band_pts = []
    for k in range(21):
        u = -1.0 + 2.0 * (k / 20.0)
        r = 0.0086 * (1.0 - 0.22 * (u ** 2))
        band_pts.append((tiara_pt(u, 0.0, d_out=0.002), r, r * 0.88))
    add_strand_to_bmesh(bm, band_pts, profile="circle", segs=16, samples_per_seg=2, up_hint=Vector((0, -1, 0)))

    # 2. Central Princess Arch (broader, plush rounded gothic point matching airin.png, peak h=0.072)
    center_arch = [
        (tiara_pt(-0.34, 0.002), 0.0072, 0.0066),
        (tiara_pt(-0.30, 0.032), 0.0068, 0.0062),
        (tiara_pt(-0.16, 0.056), 0.0066, 0.0060),
        (tiara_pt(0.00,  0.072), 0.0072, 0.0066),
        (tiara_pt(0.16,  0.056), 0.0066, 0.0060),
        (tiara_pt(0.30,  0.032), 0.0068, 0.0062),
        (tiara_pt(0.34,  0.002), 0.0072, 0.0066),
    ]
    add_strand_to_bmesh(bm, center_arch, profile="circle", segs=14, samples_per_seg=4, up_hint=Vector((0, -1, 0)))

    # Inner scalloped heart-like sub-arch inside central arch
    center_inner = [
        (tiara_pt(-0.21, 0.005), 0.0046, 0.0044),
        (tiara_pt(-0.16, 0.028), 0.0044, 0.0042),
        (tiara_pt(0.00,  0.042), 0.0046, 0.0044),
        (tiara_pt(0.16,  0.028), 0.0044, 0.0042),
        (tiara_pt(0.21,  0.005), 0.0046, 0.0044),
    ]
    add_strand_to_bmesh(bm, center_inner, profile="circle", segs=12, samples_per_seg=4, up_hint=Vector((0, -1, 0)))

    # 3. Left & Right Mid Arches + Outer Arches
    for sgn in (+1.0, -1.0):
        mid_arch = [
            (tiara_pt(sgn * 0.30, 0.006), 0.0068, 0.0062),
            (tiara_pt(sgn * 0.36, 0.038), 0.0066, 0.0060),
            (tiara_pt(sgn * 0.54, 0.054), 0.0068, 0.0062),
            (tiara_pt(sgn * 0.70, 0.038), 0.0064, 0.0058),
            (tiara_pt(sgn * 0.74, 0.004), 0.0066, 0.0060),
        ]
        add_strand_to_bmesh(bm, mid_arch, profile="circle", segs=14, samples_per_seg=4, up_hint=Vector((0, -1, 0)))

        out_arch = [
            (tiara_pt(sgn * 0.70, 0.006), 0.0062, 0.0056),
            (tiara_pt(sgn * 0.78, 0.030), 0.0060, 0.0054),
            (tiara_pt(sgn * 0.94, 0.038), 0.0060, 0.0054),
            (tiara_pt(sgn * 1.03, 0.020), 0.0056, 0.0050),
            (tiara_pt(sgn * 0.98, 0.000), 0.0062, 0.0056),
        ]
        add_strand_to_bmesh(bm, out_arch, profile="circle", segs=12, samples_per_seg=4, up_hint=Vector((0, -1, 0)))

        # Subtle sculpted gold beads at valley joints
        for u_b, h_b, rad in [(0.54, 0.056, 0.0072), (0.31, 0.010, 0.0062), (0.72, 0.010, 0.0060)]:
            bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=rad,
                                      matrix=Matrix.Translation(tiara_pt(sgn * u_b, h_b, d_out=0.002)))

    # 4. Iconic Top Cross Finial (cute rounded proportions matching airin.png!)
    cross_stem = [
        (tiara_pt(0.0, 0.068), 0.0066, 0.0060),
        (tiara_pt(0.0, 0.088), 0.0058, 0.0054),
        (tiara_pt(0.0, 0.104), 0.0060, 0.0056),
    ]
    add_strand_to_bmesh(bm, cross_stem, profile="circle", segs=12, samples_per_seg=3, up_hint=Vector((0, -1, 0)))
    cross_bar = [
        (tiara_pt(-0.108, 0.091), 0.0056, 0.0052),
        (tiara_pt(0.000,  0.091), 0.0060, 0.0056),
        (tiara_pt(0.108,  0.091), 0.0056, 0.0052),
    ]
    add_strand_to_bmesh(bm, cross_bar, profile="circle", segs=12, samples_per_seg=3, up_hint=Vector((0, -1, 0)))
    for pt_b in [tiara_pt(0.0, 0.106), tiara_pt(-0.110, 0.091), tiara_pt(0.110, 0.091)]:
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.0066, matrix=Matrix.Translation(pt_b))

    enforce_exact_symmetry(bm)
    obj = finish_part_object("Airin_Part_Tiara", bm, [mats["gold"]], rig_obj, subsurf_levels=1)
    vg = obj.vertex_groups.new(name="Head")
    vg.add(list(range(len(obj.data.vertices))), 1.0, 'REPLACE')
    return obj


# =============================================================================
# PART 2: Airin_Part_Hair_Main (Smooth PVC-figure round crown + wide flat sculpted bangs & side locks!)
# =============================================================================
def build_hair_main(rig_obj, mats):
    bm = bmesh.new()

    # 1. Smooth Round Voluminous Crown & Back Bob Cap (clean round top, NO sausage ridges!)
    #    Extended slightly further forward at temples so ZERO skin gap shows in side view!
    bm_cap = bmesh.new()
    bmesh.ops.create_uvsphere(bm_cap, u_segments=72, v_segments=48, radius=1.0)
    cap_c = Vector((0.0, -0.036, 0.742))
    rx, ry, rz = 0.148, 0.150, 0.154

    for v in bm_cap.verts:
        nx, ny, nz = v.co.x, v.co.y, v.co.z
        # Very soft central parting dimple at crown top
        part_dip = 0.0045 * math.exp(-((nx / 0.08) ** 2)) * max(0.0, (nz - 0.50) / 0.50)
        # Subtle wide organic flow waves on lower back (NOT sausage stripes!)
        ang_az = math.atan2(nx, ny)
        back_wave = 0.0022 * math.cos(ang_az * 6.0) * max(0.0, ny) * max(0.0, 0.5 - nz)
        # Hug nape smoothly at bottom
        nape_taper = 1.0 - 0.12 * max(0.0, (-nz - 0.45) / 0.55)
        r_mult = nape_taper + back_wave
        v.co = Vector((
            cap_c.x + nx * rx * r_mult,
            cap_c.y + ny * ry * r_mult,
            cap_c.z + nz * rz - part_dip,
        ))

    # Front face cutout: open cleanly in front of eyes/cheeks, keep full temple/side coverage (y > -0.095)!
    del_f = []
    for f in bm_cap.faces:
        c = f.calc_center_median()
        # High smooth arch over forehead: starts at z=0.790 at center, drops gently at temples (|x|~0.11)
        # and stays closed behind y=-0.088 so side view has ZERO skin gap near ear!
        if c.y < -0.088 and c.z < (0.792 - 0.9 * (c.x ** 2)):
            del_f.append(f)
        elif c.z < 0.602:
            del_f.append(f)
    bmesh.ops.delete(bm_cap, geom=del_f, context='FACES')
    loose = [v for v in bm_cap.verts if not v.link_faces]
    if loose:
        bmesh.ops.delete(bm_cap, geom=loose, context='VERTS')

    bmesh.ops.solidify(bm_cap, geom=list(bm_cap.faces), thickness=0.015)
    enforce_exact_symmetry(bm_cap)

    tmp_m = bpy.data.meshes.new("_tmp_cap")
    bm_cap.to_mesh(tmp_m)
    bm_cap.free()
    bm.from_mesh(tmp_m)
    bpy.data.meshes.remove(tmp_m)

    # Helper: point on forehead/hairline sphere surface with exact smooth dome integration
    # Roots start INSIDE the smooth crown cap (offset=0.002 at z=0.84) and sweep gently outward
    # over forehead (offset=0.016 at z=0.77) then curve softly inward toward eyebrow (offset=0.009 at z=0.73)!
    # This makes the top of the head look 100% SMOOTH & UNIFIED like airin.png while bangs have crisp 3D depth!
    def head_surf(x, z, offset=0.014):
        dz = (z - 0.740) / 0.150
        dx = x / 0.144
        rem = max(0.015, 1.0 - dx * dx - dz * dz)
        y_surf = -0.036 - 0.146 * math.sqrt(rem)
        n = Vector((x / 0.144, (y_surf + 0.036) / 0.146, (z - 0.740) / 0.150)).normalized()
        return Vector((x, y_surf, z)) + n * offset

    # 2. WIDE FLAT SCULPTED BANGS (airin.png faithful: broad smooth center bang + 2 crisp flanking bangs
    #    with cute real 3D slits + long curved cheek-hugging side bangs!)
    bm_bangs = bmesh.new()

    # (A) Broad Plump Center Bang Sheet (spans x in [-0.046, +0.046], root blends seamlessly into crown dome!)
    #     Composed of center broad panel + subtle twin notched lower tips so edge has airin's cute M/W fringe!
    c_main = [
        (head_surf(0.0, 0.858, -0.002), 0.042, 0.008),  # tucked seamlessly into smooth crown dome!
        (head_surf(0.0, 0.818,  0.009), 0.048, 0.011),
        (head_surf(0.0, 0.775,  0.015), 0.046, 0.011),
        (head_surf(0.0, 0.744,  0.013), 0.036, 0.009),
        (head_surf(0.0, 0.728,  0.008), 0.014, 0.004),
    ]
    add_strand_to_bmesh(bm_bangs, c_main, profile="hair_sheet", segs=18, samples_per_seg=6, up_hint=Vector((0, -1, 0)))

    # Symmetric L-side bangs & side locks (mirrored strictly to R via enforce_exact_symmetry!)
    # (A2) Center bang subtle feathered tip accent (creates airin's cute soft scalloped center bang bottom)
    c_tip_l = [
        (head_surf(0.022, 0.822,  0.006), 0.018, 0.008),
        (head_surf(0.025, 0.775,  0.014), 0.021, 0.009),
        (head_surf(0.024, 0.740,  0.012), 0.015, 0.007),
        (head_surf(0.021, 0.724,  0.007), 0.004, 0.0025),
    ]
    add_strand_to_bmesh(bm_bangs, c_tip_l, profile="hair_sheet", segs=14, samples_per_seg=5, up_hint=Vector((0.15, -0.99, 0)))

    # (B) Mid-Forehead Flat Sculpted Bang (clean 3D slit between center bang & this bang showing forehead!)
    b_mid = [
        (head_surf(0.056, 0.855, -0.002), 0.024, 0.008),
        (head_surf(0.068, 0.810,  0.011), 0.028, 0.010),
        (head_surf(0.074, 0.768,  0.016), 0.026, 0.010),
        (head_surf(0.072, 0.735,  0.013), 0.018, 0.008),
        (head_surf(0.066, 0.716,  0.008), 0.004, 0.0025),
    ]
    add_strand_to_bmesh(bm_bangs, b_mid, profile="hair_sheet", segs=16, samples_per_seg=6, up_hint=Vector((0.42, -0.91, 0)))

    # (C) Outer Temple Bang (sweeps gracefully over outer eye corner, blends into side bang!)
    b_outer = [
        (head_surf(0.088, 0.845, -0.001), 0.026, 0.009),
        (head_surf(0.104, 0.798,  0.012), 0.030, 0.011),
        (head_surf(0.112, 0.752,  0.016), 0.028, 0.010),
        (head_surf(0.112, 0.712,  0.013), 0.019, 0.008),
        (head_surf(0.104, 0.690,  0.008), 0.004, 0.0025),
    ]
    add_strand_to_bmesh(bm_bangs, b_outer, profile="hair_sheet", segs=16, samples_per_seg=6, up_hint=Vector((0.68, -0.73, 0)))

    # (D) Long Cheek-Framing Side Bang (wide flat ribbon lock curving around cheek to jaw z=0.614!)
    b_side_main = [
        (Vector((0.102, -0.048, 0.848)), 0.030, 0.010),
        (Vector((0.136, -0.095, 0.792)), 0.034, 0.012),
        (Vector((0.148, -0.102, 0.728)), 0.032, 0.012),
        (Vector((0.144, -0.104, 0.668)), 0.024, 0.010),
        (Vector((0.124, -0.110, 0.626)), 0.014, 0.007),
        (Vector((0.106, -0.114, 0.612)), 0.003, 0.002),
    ]
    add_strand_to_bmesh(bm_bangs, b_side_main, profile="hair_sheet", segs=16, samples_per_seg=6, up_hint=Vector((0.86, -0.50, 0)))

    # (E) Rear Temple Fill Layer (bridges side bang to ear wing & hair cap with ZERO skin gap!)
    b_side_fill = [
        (Vector((0.114, -0.025, 0.842)), 0.032, 0.012),
        (Vector((0.146, -0.056, 0.778)), 0.036, 0.014),
        (Vector((0.150, -0.062, 0.708)), 0.030, 0.012),
        (Vector((0.142, -0.068, 0.648)), 0.020, 0.009),
        (Vector((0.124, -0.078, 0.616)), 0.005, 0.003),
    ]
    add_strand_to_bmesh(bm_bangs, b_side_fill, profile="hair_sheet", segs=16, samples_per_seg=6, up_hint=Vector((0.96, -0.26, 0)))

    # (F) Back Head Subtle Wide Layered Bob Sheets (only 2 broad flat subtle sheets per side on lower back,
    #     blending smoothly from the round crown — matching the clean 3-view back reference!)
    back_sheets = [
        (0.034, 0.044, 0.028, 0.114, 0.606, 0.040),
        (0.082, 0.102, 0.080, 0.084, 0.610, 0.038),
    ]
    for xt, xm, xb, ym, zb, wm in back_sheets:
        pts_bk = [
            (Vector((xt, 0.042, 0.835)), wm * 0.72, 0.007),  # starts tucked into smooth round crown!
            (Vector((xm * 0.92, ym * 0.95, 0.768)), wm * 0.96, 0.011),
            (Vector((xm, ym, 0.698)), wm, 0.011),
            (Vector((xm * 0.90, ym * 0.86, 0.642)), wm * 0.78, 0.009),
            (Vector((xb, ym * 0.62, zb)), 0.008, 0.004),
        ]
        add_strand_to_bmesh(bm_bangs, pts_bk, profile="hair_sheet", segs=14, samples_per_seg=5,
                            up_hint=Vector((xm, ym, 0.0)).normalized())

    # Exact symmetry across ALL bangs + center bang!
    enforce_exact_symmetry(bm_bangs)

    tmp_b = bpy.data.meshes.new("_tmp_bangs")
    bm_bangs.to_mesh(tmp_b)
    bm_bangs.free()
    bm.from_mesh(tmp_b)
    bpy.data.meshes.remove(tmp_b)

    obj = finish_part_object("Airin_Part_Hair_Main", bm, [mats["hair"]], rig_obj, subsurf_levels=1)
    vg = obj.vertex_groups.new(name="Head")
    vg.add(list(range(len(obj.data.vertices))), 1.0, 'REPLACE')
    return obj


# =============================================================================
# PART 3: Airin_Part_Hair_Twintails (Plush flowing S-curve twintails, smooth harmonious bun + curled tips)
# =============================================================================
def build_twintails(rig_obj, mats):
    bm_l = bmesh.new()

    # 1. Core Plush Twin-Bun + Main S-Wave Tail (wider, rounder harmonious main body matching airin.png!)
    main_tail = [
        (Vector((0.120, -0.012, 0.838)), 0.038, 0.036),
        (Vector((0.184, -0.006, 0.868)), 0.064, 0.056),  # plush high round twin-bun!
        (Vector((0.220,  0.022, 0.812)), 0.064, 0.056),
        (Vector((0.208,  0.054, 0.720)), 0.056, 0.048),
        (Vector((0.186,  0.074, 0.614)), 0.048, 0.042),
        (Vector((0.190,  0.094, 0.510)), 0.050, 0.044),
        (Vector((0.226,  0.096, 0.418)), 0.045, 0.038),
        (Vector((0.270,  0.086, 0.374)), 0.028, 0.024),
        (Vector((0.292,  0.072, 0.398)), 0.013, 0.011),
        (Vector((0.285,  0.066, 0.422)), 0.003, 0.003),
    ]
    add_strand_to_bmesh(bm_l, main_tail, profile="hair_lens", segs=20, samples_per_seg=6,
                        up_hint=Vector((0.5, 0.86, 0.0)), twist_deg=30.0)

    # 2. Outer Sculpted Flow Sheet (wraps cleanly along outer edge with soft sculpted ridge, not a separate tube!)
    outer_strand = [
        (Vector((0.146, -0.014, 0.854)), 0.028, 0.018),
        (Vector((0.214, -0.006, 0.850)), 0.042, 0.024),
        (Vector((0.244,  0.020, 0.785)), 0.040, 0.022),
        (Vector((0.230,  0.048, 0.695)), 0.034, 0.020),
        (Vector((0.212,  0.072, 0.598)), 0.030, 0.018),
        (Vector((0.222,  0.088, 0.500)), 0.034, 0.020),
        (Vector((0.258,  0.082, 0.422)), 0.026, 0.016),
        (Vector((0.288,  0.066, 0.390)), 0.012, 0.008),
        (Vector((0.296,  0.058, 0.414)), 0.003, 0.003),
    ]
    add_strand_to_bmesh(bm_l, outer_strand, profile="hair_sheet", segs=16, samples_per_seg=6,
                        up_hint=Vector((0.92, -0.35, 0.0)), twist_deg=-15.0)

    # 3. Inner-Back Flowing Sheet (graceful silhouette in back view!)
    inner_strand = [
        (Vector((0.124,  0.018, 0.844)), 0.028, 0.018),
        (Vector((0.172,  0.048, 0.852)), 0.038, 0.024),
        (Vector((0.192,  0.082, 0.775)), 0.036, 0.022),
        (Vector((0.174,  0.100, 0.672)), 0.032, 0.020),
        (Vector((0.160,  0.108, 0.568)), 0.032, 0.020),
        (Vector((0.174,  0.116, 0.470)), 0.030, 0.018),
        (Vector((0.210,  0.110, 0.392)), 0.020, 0.014),
        (Vector((0.244,  0.098, 0.366)), 0.008, 0.006),
        (Vector((0.258,  0.090, 0.382)), 0.003, 0.003),
    ]
    add_strand_to_bmesh(bm_l, inner_strand, profile="hair_sheet", segs=16, samples_per_seg=6,
                        up_hint=Vector((0.2, 0.98, 0.0)))

    # 4. Cute Mid-Height Outer Flare Curl (below ear wing, signature airin silhouette!)
    mid_curl = [
        (Vector((0.168,  0.018, 0.720)), 0.024, 0.016),
        (Vector((0.198,  0.024, 0.648)), 0.028, 0.018),
        (Vector((0.218,  0.022, 0.598)), 0.022, 0.014),
        (Vector((0.240,  0.014, 0.590)), 0.012, 0.009),
        (Vector((0.248,  0.010, 0.612)), 0.003, 0.003),
    ]
    add_strand_to_bmesh(bm_l, mid_curl, profile="hair_lens", segs=14, samples_per_seg=5,
                        up_hint=Vector((0.8, -0.6, 0.0)))

    # 5. Front-Peeking Lower Wave Strand
    front_sub = [
        (Vector((0.160,  0.024, 0.690)), 0.022, 0.014),
        (Vector((0.168,  0.048, 0.590)), 0.026, 0.016),
        (Vector((0.166,  0.066, 0.490)), 0.028, 0.018),
        (Vector((0.192,  0.070, 0.412)), 0.022, 0.014),
        (Vector((0.236,  0.062, 0.376)), 0.011, 0.008),
        (Vector((0.252,  0.056, 0.396)), 0.003, 0.003),
    ]
    add_strand_to_bmesh(bm_l, front_sub, profile="hair_sheet", segs=14, samples_per_seg=5,
                        up_hint=Vector((0.3, -0.95, 0.0)))

    mirror_bmesh_x(bm_l)

    obj = finish_part_object("Airin_Part_Hair_Twintails", bm_l, [mats["hair"]], rig_obj, subsurf_levels=1)

    bones_l = ["Head", "Hair_Twin_1.L", "Hair_Twin_2.L", "Hair_Twin_3.L", "Hair_Twin_4.L"]
    bones_r = ["Head", "Hair_Twin_1.R", "Hair_Twin_2.R", "Hair_Twin_3.R", "Hair_Twin_4.R"]
    vgs = {bn: obj.vertex_groups.new(name=bn) for bn in set(bones_l + bones_r)}
    centers_z = [0.855, 0.775, 0.645, 0.520, 0.395]
    sigma = 0.088

    for i, v in enumerate(obj.data.vertices):
        p = v.co
        side_bones = bones_l if p.x >= 0.0 else bones_r
        ws = []
        for idx_b, cz in enumerate(centers_z):
            w = math.exp(-0.5 * (((p.z - cz) / sigma) ** 2))
            if idx_b == 0:
                w *= max(0.05, min(1.0, (0.185 - abs(p.x)) / 0.055))
            ws.append(w)
        s = sum(ws) or 1.0
        for bn, w in zip(side_bones, ws):
            wn = w / s
            if wn > 1e-4:
                vgs[bn].add([i], wn, 'REPLACE')
    return obj


# =============================================================================
# PART 4: Airin_Part_EarWings (2-layer 6-blade sculpted pearl feathers)
# =============================================================================
def build_ear_wings(rig_obj, mats):
    bm_l = bmesh.new()
    root_base = Vector((0.136, -0.026, 0.668))

    feathers = [
        (Vector((0.002,  0.004,  0.014)), Vector((0.052,  0.002,  0.036)), Vector((0.098,  0.014,  0.062)), 0.0165, 0.0052, Vector((0.0, -1.0, 0.2))),
        (Vector((0.002,  0.002,  0.004)), Vector((0.050,  0.006,  0.012)), Vector((0.092,  0.018,  0.024)), 0.0155, 0.0048, Vector((0.0, -1.0, 0.1))),
        (Vector((0.002,  0.000, -0.006)), Vector((0.046,  0.008, -0.010)), Vector((0.082,  0.020, -0.010)), 0.0140, 0.0045, Vector((0.0, -1.0, 0.0))),
        (Vector((0.004, -0.008,  0.006)), Vector((0.040, -0.012,  0.016)), Vector((0.072, -0.006,  0.028)), 0.0125, 0.0042, Vector((0.0, -1.0, 0.2))),
        (Vector((0.004, -0.009, -0.004)), Vector((0.036, -0.012, -0.010)), Vector((0.066, -0.006, -0.014)), 0.0115, 0.0040, Vector((0.0, -1.0, 0.0))),
        (Vector((0.004, -0.006, -0.014)), Vector((0.030, -0.008, -0.026)), Vector((0.052, -0.002, -0.038)), 0.0100, 0.0036, Vector((0.0, -1.0, -0.2))),
    ]
    for r_off, m_off, t_off, w_mid, th_mid, up_h in feathers:
        pts = [
            (root_base + r_off, w_mid * 0.55, th_mid * 0.85),
            (root_base + m_off * 0.55, w_mid * 0.92, th_mid),
            (root_base + m_off, w_mid * 1.00, th_mid * 0.95),
            (root_base + m_off.lerp(t_off, 0.65), w_mid * 0.72, th_mid * 0.72),
            (root_base + t_off, w_mid * 0.16, th_mid * 0.30),
        ]
        add_strand_to_bmesh(bm_l, pts, profile="feather", segs=14, samples_per_seg=4, up_hint=up_h)

    bmesh.ops.create_uvsphere(
        bm_l, u_segments=14, v_segments=10, radius=0.015,
        matrix=Matrix.Translation(root_base + Vector((0.008, -0.003, 0.0))) @ Matrix.Diagonal((0.9, 0.85, 1.35, 1.0)),
    )
    mirror_bmesh_x(bm_l)

    obj = finish_part_object("Airin_Part_EarWings", bm_l, [mats["wing"]], rig_obj, subsurf_levels=1)
    vg_h = obj.vertex_groups.new(name="Head")
    vg_l = obj.vertex_groups.new(name="Wing_Ear.L")
    vg_r = obj.vertex_groups.new(name="Wing_Ear.R")
    for i, v in enumerate(obj.data.vertices):
        w_wing = max(0.0, min(1.0, (abs(v.co.x) - 0.138) / 0.028))
        w_head = 1.0 - w_wing
        if w_head > 1e-4:
            vg_h.add([i], w_head, 'REPLACE')
        if w_wing > 1e-4:
            (vg_l if v.co.x >= 0 else vg_r).add([i], w_wing, 'REPLACE')
    return obj


def render_diag(out_dir):
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
        prefs.compute_device_type = 'OPTIX'
        prefs.get_devices()
        for d in prefs.devices:
            d.use = True
        scene.cycles.device = 'GPU'
    except Exception:
        scene.cycles.device = 'CPU'
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 768
    scene.render.resolution_y = 768
    scene.render.film_transparent = False
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.exposure = -0.35

    if scene.world and scene.world.use_nodes:
        bg = next((n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND'), None)
        if bg:
            bg.inputs[0].default_value = (0.36, 0.36, 0.39, 1.0)
            bg.inputs[1].default_value = 0.55

    for o in list(bpy.data.objects):
        if o.type == 'LIGHT':
            bpy.data.objects.remove(o, do_unlink=True)
    for nm, loc, tgt, en, sz in [
        ("Key",  (1.2, -1.7, 1.5), (0.0, 0.0, 0.45), 32.0, 1.4),
        ("Fill", (-1.4, -1.5, 1.1), (0.0, 0.0, 0.45), 16.0, 1.8),
        ("Rim",  (0.0, 1.8, 1.4), (0.0, 0.0, 0.50), 24.0, 1.6),
    ]:
        ld = bpy.data.lights.new(nm, 'AREA')
        ld.energy = en
        ld.size = sz
        lo = bpy.data.objects.new(nm, ld)
        scene.collection.objects.link(lo)
        lo.location = Vector(loc)
        lo.rotation_euler = (Vector(tgt) - lo.location).to_track_quat('-Z', 'Y').to_euler()

    cam = scene.camera
    if not cam:
        cam_data = bpy.data.cameras.new("DiagCam")
        cam = bpy.data.objects.new("DiagCam", cam_data)
        scene.collection.objects.link(cam)
        scene.camera = cam
    cam.data.lens = 55.0

    shots = [
        ("01_head_front.png", (0.0, -1.05, 0.77), (0.0, -0.02, 0.76)),
        ("02_head_back.png",  (0.0,  1.05, 0.75), (0.0,  0.00, 0.73)),
        ("03_head_side.png",  (1.15, -0.15, 0.75), (0.0,  0.00, 0.73)),
        ("04_full_front.png", (0.0, -2.05, 0.48), (0.0,  0.00, 0.46)),
    ]
    for fname, loc, tgt in shots:
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(out_dir, fname)
        bpy.ops.render.render(write_still=True)


def main():
    bpy.ops.wm.open_mainfile(filepath=IN_BLEND)
    rig_obj = bpy.data.objects["Airin_Rig"]
    rig_obj.data.pose_position = 'REST'
    mats = get_or_make_v3_materials()

    tiara = build_tiara(rig_obj, mats)
    hair_main = build_hair_main(rig_obj, mats)
    twintails = build_twintails(rig_obj, mats)
    wings = build_ear_wings(rig_obj, mats)

    for o in [tiara, hair_main, twintails, wings]:
        vs = o.data.vertices
        kd = kdtree.KDTree(len(vs))
        for i, v in enumerate(vs):
            kd.insert(v.co, i)
        kd.balance()
        max_e = max(kd.find(Vector((-v.co.x, v.co.y, v.co.z)))[2] for v in vs)
        print(f"PART {o.name}: verts={len(vs)} polys={len(o.data.polygons)} sym_max_err={max_e:.7f}")

    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("SAVED STEP2 v2 HEAD:", OUT_BLEND)
    render_diag(DIAG_DIR)


if __name__ == "__main__":
    main()
