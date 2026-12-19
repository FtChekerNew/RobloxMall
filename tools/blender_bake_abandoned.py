"""
Bake procedural AbandonedPack / AbandonedPackV2 materials into PBR PNG textures
(BaseColor, Roughness, Normal) and export glTF-ready .glb assets for Roblox SurfaceAppearance.

Never overwrites source .blend files. Outputs to models/export/AbandonedBaked/.
Usage:
  blender --background <file.blend> --python tools/blender_bake_abandoned.py -- [--size 512] [--only PropA,PropB]
"""
import os
import sys
import math
import bpy

argv = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
TEX_SIZE = 512
ONLY = None
i = 0
while i < len(argv):
    if argv[i] == "--size" and i + 1 < len(argv):
        TEX_SIZE = int(argv[i + 1])
        i += 2
    elif argv[i] == "--only" and i + 1 < len(argv):
        ONLY = {x.strip() for x in argv[i + 1].split(",") if x.strip()}
        i += 2
    else:
        i += 1

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT_DIR = os.path.join(ROOT, "models", "export", "AbandonedBaked")
TEX_DIR = os.path.join(OUT_DIR, "textures")
os.makedirs(TEX_DIR, exist_ok=True)

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 16
scene.cycles.use_denoising = False
scene.render.bake.margin = 8
scene.render.bake.use_clear = True
scene.render.bake.use_selected_to_active = False

# Ensure metallic surfaces bake true BaseColor (diffuse pass returns black for metallic=1).
def bake_color_as_emit(obj, img):
    saved_links = []
    temp_nodes = []
    for slot in obj.material_slots:
        mat = slot.material
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not out or not bsdf:
            continue
        orig_link = out.inputs["Surface"].links[0].from_socket if out.inputs["Surface"].is_linked else None
        emit = nt.nodes.new("ShaderNodeEmission")
        bc_in = bsdf.inputs["Base Color"]
        if bc_in.is_linked:
            nt.links.new(bc_in.links[0].from_socket, emit.inputs["Color"])
        else:
            emit.inputs["Color"].default_value = bc_in.default_value
        nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
        img_node = nt.nodes.new("ShaderNodeTexImage")
        img_node.image = img
        for n in nt.nodes:
            n.select = False
        img_node.select = True
        nt.nodes.active = img_node
        saved_links.append((nt, out, orig_link))
        temp_nodes.append((nt, emit, img_node))
    bpy.ops.object.bake(type="EMIT")
    for nt, out, orig_link in saved_links:
        if orig_link:
            nt.links.new(orig_link, out.inputs["Surface"])
    for nt, emit, img_node in temp_nodes:
        nt.nodes.remove(emit)
        nt.nodes.remove(img_node)


def bake_pass(obj, bake_type, img):
    temp_nodes = []
    for slot in obj.material_slots:
        mat = slot.material
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        img_node = nt.nodes.new("ShaderNodeTexImage")
        img_node.image = img
        for n in nt.nodes:
            n.select = False
        img_node.select = True
        nt.nodes.active = img_node
        temp_nodes.append((nt, img_node))
    bpy.ops.object.bake(type=bake_type)
    for nt, img_node in temp_nodes:
        nt.nodes.remove(img_node)


def bake_metallic_as_emit(obj, img):
    saved_links = []
    temp_nodes = []
    for slot in obj.material_slots:
        mat = slot.material
        if not mat or not mat.use_nodes:
            continue
        nt = mat.node_tree
        out = next((n for n in nt.nodes if n.type == "OUTPUT_MATERIAL"), None)
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if not out or not bsdf:
            continue
        orig_link = out.inputs["Surface"].links[0].from_socket if out.inputs["Surface"].is_linked else None
        emit = nt.nodes.new("ShaderNodeEmission")
        met_in = bsdf.inputs["Metallic"]
        if met_in.is_linked:
            nt.links.new(met_in.links[0].from_socket, emit.inputs["Color"])
        else:
            v = met_in.default_value
            emit.inputs["Color"].default_value = (v, v, v, 1.0)
        nt.links.new(emit.outputs["Emission"], out.inputs["Surface"])
        img_node = nt.nodes.new("ShaderNodeTexImage")
        img_node.image = img
        for n in nt.nodes:
            n.select = False
        img_node.select = True
        nt.nodes.active = img_node
        saved_links.append((nt, out, orig_link))
        temp_nodes.append((nt, emit, img_node))
    bpy.ops.object.bake(type="EMIT")
    for nt, out, orig_link in saved_links:
        if orig_link:
            nt.links.new(orig_link, out.inputs["Surface"])
    for nt, emit, img_node in temp_nodes:
        nt.nodes.remove(emit)
        nt.nodes.remove(img_node)


def process_collection(col):
    meshes = [o for o in col.objects if o.type == "MESH"]
    if not meshes:
        return
    name = col.name
    if ONLY and name not in ONLY:
        return
    print(f"[BAKE] {name} ({len(meshes)} parts, {TEX_SIZE}px)")

    # Duplicate meshes into a single joined temporary object.
    dups = []
    for o in meshes:
        d = o.copy()
        d.data = o.data.copy()
        scene.collection.objects.link(d)
        dups.append(d)

    bpy.ops.object.select_all(action="DESELECT")
    for d in dups:
        d.select_set(True)
    bpy.context.view_layer.objects.active = dups[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    if len(dups) > 1:
        bpy.ops.object.join()
    baked_obj = bpy.context.view_layer.objects.active
    baked_obj.name = name

    # Ensure unique copies of materials so we don't mutate shared ones across collections.
    for slot in baked_obj.material_slots:
        if slot.material:
            slot.material = slot.material.copy()

    # Smart UV unwrap cleanly on a fresh BakeUV layer.
    uv_layers = baked_obj.data.uv_layers
    if "BakeUV" in uv_layers:
        uv_layers.remove(uv_layers["BakeUV"])
    bake_uv = uv_layers.new(name="BakeUV")
    uv_layers.active = bake_uv
    bake_uv.active_render = True
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.025, scale_to_bounds=True)
    bpy.ops.object.mode_set(mode="OBJECT")

    # Create target images.
    img_col = bpy.data.images.new(f"{name}_albedo", TEX_SIZE, TEX_SIZE, alpha=False)
    img_met = bpy.data.images.new(f"{name}_metallic", TEX_SIZE, TEX_SIZE, alpha=False)
    img_met.colorspace_settings.name = "Non-Color"
    img_rgh = bpy.data.images.new(f"{name}_roughness", TEX_SIZE, TEX_SIZE, alpha=False)
    img_rgh.colorspace_settings.name = "Non-Color"
    img_nrm = bpy.data.images.new(f"{name}_normal", TEX_SIZE, TEX_SIZE, alpha=False)
    img_nrm.colorspace_settings.name = "Non-Color"

    bpy.ops.object.select_all(action="DESELECT")
    baked_obj.select_set(True)
    bpy.context.view_layer.objects.active = baked_obj

    bake_color_as_emit(baked_obj, img_col)
    bake_metallic_as_emit(baked_obj, img_met)
    bake_pass(baked_obj, "ROUGHNESS", img_rgh)
    bake_pass(baked_obj, "NORMAL", img_nrm)

    paths = {}
    for key, img in (("albedo", img_col), ("metallic", img_met), ("roughness", img_rgh), ("normal", img_nrm)):
        fp = os.path.join(TEX_DIR, f"{name}_{key}.png")
        img.filepath_raw = fp
        img.file_format = "PNG"
        img.save()
        paths[key] = fp

    # Assign clean single glTF-ready PBR material wired to baked PNG maps.
    mat = bpy.data.materials.new(name=f"{name}_PBR")
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    def add_tex(fp, non_color=False):
        t = nt.nodes.new("ShaderNodeTexImage")
        loaded = bpy.data.images.load(fp, check_existing=True)
        loaded.colorspace_settings.name = "Non-Color" if non_color else "sRGB"
        t.image = loaded
        return t

    t_col = add_tex(paths["albedo"], False)
    t_met = add_tex(paths["metallic"], True)
    t_rgh = add_tex(paths["roughness"], True)
    t_nrm = add_tex(paths["normal"], True)
    nrm_node = nt.nodes.new("ShaderNodeNormalMap")
    nrm_node.inputs["Strength"].default_value = 1.0

    nt.links.new(t_col.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(t_met.outputs["Color"], bsdf.inputs["Metallic"])
    nt.links.new(t_rgh.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(t_nrm.outputs["Color"], nrm_node.inputs["Color"])
    nt.links.new(nrm_node.outputs["Normal"], bsdf.inputs["Normal"])

    baked_obj.data.materials.clear()
    baked_obj.data.materials.append(mat)

    # Export clean GLB centered at collection XY centroid, base sitting on Z=0.
    min_z = min((baked_obj.matrix_world @ v.co).z for v in baked_obj.data.vertices)
    xs = [(baked_obj.matrix_world @ v.co).x for v in baked_obj.data.vertices]
    ys = [(baked_obj.matrix_world @ v.co).y for v in baked_obj.data.vertices]
    baked_obj.location.x -= (min(xs) + max(xs)) / 2
    baked_obj.location.y -= (min(ys) + max(ys)) / 2
    baked_obj.location.z -= min_z

    glb_path = os.path.join(OUT_DIR, f"{name}.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        use_selection=True,
        export_format="GLB",
        export_apply=True,
        export_materials="EXPORT",
    )
    print(f"  -> {glb_path} ({os.path.getsize(glb_path)//1024} KB)")

    # Cleanup temp object & images
    mesh_data = baked_obj.data
    bpy.data.objects.remove(baked_obj, do_unlink=True)
    bpy.data.meshes.remove(mesh_data, do_unlink=True)


for col in list(bpy.data.collections):
    process_collection(col)
print("[BAKE_DONE]")
