import json
import math
import os
import bpy
import bmesh
from mathutils import Vector, Euler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(ROOT, "models", "source", "MallKit")
EXP_DIR = os.path.join(ROOT, "models", "export", "MallKit")
REND_DIR = os.path.join(ROOT, "renders")
os.makedirs(SRC_DIR, exist_ok=True)
os.makedirs(EXP_DIR, exist_ok=True)
os.makedirs(REND_DIR, exist_ok=True)

PALETTE = {
    "dark":      ("16242B", 0.72, 0.36),
    "chassis":   ("232A30", 0.85, 0.32),
    "steel":     ("425259", 0.88, 0.30),
    "teal":      ("176A70", 0.25, 0.42),
    "bronze":    ("B5814B", 0.88, 0.28),
    "cream":     ("E3DAC5", 0.05, 0.55),
    "wood":      ("8C5B38", 0.05, 0.58),
    "amber":     ("FFAC48", 0.10, 0.25),
    "red_glow":  ("FF4826", 0.05, 0.18),
    "cyan_glow": ("78FFEE", 0.05, 0.18),
    "med_red":   ("A8322E", 0.12, 0.42),
    "rubber":    ("14171A", 0.05, 0.82),
    "glass":     ("9ED4E0", 0.00, 0.08),
}

def hex_to_rgba(hx):
    hx = hx.lstrip("#")
    r, g, b = [int(hx[i:i+2], 16) / 255.0 for i in (0, 2, 4)]
    lin = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (lin(r), lin(g), lin(b), 1.0)

def get_mat(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    hx, metal, rough = PALETTE[name]
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = hex_to_rgba(hx)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    if name in ("red_glow", "cyan_glow"):
        bsdf.inputs["Emission Color"].default_value = hex_to_rgba(hx)
        bsdf.inputs["Emission Strength"].default_value = 2.6
    if name == "glass":
        bsdf.inputs["Alpha"].default_value = 0.26
    return m

def add_box(name, size, loc, mat_name, rot=(0, 0, 0), bevel=0.03, segs=2, col=None):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, min(size) * 0.22), segments=segs, affect="EDGES", clamp_overlap=True)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot, "XYZ")
    obj.data.materials.append(get_mat(mat_name))
    (col or bpy.context.scene.collection).objects.link(obj)
    return obj

def add_cyl(name, r1, r2, depth, loc, mat_name, verts=20, rot=(0, 0, 0), bevel=0.0, col=None):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts, radius1=r1, radius2=r2, depth=depth)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(loc)
    obj.rotation_euler = Euler(rot, "XYZ")
    obj.data.materials.append(get_mat(mat_name))
    (col or bpy.context.scene.collection).objects.link(obj)
    return obj

def finalize_mesh(objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    for o in objs:
        if o.type != "MESH":
            continue
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
        bpy.ops.object.mode_set(mode="OBJECT")

def export_prop(name, objs):
    finalize_mesh(objs)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    glb = os.path.join(EXP_DIR, f"{name}.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb,
        use_selection=True,
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_texcoords=True,
        export_normals=True,
        export_materials="EXPORT",
    )
    pal = {o.name: {"material": o.data.materials[0].name, "hex": PALETTE[o.data.materials[0].name][0]} for o in objs if o.data.materials}
    with open(os.path.join(EXP_DIR, f"{name}-palette.json"), "w", encoding="utf-8") as f:
        json.dump(pal, f, indent=2)
    return glb

def build_watcher(col):
    objs = []
    # Legs & heavy weighted feet
    for s in (-1, 1):
        lx = s * 0.28
        objs.append(add_box(f"W_Foot_{s}", (0.28, 0.44, 0.14), (lx, -0.04, 0.07), "dark", bevel=0.02, col=col))
        objs.append(add_cyl(f"W_Shin_{s}", 0.11, 0.13, 0.78, (lx, 0.02, 0.50), "chassis", verts=12, col=col))
        objs.append(add_cyl(f"W_Knee_{s}", 0.13, 0.13, 0.14, (lx, -0.02, 0.90), "bronze", verts=12, rot=(0, math.pi/2, 0), col=col))
        objs.append(add_cyl(f"W_Thigh_{s}", 0.14, 0.16, 0.72, (lx, 0.04, 1.28), "chassis", verts=12, col=col))
    # Pelvis & armored torso (slightly hunched forward)
    objs.append(add_box("W_Pelvis", (0.76, 0.44, 0.28), (0, 0.04, 1.68), "dark", bevel=0.04, col=col))
    objs.append(add_box("W_Torso", (0.98, 0.58, 1.05), (0, -0.02, 2.34), "chassis", rot=(0.08, 0, 0), bevel=0.06, col=col))
    objs.append(add_box("W_ChestPlate", (0.72, 0.14, 0.56), (0, -0.32, 2.42), "steel", rot=(0.08, 0, 0), bevel=0.03, col=col))
    objs.append(add_box("W_ChestCore", (0.36, 0.08, 0.10), (0, -0.38, 2.44), "red_glow", rot=(0.08, 0, 0), bevel=0.01, col=col))
    # Head & iconic red horizontal visor slit
    objs.append(add_cyl("W_Neck", 0.14, 0.18, 0.22, (0, -0.06, 2.94), "dark", verts=12, col=col))
    objs.append(add_box("W_Head", (0.64, 0.58, 0.46), (0, -0.10, 3.24), "dark", rot=(0.12, 0, 0), bevel=0.06, col=col))
    objs.append(add_box("W_Visor", (0.58, 0.10, 0.12), (0, -0.39, 3.25), "red_glow", rot=(0.12, 0, 0), bevel=0.015, col=col))
    # Broad shoulders & long menacing articulated arms
    for s in (-1, 1):
        objs.append(add_box(f"W_Shoulder_{s}", (0.38, 0.52, 0.34), (s * 0.66, -0.02, 2.74), "steel", rot=(0.08, 0, s * -0.18), bevel=0.04, col=col))
        objs.append(add_cyl(f"W_ArmJoint_{s}", 0.13, 0.13, 0.16, (s * 0.72, -0.02, 2.52), "bronze", verts=12, rot=(0, math.pi/2, 0), col=col))
        objs.append(add_cyl(f"W_UpperArm_{s}", 0.11, 0.10, 0.90, (s * 0.76, -0.04, 2.04), "chassis", verts=10, rot=(0.04, 0, 0), col=col))
        objs.append(add_cyl(f"W_Elbow_{s}", 0.11, 0.11, 0.16, (s * 0.76, -0.06, 1.56), "bronze", verts=10, rot=(0, math.pi/2, 0), col=col))
        objs.append(add_cyl(f"W_ForeArm_{s}", 0.095, 0.075, 0.94, (s * 0.76, -0.10, 1.07), "dark", verts=10, rot=(-0.08, 0, 0), col=col))
    return objs

def build_listener(col):
    objs = []
    # Tall, spindly acoustic horror silhouette
    for s in (-1, 1):
        lx = s * 0.24
        objs.append(add_box(f"L_Foot_{s}", (0.20, 0.42, 0.10), (lx, -0.05, 0.05), "dark", bevel=0.02, col=col))
        objs.append(add_cyl(f"L_Shin_{s}", 0.065, 0.075, 1.15, (lx, 0.02, 0.65), "chassis", verts=10, rot=(0.08, 0, 0), col=col))
        objs.append(add_cyl(f"L_Knee_{s}", 0.09, 0.09, 0.10, (lx, -0.03, 1.24), "cyan_glow", verts=10, rot=(0, math.pi/2, 0), col=col))
        objs.append(add_cyl(f"L_Thigh_{s}", 0.08, 0.095, 1.05, (lx, 0.03, 1.76), "chassis", verts=10, rot=(-0.06, 0, 0), col=col))
    # Ribbed skeletal spine torso
    objs.append(add_cyl("L_Spine", 0.13, 0.10, 1.38, (0, 0.02, 2.88), "dark", verts=10, col=col))
    for i in range(4):
        z = 2.48 + i * 0.26
        objs.append(add_box(f"L_Rib_{i}", (0.64 + i * 0.06, 0.36, 0.09), (0, -0.02, z), "steel", bevel=0.02, col=col))
    # Elongated vertical acoustic head + cyan vertical eye + flared ear fins
    objs.append(add_box("L_Head", (0.42, 0.48, 0.88), (0, -0.04, 3.88), "dark", bevel=0.05, col=col))
    objs.append(add_box("L_Sensor", (0.09, 0.10, 0.72), (0, -0.29, 3.88), "cyan_glow", bevel=0.015, col=col))
    for s in (-1, 1):
        objs.append(add_box(f"L_EarFin_{s}", (0.06, 0.42, 1.12), (s * 0.34, 0.04, 4.10), "cyan_glow", rot=(0.10, s * -0.28, 0), bevel=0.015, col=col))
        objs.append(add_box(f"L_EarFrame_{s}", (0.10, 0.50, 1.20), (s * 0.36, 0.08, 4.10), "chassis", rot=(0.10, s * -0.28, 0), bevel=0.02, col=col))
        # Connected ultra-long hanging arms + wrist joint + claws
        objs.append(add_box(f"L_Shoulder_{s}", (0.32, 0.22, 0.16), (s * 0.36, -0.02, 3.22), "steel", bevel=0.02, col=col))
        objs.append(add_cyl(f"L_Arm_{s}", 0.075, 0.055, 1.85, (s * 0.52, -0.04, 2.28), "chassis", verts=8, rot=(0.04, 0, 0), col=col))
        objs.append(add_cyl(f"L_Wrist_{s}", 0.07, 0.07, 0.10, (s * 0.52, -0.08, 1.35), "cyan_glow", verts=8, rot=(0, math.pi/2, 0), col=col))
        objs.append(add_cyl(f"L_Claw_{s}", 0.06, 0.025, 0.78, (s * 0.52, -0.14, 0.96), "steel", verts=8, rot=(-0.12, 0, 0), col=col))
    return objs

def build_escalator(col):
    objs = []
    steps = 12
    step_d = 0.28
    step_h = 0.18
    width = 1.65
    # Stepped ribbed treads rising toward +Y
    for i in range(steps):
        y = -steps * step_d * 0.5 + i * step_d
        z = i * step_h + step_h * 0.5
        objs.append(add_box(f"Step_{i}", (width, step_h * 1.1, step_d), (0, y, z), "steel", bevel=0.012, col=col))
        objs.append(add_box(f"StepEdge_{i}", (width, 0.025, 0.04), (0, y - step_d * 0.45, z + step_h * 0.45), "amber", bevel=0.004, col=col))
    total_len = math.hypot(steps * step_d, steps * step_h)
    angle = math.atan2(steps * step_h, steps * step_d)
    mid_z = steps * step_h * 0.5
    # Sloped structural truss under stairs
    objs.append(add_box("EscTruss", (width + 0.36, total_len, 0.36), (0, 0, mid_z - 0.18), "dark", rot=(angle, 0, 0), bevel=0.025, col=col))
    # Glass balustrades + rubber handrails
    for s in (-1, 1):
        bx = s * (width * 0.5 + 0.14)
        objs.append(add_box(f"EscSkirt_{s}", (0.18, total_len + 0.4, 0.38), (bx, 0, mid_z + 0.10), "chassis", rot=(angle, 0, 0), bevel=0.02, col=col))
        objs.append(add_box(f"EscGlass_{s}", (0.06, total_len + 0.2, 0.72), (bx, 0, mid_z + 0.62), "glass", rot=(angle, 0, 0), bevel=0.008, col=col))
        objs.append(add_box(f"EscRail_{s}", (0.16, total_len + 0.6, 0.10), (bx, 0, mid_z + 1.02), "rubber", rot=(angle, 0, 0), bevel=0.025, col=col))
    return objs

def build_kiosk(col):
    objs = []
    # Base plinth & counter body
    objs.append(add_box("K_Plinth", (2.8, 1.8, 0.14), (0, 0, 0.07), "dark", bevel=0.02, col=col))
    objs.append(add_box("K_Counter", (2.6, 1.6, 0.96), (0, 0, 0.62), "teal", bevel=0.04, col=col))
    objs.append(add_box("K_Ledge", (2.82, 1.82, 0.08), (0, 0, 1.14), "cream", bevel=0.02, col=col))
    objs.append(add_box("K_Trim", (2.68, 1.68, 0.06), (0, 0, 1.04), "bronze", bevel=0.01, col=col))
    # Corner bronze posts supporting canopy roof
    for sx in (-1, 1):
        for sy in (-1, 1):
            objs.append(add_cyl(f"K_Post_{sx}_{sy}", 0.07, 0.07, 1.55, (sx * 1.20, sy * 0.70, 1.94), "bronze", verts=12, col=col))
    # Canopy fascia + glowing accent strip
    objs.append(add_box("K_Roof", (3.0, 2.0, 0.34), (0, 0, 2.86), "dark", bevel=0.04, col=col))
    objs.append(add_box("K_Fascia", (3.06, 2.06, 0.12), (0, 0, 2.74), "amber", bevel=0.015, col=col))
    # Display monitor / register inside
    objs.append(add_box("K_Register", (0.58, 0.42, 0.34), (-0.55, 0.10, 1.35), "chassis", bevel=0.02, col=col))
    objs.append(add_box("K_Screen", (0.44, 0.06, 0.24), (-0.55, -0.11, 1.38), "cyan_glow", bevel=0.01, col=col))
    return objs

def build_loot_pack(col):
    objs = []
    # Radio receiver (left)
    rx = -0.82
    objs.append(add_box("Radio_Body", (0.68, 0.34, 0.44), (rx, 0, 0.22), "wood", bevel=0.03, col=col))
    objs.append(add_box("Radio_Face", (0.62, 0.04, 0.36), (rx, -0.17, 0.22), "dark", bevel=0.01, col=col))
    objs.append(add_cyl("Radio_Spk", 0.12, 0.12, 0.04, (rx - 0.15, -0.19, 0.22), "steel", verts=16, rot=(math.pi/2, 0, 0), col=col))
    objs.append(add_box("Radio_Dial", (0.24, 0.04, 0.10), (rx + 0.15, -0.19, 0.28), "amber", bevel=0.008, col=col))
    # Medkit (center)
    mx = 0.0
    objs.append(add_box("Med_Case", (0.56, 0.28, 0.42), (mx, 0, 0.21), "med_red", bevel=0.04, col=col))
    objs.append(add_box("Med_CrossH", (0.22, 0.04, 0.07), (mx, -0.15, 0.22), "cream", bevel=0.006, col=col))
    objs.append(add_box("Med_CrossV", (0.07, 0.04, 0.22), (mx, -0.15, 0.22), "cream", bevel=0.006, col=col))
    objs.append(add_box("Med_Handle", (0.22, 0.06, 0.08), (mx, 0, 0.45), "dark", bevel=0.012, col=col))
    # Relay Core (right)
    cx = 0.82
    objs.append(add_cyl("Core_Base", 0.24, 0.22, 0.10, (cx, 0, 0.05), "dark", verts=16, bevel=0.01, col=col))
    objs.append(add_cyl("Core_Tube", 0.16, 0.16, 0.44, (cx, 0, 0.30), "cyan_glow", verts=16, col=col))
    objs.append(add_cyl("Core_Cap", 0.24, 0.24, 0.08, (cx, 0, 0.54), "bronze", verts=16, bevel=0.01, col=col))
    for i in range(3):
        objs.append(add_cyl(f"Core_Ring_{i}", 0.20, 0.20, 0.04, (cx, 0, 0.18 + i * 0.12), "steel", verts=16, col=col))
    return objs

BUILDERS = [
    ("WatcherEntity", build_watcher, (-5.8, 0, 0)),
    ("ListenerEntity", build_listener, (-3.1, 0, 0)),
    ("EscalatorUnit", build_escalator, (0.2, 0, 0)),
    ("KioskBooth", build_kiosk, (3.6, 0, 0)),
    ("LootPack", build_loot_pack, (6.8, 0, 0)),
]

def render_overview():
    scene = bpy.context.scene
    add_box("StudioFloor", (24, 16, 0.1), (0.3, 0, -0.05), "dark", bevel=0)
    for name, loc, energy, size, col in [
        ("KeyLight", (4, -10, 9), 2200, 8, (1.0, 0.94, 0.85)),
        ("FillLight", (-7, -8, 6), 950, 7, (0.70, 0.88, 1.0)),
        ("RimLight", (0, 8, 8), 1400, 6, (1.0, 0.82, 0.60)),
    ]:
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = col
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        lo.rotation_euler = (Vector((0.3, 0, 1.8)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lo)
    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 34
    cam = bpy.data.objects.new("Cam", cam_d)
    cam.location = (0.4, -16.8, 4.4)
    cam.rotation_euler = (Vector((0.4, 0, 1.7)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.032, 0.048, 0.068, 1.0)
    bg.inputs["Strength"].default_value = 0.65
    scene.world = world
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [i.identifier for i in scene.render.bl_rna.properties["engine"].enum_items] else "CYCLES"
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 760
    scene.render.filepath = os.path.join(REND_DIR, "blender_mall_kit_v2.png")
    bpy.ops.render.render(write_still=True)

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for name, fn, offset in BUILDERS:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
        objs = fn(col)
        export_prop(name, objs)
        for o in objs:
            o.location += Vector(offset)
        print(f"EXPORTED {name}: {len(objs)} parts")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SRC_DIR, "MallKitV2.blend"))
    render_overview()
    print("DONE MallKitV2")

if __name__ == "__main__":
    main()
