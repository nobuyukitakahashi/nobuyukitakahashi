import bpy
import bmesh
import json
import math
import os
import sys
import numpy as np
from mathutils import Vector

WORK_DIR = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\blender\drafts\20270101_airin_material_mesh_upgrade"
CLIENT_BASE = r"C:\Users\nobuy\OneDrive\My Documents\クライアント別\飯田ケーブルテレビ_ICTV_cvn\logo_data\あいりんの教えてあげる⤴\3d\airin_dance_v1"
ANIM_V1 = os.path.join(CLIENT_BASE, "04_animation", "airin_dance_bunbunbun_v1.blend")
ANIM_V2 = os.path.join(CLIENT_BASE, "04_animation", "airin_dance_bunbunbun_v2.blend")
RIG_V1  = os.path.join(CLIENT_BASE, "03_rig", "airin_rig_v1.blend")
RIG_V2  = os.path.join(CLIENT_BASE, "03_rig", "airin_rig_v2.blend")

STEP3_BLEND = os.path.join(WORK_DIR, "airin_step3_upgraded.blend")
TEX_DIR = os.path.join(WORK_DIR, "textures_v2")
QA_DIR = os.path.join(WORK_DIR, "qa_verify")
os.makedirs(QA_DIR, exist_ok=True)

sys.path.insert(0, WORK_DIR)


def audit_blend_integrity(blend_path, expect_anim=True):
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    scene = bpy.context.scene
    body = bpy.data.objects.get("Airin_Body_Quad")
    wand = bpy.data.objects.get("Airin_Magic_Wand")
    arm  = bpy.data.objects.get("Airin_Rig")

    res = {
        "file": blend_path,
        "exists": os.path.exists(blend_path),
        "size_mb": round(os.path.getsize(blend_path) / (1024 * 1024), 2) if os.path.exists(blend_path) else 0,
        "body_verts": len(body.data.vertices) if body else -1,
        "body_polys": len(body.data.polygons) if body else -1,
        "body_materials": [m.name for m in body.data.materials] if body else [],
        "body_material_count": len(body.data.materials) if body else 0,
        "body_has_custom_normals": body.data.has_custom_normals if body else None,
        "body_shapekeys": [sk.name for sk in body.data.shape_keys.key_blocks] if (body and body.data.shape_keys) else [],
        "wand_materials": [m.name for m in wand.data.materials] if wand else [],
        "armature_pose_position": arm.data.pose_position if arm else None,
        "film_transparent": scene.render.film_transparent,
        "view_transform": scene.view_settings.view_transform,
        "eevee_raytracing": getattr(scene.eevee, "use_raytracing", None),
        "face_drivers_count": 0,
        "unpacked_images": [],
        "missing_node_links": [],
        "non_manifold_edges": -1,
        "boundary_edges": -1,
        "passed": True,
    }

    if body:
        bm = bmesh.new()
        bm.from_mesh(body.data)
        res["non_manifold_edges"] = sum(1 for e in bm.edges if not e.is_manifold)
        res["boundary_edges"] = sum(1 for e in bm.edges if e.is_boundary)
        bm.free()

        face_mat = body.data.materials[0] if body.data.materials else None
        if face_mat and face_mat.node_tree and face_mat.node_tree.animation_data:
            res["face_drivers_count"] = len(face_mat.node_tree.animation_data.drivers)

        # Verify every body material has valid Output <- BSDF <- BaseColor link
        for m in body.data.materials:
            if not m or not m.node_tree:
                res["missing_node_links"].append(f"{m}: no node_tree")
                continue
            out_n = next((n for n in m.node_tree.nodes if n.type == "OUTPUT_MATERIAL"), None)
            bsdf_n = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if not out_n or not out_n.inputs["Surface"].is_linked:
                res["missing_node_links"].append(f"{m.name}: Output Surface unlinked")
            if not bsdf_n or not bsdf_n.inputs["Base Color"].is_linked:
                res["missing_node_links"].append(f"{m.name}: BSDF Base Color unlinked")

    for img in bpy.data.images:
        if img.source == 'FILE' and img.packed_file is None and img.users > 0:
            res["unpacked_images"].append(img.name)

    # Strict expression skin color sync verification (max channel diff vs [0.992, 0.878, 0.816] < 0.020)
    expr_max_diff = 0.0
    expr_checked = 0
    target_skin = np.array([0.992, 0.878, 0.816], dtype=np.float32)
    for img in bpy.data.images:
        if img.name.startswith("Expr_") and img.users > 0:
            w, h = img.size
            arr = np.empty(w * h * 4, dtype=np.float32)
            img.pixels.foreach_get(arr)
            arr = arr.reshape((h, w, 4))
            m = (arr[:, :, 3] > 0.85) & (arr[:, :, 0] > 0.85) & ((arr[:, :, 0] - arr[:, :, 1]) < 0.16)
            if m.any():
                med = np.median(arr[m, :3], axis=0)
                diff = float(np.max(np.abs(med - target_skin)))
                expr_max_diff = max(expr_max_diff, diff)
                expr_checked += 1
    res["expr_checked"] = expr_checked
    res["expr_skin_max_diff"] = round(expr_max_diff, 4)

    # Strict pass checks
    checks = [
        res["body_verts"] == 32787,
        res["body_polys"] == 34464,
        res["body_material_count"] == 10,
        res["non_manifold_edges"] == 0,
        res["boundary_edges"] == 0,
        res["face_drivers_count"] == 10,
        len(res["body_shapekeys"]) == 12,
        len(res["unpacked_images"]) == 0,
        len(res["missing_node_links"]) == 0,
        res["film_transparent"] is True,
        res["expr_checked"] == 10,
        res["expr_skin_max_diff"] < 0.020,
    ]
    if expect_anim:
        checks.append(res["armature_pose_position"] == 'POSE')
    res["passed"] = all(checks)
    return res


def transfer_upgrade_to_rig(anim_v2_path, rig_v1_path, rig_v2_path):
    """Apply identical smoothed Basis/ShapeKeys, 10 separated materials, wand materials, studio world & lighting to airin_rig_v1.blend -> airin_rig_v2.blend!"""
    # Step A: Read exact Basis + ShapeKey coordinates + polygon material_index from anim_v2
    bpy.ops.wm.open_mainfile(filepath=anim_v2_path)
    src_body = bpy.data.objects["Airin_Body_Quad"]
    src_mesh = src_body.data
    n_verts = len(src_mesh.vertices)
    basis_cos = [v.co.copy() for v in src_mesh.shape_keys.key_blocks["Basis"].data]
    sk_all = {
        kb.name: [v.co.copy() for v in kb.data]
        for kb in src_mesh.shape_keys.key_blocks
    }
    poly_mat_idx = [p.material_index for p in src_mesh.polygons]
    body_mat_names = [m.name for m in src_mesh.materials]
    wand_mat_names = [m.name for m in bpy.data.objects["Airin_Magic_Wand"].data.materials] if "Airin_Magic_Wand" in bpy.data.objects else []

    # Step B: Open rig_v1 and transfer geometry + append upgraded materials & studio world
    bpy.ops.wm.open_mainfile(filepath=rig_v1_path)
    dst_body = bpy.data.objects["Airin_Body_Quad"]
    dst_mesh = dst_body.data
    assert len(dst_mesh.vertices) == n_verts, f"Vertex mismatch: {len(dst_mesh.vertices)} vs {n_verts}"

    # Apply smoothed coordinates to Basis & all ShapeKeys
    for kb in dst_mesh.shape_keys.key_blocks:
        if kb.name in sk_all:
            for i in range(n_verts):
                kb.data[i].co = sk_all[kb.name][i]
    for i in range(n_verts):
        dst_mesh.vertices[i].co = basis_cos[i]

    bpy.context.view_layer.objects.active = dst_body
    dst_body.select_set(True)
    if dst_mesh.has_custom_normals:
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    for p in dst_mesh.polygons:
        p.use_smooth = True
    dst_mesh.update()

    # Remove old body materials & images that will be cleanly appended from anim_v2
    old_mats = list(dst_mesh.materials)
    dst_mesh.materials.clear()
    for om in old_mats:
        if om and om.users == 0:
            bpy.data.materials.remove(om)

    # Append all 10 body materials + wand materials + studio world from anim_v2
    with bpy.data.libraries.load(anim_v2_path, link=False) as (data_from, data_to):
        data_to.materials = [m for m in body_mat_names if m in data_from.materials]
        data_to.worlds = ["AirinBroadcastWorld"] if "AirinBroadcastWorld" in data_from.worlds else []

    for m_name in body_mat_names:
        m = bpy.data.materials.get(m_name)
        if m:
            dst_mesh.materials.append(m)

    for pi, p in enumerate(dst_mesh.polygons):
        p.material_index = poly_mat_idx[pi]

    # Rebind Airin_Face_Skin drivers strictly to dst_mesh.shape_keys (so drivers target local Key datablock!)
    face_mat = dst_mesh.materials[0]
    if face_mat and face_mat.node_tree and face_mat.node_tree.animation_data:
        for fc in face_mat.node_tree.animation_data.drivers:
            for var in fc.driver.variables:
                for tgt in var.targets:
                    if tgt.id_type == 'KEY':
                        tgt.id = dst_mesh.shape_keys

    # Upgrade wand materials in rig if wand exists
    dst_wand = bpy.data.objects.get("Airin_Magic_Wand")
    if dst_wand and wand_mat_names:
        # Update values directly to match anim_v2
        updates = {
            "Airin_Wand_Gold": {"Base Color": (0.99, 0.83, 0.44, 1.0), "Metallic": 0.92, "Roughness": 0.17, "Coat Weight": 0.42, "Coat Roughness": 0.05},
            "Airin_Wand_Gold_Star": {"Base Color": (1.00, 0.88, 0.50, 1.0), "Metallic": 0.84, "Roughness": 0.17, "Coat Weight": 0.50, "Coat Roughness": 0.05, "Emission Strength": 0.16},
            "Airin_Wand_Pink_Gem": {"Base Color": (0.98, 0.25, 0.49, 1.0), "Metallic": 0.04, "Roughness": 0.05, "Coat Weight": 1.0, "Coat Roughness": 0.02, "Emission Strength": 0.18},
            "Airin_Wand_Pink_PVC": {"Base Color": (0.96, 0.54, 0.70, 1.0), "Metallic": 0.0, "Roughness": 0.28, "Coat Weight": 0.35, "Coat Roughness": 0.08},
            "Airin_Wand_White_Pearl": {"Base Color": (0.97, 0.96, 0.99, 1.0), "Metallic": 0.0, "Roughness": 0.28, "Coat Weight": 0.38, "Coat Roughness": 0.10, "Sheen Weight": 0.35},
        }
        for m in dst_wand.data.materials:
            if m and m.name in updates and m.node_tree:
                bsdf = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                if bsdf:
                    for k, v in updates[m.name].items():
                        if k in bsdf.inputs:
                            bsdf.inputs[k].default_value = v

    # Assign upgraded studio world
    new_world = bpy.data.worlds.get("AirinBroadcastWorld.001") or bpy.data.worlds.get("AirinBroadcastWorld")
    if new_world:
        bpy.context.scene.world = new_world

    # Sync render & lighting settings
    scene = bpy.context.scene
    scene.render.film_transparent = True
    if hasattr(scene.eevee, "use_raytracing"):
        scene.eevee.use_raytracing = True
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'

    # Pack all images so rig_v2 is 100% self-contained
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=rig_v2_path)
    print("SAVED RIG V2:", rig_v2_path)


def render_production_alpha_qa(anim_v2_path):
    """Render 1920x1080 RGBA transparent broadcast frames (f001, f073, f187, f331) for strict alpha/QA verification."""
    bpy.ops.wm.open_mainfile(filepath=anim_v2_path)
    scene = bpy.context.scene
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'

    out_files = []
    for fnum, tag in [(1, "prod_alpha_f001_front"), (73, "prod_alpha_f073_wink"), (187, "prod_alpha_f187_smile"), (331, "prod_alpha_f331_back")]:
        scene.frame_set(fnum)
        bpy.context.view_layer.update()
        fp = os.path.join(QA_DIR, f"{tag}.png")
        scene.render.filepath = fp
        bpy.ops.render.render(write_still=True)
        out_files.append(fp)
    return out_files


# 1. Copy verified Step 3 blend to client 04_animation/airin_dance_bunbunbun_v2.blend (clean pack & save)
bpy.ops.wm.open_mainfile(filepath=STEP3_BLEND)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=ANIM_V2)
print("SAVED ANIM V2:", ANIM_V2)

# 2. Transfer identical upgrade to client 03_rig/airin_rig_v2.blend
transfer_upgrade_to_rig(ANIM_V2, RIG_V1, RIG_V2)

# 3. Render 1920x1080 RGBA transparent production verification frames
alpha_files = render_production_alpha_qa(ANIM_V2)

# 4. Run 2-cycle reopen integrity audit on BOTH v2 blends
audit_anim = audit_blend_integrity(ANIM_V2, expect_anim=True)
audit_rig  = audit_blend_integrity(RIG_V2, expect_anim=False)

report = {
    "anim_v2_audit": audit_anim,
    "rig_v2_audit": audit_rig,
    "prod_alpha_frames": alpha_files,
}
with open(os.path.join(QA_DIR, "v2_integrity_audit.json"), "w", encoding="utf-8") as f:
    json.dump(report, f, indent=2, ensure_ascii=False)

print("ANIM V2 PASSED:", audit_anim["passed"], "| RIG V2 PASSED:", audit_rig["passed"])
assert audit_anim["passed"], f"ANIM V2 AUDIT FAILED: {json.dumps(audit_anim, ensure_ascii=False)}"
assert audit_rig["passed"],  f"RIG V2 AUDIT FAILED: {json.dumps(audit_rig, ensure_ascii=False)}"
print("STEP 4 BUILD & INTEGRITY AUDIT 100% PASSED!")
