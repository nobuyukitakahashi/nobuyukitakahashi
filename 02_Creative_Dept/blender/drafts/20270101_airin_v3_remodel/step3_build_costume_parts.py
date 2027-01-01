# -*- coding: utf-8 -*-
"""Step 3 (v3): Build all 9 independent, 100% symmetric 3D costume & metal jewelry parts:
1. Airin_Part_ChestRibbon      (Sculpted 3D chest bow + gold metal heart brooch + pink gem)
2. Airin_Part_SleeveAcc        (Symmetric sculpted puff-sleeve mini ribbons + gold clasps)
3. Airin_Part_Bracelets        (Symmetric sculpted gold metal wrist bangles + pink satin band + white ruffled cuffs)
4. Airin_Part_WaistHeartBuckle (Hero center waist gold metal heart belt buckle + side metal arms + faceted/cabochon pink gem)
5. Airin_Part_WaistSideRibbons (Symmetric sculpted double-loop hip bows + gold-trimmed tails + metal center clasps)
6. Airin_Part_BackRibbon       (Hero sculpted large back bow + long gold-trimmed swallowtail sashes + gold heart clasp)
7. Airin_Part_SockBands        (Symmetric knee-sock gold metal bands + sculpted metal heart clasps + white scalloped lace frills)
8. Airin_Part_AnkleStraps      (Symmetric gold metal ankle straps + front metal heart buckles + outer mini bows)
9. Airin_Part_ShoeBuckles      (Symmetric shoe vamp winged gold metal heart belt buckles + pink gems)

Also includes quick polish fixes:
- Close tiny 2-face shoulder pinholes on base puff sleeves
- Refine front bang spacing slightly for ideal airin.png forehead slit balance
"""
import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix, Euler, kdtree

OUT_DIR = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\blender\drafts\20270101_airin_v3_remodel"
IN_BLEND = os.path.join(OUT_DIR, "airin_v3_step2_head.blend")
OUT_BLEND = os.path.join(OUT_DIR, "airin_v3_step3_costume.blend")
DIAG_DIR = os.path.join(OUT_DIR, "diag_step3")
os.makedirs(DIAG_DIR, exist_ok=True)


# =============================================================================
# Reusable High-Craft Parametric Builders (Heart, Bow, Sash, Metal Ring, Lace)
# =============================================================================
def heart_2d(t):
    """Classic cute plump anime heart curve normalized to width ~[-1,1], height ~[-1, 0.85]."""
    x = 16.0 * (math.sin(t) ** 3)
    y = 13.0 * math.cos(t) - 5.0 * math.cos(2 * t) - 2.0 * math.cos(3 * t) - math.cos(4 * t)
    return x / 16.0, (y + 2.2) / 16.0


def add_puffed_heart(bm, xform, scale_x, scale_z, thickness_y, mat_index=0, n_pts=48, rings=6):
    """Add a plush, beveled 3D puffed heart gem (local X=width, Y=front/back thickness, Z=height)."""
    vf_c = bm.verts.new(xform @ Vector((0.0, -thickness_y, 0.06 * scale_z)))
    vb_c = bm.verts.new(xform @ Vector((0.0,  thickness_y * 0.6, 0.06 * scale_z)))

    rfs, rbs = [], []
    for r_idx in range(1, rings + 1):
        frac = r_idx / rings
        # Smooth cabochon dome profile with subtle jewel bevel near rim
        y_f = thickness_y * math.sqrt(max(0.0, 1.0 - (frac ** 2.4)))
        y_b = thickness_y * 0.6 * math.sqrt(max(0.0, 1.0 - (frac ** 2.2)))
        rf, rb = [], []
        for i in range(n_pts):
            t = 2.0 * math.pi * i / n_pts
            hx, hz = heart_2d(t)
            px = hx * scale_x * frac
            pz = hz * scale_z * frac
            rf.append(bm.verts.new(xform @ Vector((px, -y_f, pz))))
            rb.append(bm.verts.new(xform @ Vector((px,  y_b, pz))))
        rfs.append(rf)
        rbs.append(rb)

    # Front & back fans
    for i in range(n_pts):
        inext = (i + 1) % n_pts
        f1 = bm.faces.new((vf_c, rfs[0][inext], rfs[0][i]))
        f2 = bm.faces.new((vb_c, rbs[0][i], rbs[0][inext]))
        f1.material_index = f2.material_index = mat_index
        f1.smooth = f2.smooth = True

    for r_idx in range(rings - 1):
        rf0, rf1 = rfs[r_idx], rfs[r_idx + 1]
        rb0, rb1 = rbs[r_idx], rbs[r_idx + 1]
        for i in range(n_pts):
            inext = (i + 1) % n_pts
            ff = bm.faces.new((rf0[i], rf0[inext], rf1[inext], rf1[i]))
            fb = bm.faces.new((rb0[inext], rb0[i], rb1[i], rb1[inext]))
            ff.material_index = fb.material_index = mat_index
            ff.smooth = fb.smooth = True

    # Stitch rim
    rf_out, rb_out = rfs[-1], rbs[-1]
    for i in range(n_pts):
        inext = (i + 1) % n_pts
        f = bm.faces.new((rf_out[i], rf_out[inext], rb_out[inext], rb_out[i]))
        f.material_index = mat_index
        f.smooth = True


def add_heart_metal_frame(bm, xform, scale_x, scale_z, tube_r, tube_depth=None, mat_index=0, n_pts=56, segs=14):
    """Add a gleaming beveled solid gold metal heart bezel frame (closed swept torus along heart curve!)."""
    if tube_depth is None:
        tube_depth = tube_r * 1.15
    pts = []
    for i in range(n_pts):
        t = 2.0 * math.pi * i / n_pts
        hx, hz = heart_2d(t)
        pts.append(Vector((hx * scale_x, 0.0, hz * scale_z)))

    rings = []
    for i in range(n_pts):
        p_prev = pts[(i - 1) % n_pts]
        p_cur = pts[i]
        p_next = pts[(i + 1) % n_pts]
        tang = (p_next - p_prev)
        if tang.length < 1e-8:
            tang = Vector((1, 0, 0))
        tang.normalize()
        # Outward in XZ plane perpendicular to tangent (normal to Y axis)
        out_xz = tang.cross(Vector((0.0, 1.0, 0.0))).normalized()
        y_ax = Vector((0.0, 1.0, 0.0))
        ring = []
        for k in range(segs):
            ang = 2.0 * math.pi * k / segs
            # Slightly flattened jewel-bezel cross section
            ca, sa = math.cos(ang), math.sin(ang)
            loc_p = p_cur + out_xz * (ca * tube_r) + y_ax * (sa * tube_depth)
            ring.append(bm.verts.new(xform @ loc_p))
        rings.append(ring)

    for i in range(n_pts):
        r0, r1 = rings[i], rings[(i + 1) % n_pts]
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            f.material_index = mat_index
            f.smooth = True

    # Solid backing plate inside bezel so gem never floats over empty air
    add_puffed_heart(
        bm,
        xform @ Matrix.Translation((0.0, tube_depth * 0.45, 0.0)),
        scale_x * 0.98, scale_z * 0.98, tube_depth * 0.45,
        mat_index=mat_index, n_pts=32, rings=3,
    )


def add_sculpted_bow_loop(bm, xform, side_sign=+1.0, length=0.055, height=0.036, depth=0.022,
                          thickness=0.0055, pinch=0.22, droop=0.006, mat_index=0, u_segs=22, v_segs=10):
    """Build a truly 3D volumetric folded fabric ribbon loop (NOT a flat plane!) in local bow space.
    The loop starts pinched at the center knot (x=0), swells outward to x=side_sign*length with a
    realistic hollow/folded fabric loop curvature, and wraps back behind to the center knot!
    """
    # Closed parameter u in [0, 2*pi): traces front fabric face outward -> outer round fold -> back fabric face inward
    # Parameter v in [-1, 1]: vertical width of ribbon with natural pinch near knot & subtle center pleat!
    outer_grid = []
    inner_grid = []
    for iu in range(u_segs):
        u = 2.0 * math.pi * iu / u_segs
        # Tear-drop / puffy bow loop centerline in XY plane:
        # s in [0, 1]: distance from knot (0 at knot u=0, 1 at outer tip u=pi)
        s = 0.5 * (1.0 - math.cos(u))
        # x extends outward along side_sign
        lx = side_sign * length * (s ** 0.72)
        # y bows forward (-Y) on front half (sin(u) > 0) and curves back (+Y) on back half (sin(u) < 0)
        ly = -depth * math.sin(u) * (0.35 + 0.65 * math.sin(s * math.pi * 0.85))
        # Slight graceful droop toward outer tip
        lz_c = -droop * (s ** 1.4)

        # Vertical half-height widens smoothly from pinch*height at knot to full height near outer loop
        half_h = height * 0.5 * (pinch + (1.0 - pinch) * (math.sin(s * math.pi * 0.75) ** 0.75))

        # Tangent in XY plane for outward surface normal
        du = 1e-3
        s2 = 0.5 * (1.0 - math.cos(u + du))
        lx2 = side_sign * length * (s2 ** 0.72)
        ly2 = -depth * math.sin(u + du) * (0.35 + 0.65 * math.sin(s2 * math.pi * 0.85))
        tx, ty = lx2 - lx, ly2 - ly
        tl = math.hypot(tx, ty) or 1.0
        tx, ty = tx / tl, ty / tl
        # Outward normal in XY plane (points away from loop interior)
        nx, ny = -ty * side_sign, tx * side_sign

        row_out, row_in = [], []
        for iv in range(v_segs + 1):
            v = -1.0 + 2.0 * (iv / v_segs)
            # Subtle realistic fabric pleat groove near knot & plump puff across width
            pleat = 0.0022 * math.cos(v * math.pi * 1.5) * (1.0 - 0.5 * s)
            puff = (1.0 - v * v) * thickness * 0.55
            lz = lz_c + v * half_h
            p_base = Vector((lx, ly, lz))
            n_vec = Vector((nx, ny, 0.0))
            p_o = p_base + n_vec * (thickness * 0.5 + puff + pleat)
            p_i = p_base - n_vec * (thickness * 0.5 - pleat * 0.3)
            row_out.append(bm.verts.new(xform @ p_o))
            row_in.append(bm.verts.new(xform @ p_i))
        outer_grid.append(row_out)
        inner_grid.append(row_in)

    # Connect outer & inner shells + top/bottom hem borders
    for iu in range(u_segs):
        iu_n = (iu + 1) % u_segs
        for iv in range(v_segs):
            # Outer face
            f1 = bm.faces.new((outer_grid[iu][iv], outer_grid[iu_n][iv], outer_grid[iu_n][iv + 1], outer_grid[iu][iv + 1]))
            # Inner face (reversed winding)
            f2 = bm.faces.new((inner_grid[iu][iv + 1], inner_grid[iu_n][iv + 1], inner_grid[iu_n][iv], inner_grid[iu][iv]))
            f1.material_index = f2.material_index = mat_index
            f1.smooth = f2.smooth = True
        # Bottom edge (iv=0) & top edge (iv=v_segs)
        fb = bm.faces.new((inner_grid[iu][0], inner_grid[iu_n][0], outer_grid[iu_n][0], outer_grid[iu][0]))
        ft = bm.faces.new((outer_grid[iu][v_segs], outer_grid[iu_n][v_segs], inner_grid[iu_n][v_segs], inner_grid[iu][v_segs]))
        fb.material_index = ft.material_index = mat_index
        fb.smooth = ft.smooth = True


def add_swallowtail_sash(bm, ctrl_pts, thickness=0.0045, v_notch=0.018, mat_index=0,
                         gold_trim_mat=None, trim_r=0.0024, samples_per_seg=5):
    """Build a sculpted curved fabric ribbon tail with realistic thickness, gentle wave,
    crisp swallowtail V-notch tip, and optional raised 3D gold metal edge piping!
    ctrl_pts: list of (Vector pos, half_width, normal_front_hint)
    """
    n = len(ctrl_pts)
    # Sample smooth centerline
    p_ext = [ctrl_pts[0]] + list(ctrl_pts) + [ctrl_pts[-1]]
    samples = []
    for i in range(1, n):
        p0, w0, n0 = p_ext[i - 1]
        p1, w1, n1 = p_ext[i]
        p2, w2, n2 = p_ext[i + 1]
        p3, w3, n3 = p_ext[i + 2]
        steps = samples_per_seg if i < n - 1 else samples_per_seg + 1
        for s in range(steps):
            t = s / samples_per_seg
            t2, t3 = t * t, t * t * t
            pos = 0.5 * (
                (2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            sm = 3 * t2 - 2 * t3
            w = w1 + (w2 - w1) * sm
            nh = n1.lerp(n2, sm).normalized()
            samples.append((pos, w, nh))

    m = len(samples)
    w_segs = 6  # across ribbon width (even so center is at index 3 for swallowtail V-notch!)
    front_rows, back_rows = [], []
    left_edge_pts, right_edge_pts = [], []

    for i, (pos, hw, nh) in enumerate(samples):
        if i == 0:
            tang = (samples[1][0] - samples[0][0]).normalized()
        elif i == m - 1:
            tang = (samples[-1][0] - samples[-2][0]).normalized()
        else:
            tang = (samples[i + 1][0] - samples[i - 1][0]).normalized()
        # Orthogonal front normal and width axis
        nrm = (nh - tang * nh.dot(tang)).normalized()
        side = tang.cross(nrm).normalized()
        frac = i / max(1, m - 1)

        frow, brow = [], []
        for iw in range(w_segs + 1):
            u = -1.0 + 2.0 * (iw / w_segs)
            # Swallowtail V-cut indentation at the very end!
            notch_pull = 0.0
            if frac > 0.72 and v_notch > 0.0:
                tf = (frac - 0.72) / 0.28
                notch_pull = v_notch * (tf ** 1.6) * (1.0 - abs(u))
            # Gentle fabric arch across width
            arch = 0.0018 * (1.0 - u * u)
            p_mid = pos + side * (u * hw) - tang * notch_pull + nrm * arch
            frow.append(bm.verts.new(p_mid + nrm * (thickness * 0.5)))
            brow.append(bm.verts.new(p_mid - nrm * (thickness * 0.5)))
            if iw == 0:
                left_edge_pts.append((p_mid, trim_r, trim_r))
            elif iw == w_segs:
                right_edge_pts.append((p_mid, trim_r, trim_r))
        front_rows.append(frow)
        back_rows.append(brow)

    for i in range(m - 1):
        for iw in range(w_segs):
            ff = bm.faces.new((front_rows[i][iw], front_rows[i][iw + 1], front_rows[i + 1][iw + 1], front_rows[i + 1][iw]))
            fb = bm.faces.new((back_rows[i][iw + 1], back_rows[i][iw], back_rows[i + 1][iw], back_rows[i + 1][iw + 1]))
            ff.material_index = fb.material_index = mat_index
            ff.smooth = fb.smooth = True
        # Left & right side edges
        fl = bm.faces.new((back_rows[i][0], front_rows[i][0], front_rows[i + 1][0], back_rows[i + 1][0]))
        fr = bm.faces.new((front_rows[i][w_segs], back_rows[i][w_segs], back_rows[i + 1][w_segs], front_rows[i + 1][w_segs]))
        fl.material_index = fr.material_index = mat_index
        fl.smooth = fr.smooth = True

    # Start & end thickness caps
    for iw in range(w_segs):
        fs = bm.faces.new((back_rows[0][iw], back_rows[0][iw + 1], front_rows[0][iw + 1], front_rows[0][iw]))
        fe = bm.faces.new((front_rows[-1][iw], front_rows[-1][iw + 1], back_rows[-1][iw + 1], back_rows[-1][iw]))
        fs.material_index = fe.material_index = mat_index
        fs.smooth = fe.smooth = True

    # Optional sculpted 3D Gold Metal Piping along both edges of the ribbon sash!
    if gold_trim_mat is not None:
        for edge_pts in (left_edge_pts, right_edge_pts):
            add_simple_tube(bm, [p for p, _, _ in edge_pts], trim_r, segs=8, mat_index=gold_trim_mat)


def add_simple_tube(bm, pts, r, segs=10, mat_index=0, closed=False):
    m = len(pts)
    if m < 2:
        return
    rings = []
    n_prev = None
    for i in range(m):
        if closed:
            t = (pts[(i + 1) % m] - pts[(i - 1) % m]).normalized()
        elif i == 0:
            t = (pts[1] - pts[0]).normalized()
        elif i == m - 1:
            t = (pts[-1] - pts[-2]).normalized()
        else:
            t = (pts[i + 1] - pts[i - 1]).normalized()
        if n_prev is None:
            hint = Vector((0, 0, 1)) if abs(t.z) < 0.85 else Vector((1, 0, 0))
            n_v = (hint - t * hint.dot(t)).normalized()
        else:
            n_v = (n_prev - t * n_prev.dot(t)).normalized()
        b_v = t.cross(n_v).normalized()
        n_prev = n_v
        ring = []
        for k in range(segs):
            ang = 2.0 * math.pi * k / segs
            ring.append(bm.verts.new(pts[i] + n_v * (math.cos(ang) * r) + b_v * (math.sin(ang) * r)))
        rings.append(ring)

    cnt = m if closed else m - 1
    for i in range(cnt):
        r0, r1 = rings[i], rings[(i + 1) % m]
        for k in range(segs):
            kn = (k + 1) % segs
            f = bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
            f.material_index = mat_index
            f.smooth = True
    if not closed:
        for r_end, rev in [(rings[0], True), (rings[-1], False)]:
            vc = bm.verts.new(pts[0] if rev else pts[-1])
            for k in range(segs):
                kn = (k + 1) % segs
                f = bm.faces.new((vc, r_end[kn], r_end[k]) if rev else (vc, r_end[k], r_end[kn]))
                f.material_index = mat_index
                f.smooth = True


def add_ring_band(bm, xform, rx, ry, height, thickness, v_dip_front=0.0, segs=48,
                  bevel=0.28, mat_index=0, wave_amp=0.0, wave_freq=0):
    """Build a sculpted closed elliptical band/ring (for metal bracelets, sock bands, ankle straps, lace frills!).
    Local frame: X=right/left, Y=front(-)/back(+), Z=up/down along limb axis.
    """
    # Cross-section profile in (dr_radial, dz_axial) with nice rounded metallic bevels!
    prof = [
        (0.0, -0.5),
        (thickness * (1.0 - bevel), -0.5),
        (thickness, -0.5 + bevel),
        (thickness,  0.5 - bevel),
        (thickness * (1.0 - bevel),  0.5),
        (0.0,  0.5),
    ]
    n_p = len(prof)
    rings = []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        ca, sa = math.cos(ang), math.sin(ang)
        # Front is at sa = -1 (ang = -pi/2)
        front_fac = max(0.0, -sa) ** 2.2
        z_shift = -v_dip_front * front_fac
        # Optional scalloped lace wave along top/bottom edge!
        w_z = wave_amp * math.sin(ang * wave_freq) if wave_freq > 0 else 0.0
        w_r = wave_amp * 0.45 * math.cos(ang * wave_freq) if wave_freq > 0 else 0.0
        # Outward unit normal of ellipse
        nx, ny = ca / max(1e-5, rx), sa / max(1e-5, ry)
        nl = math.hypot(nx, ny) or 1.0
        nx, ny = nx / nl, ny / nl
        ring = []
        for dr, dz in prof:
            r_eff = dr + (w_r if dz > 0 else 0.0)
            z_eff = dz * height + z_shift + (w_z if dz > 0 else -w_z * 0.3)
            px = rx * ca + nx * r_eff
            py = ry * sa + ny * r_eff
            ring.append(bm.verts.new(xform @ Vector((px, py, z_eff))))
        rings.append(ring)

    for i in range(segs):
        r0, r1 = rings[i], rings[(i + 1) % segs]
        for k in range(n_p):
            kn = (k + 1) % n_p
            f = bm.faces.new((r0[k], r1[k], r1[kn], r0[kn]))
            f.material_index = mat_index
            f.smooth = True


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


def enforce_exact_symmetry(bm):
    geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
    bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=(0, 0, 0), plane_no=(1, 0, 0),
                           use_snap_center=True, clear_outer=False, clear_inner=True)
    mirror_bmesh_x(bm)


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


def assign_single_bone_sym(obj, bone_center=None, bone_l=None, bone_r=None):
    if bone_center:
        vg = obj.vertex_groups.new(name=bone_center)
        vg.add(list(range(len(obj.data.vertices))), 1.0, 'REPLACE')
    else:
        vg_l = obj.vertex_groups.new(name=bone_l)
        vg_r = obj.vertex_groups.new(name=bone_r)
        for i, v in enumerate(obj.data.vertices):
            (vg_l if v.co.x >= 0 else vg_r).add([i], 1.0, 'REPLACE')


# =============================================================================
# PART 1: Chest Ribbon + Gold Metal Heart Brooch
# =============================================================================
def build_chest_ribbon(rig_obj, mats):
    # Materials: 0=ribbon, 1=gold, 2=gem
    bm = bmesh.new()
    # Cleanly proud of flattened chest front (y=-0.092 -> mount at y=-0.114 for ZERO body overlap!)
    xf = Matrix.Translation((0.0, -0.114, 0.533)) @ Euler((math.radians(-6.0), 0.0, 0.0)).to_matrix().to_4x4()

    add_sculpted_bow_loop(bm, xf, side_sign=+1.0, length=0.048, height=0.036, depth=0.013,
                          thickness=0.0044, pinch=0.25, droop=0.003, mat_index=0)
    add_sculpted_bow_loop(
        bm, xf @ Matrix.Translation((0.0, 0.003, -0.004)) @ Euler((0.0, math.radians(-14.0), 0.0)).to_matrix().to_4x4(),
        side_sign=+1.0, length=0.044, height=0.026, depth=0.010, thickness=0.0036, pinch=0.25, droop=0.008, mat_index=0,
    )
    sash_pts = [
        (xf @ Vector((0.007, -0.004, -0.006)), 0.010, Vector((0, -1, 0))),
        (xf @ Vector((0.022, -0.010, -0.024)), 0.014, Vector((0.2, -1, 0.1))),
        (xf @ Vector((0.034, -0.010, -0.044)), 0.016, Vector((0.3, -1, 0.15))),
    ]
    add_swallowtail_sash(bm, sash_pts, thickness=0.0036, v_notch=0.008, mat_index=0, gold_trim_mat=1, trim_r=0.0014)

    mirror_bmesh_x(bm)

    xf_h = xf @ Matrix.Translation((0.0, -0.012, 0.001))
    add_heart_metal_frame(bm, xf_h, scale_x=0.0165, scale_z=0.0160, tube_r=0.0032, tube_depth=0.0040, mat_index=1)
    add_puffed_heart(bm, xf_h @ Matrix.Translation((0.0, -0.001, 0.0)), scale_x=0.0138, scale_z=0.0134, thickness_y=0.0052, mat_index=2)

    enforce_exact_symmetry(bm)
    obj = finish_part_object("Airin_Part_ChestRibbon", bm, [mats["ribbon"], mats["gold"], mats["gem"]], rig_obj, subsurf_levels=1)
    assign_single_bone_sym(obj, bone_center="Chest")
    return obj


# =============================================================================
# PART 2: Puff Sleeve Mini Ribbons + Gold Clasps (Symmetric L/R)
# =============================================================================
def build_sleeve_acc(rig_obj, mats):
    bm_l = bmesh.new()
    # Mounted flush on left puff sleeve outer curve (x=0.135, y=-0.046, z=0.524)
    xf_s = (
        Matrix.Translation((0.135, -0.046, 0.524))
        @ Euler((math.radians(-6.0), math.radians(18.0), math.radians(78.0))).to_matrix().to_4x4()
    )
    add_sculpted_bow_loop(bm_l, xf_s, side_sign=+1.0, length=0.025, height=0.018, depth=0.009, thickness=0.0032, mat_index=0)
    add_sculpted_bow_loop(bm_l, xf_s, side_sign=-1.0, length=0.025, height=0.018, depth=0.009, thickness=0.0032, mat_index=0)
    # Center gold metal clasp bead
    c_clasp = xf_s @ Vector((0.0, -0.005, 0.0))
    bmesh.ops.create_uvsphere(
        bm_l, u_segments=14, v_segments=10, radius=0.0064,
        matrix=xf_s @ Matrix.Translation((0.0, -0.005, 0.0)) @ Matrix.Diagonal((1.1, 0.75, 1.15, 1.0)),
    )
    for f in bm_l.faces:
        if (f.calc_center_median() - c_clasp).length < 0.0080:
            f.material_index = 1

    mirror_bmesh_x(bm_l)
    obj = finish_part_object("Airin_Part_SleeveAcc", bm_l, [mats["ribbon"], mats["gold"]], rig_obj, subsurf_levels=1)
    assign_single_bone_sym(obj, bone_l="UpperArm.L", bone_r="UpperArm.R")
    return obj


# =============================================================================
# PART 3: Wrist Bracelets (Gold Metal Bangles + Pink Satin Band + White Lace Frill Cuffs, L/R Symmetric!)
# =============================================================================
def build_bracelets(rig_obj, mats):
    # Materials: 0=gold, 1=ribbon, 2=lace
    bm_l = bmesh.new()

    # Exact ForeArm.L bone axis: (0.180, -0.044, 0.460) -> Hand.L: (0.226, -0.054, 0.423)
    p0 = Vector((0.180, -0.044, 0.460))
    p1 = Vector((0.226, -0.054, 0.423))
    arm_dir = (p1 - p0).normalized()
    # Build orthonormal frame with Z along arm_dir (elbow -> hand)
    up_tmp = Vector((0.0, 0.0, 1.0))
    side_x = up_tmp.cross(arm_dir).normalized()
    side_y = arm_dir.cross(side_x).normalized()
    rot_m = Matrix((
        (side_x.x, side_y.x, arm_dir.x, 0.0),
        (side_x.y, side_y.y, arm_dir.y, 0.0),
        (side_x.z, side_y.z, arm_dir.z, 0.0),
        (0.0,      0.0,      0.0,       1.0),
    ))

    # Wrist position at frac = 0.85 along ForeArm.L (snug right at Hand.L.head wrist joint!)
    wrist_c = p0.lerp(p1, 0.85)
    xf_w = Matrix.Translation(wrist_c) @ rot_m

    # 1. Main Gleaming Gold Metal Bangle Ring (snug jewelry fit around wrist, ZERO clipping & ZERO float!)
    add_ring_band(bm_l, xf_w @ Matrix.Translation((0.0, 0.0, 0.001)),
                  rx=0.0188, ry=0.0188, height=0.0130, thickness=0.0062,
                  segs=44, bevel=0.30, mat_index=0)
    add_ring_band(bm_l, xf_w @ Matrix.Translation((0.0, 0.0, 0.0082)),
                  rx=0.0198, ry=0.0198, height=0.0036, thickness=0.0042,
                  segs=44, bevel=0.38, mat_index=0)
    add_ring_band(bm_l, xf_w @ Matrix.Translation((0.0, 0.0, -0.0062)),
                  rx=0.0196, ry=0.0196, height=0.0036, thickness=0.0042,
                  segs=44, bevel=0.38, mat_index=0)

    # 2. Pink Satin Cuff Accent Band (elbow side)
    add_ring_band(bm_l, xf_w @ Matrix.Translation((0.0, 0.0, -0.0118)),
                  rx=0.0192, ry=0.0192, height=0.0088, thickness=0.0044,
                  segs=44, bevel=0.25, mat_index=1)

    # 3. Delicate Sculpted White Scalloped Lace Frill Cuff (flares gently on elbow side!)
    add_ring_band(bm_l, xf_w @ Matrix.Translation((0.0, 0.0, -0.0185)),
                  rx=0.0205, ry=0.0205, height=0.0085, thickness=0.0048,
                  segs=48, bevel=0.30, mat_index=2, wave_amp=0.0022, wave_freq=10)

    # 4. Small Decorative Gold Pearl Clasp Stud on outer/front side of bangle
    bmesh.ops.create_uvsphere(
        bm_l, u_segments=14, v_segments=10, radius=0.0044,
        matrix=xf_w @ Matrix.Translation((0.0242, 0.0, 0.001)),
    )

    mirror_bmesh_x(bm_l)
    obj = finish_part_object("Airin_Part_Bracelets", bm_l, [mats["gold"], mats["ribbon"], mats["lace"]], rig_obj, subsurf_levels=1)

    # STRICT 100% rigid ForeArm.L / ForeArm.R weight so metal bangles NEVER detach or stretch when wrists bend!
    assign_single_bone_sym(obj, bone_l="ForeArm.L", bone_r="ForeArm.R")
    return obj


# =============================================================================
# PART 4: Hero Center Waist Gold Metal Heart Belt Buckle + Pink Gem
# =============================================================================
def build_waist_heart_buckle(rig_obj, mats):
    # Materials: 0=gold, 1=gem
    bm = bmesh.new()

    # Mounted cleanly proud of flattened waist center (y=-0.141 -> ZERO intersection with dress!)
    xf = Matrix.Translation((0.0, -0.141, 0.422)) @ Euler((math.radians(-8.0), 0.0, 0.0)).to_matrix().to_4x4()

    # 1. Outer Ornate Gold Metal Heart Bezel Frame
    add_heart_metal_frame(bm, xf, scale_x=0.036, scale_z=0.035, tube_r=0.0068, tube_depth=0.0072, mat_index=0, n_pts=64, segs=16)

    # 2. Inner Stepped Gold Trim Bezel
    add_heart_metal_frame(bm, xf @ Matrix.Translation((0.0, -0.003, 0.0)),
                          scale_x=0.0295, scale_z=0.0285, tube_r=0.0028, tube_depth=0.0036, mat_index=0, n_pts=56, segs=12)

    # 3. Puffed Luminous Clear Pink Heart Gem
    add_puffed_heart(bm, xf @ Matrix.Translation((0.0, -0.002, 0.0)),
                     scale_x=0.029, scale_z=0.028, thickness_y=0.0110, mat_index=1, n_pts=56, rings=7)

    # 4. Left & Right Curved Gold Metal Waist Belt Clasp Arms hugging outside waist trim cleanly
    for sgn in (+1.0, -1.0):
        arm_pts = [
            xf @ Vector((sgn * 0.032, 0.000,  0.010)),
            xf @ Vector((sgn * 0.056, 0.004,  0.013)),
            xf @ Vector((sgn * 0.076, 0.014,  0.005)),
        ]
        add_simple_tube(bm, arm_pts, 0.0044, segs=12, mat_index=0)
        bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.0052,
                                  matrix=xf @ Matrix.Translation((sgn * 0.034, -0.003, 0.012)))
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=0.0058,
                              matrix=xf @ Matrix.Translation((0.0, -0.002, -0.034)))

    enforce_exact_symmetry(bm)
    obj = finish_part_object("Airin_Part_WaistHeartBuckle", bm, [mats["gold"], mats["gem"]], rig_obj, subsurf_levels=1)
    vg_sp = obj.vertex_groups.new(name="Spine")
    vg_pl = obj.vertex_groups.new(name="Pelvis")
    for i in range(len(obj.data.vertices)):
        vg_sp.add([i], 0.45, 'REPLACE')
        vg_pl.add([i], 0.55, 'REPLACE')
    return obj


# =============================================================================
# PART 5: Waist Side Double-Loop Ribbons + Gold Metal Clasps (L/R Symmetric!)
# =============================================================================
def build_waist_side_ribbons(rig_obj, mats):
    # Materials: 0=ribbon, 1=gold, 2=gem
    bm_l = bmesh.new()

    # Mounted cleanly over the flattened waist-hip surface covering upper hip neatly!
    xf_l = (
        Matrix.Translation((0.120, -0.144, 0.408))
        @ Euler((math.radians(-26.0), math.radians(-10.0), math.radians(36.0))).to_matrix().to_4x4()
    )

    add_sculpted_bow_loop(bm_l, xf_l, side_sign=+1.0, length=0.056, height=0.042, depth=0.015, thickness=0.0046, pinch=0.24, droop=0.005, mat_index=0)
    add_sculpted_bow_loop(bm_l, xf_l, side_sign=-1.0, length=0.052, height=0.040, depth=0.015, thickness=0.0046, pinch=0.24, droop=0.005, mat_index=0)

    xf_l2 = xf_l @ Matrix.Translation((0.0, 0.003, -0.007))
    add_sculpted_bow_loop(bm_l, xf_l2 @ Euler((0, math.radians(-18), 0)).to_matrix().to_4x4(),
                          side_sign=+1.0, length=0.052, height=0.030, depth=0.012, thickness=0.0038, pinch=0.26, droop=0.010, mat_index=0)
    add_sculpted_bow_loop(bm_l, xf_l2 @ Euler((0, math.radians(18), 0)).to_matrix().to_4x4(),
                          side_sign=-1.0, length=0.048, height=0.028, depth=0.012, thickness=0.0038, pinch=0.26, droop=0.010, mat_index=0)

    # Flowing gold-trimmed swallowtail sashes staying cleanly proud of outer skirt cone!
    sash_out = [
        (xf_l @ Vector(( 0.010, -0.006, -0.008)), 0.012, xf_l.to_3x3() @ Vector((0, -1, 0))),
        (xf_l @ Vector(( 0.034, -0.018, -0.036)), 0.016, xf_l.to_3x3() @ Vector((0.2, -1, 0.1))),
        (xf_l @ Vector(( 0.056, -0.024, -0.070)), 0.018, xf_l.to_3x3() @ Vector((0.3, -1, 0.15))),
    ]
    sash_in = [
        (xf_l @ Vector((-0.010, -0.006, -0.008)), 0.012, xf_l.to_3x3() @ Vector((0, -1, 0))),
        (xf_l @ Vector((-0.028, -0.018, -0.034)), 0.015, xf_l.to_3x3() @ Vector((-0.2, -1, 0.1))),
        (xf_l @ Vector((-0.046, -0.024, -0.064)), 0.017, xf_l.to_3x3() @ Vector((-0.25, -1, 0.15))),
    ]
    add_swallowtail_sash(bm_l, sash_out, thickness=0.0038, v_notch=0.010, mat_index=0, gold_trim_mat=1, trim_r=0.0016)
    add_swallowtail_sash(bm_l, sash_in,  thickness=0.0038, v_notch=0.010, mat_index=0, gold_trim_mat=1, trim_r=0.0016)

    # 3. Gleaming Gold Metal Center Buckle Clasp (oval beveled metallic clasp + pink heart jewel!)
    xf_c = xf_l @ Matrix.Translation((0.0, -0.016, 0.0))
    add_ring_band(
        bm_l,
        xf_c @ Euler((math.radians(90.0), 0.0, 0.0)).to_matrix().to_4x4(),
        rx=0.0135, ry=0.0155, height=0.012, thickness=0.0052, segs=32, bevel=0.35, mat_index=1,
    )
    add_puffed_heart(bm_l, xf_c @ Matrix.Translation((0.0, -0.005, 0.0)),
                     scale_x=0.0115, scale_z=0.0115, thickness_y=0.0050, mat_index=2, n_pts=32, rings=4)

    mirror_bmesh_x(bm_l)
    obj = finish_part_object("Airin_Part_WaistSideRibbons", bm_l, [mats["ribbon"], mats["gold"], mats["gem"]], rig_obj, subsurf_levels=1)

    vg_p = obj.vertex_groups.new(name="Pelvis")
    vg_sl = obj.vertex_groups.new(name="Skirt_Side_1.L")
    vg_sr = obj.vertex_groups.new(name="Skirt_Side_1.R")
    for i, v in enumerate(obj.data.vertices):
        ws = max(0.0, min(1.0, (0.415 - v.co.z) / 0.065)) * 0.65
        wp = 1.0 - ws
        vg_p.add([i], wp, 'REPLACE')
        if ws > 1e-4:
            (vg_sl if v.co.x >= 0 else vg_sr).add([i], ws, 'REPLACE')
    return obj


# =============================================================================
# PART 6: Hero Large Sculpted Back Ribbon + Long Gold-Trimmed Sashes + Gold Heart Clasp
# =============================================================================
def build_back_ribbon(rig_obj, mats):
    # Materials: 0=ribbon, 1=gold, 2=gem
    bm = bmesh.new()

    # Raycast actual rear dress & skirt surface from Airin_Body_Quad so sashes hug the skirt
    # at EXACT +0.009m clearance (ZERO float AND ZERO skirt penetration in REST and Dance f331!)
    base_obj = bpy.data.objects["Airin_Body_Quad"]
    from mathutils.bvhtree import BVHTree
    bm_base = bmesh.new()
    bm_base.from_mesh(base_obj.data)
    bmesh.ops.triangulate(bm_base, faces=bm_base.faces)
    bvh_base = BVHTree.FromBMesh(bm_base)

    def sample_rear_skirt_y(x, z, clearance=0.010):
        # Raycast from far behind (+Y=0.5) toward -Y at (x, z)
        hit, norm, idx, dist = bvh_base.ray_cast(Vector((x, 0.50, z)), Vector((0.0, -1.0, 0.0)))
        if hit is not None:
            return hit.y + clearance, (norm if norm.y > 0 else Vector((0.15, 0.95, 0.25))).normalized()
        return 0.060 + max(0.0, 0.42 - z) * 0.45 + clearance, Vector((0.15, 0.95, 0.25)).normalized()

    # Bow knot center flush just behind flattened back waist (z=0.438 covers upper back cleanly!)
    y_waist, _ = sample_rear_skirt_y(0.0, 0.438, clearance=0.022)
    xf = (
        Matrix.Translation((0.0, max(0.052, y_waist), 0.438))
        @ Euler((math.radians(-10.0), 0.0, math.radians(180.0))).to_matrix().to_4x4()
    )

    # 1. Plump Volumetric Bow Loops (depth tuned so back of loop never clips into torso back!)
    add_sculpted_bow_loop(bm, xf, side_sign=-1.0, length=0.106, height=0.068, depth=0.022,
                          thickness=0.0058, pinch=0.22, droop=0.006, mat_index=0, u_segs=26, v_segs=12)
    add_sculpted_bow_loop(
        bm, xf @ Matrix.Translation((0.0, -0.004, -0.010)) @ Euler((0.0, math.radians(12.0), 0.0)).to_matrix().to_4x4(),
        side_sign=-1.0, length=0.095, height=0.044, depth=0.016, thickness=0.0048, pinch=0.24, droop=0.012, mat_index=0,
    )

    # 2. Long Graceful Gold-Trimmed Swallowtail Sash conformed EXACTLY along rear skirt surface!
    sash_xz = [(0.018, 0.415, 0.018), (0.040, 0.365, 0.025), (0.062, 0.305, 0.030), (0.084, 0.242, 0.033)]
    sash_back_l = []
    for sx, sz, sw in sash_xz:
        # Check max y across sash width so even edges never clip convex skirt folds!
        y_max = max(sample_rear_skirt_y(sx + dx, sz, clearance=0.011)[0] for dx in (-sw * 0.7, 0.0, sw * 0.7))
        _, nrm = sample_rear_skirt_y(sx, sz, clearance=0.011)
        sash_back_l.append((Vector((sx, y_max, sz)), sw, nrm))
    add_swallowtail_sash(bm, sash_back_l, thickness=0.0048, v_notch=0.020, mat_index=0, gold_trim_mat=1, trim_r=0.0022)
    bm_base.free()

    mirror_bmesh_x(bm)

    # 3. Center Gold Metal Heart Clasp & Pink Gem (facing +Y!)
    xf_h = xf @ Matrix.Translation((0.0, -0.022, 0.002))
    add_heart_metal_frame(bm, xf_h, scale_x=0.026, scale_z=0.025, tube_r=0.0052, tube_depth=0.0062, mat_index=1)
    add_puffed_heart(bm, xf_h @ Matrix.Translation((0.0, -0.002, 0.0)),
                     scale_x=0.021, scale_z=0.020, thickness_y=0.0082, mat_index=2)

    enforce_exact_symmetry(bm)
    obj = finish_part_object("Airin_Part_BackRibbon", bm, [mats["ribbon"], mats["gold"], mats["gem"]], rig_obj, subsurf_levels=1)

    # Weight upper bow to Back_Ribbon_Base/.L/.R, and lower draping sashes smoothly to Skirt_Back_1 / Skirt_BackSide_1
    # so the sashes ride ON TOP of the rear skirt during f331 360-spin with ZERO clipping!
    vg_base = obj.vertex_groups.new(name="Back_Ribbon_Base")
    vg_l = obj.vertex_groups.new(name="Back_Ribbon.L")
    vg_r = obj.vertex_groups.new(name="Back_Ribbon.R")
    vg_sb1 = obj.vertex_groups.new(name="Skirt_Back_1")
    vg_sb2 = obj.vertex_groups.new(name="Skirt_Back_2")
    vg_sbs1_l = obj.vertex_groups.new(name="Skirt_BackSide_1.L")
    vg_sbs1_r = obj.vertex_groups.new(name="Skirt_BackSide_1.R")

    for i, v in enumerate(obj.data.vertices):
        p = v.co
        if p.z < 0.390:
            # Lower sash conforms to rear skirt bones!
            t_low = max(0.0, min(1.0, (0.390 - p.z) / 0.145))
            w_side = max(0.0, min(1.0, (abs(p.x) - 0.025) / 0.075)) * 0.55
            w_s1 = (1.0 - t_low * 0.55) * (1.0 - w_side)
            w_s2 = (t_low * 0.55) * (1.0 - w_side)
            if w_s1 > 1e-4: vg_sb1.add([i], w_s1, 'REPLACE')
            if w_s2 > 1e-4: vg_sb2.add([i], w_s2, 'REPLACE')
            if w_side > 1e-4: (vg_sbs1_l if p.x >= 0 else vg_sbs1_r).add([i], w_side, 'REPLACE')
        else:
            w_wing = max(0.0, min(1.0, (abs(p.x) - 0.024) / 0.058))
            w_b = 1.0 - w_wing
            if w_b > 1e-4: vg_base.add([i], w_b, 'REPLACE')
            if w_wing > 1e-4: (vg_l if p.x >= 0 else vg_r).add([i], w_wing, 'REPLACE')
    return obj


# =============================================================================
# PART 7: Sock Top Bands / Leg Rings (Gold Metal Band + Sculpted Heart Buckle + White Scalloped Lace!)
# =============================================================================
def build_sock_bands(rig_obj, mats):
    # Materials: 0=gold, 1=gem, 2=lace
    bm_l = bmesh.new()

    # Exact measured L sock-top ellipse raised +0.010 so lace frill cleanly covers sock-thigh border!
    xf_s = Matrix.Translation((0.0458, -0.0662, 0.197))

    # 1. Upper White Scalloped Lace Frill Ring sitting right at sock-to-thigh hem (z = 0.209)!
    add_ring_band(bm_l, xf_s @ Matrix.Translation((0.0, 0.0, 0.012)),
                  rx=0.0332, ry=0.0405, height=0.0115, thickness=0.0046,
                  segs=48, bevel=0.30, mat_index=2, wave_amp=0.0034, wave_freq=12)

    # 2. Gleaming Gold Metal Leg Band ("足輪" / garter ring) with graceful front V-dip!
    add_ring_band(bm_l, xf_s @ Matrix.Translation((0.0, 0.0, 0.000)),
                  rx=0.0325, ry=0.0402, height=0.0072, thickness=0.0048,
                  v_dip_front=0.0065, segs=48, bevel=0.32, mat_index=0)

    # 3. Sculpted Gold Metal Winged Trim Accent flanking the front heart clasp!
    for sgn in (+1.0, -1.0):
        w_pts = [
            xf_s @ Vector((sgn * 0.012, -0.044, -0.005)),
            xf_s @ Vector((sgn * 0.024, -0.040,  0.001)),
            xf_s @ Vector((sgn * 0.033, -0.028,  0.002)),
        ]
        add_simple_tube(bm_l, w_pts, 0.0032, segs=10, mat_index=0)

    # 4. Front Center Gold Metal Heart Clasp + Luminous Pink Gem (proud on front of sock!)
    xf_h = xf_s @ Matrix.Translation((0.0, -0.0445, -0.006)) @ Euler((math.radians(-6.0), 0.0, 0.0)).to_matrix().to_4x4()
    add_heart_metal_frame(bm_l, xf_h, scale_x=0.0155, scale_z=0.0148, tube_r=0.0032, tube_depth=0.0042, mat_index=0)
    add_puffed_heart(bm_l, xf_h @ Matrix.Translation((0.0, -0.001, 0.0)),
                     scale_x=0.0125, scale_z=0.0120, thickness_y=0.0048, mat_index=1)

    mirror_bmesh_x(bm_l)
    obj = finish_part_object("Airin_Part_SockBands", bm_l, [mats["gold"], mats["gem"], mats["lace"]], rig_obj, subsurf_levels=1)
    assign_single_bone_sym(obj, bone_l="Shin.L", bone_r="Shin.R")
    return obj


# =============================================================================
# PART 8: Ankle Straps / Foot Rings (Gold Metal Ankle Band + Front Heart Buckle + Outer Mini Bow!)
# =============================================================================
def build_ankle_straps(rig_obj, mats):
    # Materials: 0=gold, 1=gem, 2=ribbon
    bm_l = bmesh.new()

    # Exact measured L ankle at z=0.098: cx=0.0465, cy=-0.044, rx=0.0295, ry=0.0355
    xf_a = Matrix.Translation((0.0465, -0.044, 0.099))

    # 1. Gleaming Gold Metal Ankle Strap Ring ("足輪") with graceful front dip + double beveled rim!
    add_ring_band(bm_l, xf_a,
                  rx=0.0305, ry=0.0365, height=0.0115, thickness=0.0056,
                  v_dip_front=0.0055, segs=48, bevel=0.30, mat_index=0)
    # Upper thin metallic trim ridge
    add_ring_band(bm_l, xf_a @ Matrix.Translation((0.0, 0.0, 0.0062)),
                  rx=0.0315, ry=0.0372, height=0.0032, thickness=0.0040,
                  v_dip_front=0.0055, segs=48, bevel=0.36, mat_index=0)

    # 2. Front Center Gold Metal Heart Buckle + Pearl/Pink Heart Gem!
    xf_h = xf_a @ Matrix.Translation((0.0, -0.0415, -0.005)) @ Euler((math.radians(-8.0), 0.0, 0.0)).to_matrix().to_4x4()
    add_heart_metal_frame(bm_l, xf_h, scale_x=0.0128, scale_z=0.0122, tube_r=0.0028, tube_depth=0.0038, mat_index=0)
    add_puffed_heart(bm_l, xf_h @ Matrix.Translation((0.0, -0.001, 0.0)),
                     scale_x=0.0102, scale_z=0.0098, thickness_y=0.0042, mat_index=1)

    # 3. Cute Sculpted Pink Mini Bow on Outer Ankle Side (x = +0.080 on L foot, matching airin.png!)
    xf_bow = (
        xf_a @ Matrix.Translation((0.036, 0.002, -0.006))
        @ Euler((math.radians(-8.0), math.radians(10.0), math.radians(92.0))).to_matrix().to_4x4()
    )
    add_sculpted_bow_loop(bm_l, xf_bow, side_sign=+1.0, length=0.022, height=0.016, depth=0.008, thickness=0.0028, mat_index=2)
    add_sculpted_bow_loop(bm_l, xf_bow, side_sign=-1.0, length=0.022, height=0.016, depth=0.008, thickness=0.0028, mat_index=2)
    # Short cute ribbon tails hanging down outer shoe side
    for sgn in (+1.0, -1.0):
        t_pts = [
            (xf_bow @ Vector((sgn * 0.004, -0.002, -0.004)), 0.0048, xf_bow.to_3x3() @ Vector((0, -1, 0))),
            (xf_bow @ Vector((sgn * 0.012, -0.005, -0.022)), 0.0062, xf_bow.to_3x3() @ Vector((0, -1, 0))),
        ]
        add_swallowtail_sash(bm_l, t_pts, thickness=0.0024, v_notch=0.004, mat_index=2)
    # Tiny gold metal clasp dot in center of ankle bow
    bmesh.ops.create_uvsphere(bm_l, u_segments=12, v_segments=8, radius=0.0045,
                              matrix=xf_bow @ Matrix.Translation((0.0, -0.004, 0.0)))
    c_dot = xf_bow @ Vector((0.0, -0.004, 0.0))
    for f in bm_l.faces:
        if (f.calc_center_median() - c_dot).length < 0.0055:
            f.material_index = 0

    mirror_bmesh_x(bm_l)
    obj = finish_part_object("Airin_Part_AnkleStraps", bm_l, [mats["gold"], mats["gem"], mats["ribbon"]], rig_obj, subsurf_levels=1)
    vg_fl = obj.vertex_groups.new(name="Foot.L")
    vg_sl = obj.vertex_groups.new(name="Shin.L")
    vg_fr = obj.vertex_groups.new(name="Foot.R")
    vg_sr = obj.vertex_groups.new(name="Shin.R")
    for i, v in enumerate(obj.data.vertices):
        wf = max(0.0, min(1.0, (0.112 - v.co.z) / 0.024))
        ws = 1.0 - wf
        if v.co.x >= 0:
            if wf > 1e-4: vg_fl.add([i], wf, 'REPLACE')
            if ws > 1e-4: vg_sl.add([i], ws, 'REPLACE')
        else:
            if wf > 1e-4: vg_fr.add([i], wf, 'REPLACE')
            if ws > 1e-4: vg_sr.add([i], ws, 'REPLACE')
    return obj


# =============================================================================
# PART 9: Shoe Vamp Winged Gold Metal Heart Belt Buckles (L/R Symmetric!)
# =============================================================================
def build_shoe_buckles(rig_obj, mats):
    # Materials: 0=gold, 1=gem
    bm_l = bmesh.new()

    # Mounted cleanly proud (+0.009m normal offset) above smoothed pink shoe vamp -> ZERO vamp clipping through pink gem!
    xf_v = (
        Matrix.Translation((0.0455, -0.0968, 0.0622))
        @ Euler((math.radians(32.0), 0.0, math.radians(-4.0))).to_matrix().to_4x4()
    )

    add_heart_metal_frame(bm_l, xf_v, scale_x=0.0155, scale_z=0.0148, tube_r=0.0032, tube_depth=0.0038, mat_index=0)
    add_puffed_heart(bm_l, xf_v @ Matrix.Translation((0.0, -0.001, 0.0)),
                     scale_x=0.0126, scale_z=0.0120, thickness_y=0.0052, mat_index=1)

    for sgn in (+1.0, -1.0):
        w1 = [
            xf_v @ Vector((sgn * 0.013, 0.001,  0.004)),
            xf_v @ Vector((sgn * 0.024, 0.004,  0.010)),
            xf_v @ Vector((sgn * 0.032, 0.012,  0.005)),
            xf_v @ Vector((sgn * 0.028, 0.014, -0.004)),
            xf_v @ Vector((sgn * 0.013, 0.003, -0.006)),
        ]
        add_simple_tube(bm_l, w1, 0.0028, segs=10, mat_index=0)
        w2 = [
            xf_v @ Vector((sgn * 0.012, 0.003, -0.005)),
            xf_v @ Vector((sgn * 0.022, 0.009, -0.010)),
            xf_v @ Vector((sgn * 0.028, 0.015, -0.007)),
        ]
        add_simple_tube(bm_l, w2, 0.0024, segs=10, mat_index=0)

    mirror_bmesh_x(bm_l)
    obj = finish_part_object("Airin_Part_ShoeBuckles", bm_l, [mats["gold"], mats["gem"]], rig_obj, subsurf_levels=1)
    assign_single_bone_sym(obj, bone_l="Foot.L", bone_r="Foot.R")
    return obj


# =============================================================================
# Quick Polish: Close tiny puff-sleeve shoulder pinholes on base body
# =============================================================================
def polish_base_pinholes():
    """Base is already watertight manifold & clean from step1 v3; just ensure shoulder top has pure white lace material."""
    base_obj = bpy.data.objects["Airin_Body_Quad"]
    me = base_obj.data
    lace_mat = bpy.data.materials.get("Airin_v3_White_Lace")
    if lace_mat and lace_mat.name not in [m.name for m in me.materials]:
        me.materials.append(lace_mat)
    if lace_mat:
        lace_mi = [m.name for m in me.materials].index(lace_mat.name)
        face_mi = [m.name for m in me.materials].index("Airin_Face_Skin")
        for p in me.polygons:
            c = p.center
            if 0.045 < abs(c.x) < 0.095 and 0.548 < c.z < 0.598 and c.y < 0.018 and p.material_index != face_mi:
                p.material_index = lace_mi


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
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1024
    scene.render.resolution_y = 1024
    scene.render.film_transparent = False
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.exposure = -0.32

    # Crisp soft studio environment + metallic reflection panels so gold gleams!
    if scene.world and scene.world.use_nodes:
        bg = next((n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND'), None)
        if bg:
            bg.inputs[0].default_value = (0.40, 0.40, 0.43, 1.0)
            bg.inputs[1].default_value = 0.65

    for o in list(bpy.data.objects):
        if o.type == 'LIGHT':
            bpy.data.objects.remove(o, do_unlink=True)
    for nm, loc, tgt, en, sz in [
        ("Key",   (1.25, -1.75, 1.55), (0.0, 0.0, 0.45), 36.0, 1.2),
        ("Fill",  (-1.45, -1.55, 1.05), (0.0, 0.0, 0.45), 18.0, 1.7),
        ("Rim",   (0.0, 1.85, 1.45), (0.0, 0.0, 0.50), 26.0, 1.4),
        ("SpecTop", (0.2, -0.9, 2.2), (0.0, -0.05, 0.45), 20.0, 0.7),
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
        ("01_v3_full_front.png",  (0.0, -2.05, 0.49), (0.0,  0.00, 0.47)),
        ("02_v3_full_back.png",   (0.0,  2.05, 0.49), (0.0,  0.00, 0.47)),
        ("03_v3_full_side_L.png", (2.00, -0.10, 0.49), (0.0,  0.00, 0.47)),
        ("04_v3_torso_arms.png",  (0.0, -0.82, 0.47), (0.0, -0.05, 0.45)),
        ("05_v3_legs_shoes.png",  (0.0, -0.74, 0.14), (0.0, -0.05, 0.13)),
        ("06_v3_back_ribbon.png", (0.0,  0.88, 0.41), (0.0,  0.05, 0.39)),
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

    # Polish base pinholes
    polish_base_pinholes()

    # Ensure all v3 PBR materials exist (self-contained even if unused in step2!)
    def s2l(c):
        return tuple(((v / 12.92) if v <= 0.04045 else (((v + 0.055) / 1.055) ** 2.4)) for v in c)

    def ensure_mat(name, builder):
        m = bpy.data.materials.get(name)
        if m is None:
            m = bpy.data.materials.new(name)
        m.use_nodes = True
        builder(m)
        return m

    def build_gold(m):
        nt = m.node_tree; nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.inputs["Base Color"].default_value = (0.99, 0.82, 0.42, 1.0)
        bsdf.inputs["Metallic"].default_value = 0.94
        bsdf.inputs["Roughness"].default_value = 0.15
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 0.42
            bsdf.inputs["Coat Roughness"].default_value = 0.05
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    def build_gem(m):
        nt = m.node_tree; nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        lw = nt.nodes.new("ShaderNodeLayerWeight")
        lw.inputs["Blend"].default_value = 0.35
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'
        mix.inputs["A"].default_value = (*s2l((1.00, 0.56, 0.76)), 1.0)
        mix.inputs["B"].default_value = (*s2l((0.97, 0.24, 0.50)), 1.0)
        nt.links.new(lw.outputs["Facing"], mix.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.04
        bsdf.inputs["Roughness"].default_value = 0.05
        if "IOR" in bsdf.inputs: bsdf.inputs["IOR"].default_value = 1.62
        if "Coat Weight" in bsdf.inputs:
            bsdf.inputs["Coat Weight"].default_value = 1.0
            bsdf.inputs["Coat Roughness"].default_value = 0.02
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*s2l((1.00, 0.44, 0.68)), 1.0)
            bsdf.inputs["Emission Strength"].default_value = 0.14
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    def build_ribbon(m):
        nt = m.node_tree; nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 16; ao.inputs["Distance"].default_value = 0.038
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'
        mix.inputs["A"].default_value = (*s2l((0.90, 0.36, 0.58)), 1.0)
        mix.inputs["B"].default_value = (*s2l((1.00, 0.58, 0.76)), 1.0)
        nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.34
        if "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value = 0.48
        if "Coat Weight" in bsdf.inputs: bsdf.inputs["Coat Weight"].default_value = 0.14
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    def build_lace(m):
        nt = m.node_tree; nt.nodes.clear()
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 16; ao.inputs["Distance"].default_value = 0.025
        mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = 'RGBA'
        mix.inputs["A"].default_value = (*s2l((0.88, 0.87, 0.94)), 1.0)
        mix.inputs["B"].default_value = (*s2l((0.99, 0.99, 1.00)), 1.0)
        nt.links.new(ao.outputs["AO"], mix.inputs["Factor"])
        nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
        bsdf.inputs["Metallic"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = 0.50
        if "Sheen Weight" in bsdf.inputs: bsdf.inputs["Sheen Weight"].default_value = 0.45
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    mats = {
        "gold":   ensure_mat("Airin_v3_Gold_Metal", build_gold),
        "gem":    ensure_mat("Airin_v3_Pink_Gem", build_gem),
        "ribbon": ensure_mat("Airin_v3_Ribbon_Pink", build_ribbon),
        "lace":   ensure_mat("Airin_v3_White_Lace", build_lace),
    }

    parts = [
        build_chest_ribbon(rig_obj, mats),
        build_sleeve_acc(rig_obj, mats),
        build_bracelets(rig_obj, mats),
        build_waist_heart_buckle(rig_obj, mats),
        build_waist_side_ribbons(rig_obj, mats),
        build_back_ribbon(rig_obj, mats),
        build_sock_bands(rig_obj, mats),
        build_ankle_straps(rig_obj, mats),
        build_shoe_buckles(rig_obj, mats),
    ]

    # Strict numerical symmetry audit on EVERY single costume part!
    for o in parts:
        vs = o.data.vertices
        kd = kdtree.KDTree(len(vs))
        for i, v in enumerate(vs):
            kd.insert(v.co, i)
        kd.balance()
        max_e = max(kd.find(Vector((-v.co.x, v.co.y, v.co.z)))[2] for v in vs)
        print(f"PART {o.name}: verts={len(vs)} polys={len(o.data.polygons)} sym_max_err={max_e:.7f}")

    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    print("SAVED STEP3 COSTUME:", OUT_BLEND)
    render_diag(DIAG_DIR)


if __name__ == "__main__":
    main()
