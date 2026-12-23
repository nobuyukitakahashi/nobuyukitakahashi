
import bpy, os

print("BLENDER_VERSION:", bpy.app.version_string)
scene = bpy.context.scene
engines = [it.identifier for it in scene.render.bl_rna.properties["engine"].enum_items]
print("ENGINES:", engines)
print("VIEW_TRANSFORMS:", [it.identifier for it in scene.view_settings.bl_rna.properties["view_transform"].enum_items])

# Clear scene
bpy.ops.wm.read_factory_settings(use_empty=True)
flat_svg = r"G:\マイドライブ\git\nobuyukitakahashi\02_Creative_Dept\davinci\drafts\20261223_iiden_home_cm36_v1\blender_3dcg\logo_flat_for_blender.svg"
bpy.ops.import_curve.svg(filepath=flat_svg)
objs = [o for o in bpy.data.objects if o.type == "CURVE"]
print("IMPORTED_SVG_CURVES:", len(objs))
xs = []
for o in objs:
    for b in o.bound_box:
        v = o.matrix_world @ __import__("mathutils").Vector(b)
        xs.append(v.x)
print("SVG_X_RANGE:", round(min(xs), 4), round(max(xs), 4), "WIDTH:", round(max(xs)-min(xs), 4))
for o in objs[:6]:
    mat = o.data.materials[0].name if o.data.materials else "NONE"
    print("  curve:", o.name, "mat:", mat, "fill_mode:", o.data.fill_mode)

# Test loading bold Japanese fonts
for fp in [
    r"C:\Windows\Fonts\BIZ-UDGothicB.ttc",
    r"C:\Windows\Fonts\meiryob.ttc",
    r"C:\Windows\Fonts\YuGothB.ttc",
    r"C:\Windows\Fonts\DFGothic-EB.ttf",
    r"C:\Windows\Fonts\NotoSansJP-VF.ttf",
]:
    if os.path.exists(fp):
        try:
            f = bpy.data.fonts.load(fp)
            print("FONT_OK:", os.path.basename(fp), "->", f.name)
        except Exception as e:
            print("FONT_ERR:", os.path.basename(fp), e)
