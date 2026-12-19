import json
import math
import os
import sys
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
    "dark":      ("192E36", 0.72, 0.38),
    "steel":     ("2E3D42", 0.85, 0.34),
    "teal":      ("176A70", 0.25, 0.42),
    "bronze":    ("B5814B", 0.88, 0.30),
    "cream":     ("E3DAC5", 0.05, 0.55),
    "wood":      ("9A6842", 0.05, 0.58),
    "wood_dark": ("6B462B", 0.05, 0.62),
    "amber":     ("FFAC48", 0.10, 0.30),
    "terra":     ("AE7048", 0.05, 0.78),
    "soil":      ("382F29", 0.00, 0.92),
    "leaf_a":    ("3E6E4E", 0.00, 0.62),
    "leaf_b":    ("2E5746", 0.00, 0.65),
    "velvet":    ("6B2E4E", 0.00, 0.82),
    "cardboard": ("A67E53", 0.00, 0.85),
    "crate_tl":  ("2A6368", 0.35, 0.45),
    "glass":     ("9ED4E0", 0.00, 0.08),
}

def hex_to_rgba(hx):
    hx = hx.lstrip("#")
    r, g, b = [int(hx[i:i+2], 16) / 255.0 for i in (0, 2, 4)]
    # sRGB to linear approximation for Blender Principled BSDF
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
    if name == "glass":
        bsdf.inputs["Alpha"].default_value = 0.28
        m.blend_method = "BLEND" if hasattr(m, "blend_method") else "HASHED"
    return m

def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def add_bevel_box(name, size, loc, mat_name, rot=(0, 0, 0), bevel=0.04, segs=2, col=None):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    if bevel > 0:
        bmesh.ops.bevel(
            bm,
            geom=bm.edges[:],
            offset=min(bevel, min(size) * 0.22),
            segments=segs,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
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
    # Apply transforms, smart-UV unwrap, and shade smooth with auto-angle look
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    for o in objs:
        if o.type != "MESH":
            continue
        for p in o.data.polygons:
            p.use_smooth = False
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
    pal = {}
    for o in objs:
        if o.data.materials:
            mn = o.data.materials[0].name
            pal[o.name] = {"material": mn, "hex": PALETTE[mn][0]}
    with open(os.path.join(EXP_DIR, f"{name}-palette.json"), "w", encoding="utf-8") as f:
        json.dump(pal, f, indent=2)
    return glb

def build_bench(col):
    objs = []
    # 5 contoured wood seat slats + 4 backrest slats
    for i in range(5):
        y = -0.32 + i * 0.16
        objs.append(add_bevel_box(f"BenchSeat_{i}", (2.4, 0.06, 0.13), (0, y, 0.44), "wood", bevel=0.015, col=col))
    for i in range(4):
        z = 0.62 + i * 0.15
        y = 0.36 + i * 0.035
        objs.append(add_bevel_box(f"BenchBack_{i}", (2.4, 0.055, 0.12), (0, y, z), "wood", rot=(0.18, 0, 0), bevel=0.015, col=col))
    # Sculpted dark cast-metal legs & armrests
    for s in (-1, 1):
        lx = s * 0.96
        objs.append(add_bevel_box(f"BenchLegF_{s}", (0.08, 0.08, 0.43), (lx, -0.30, 0.215), "dark", bevel=0.012, col=col))
        objs.append(add_bevel_box(f"BenchLegB_{s}", (0.08, 0.08, 1.05), (lx, 0.35, 0.525), "dark", rot=(-0.09, 0, 0), bevel=0.012, col=col))
        objs.append(add_bevel_box(f"BenchRail_{s}", (0.07, 0.72, 0.07), (lx, 0.02, 0.39), "dark", bevel=0.01, col=col))
        objs.append(add_bevel_box(f"BenchArm_{s}", (0.09, 0.66, 0.05), (lx, 0.04, 0.66), "bronze", bevel=0.015, col=col))
        objs.append(add_bevel_box(f"BenchArmPost_{s}", (0.06, 0.06, 0.26), (lx, -0.26, 0.53), "dark", bevel=0.01, col=col))
        objs.append(add_bevel_box(f"BenchFoot_{s}", (0.14, 0.14, 0.04), (lx, -0.30, 0.02), "bronze", bevel=0.008, col=col))
    # Center bracing bar
    objs.append(add_bevel_box("BenchBrace", (1.92, 0.05, 0.05), (0, 0.05, 0.22), "steel", bevel=0.008, col=col))
    return objs

def add_palm_frond(name, base_pos, yaw, pitch, length, width, droop, mat_name, col):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    segs = 6
    rings = []
    for i in range(segs + 1):
        t = i / segs
        # Tapered width along frond + gentle arch drooping downward
        w = width * math.sin(max(0.05, t) * math.pi) * (1.0 - 0.15 * t)
        if i == 0:
            w = width * 0.18
        if i == segs:
            w = 0.015
        y = t * length
        z = math.sin(t * math.pi * 0.72) * 0.28 - droop * (t ** 2)
        v_l = bm.verts.new((-w, y, z - 0.015))
        v_m = bm.verts.new((0.0, y, z + 0.045))
        v_r = bm.verts.new((w, y, z - 0.015))
        rings.append((v_l, v_m, v_r))
    for i in range(segs):
        a, b = rings[i], rings[i + 1]
        bm.faces.new((a[0], a[1], b[1], b[0]))
        bm.faces.new((a[1], a[2], b[2], b[1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = Vector(base_pos)
    obj.rotation_euler = Euler((pitch, 0, yaw), "XYZ")
    obj.data.materials.append(get_mat(mat_name))
    col.objects.link(obj)
    return obj

def build_planter(col):
    objs = []
    objs.append(add_cyl("PlanterBase", 0.72, 0.88, 0.78, (0, 0, 0.39), "terra", verts=24, bevel=0.02, col=col))
    objs.append(add_cyl("PlanterPlinth", 0.76, 0.72, 0.10, (0, 0, 0.05), "dark", verts=24, bevel=0.01, col=col))
    objs.append(add_cyl("PlanterRim", 0.92, 0.94, 0.12, (0, 0, 0.80), "bronze", verts=24, bevel=0.018, col=col))
    objs.append(add_cyl("PlanterSoil", 0.82, 0.82, 0.08, (0, 0, 0.78), "soil", verts=20, col=col))
    # Smoothly aligned slightly arched palm trunk
    cx, cy, cz = 0.0, 0.0, 0.82
    for i in range(6):
        h_seg = 0.32
        r_bot = 0.145 - i * 0.012
        r_top = 0.132 - i * 0.012
        tilt = 0.045 * i
        objs.append(add_cyl(f"Trunk_{i}", r_bot, r_top, h_seg + 0.04, (cx, cy, cz + h_seg * 0.5), "wood_dark", verts=14, rot=(0, tilt, 0), col=col))
        cx += math.sin(tilt) * h_seg * 0.55
        cz += h_seg * 0.90
    crown = (cx, cy, cz - 0.04)
    # 11 arched drooping palm fronds in two layers
    for i in range(11):
        ang = i * (2 * math.pi / 11)
        tier = 0 if i % 2 == 0 else 1
        pitch = 0.16 if tier == 0 else 0.44
        length = 1.38 if tier == 0 else 1.12
        droop = 0.68 if tier == 0 else 0.42
        width = 0.24 if tier == 0 else 0.20
        mat = "leaf_a" if tier == 0 else "leaf_b"
        objs.append(add_palm_frond(f"Frond_{i}", crown, ang, pitch, length, width, droop, mat, col))
    return objs

def build_plinth(col):
    objs = []
    objs.append(add_cyl("PlinthStep", 1.12, 1.08, 0.14, (0, 0, 0.07), "dark", verts=8, bevel=0.015, col=col))
    objs.append(add_cyl("PlinthBody", 0.92, 0.92, 0.92, (0, 0, 0.60), "cream", verts=8, bevel=0.025, col=col))
    objs.append(add_cyl("PlinthBand", 0.95, 0.95, 0.08, (0, 0, 0.98), "bronze", verts=8, bevel=0.012, col=col))
    objs.append(add_cyl("PlinthCap", 0.98, 0.98, 0.10, (0, 0, 1.10), "teal", verts=8, bevel=0.016, col=col))
    objs.append(add_bevel_box("PlinthGlass", (1.28, 1.28, 0.92), (0, 0, 1.61), "glass", bevel=0.015, col=col))
    # Corner frame mullions
    for sx in (-1, 1):
        for sy in (-1, 1):
            objs.append(add_bevel_box(f"VitrinePost_{sx}_{sy}", (0.045, 0.045, 0.94), (sx * 0.63, sy * 0.63, 1.61), "bronze", bevel=0.008, col=col))
    objs.append(add_bevel_box("VitrineTop", (1.32, 1.32, 0.05), (0, 0, 2.09), "bronze", bevel=0.01, col=col))
    return objs

def build_cargo_rack(col):
    objs = []
    w, d, h = 2.6, 0.95, 2.45
    # 4 uprights
    for sx in (-1, 1):
        for sy in (-1, 1):
            objs.append(add_bevel_box(f"RackPost_{sx}_{sy}", (0.09, 0.09, h), (sx * (w/2 - 0.05), sy * (d/2 - 0.05), h/2), "steel", bevel=0.012, col=col))
            objs.append(add_bevel_box(f"RackFoot_{sx}_{sy}", (0.16, 0.16, 0.04), (sx * (w/2 - 0.05), sy * (d/2 - 0.05), 0.02), "amber", bevel=0.008, col=col))
    # 3 shelves + cross rails
    for lv, z in enumerate((0.45, 1.25, 2.05)):
        objs.append(add_bevel_box(f"RackDeck_{lv}", (w, d, 0.07), (0, 0, z), "dark", bevel=0.012, col=col))
        objs.append(add_bevel_box(f"RackEdge_{lv}", (w + 0.02, 0.05, 0.10), (0, -d/2, z - 0.01), "amber", bevel=0.008, col=col))
    # Stacked crates
    objs.append(add_bevel_box("Crate_0", (0.76, 0.68, 0.56), (-0.72, 0, 0.77), "cardboard", rot=(0, 0, 0.08), bevel=0.025, col=col))
    objs.append(add_bevel_box("Crate_1", (0.64, 0.62, 0.48), (0.35, 0.04, 0.73), "crate_tl", rot=(0, 0, -0.06), bevel=0.02, col=col))
    objs.append(add_bevel_box("Crate_2", (0.82, 0.72, 0.52), (-0.42, -0.02, 1.55), "cardboard", rot=(0, 0, -0.05), bevel=0.025, col=col))
    objs.append(add_bevel_box("Crate_3", (0.58, 0.54, 0.44), (0.68, 0, 1.51), "cardboard", rot=(0, 0, 0.12), bevel=0.022, col=col))
    objs.append(add_bevel_box("Crate_4", (0.68, 0.62, 0.34), (0.10, 0, 2.26), "crate_tl", bevel=0.02, col=col))
    return objs

def build_cinema_seat(col):
    objs = []
    # Side steel standards
    for s in (-1, 1):
        objs.append(add_bevel_box(f"SeatSide_{s}", (0.08, 0.48, 0.64), (s * 0.36, 0, 0.32), "dark", bevel=0.015, col=col))
        objs.append(add_bevel_box(f"SeatFoot_{s}", (0.14, 0.58, 0.04), (s * 0.36, 0, 0.02), "steel", bevel=0.008, col=col))
        objs.append(add_bevel_box(f"SeatArm_{s}", (0.11, 0.48, 0.06), (s * 0.36, -0.02, 0.66), "bronze", bevel=0.015, col=col))
    # Velvet seat cushion + curved angled backrest + headrest
    objs.append(add_bevel_box("SeatPan", (0.62, 0.50, 0.14), (0, -0.06, 0.42), "velvet", bevel=0.045, segs=3, col=col))
    objs.append(add_bevel_box("SeatBack", (0.62, 0.14, 0.72), (0, 0.22, 0.78), "velvet", rot=(0.16, 0, 0), bevel=0.045, segs=3, col=col))
    objs.append(add_bevel_box("SeatShell", (0.66, 0.06, 0.76), (0, 0.29, 0.78), "dark", rot=(0.16, 0, 0), bevel=0.02, col=col))
    objs.append(add_bevel_box("SeatBadge", (0.14, 0.03, 0.07), (0.36, -0.25, 0.52), "amber", bevel=0.005, col=col))
    return objs

def build_food_table(col):
    objs = []
    # Central pedestal table
    objs.append(add_cyl("TableFoot", 0.52, 0.48, 0.06, (0, 0, 0.03), "dark", verts=20, bevel=0.01, col=col))
    objs.append(add_cyl("TableCol", 0.09, 0.08, 0.72, (0, 0, 0.40), "steel", verts=16, col=col))
    objs.append(add_cyl("TableTop", 0.68, 0.68, 0.06, (0, 0, 0.78), "cream", verts=28, bevel=0.015, col=col))
    objs.append(add_cyl("TableRim", 0.70, 0.70, 0.04, (0, 0, 0.77), "bronze", verts=28, bevel=0.008, col=col))
    # Two paired bistro chairs
    for s in (-1, 1):
        cx = s * 0.96
        rot_z = -math.pi/2 if s == 1 else math.pi/2
        objs.append(add_bevel_box(f"ChairSeat_{s}", (0.46, 0.46, 0.055), (cx, 0, 0.46), "wood", rot=(0, 0, rot_z), bevel=0.018, col=col))
        objs.append(add_bevel_box(f"ChairBack_{s}", (0.44, 0.05, 0.36), (cx + s * 0.22, 0, 0.72), "teal", rot=(0, 0, rot_z), bevel=0.018, col=col))
        for lx in (-0.18, 0.18):
            for ly in (-0.18, 0.18):
                objs.append(add_cyl(f"ChairLeg_{s}_{lx}_{ly}", 0.022, 0.026, 0.45, (cx + lx, ly, 0.225), "dark", verts=8, col=col))
    return objs

BUILDERS = [
    ("MallBench", build_bench, (-6.2, 0, 0)),
    ("MallPlanter", build_planter, (-3.6, 0, 0)),
    ("DisplayPlinth", build_plinth, (-1.2, 0, 0)),
    ("CargoRack", build_cargo_rack, (1.8, 0, 0)),
    ("CinemaSeat", build_cinema_seat, (4.3, 0, 0)),
    ("FoodTable", build_food_table, (6.8, 0, 0)),
]

def render_overview():
    scene = bpy.context.scene
    # Matte studio floor
    floor = add_bevel_box("StudioFloor", (26, 16, 0.1), (0.3, 0, -0.05), "dark", bevel=0)
    floor.data.materials[0] = get_mat("dark")
    # Three-point studio lighting + clean Eevee/Workbench fallback
    for name, loc, energy, size, col in [
        ("KeyLight", (4, -8, 9), 1800, 8, (1.0, 0.94, 0.85)),
        ("FillLight", (-7, -6, 6), 750, 7, (0.76, 0.88, 1.0)),
        ("RimLight", (0, 8, 7), 1100, 6, (1.0, 0.86, 0.65)),
    ]:
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = col
        lo = bpy.data.objects.new(name, ld)
        lo.location = loc
        direction = Vector((0.3, 0, 1.0)) - Vector(loc)
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lo)
    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 32
    cam = bpy.data.objects.new("Cam", cam_d)
    cam.location = (0.3, -15.8, 4.4)
    direction = Vector((0.3, 0, 1.15)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.045, 0.068, 0.082, 1.0)
    bg.inputs["Strength"].default_value = 0.7
    scene.world = world
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [i.identifier for i in scene.render.bl_rna.properties["engine"].enum_items] else "CYCLES"
    if scene.render.engine == "CYCLES":
        scene.cycles.samples = 24
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 720
    scene.render.filepath = os.path.join(REND_DIR, "blender_mall_kit.png")
    bpy.ops.render.render(write_still=True)

def main():
    clear_scene()
    manifest = {}
    for name, fn, offset in BUILDERS:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
        objs = fn(col)
        glb = export_prop(name, objs)
        verts = sum(len(o.data.vertices) for o in objs)
        polys = sum(len(o.data.polygons) for o in objs)
        manifest[name] = {"glb": os.path.relpath(glb, ROOT), "parts": len(objs), "verts": verts, "polys": polys}
        # Shift aside for the combined contact-sheet render & MallKit.blend
        for o in objs:
            o.location += Vector(offset)
        print(f"EXPORTED {name}: {len(objs)} parts, {verts} verts, {polys} polys")
    with open(os.path.join(EXP_DIR, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SRC_DIR, "MallKit.blend"))
    render_overview()
    print("SAVED MallKit.blend and renders/blender_mall_kit.png")

if __name__ == "__main__":
    main()
