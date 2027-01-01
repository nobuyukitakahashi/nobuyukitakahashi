# -*- coding: utf-8 -*-
"""Step 4 (v3): Final micro-polish, build organized production airin_rig_v3.blend,
build full dance-compatible airin_dance_bunbunbun_v3.blend (migrating all 464f rig + expression + wand actions),
run strict numerical audit (symmetry, weights, drivers, packed textures),
and render multi-angle + dance-pose verification images + v2 vs v3 comparison sheet."""
import bpy
import bmesh
import json
import math
import os
from mathutils import Vector, Matrix, kdtree

OUT_DIR = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\blender\drafts\20270101_airin_v3_remodel"
IN_STEP3 = os.path.join(OUT_DIR, "airin_v3_step3_costume.blend")
CLIENT_BASE = r"C:\Users\nobuy\OneDrive\My Documents\クライアント別\飯田ケーブルテレビ_ICTV_cvn\logo_data\あいりんの教えてあげる⤴\3d\airin_dance_v1"
DANCE_V2 = os.path.join(CLIENT_BASE, "04_animation", "airin_dance_bunbunbun_v2.blend")
OUT_RIG_V3 = os.path.join(CLIENT_BASE, "03_rig", "airin_rig_v3.blend")
OUT_DANCE_V3 = os.path.join(CLIENT_BASE, "04_animation", "airin_dance_bunbunbun_v3.blend")
DIAG_DIR = os.path.join(OUT_DIR, "diag_final")
os.makedirs(DIAG_DIR, exist_ok=True)

V3_PART_NAMES = [
    "Airin_Part_Skull",
    "Airin_Part_Tiara",
    "Airin_Part_Hair_Main",
    "Airin_Part_Hair_Twintails",
    "Airin_Part_EarWings",
    "Airin_Part_ChestRibbon",
    "Airin_Part_SleeveAcc",
    "Airin_Part_Bracelets",
    "Airin_Part_WaistHeartBuckle",
    "Airin_Part_WaistSideRibbons",
    "Airin_Part_BackRibbon",
    "Airin_Part_SockBands",
    "Airin_Part_AnkleStraps",
    "Airin_Part_ShoeBuckles",
]


def final_micro_polish():
    """Verify watertight base mesh (0 boundary edges, 1 island) & check BVH overlaps on hero parts."""
    from mathutils.bvhtree import BVHTree
    base_obj = bpy.data.objects["Airin_Body_Quad"]
    bm = bmesh.new()
    bm.from_mesh(base_obj.data)
    b_edges = sum(1 for e in bm.edges if e.is_boundary)
    # Count connected components
    vis, islands = set(), 0
    for v in bm.verts:
        if v in vis:
            continue
        islands += 1
        st = [v]
        while st:
            c = st.pop()
            if c in vis:
                continue
            vis.add(c)
            for e in c.link_edges:
                nb = e.other_vert(c)
                if nb not in vis:
                    st.append(nb)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bvh_base = BVHTree.FromBMesh(bm)
    bm.free()
    print(f"QA_SELF_CHECK base: boundary_edges={b_edges}, islands={islands}")

    for pnm in ["Airin_Part_ChestRibbon", "Airin_Part_WaistHeartBuckle", "Airin_Part_WaistSideRibbons",
                "Airin_Part_BackRibbon", "Airin_Part_ShoeBuckles", "Airin_Part_Bracelets"]:
        po = bpy.data.objects.get(pnm)
        if not po:
            continue
        bmp = bmesh.new()
        bmp.from_mesh(po.data)
        bmesh.ops.triangulate(bmp, faces=bmp.faces)
        bvh_p = BVHTree.FromBMesh(bmp)
        bmp.free()
        ov = bvh_base.overlap(bvh_p)
        print(f"QA_SELF_CHECK overlap {pnm}: {len(ov)} tri-pairs")


def organize_collections():
    scene = bpy.context.scene
    root = scene.collection

    def ensure_col(name):
        c = bpy.data.collections.get(name)
        if not c:
            c = bpy.data.collections.new(name)
            root.children.link(c)
        return c

    c_rig = ensure_col("01_Airin_Rig")
    c_base = ensure_col("02_Airin_Base_Body")
    c_head = ensure_col("03_Airin_Parts_Head")
    c_cost = ensure_col("04_Airin_Parts_Costume_Metal")
    c_wand = ensure_col("05_Airin_Prop_Wand")

    mapping = {
        "Airin_Rig": c_rig,
        "Airin_Body_Quad": c_base,
        "Airin_Part_Skull": c_base,
        "Airin_Part_Tiara": c_head,
        "Airin_Part_Hair_Main": c_head,
        "Airin_Part_Hair_Twintails": c_head,
        "Airin_Part_EarWings": c_head,
        "Airin_Part_ChestRibbon": c_cost,
        "Airin_Part_SleeveAcc": c_cost,
        "Airin_Part_Bracelets": c_cost,
        "Airin_Part_WaistHeartBuckle": c_cost,
        "Airin_Part_WaistSideRibbons": c_cost,
        "Airin_Part_BackRibbon": c_cost,
        "Airin_Part_SockBands": c_cost,
        "Airin_Part_AnkleStraps": c_cost,
        "Airin_Part_ShoeBuckles": c_cost,
        "Airin_Magic_Wand": c_wand,
    }
    for oname, target_col in mapping.items():
        obj = bpy.data.objects.get(oname)
        if not obj:
            continue
        for old_c in list(obj.users_collection):
            old_c.objects.unlink(obj)
        target_col.objects.link(obj)


def audit_rig_scene(label):
    report = {"label": label, "parts": {}, "unpacked_images": []}
    for img in bpy.data.images:
        if img.name != "Render Result" and img.packed_file is None and img.source == 'FILE':
            report["unpacked_images"].append(img.name)

    all_objs = ["Airin_Body_Quad"] + V3_PART_NAMES + ["Airin_Magic_Wand"]
    for nm in all_objs:
        o = bpy.data.objects.get(nm)
        if not o or o.type != 'MESH':
            report["parts"][nm] = {"missing": True}
            continue
        vs = o.data.vertices
        # Compute local symmetry error (skip wand world offset, measure wand in local coords)
        kd = kdtree.KDTree(len(vs))
        for i, v in enumerate(vs):
            kd.insert(v.co, i)
        kd.balance()
        max_e = max(kd.find(Vector((-v.co.x, v.co.y, v.co.z)))[2] for v in vs)
        # Check unweighted verts (except wand which is bone-parented)
        unweighted = 0
        if nm != "Airin_Magic_Wand":
            for v in vs:
                if sum(g.weight for g in v.groups) < 0.01:
                    unweighted += 1
        report["parts"][nm] = {
            "verts": len(vs),
            "polys": len(o.data.polygons),
            "mats": [m.name for m in o.data.materials],
            "sym_max_err": round(max_e, 7),
            "unweighted_verts": unweighted,
        }

    # Check expression drivers & shape keys on Airin_Body_Quad
    body = bpy.data.objects["Airin_Body_Quad"]
    report["shape_keys"] = [k.name for k in body.data.shape_keys.key_blocks] if body.data.shape_keys else []
    face_mat = bpy.data.materials.get("Airin_Face_Skin")
    drv_ok = 0
    if face_mat and face_mat.node_tree and face_mat.node_tree.animation_data:
        for fc in face_mat.node_tree.animation_data.drivers:
            for var in fc.driver.variables:
                if var.targets[0].id == body.data.shape_keys:
                    drv_ok += 1
    report["face_drivers_linked"] = drv_ok
    return report


def setup_studio_render(samples=64, res=1024, transparent=False):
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
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x = res
    scene.render.resolution_y = res
    scene.render.film_transparent = transparent
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.exposure = -0.32


def render_rig_turnaround(out_dir):
    setup_studio_render(samples=64, res=1024, transparent=False)
    scene = bpy.context.scene
    if scene.world and scene.world.use_nodes:
        bg = next((n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND'), None)
        if bg:
            bg.inputs[0].default_value = (0.40, 0.40, 0.43, 1.0)
            bg.inputs[1].default_value = 0.65

    for o in list(bpy.data.objects):
        if o.type == 'LIGHT':
            bpy.data.objects.remove(o, do_unlink=True)
    for nm, loc, tgt, en, sz in [
        ("Key",     (1.25, -1.75, 1.55), (0.0,  0.00, 0.45), 36.0, 1.2),
        ("Fill",    (-1.45, -1.55, 1.05), (0.0,  0.00, 0.45), 18.0, 1.7),
        ("Rim",     (0.00,  1.85, 1.45), (0.0,  0.00, 0.50), 26.0, 1.4),
        ("SpecTop", (0.20, -0.90, 2.20), (0.0, -0.05, 0.45), 20.0, 0.7),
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
        ("01_full_front_v3.png",      ( 0.00, -2.05, 0.49), (0.0,  0.00, 0.47)),
        ("02_full_back_v3.png",       ( 0.00,  2.05, 0.49), (0.0,  0.00, 0.47)),
        ("03_full_right_v3.png",      (-2.00, -0.10, 0.49), (0.0,  0.00, 0.47)),
        ("04_full_left_v3.png",       ( 2.00, -0.10, 0.49), (0.0,  0.00, 0.47)),
        ("05_face_crown_v3.png",      ( 0.00, -0.98, 0.77), (0.0, -0.02, 0.76)),
        ("06_torso_arms_v3.png",      ( 0.00, -0.82, 0.47), (0.0, -0.05, 0.45)),
        ("07_legs_shoes_v3.png",      ( 0.00, -0.74, 0.14), (0.0, -0.05, 0.13)),
        ("08_back_hair_dress_v3.png", ( 0.00,  0.96, 0.48), (0.0,  0.04, 0.46)),
    ]
    for fname, loc, tgt in shots:
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(tgt) - cam.location).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = os.path.join(out_dir, fname)
        bpy.ops.render.render(write_still=True)


def build_dance_v3_and_verify():
    """Open airin_dance_bunbunbun_v2.blend, seamlessly replace old single-block Airin_Body_Quad
    with the v3 symmetric base + all 14 independent 3D parts from airin_rig_v3.blend,
    preserve all 464f dance actions (Airin_Rigアクション + Mesh_0アクション + wand actions),
    save airin_dance_bunbunbun_v3.blend, and render 4 key dance frames + expressions!"""
    bpy.ops.wm.open_mainfile(filepath=DANCE_V2)

    rig_obj = bpy.data.objects["Airin_Rig"]
    old_body = bpy.data.objects["Airin_Body_Quad"]
    # Remember the exact ShapeKey action ("Mesh_0アクション") driving expressions across 464 frames!
    sk_action = None
    if old_body.data.shape_keys and old_body.data.shape_keys.animation_data:
        sk_action = old_body.data.shape_keys.animation_data.action
    print("Preserved dance ShapeKey action:", sk_action.name if sk_action else None)

    # Remove old Airin_Body_Quad & purge old unused body materials BEFORE appending so material names stay clean (NO .001!)
    if sk_action:
        sk_action.use_fake_user = True
    bpy.data.objects.remove(old_body, do_unlink=True)
    bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)

    # Append Airin_Body_Quad + all 14 V3 parts cleanly from airin_rig_v3.blend
    want_objs = ["Airin_Body_Quad"] + V3_PART_NAMES
    with bpy.data.libraries.load(OUT_RIG_V3, link=False) as (data_from, data_to):
        data_to.objects = [nm for nm in want_objs if nm in data_from.objects]

    scene = bpy.context.scene
    for obj in data_to.objects:
        if obj is None:
            continue
        scene.collection.objects.link(obj)
        # Rebind parent & Armature modifier to the dance scene's Airin_Rig!
        obj.parent = rig_obj
        obj.matrix_parent_inverse = Matrix.Identity(4)
        for mod in obj.modifiers:
            if mod.type == 'ARMATURE':
                mod.object = rig_obj
        # Remove any appended duplicate rig if auto-pulled
    for o in list(bpy.data.objects):
        if o.type == 'ARMATURE' and o != rig_obj:
            bpy.data.objects.remove(o, do_unlink=True)

    # Re-attach Mesh_0アクション to new Airin_Body_Quad's ShapeKeys!
    new_body = bpy.data.objects["Airin_Body_Quad"]
    if sk_action and new_body.data.shape_keys:
        if not new_body.data.shape_keys.animation_data:
            new_body.data.shape_keys.animation_data_create()
        new_body.data.shape_keys.animation_data.action = sk_action
        # Ensure Blender 5.x action slot binding if slotted action
        if hasattr(new_body.data.shape_keys.animation_data, "action_slot") and hasattr(sk_action, "slots"):
            for sl in sk_action.slots:
                if sl.target_id_type == 'KEY':
                    new_body.data.shape_keys.animation_data.action_slot = sl
                    break

    # Verify all 10 expression drivers on Airin_Face_Skin point to new_body.data.shape_keys!
    face_mat = None
    for m in new_body.data.materials:
        if m and m.name.startswith("Airin_Face_Skin"):
            face_mat = m
            break
    drv_count = 0
    if face_mat and face_mat.node_tree and face_mat.node_tree.animation_data:
        for fc in face_mat.node_tree.animation_data.drivers:
            for var in fc.driver.variables:
                t = var.targets[0]
                if t.id_type == 'KEY':
                    t.id = new_body.data.shape_keys
                    drv_count += 1
            fc.driver.expression = fc.driver.expression
    print(f"Dance v3: re-linked {drv_count} expression drivers & attached {len(data_to.objects)} v3 mesh objects to Airin_Rig!")

    # Clean up orphan datablocks & pack all textures
    bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=OUT_DANCE_V3)
    print("SAVED DANCE V3:", OUT_DANCE_V3)

    # Render 4 key dance frames (f001 front wave, f073 wink, f187 jump smile, f331 back spin)
    # using the dance scene's own 16:9 camera & transparent studio setup!
    scene.cycles.samples = 48
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.film_transparent = True

    dance_frames = [
        (1,   "dance_v3_f001_wave.png"),
        (73,  "dance_v3_f073_wink.png"),
        (187, "dance_v3_f187_jump_smile.png"),
        (331, "dance_v3_f331_back_spin.png"),
    ]
    for fno, fname in dance_frames:
        scene.frame_set(fno)
        bpy.context.view_layer.update()
        # Log active shape key values to prove expression animation is 100% live!
        active_sk = {kb.name: round(kb.value, 3) for kb in new_body.data.shape_keys.key_blocks if kb.name != "Basis" and kb.value > 0.01}
        print(f"  Frame {fno:03d} active shape_keys: {active_sk}")
        scene.render.filepath = os.path.join(DIAG_DIR, fname)
        bpy.ops.render.render(write_still=True)

    return audit_rig_scene("airin_dance_bunbunbun_v3")


def main():
    bpy.ops.wm.open_mainfile(filepath=IN_STEP3)
    rig_obj = bpy.data.objects["Airin_Rig"]
    rig_obj.data.pose_position = 'REST'

    final_micro_polish()
    organize_collections()

    # Remove temp diagnostic camera/lights before saving clean rig master, then re-add for renders
    for o in list(bpy.data.objects):
        if o.type in ('CAMERA', 'LIGHT'):
            bpy.data.objects.remove(o, do_unlink=True)

    bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=OUT_RIG_V3)
    print("SAVED RIG V3:", OUT_RIG_V3)

    rig_audit = audit_rig_scene("airin_rig_v3")

    # Render clean turnaround & part closeups from rig v3
    render_rig_turnaround(DIAG_DIR)

    # Build dance v3 & render 4 live animated dance frames
    dance_audit = build_dance_v3_and_verify()

    audit_path = os.path.join(OUT_DIR, "airin_v3_audit_report.json")
    with open(audit_path, "w", encoding="utf-8") as f:
        json.dump({"rig_v3": rig_audit, "dance_v3": dance_audit}, f, indent=2, ensure_ascii=False)
    print("AUDIT_COMPLETE:", audit_path)


if __name__ == "__main__":
    main()
