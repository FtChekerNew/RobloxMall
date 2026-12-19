import json
import math
import os
import random
import bpy
import bmesh
from mathutils import Vector, Euler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_DIR = os.path.join(ROOT, "models", "source", "Abandoned")
EXP_DIR = os.path.join(ROOT, "models", "export", "Abandoned")
REND_DIR = os.path.join(ROOT, "renders")
os.makedirs(SRC_DIR, exist_ok=True)
os.makedirs(EXP_DIR, exist_ok=True)
os.makedirs(REND_DIR, exist_ok=True)

RNG = random.Random(1986)

def hex_lin(hx):
    hx = hx.lstrip("#")
    r, g, b = [int(hx[i:i+2], 16) / 255.0 for i in (0, 2, 4)]
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (f(r), f(g), f(b), 1.0)

def make_weathered_mat(name, col_a, col_b, metal=0.0, r_min=0.45, r_max=0.9, scale=8.0, bump_str=0.14, emit=None, emit_str=0.0, alpha=1.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    # Coordinate + noise for procedural grime/wear/dust variation
    coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 7.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(coord.outputs["Object"], noise.inputs["Vector"])

    # Two-tone grime color mix
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = hex_lin(col_a)
    mix.inputs["B"].default_value = hex_lin(col_b)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[1].position = 0.72
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])

    # Roughness variation (dirty patches rougher, worn edges slightly smoother)
    rmap = nt.nodes.new("ShaderNodeMapRange")
    rmap.inputs["To Min"].default_value = r_min
    rmap.inputs["To Max"].default_value = r_max
    nt.links.new(noise.outputs["Fac"], rmap.inputs["Value"])
    nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])

    bsdf.inputs["Metallic"].default_value = metal
    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha

    if bump_str > 0:
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_str
        bump.inputs["Distance"].default_value = 0.03
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])

    if emit and emit_str > 0:
        bsdf.inputs["Emission Color"].default_value = hex_lin(emit)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    return m

def init_materials():
    return {
        "rust_steel":   make_weathered_mat("rust_steel",   "3B4042", "6E3B25", metal=0.72, r_min=0.45, r_max=0.92, scale=9.0, bump_str=0.22),
        "chrome_dirty": make_weathered_mat("chrome_dirty", "7A7F7D", "5C4332", metal=0.88, r_min=0.28, r_max=0.72, scale=14.0, bump_str=0.10),
        "faded_teal":   make_weathered_mat("faded_teal",   "225659", "3D4037", metal=0.18, r_min=0.52, r_max=0.92, scale=6.5, bump_str=0.16),
        "chipped_cream":make_weathered_mat("chipped_cream","B8AE97", "6B6251", metal=0.04, r_min=0.62, r_max=0.95, scale=7.0, bump_str=0.18),
        "old_wood":     make_weathered_mat("old_wood",     "6B4D36", "3B2D22", metal=0.02, r_min=0.68, r_max=0.95, scale=11.0, bump_str=0.24),
        "tarnish_brass":make_weathered_mat("tarnish_brass","8C653D", "3F3526", metal=0.80, r_min=0.36, r_max=0.78, scale=10.0, bump_str=0.12),
        "terra_crack":  make_weathered_mat("terra_crack",  "8E5A3E", "4C3B31", metal=0.02, r_min=0.76, r_max=0.96, scale=8.0, bump_str=0.26),
        "soil":         make_weathered_mat("soil",         "2D241E", "1C1713", metal=0.00, r_min=0.90, r_max=1.00, scale=16.0, bump_str=0.30),
        "leaf_olive":   make_weathered_mat("leaf_olive",   "40573B", "5A5233", metal=0.00, r_min=0.65, r_max=0.92, scale=10.0, bump_str=0.10),
        "leaf_dead":    make_weathered_mat("leaf_dead",    "6E5734", "3D3020", metal=0.00, r_min=0.78, r_max=0.96, scale=10.0, bump_str=0.14),
        "cardboard":    make_weathered_mat("cardboard",    "876B4B", "4E3E2D", metal=0.00, r_min=0.84, r_max=0.98, scale=9.0, bump_str=0.20),
        "crate_teal":   make_weathered_mat("crate_teal",   "294C52", "3C372D", metal=0.20, r_min=0.60, r_max=0.92, scale=7.0, bump_str=0.18),
        "rubber":       make_weathered_mat("rubber",       "1A1C1D", "2C2824", metal=0.05, r_min=0.72, r_max=0.96, scale=12.0, bump_str=0.15),
        "tape_warn":    make_weathered_mat("tape_warn",    "B88233", "4A3B22", metal=0.05, r_min=0.58, r_max=0.88, scale=10.0, bump_str=0.10),
        "dirty_glass":  make_weathered_mat("dirty_glass",  "6F8C91", "3B433F", metal=0.05, r_min=0.18, r_max=0.65, scale=8.0, bump_str=0.08, alpha=0.38),
        "paper":        make_weathered_mat("paper",        "B8AE94", "756A54", metal=0.00, r_min=0.85, r_max=0.98, scale=14.0, bump_str=0.08),
        "can_red":      make_weathered_mat("can_red",      "7A312A", "40241D", metal=0.68, r_min=0.38, r_max=0.76, scale=12.0, bump_str=0.10),
        "tube_dead":    make_weathered_mat("tube_dead",    "5C5E58", "313330", metal=0.05, r_min=0.35, r_max=0.75, scale=10.0, bump_str=0.05),
        "tube_dim":     make_weathered_mat("tube_dim",     "D6B06E", "9E7B42", metal=0.00, r_min=0.25, r_max=0.45, scale=6.0, bump_str=0.0, emit="E3B66B", emit_str=3.4),
        "wet_tile":     make_weathered_mat("wet_tile",     "272E30", "171C1E", metal=0.12, r_min=0.18, r_max=0.78, scale=2.6, bump_str=0.12),
    }

def box(name, size, loc, mat, rot=(0, 0, 0), bevel=0.025, segs=2, col=None):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]
        v.co.y *= size[1]
        v.co.z *= size[2]
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, min(size)*0.22), segments=segs, affect="EDGES", clamp_overlap=True)
    bm.to_mesh(mesh)
    bm.free()
    o = bpy.data.objects.new(name, mesh)
    o.location = Vector(loc)
    o.rotation_euler = Euler(rot, "XYZ")
    o.data.materials.append(mat)
    (col or bpy.context.scene.collection).objects.link(o)
    return o

def cyl(name, r1, r2, depth, loc, mat, verts=16, rot=(0, 0, 0), bevel=0.0, col=None):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts, radius1=r1, radius2=r2, depth=depth)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    bm.to_mesh(mesh)
    bm.free()
    o = bpy.data.objects.new(name, mesh)
    o.location = Vector(loc)
    o.rotation_euler = Euler(rot, "XYZ")
    o.data.materials.append(mat)
    (col or bpy.context.scene.collection).objects.link(o)
    return o

def rod(name, p1, p2, r, mat, verts=10, col=None):
    a, b = Vector(p1), Vector(p2)
    vec = b - a
    length = vec.length
    mid = (a + b) * 0.5
    o = cyl(name, r, r, length, mid, mat, verts=verts, col=col)
    o.rotation_euler = vec.to_track_quat("Z", "Y").to_euler()
    return o

def frond(name, base_pos, yaw, pitch, length, width, droop, mat, col):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    segs = 6
    rings = []
    for i in range(segs + 1):
        t = i / segs
        w = width * math.sin(max(0.05, t) * math.pi) * (1.0 - 0.12 * t)
        if i == 0: w = width * 0.18
        if i == segs: w = 0.015
        y = t * length
        z = math.sin(t * math.pi * 0.65) * 0.22 - droop * (t ** 1.9)
        rings.append((bm.verts.new((-w, y, z - 0.018)), bm.verts.new((0, y, z + 0.045)), bm.verts.new((w, y, z - 0.018))))
    for i in range(segs):
        a, b = rings[i], rings[i + 1]
        bm.faces.new((a[0], a[1], b[1], b[0]))
        bm.faces.new((a[1], a[2], b[2], b[1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(mesh)
    bm.free()
    o = bpy.data.objects.new(name, mesh)
    o.location = Vector(base_pos)
    o.rotation_euler = Euler((pitch, 0, yaw), "XYZ")
    o.data.materials.append(mat)
    col.objects.link(o)
    return o

def finalize_export(name, objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    for o in objs:
        if o.type != "MESH": continue
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
        bpy.ops.object.mode_set(mode="OBJECT")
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
    return glb

# 1. Rusted abandoned shopping cart with jammed wheel & tossed box
def build_cart(col, M):
    o = []
    # Lower frame rails + tray
    for s in (-1, 1):
        o.append(rod(f"CartBase_{s}", (s*0.32, -0.52, 0.22), (s*0.34, 0.50, 0.22), 0.022, M["rust_steel"], col=col))
        o.append(rod(f"CartRearUp_{s}", (s*0.34, 0.48, 0.22), (s*0.36, 0.62, 1.06), 0.022, M["rust_steel"], col=col))
        # Casters (front-right wheel jammed/twisted!)
        for wy, front in ((-0.44, True), (0.42, False)):
            yaw = 0.55 if (front and s == 1) else 0.06 * s
            o.append(cyl(f"WheelFork_{s}_{front}", 0.02, 0.02, 0.14, (s*0.32, wy, 0.14), M["rust_steel"], rot=(0, 0, yaw), col=col))
            o.append(cyl(f"Wheel_{s}_{front}", 0.075, 0.075, 0.04, (s*0.32, wy, 0.075), M["rubber"], verts=14, rot=(0, math.pi/2, yaw), col=col))
    o.append(rod("CartFrontCross", (-0.32, -0.52, 0.22), (0.32, -0.52, 0.22), 0.022, M["rust_steel"], col=col))
    o.append(box("CartTray", (0.62, 0.88, 0.025), (0, -0.02, 0.24), M["rust_steel"], bevel=0.006, col=col))
    # Push handle (tarnished cracked red/rubber grip)
    o.append(rod("CartHandle", (-0.38, 0.62, 1.06), (0.38, 0.62, 1.06), 0.030, M["rubber"], verts=12, col=col))
    # Wire basket (tapered, real perimeter + vertical ribs)
    b_bot, b_top = 0.46, 0.96
    fb_y, bb_y = -0.54, 0.46
    ft_y, bt_y = -0.66, 0.50
    for z, w, yf, yb in ((b_bot, 0.30, fb_y, bb_y), (0.71, 0.33, -0.60, 0.48), (b_top, 0.36, ft_y, bt_y)):
        o.append(rod(f"WireF_{z}", (-w, yf, z), (w, yf, z), 0.012, M["chrome_dirty"], verts=8, col=col))
        o.append(rod(f"WireB_{z}", (-w, yb, z), (w, yb, z), 0.012, M["chrome_dirty"], verts=8, col=col))
        o.append(rod(f"WireL_{z}", (-w, yf, z), (-w, yb, z), 0.012, M["chrome_dirty"], verts=8, col=col))
        o.append(rod(f"WireR_{z}", (w, yf, z), (w, yb, z), 0.012, M["chrome_dirty"], verts=8, col=col))
    for i in range(5):
        t = (i / 4) * 2 - 1
        o.append(rod(f"SideL_{i}", (-0.30, -0.04 + t*0.44, b_bot), (-0.36, -0.08 + t*0.50, b_top), 0.009, M["chrome_dirty"], verts=6, col=col))
        o.append(rod(f"SideR_{i}", (0.30, -0.04 + t*0.44, b_bot), (0.36, -0.08 + t*0.50, b_top), 0.009, M["chrome_dirty"], verts=6, col=col))
        o.append(rod(f"EndF_{i}", (t*0.28, fb_y, b_bot), (t*0.34, ft_y, b_top), 0.009, M["chrome_dirty"], verts=6, col=col))
    # Abandoned crumpled box + crushed can + torn paper inside
    o.append(box("CartBox", (0.38, 0.44, 0.30), (-0.06, -0.10, 0.62), M["cardboard"], rot=(0.14, -0.08, 0.34), bevel=0.02, col=col))
    o.append(cyl("CartCan", 0.055, 0.055, 0.16, (0.18, 0.14, 0.54), M["can_red"], verts=12, rot=(1.32, 0.25, 0.4), col=col))
    o.append(box("CartTag", (0.14, 0.01, 0.20), (-0.36, -0.30, 0.80), M["paper"], rot=(0.2, 0.3, -0.18), bevel=0.002, col=col))
    return o

# 2. Collapsed rusted cargo rack with spilled crates & cans
def build_collapsed_rack(col, M):
    o = []
    tilt = Euler((0.0, 0.11, 0.0), "XYZ")
    def placed(obj):
        obj.location = (tilt.to_matrix() @ obj.location) + Vector((0, 0, 0.12))
        obj.rotation_euler = (tilt.to_matrix() @ obj.rotation_euler.to_matrix()).to_euler()
        return obj
    w, d, h = 2.6, 0.96, 2.5
    for sx in (-1, 1):
        for sy in (-1, 1):
            o.append(placed(box(f"RP_{sx}_{sy}", (0.09, 0.09, h), (sx*(w/2-0.05), sy*(d/2-0.05), h/2), M["rust_steel"], bevel=0.012, col=col)))
    # Top & bottom shelves intact-ish, middle shelf snapped & sloping hard!
    o.append(placed(box("Deck_0", (w, d, 0.07), (0, 0, 0.42), M["rust_steel"], bevel=0.012, col=col)))
    o.append(placed(box("Edge_0", (w+0.02, 0.05, 0.10), (0, -d/2, 0.41), M["tape_warn"], bevel=0.008, col=col)))
    o.append(placed(box("Deck_1_Snapped", (w*1.01, d, 0.07), (0.04, -0.05, 1.18), M["rust_steel"], rot=(0.06, 0.22, -0.04), bevel=0.012, col=col)))
    o.append(placed(box("Deck_2", (w, d, 0.07), (0, 0, 2.12), M["rust_steel"], bevel=0.012, col=col)))
    o.append(placed(box("Edge_2", (w+0.02, 0.05, 0.10), (0, -d/2, 2.11), M["tape_warn"], bevel=0.008, col=col)))
    # Crates on surviving shelves
    o.append(placed(box("SCrate_0", (0.72, 0.64, 0.50), (-0.70, 0, 0.72), M["cardboard"], rot=(0, 0, 0.12), bevel=0.025, col=col)))
    o.append(placed(box("SCrate_1", (0.64, 0.60, 0.46), (0.58, -0.02, 2.38), M["crate_teal"], rot=(0, 0, -0.18), bevel=0.02, col=col)))
    # Spilled crates & cans sitting on ground in front of rack!
    o.append(box("SpillCrate_A", (0.68, 0.62, 0.48), (-0.28, -0.96, 0.24), M["cardboard"], rot=(0.02, 0.04, 0.48), bevel=0.025, col=col))
    o.append(box("SpillCrate_B", (0.58, 0.52, 0.42), (0.62, -1.18, 0.21), M["crate_teal"], rot=(0, 0, -0.35), bevel=0.02, col=col))
    for i, (cx, cy, ry) in enumerate([(-0.88, -1.06, 1.57), (-0.98, -0.82, 0.0), (0.18, -1.42, 1.57)]):
        o.append(cyl(f"SpillCan_{i}", 0.06, 0.06, 0.18, (cx, cy, 0.06 if ry else 0.09), M["can_red"], rot=(ry, 0, i*0.8), col=col))
    # Torn flyers on floor
    o.append(box("Flyer_0", (0.28, 0.36, 0.008), (0.12, -0.78, 0.005), M["paper"], rot=(0, 0, 0.6), bevel=0, col=col))
    o.append(box("Flyer_1", (0.24, 0.32, 0.008), (-0.64, -1.44, 0.005), M["paper"], rot=(0, 0, -0.4), bevel=0, col=col))
    return o

# 3. Dead retro vending machine (cracked glass, kicked flap, dead top marquee, trailing cable)
def build_broken_vending(col, M):
    o = []
    # Main rusted cabinet
    o.append(box("VM_Body", (1.28, 0.96, 2.38), (0, 0, 1.19), M["faded_teal"], rot=(0.0, -0.025, 0.0), bevel=0.045, col=col))
    o.append(box("VM_Plinth", (1.32, 1.00, 0.14), (0, 0, 0.07), M["rust_steel"], bevel=0.02, col=col))
    o.append(box("VM_SideRust", (0.04, 0.88, 2.24), (0.65, 0, 1.18), M["rust_steel"], bevel=0.01, col=col))
    # Recessed dark display bay + tilted interior shelves & fallen cans
    o.append(box("VM_Bay", (0.86, 0.18, 1.32), (-0.12, -0.42, 1.34), M["soil"], bevel=0.01, col=col))
    for i, z in enumerate((0.92, 1.24, 1.56, 1.84)):
        o.append(box(f"VM_Shelf_{i}", (0.82, 0.18, 0.03), (-0.12, -0.42, z), M["chrome_dirty"], rot=(0.0, 0.08 if i==1 else -0.02, 0), bevel=0.004, col=col))
        for j in range(3):
            if i == 2 and j == 1: continue  # empty missing slot
            o.append(cyl(f"VM_Can_{i}_{j}", 0.048, 0.048, 0.15, (-0.36 + j*0.24, -0.44, z + 0.09), M["can_red"] if (i+j)%2==0 else M["crate_teal"], rot=(0.15 if i==1 else 0, 0.25 if i==1 else 0, 0), col=col))
    # Partially shattered dirty glass pane (skewed slab + missing corner gap!)
    o.append(box("VM_GlassMain", (0.58, 0.03, 1.18), (-0.25, -0.50, 1.34), M["dirty_glass"], bevel=0.005, col=col))
    o.append(box("VM_GlassShard", (0.28, 0.03, 0.62), (0.16, -0.51, 1.06), M["dirty_glass"], rot=(0.05, 0.14, 0.08), bevel=0.005, col=col))
    # Control keypad panel & coin slot
    o.append(box("VM_Panel", (0.26, 0.06, 1.28), (0.45, -0.49, 1.34), M["rust_steel"], bevel=0.015, col=col))
    o.append(box("VM_ButtonLit", (0.10, 0.03, 0.06), (0.45, -0.53, 1.62), M["tube_dim"], bevel=0.006, col=col))
    # Kicked-in crooked delivery flap at bottom
    o.append(box("VM_ChuteFrame", (0.82, 0.10, 0.34), (-0.12, -0.48, 0.38), M["rust_steel"], bevel=0.012, col=col))
    o.append(box("VM_ChuteFlap", (0.72, 0.04, 0.26), (-0.10, -0.42, 0.36), M["chrome_dirty"], rot=(-0.48, 0.08, 0), bevel=0.006, col=col))
    # Flickering/dying marquee header box
    o.append(box("VM_Marquee", (1.20, 0.14, 0.26), (0, -0.44, 2.22), M["tube_dim"], bevel=0.015, col=col))
    # Fallen glass shard & loose cord trailing onto floor
    o.append(box("VM_ShardFloor", (0.24, 0.18, 0.018), (0.18, -0.78, 0.01), M["dirty_glass"], rot=(0, 0, 0.72), bevel=0.002, col=col))
    o.append(rod("VM_Cord1", (0.64, 0.20, 0.38), (0.94, 0.02, 0.03), 0.022, M["rubber"], col=col))
    o.append(rod("VM_Cord2", (0.94, 0.02, 0.03), (1.30, -0.26, 0.025), 0.022, M["rubber"], col=col))
    return o

# 4. Weathered bench (broken missing slat, rusted cast-iron frame, dead leaves & flyers)
def build_decayed_bench(col, M):
    o = []
    for i in range(5):
        y = -0.32 + i * 0.16
        if i == 2:
            # Cracked snapped slat tilted slightly!
            o.append(box("BS_CrackA", (1.12, 0.13, 0.055), (-0.62, y, 0.43), M["old_wood"], rot=(0.04, 0.12, -0.02), bevel=0.012, col=col))
            o.append(box("BS_CrackB", (0.86, 0.13, 0.055), (0.72, y + 0.02, 0.41), M["old_wood"], rot=(-0.05, -0.18, 0.03), bevel=0.012, col=col))
        else:
            o.append(box(f"BS_{i}", (2.4, 0.13, 0.055), (0, y, 0.44), M["old_wood"], bevel=0.012, col=col))
    for i in range(4):
        if i == 3: continue  # missing top slat on abandoned bench!
        z = 0.62 + i * 0.15
        y = 0.36 + i * 0.035
        o.append(box(f"BB_{i}", (2.4, 0.12, 0.055), (0, y, z), M["old_wood"], rot=(0.18 + (0.04 if i==2 else 0), 0.02 if i==2 else 0, 0), bevel=0.012, col=col))
    for s in (-1, 1):
        lx = s * 0.96
        o.append(box(f"BLF_{s}", (0.08, 0.08, 0.43), (lx, -0.30, 0.215), M["rust_steel"], bevel=0.012, col=col))
        o.append(box(f"BLB_{s}", (0.08, 0.08, 1.02), (lx, 0.35, 0.51), M["rust_steel"], rot=(-0.09, 0, 0), bevel=0.012, col=col))
        o.append(box(f"BR_{s}", (0.07, 0.72, 0.07), (lx, 0.02, 0.39), M["rust_steel"], bevel=0.01, col=col))
        o.append(box(f"BA_{s}", (0.09, 0.66, 0.05), (lx, 0.04, 0.66), M["tarnish_brass"], bevel=0.012, col=col))
        o.append(box(f"BP_{s}", (0.06, 0.06, 0.26), (lx, -0.26, 0.53), M["rust_steel"], bevel=0.01, col=col))
    o.append(box("BBrace", (1.92, 0.05, 0.05), (0, 0.05, 0.22), M["rust_steel"], bevel=0.008, col=col))
    # Stray flyers & dead leaf resting on seat
    o.append(box("BFlyer", (0.28, 0.36, 0.008), (0.38, -0.05, 0.48), M["paper"], rot=(0, 0, 0.42), bevel=0, col=col))
    o.append(box("BDeadLeaf", (0.14, 0.42, 0.015), (-0.42, -0.14, 0.48), M["leaf_dead"], rot=(0.05, 0.08, -0.7), bevel=0.004, col=col))
    return o

# 5. Cracked dusty planter with spilled soil & overgrown half-dead palm
def build_dead_planter(col, M):
    o = []
    o.append(cyl("DP_Base", 0.72, 0.88, 0.78, (0, 0, 0.39), M["terra_crack"], verts=24, bevel=0.02, col=col))
    o.append(cyl("DP_Plinth", 0.76, 0.72, 0.10, (0, 0, 0.05), M["rust_steel"], verts=24, bevel=0.01, col=col))
    o.append(cyl("DP_Rim", 0.92, 0.94, 0.12, (0, 0, 0.80), M["tarnish_brass"], verts=24, bevel=0.018, col=col))
    o.append(cyl("DP_Soil", 0.82, 0.82, 0.08, (0, 0, 0.78), M["soil"], verts=20, col=col))
    # Broken chunk & spilled soil mound beside planter
    o.append(box("DP_Chunk", (0.26, 0.18, 0.09), (0.98, -0.34, 0.045), M["terra_crack"], rot=(0.08, 0.12, 0.6), bevel=0.015, col=col))
    o.append(cyl("DP_Spill", 0.42, 0.08, 0.06, (0.94, -0.18, 0.03), M["soil"], verts=14, col=col))
    # Curved dusty trunk
    cx, cz = 0.0, 0.82
    for i in range(6):
        h_s = 0.32
        tilt = 0.055 * i
        o.append(cyl(f"DP_Trk_{i}", 0.145 - i*0.012, 0.132 - i*0.012, h_s + 0.05, (cx, 0, cz + h_s*0.5), M["old_wood"], verts=12, rot=(0, tilt, 0), col=col))
        cx += math.sin(tilt) * h_s * 0.58
        cz += h_s * 0.88
    crown = (cx, 0.0, cz - 0.04)
    for i in range(12):
        ang = i * (2 * math.pi / 12)
        dead = i % 3 == 0
        tier = 0 if i % 2 == 0 else 1
        pitch = -0.12 if dead else (0.14 if tier == 0 else 0.42)
        droop = 0.96 if dead else (0.68 if tier == 0 else 0.42)
        length = 1.48 if dead else (1.36 if tier == 0 else 1.10)
        mat = M["leaf_dead"] if dead else M["leaf_olive"]
        o.append(frond(f"DP_Frond_{i}", crown, ang, pitch, length, 0.24, droop, mat, col))
    return o

# 6. Tilted hanging fluorescent ceiling fixture (one snapped cable, one dead tube, one dim warm tube)
def build_hanging_lamp(col, M):
    o = []
    # Tilt fixture asymmetrically around X/Y to look like one suspension cable snapped!
    tilt = Euler((0.0, 0.24, 0.0), "XYZ")
    center = Vector((0, 0, 2.35))
    def place(obj):
        obj.location = center + (tilt.to_matrix() @ obj.location)
        obj.rotation_euler = (tilt.to_matrix() @ obj.rotation_euler.to_matrix()).to_euler()
        return obj
    o.append(place(box("Lamp_Hood", (2.4, 0.42, 0.14), (0, 0, 0.07), M["rust_steel"], bevel=0.015, col=col)))
    o.append(place(box("Lamp_EndL", (0.06, 0.46, 0.22), (-1.18, 0, -0.02), M["rust_steel"], bevel=0.01, col=col)))
    o.append(place(box("Lamp_EndR", (0.06, 0.46, 0.22), (1.18, 0, -0.02), M["rust_steel"], bevel=0.01, col=col)))
    # One dying warm tube + one crooked dead/shattered tube
    o.append(place(cyl("Lamp_TubeLit", 0.045, 0.045, 2.26, (0, -0.09, -0.06), M["tube_dim"], verts=12, rot=(0, math.pi/2, 0), col=col)))
    o.append(place(cyl("Lamp_TubeDead", 0.045, 0.045, 1.85, (-0.16, 0.10, -0.10), M["tube_dead"], verts=12, rot=(0.06, math.pi/2 + 0.08, 0), col=col)))
    # Intact left cable from ceiling (z=3.65) attached to tilted hood + snapped right cable
    left_hook = center + (tilt.to_matrix() @ Vector((-0.98, 0, 0.12)))
    o.append(rod("Cable_Intact", (-0.98, 0, 3.65), left_hook, 0.018, M["rubber"], verts=8, col=col))
    o.append(rod("Cable_SnappedA", (0.98, 0, 3.65), (0.90, -0.04, 3.12), 0.018, M["rubber"], verts=8, col=col))
    o.append(rod("Cable_SnappedB", (0.90, -0.04, 3.12), (1.06, 0.05, 2.75), 0.016, M["rubber"], verts=8, col=col))
    return o

def setup_scene_and_render(all_objs):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [i.identifier for i in scene.render.bl_rna.properties["engine"].enum_items] else "CYCLES"
    # Dramatic wet dusty abandoned mall floor
    M = init_materials()
    box("AbandonedFloor", (28, 18, 0.12), (0, -0.6, -0.06), M["wet_tile"], bevel=0)
    # Subtle back wall for depth shadow play
    box("AbandonedWall", (28, 0.3, 8.0), (0, 3.8, 4.0), M["chipped_cream"], bevel=0)
    box("AbandonedDado", (28, 0.34, 1.2), (0, 3.76, 0.6), M["faded_teal"], bevel=0)

    # Mood: dark slate shadows + one dying warm overhead lamp + faint teal window bounce
    for nm, loc, energy, size, col in [
        ("DyingLampKey", (1.2, -3.2, 5.2), 1600, 4.2, (1.0, 0.80, 0.50)),
        ("CoolBounce",   (-6.2, -5.0, 4.8), 650, 6.0, (0.48, 0.68, 0.82)),
        ("BackRim",      (0.0, 2.6, 5.4), 700, 5.0, (0.65, 0.78, 0.85)),
    ]:
        ld = bpy.data.lights.new(nm, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = col
        lo = bpy.data.objects.new(nm, ld)
        lo.location = loc
        lo.rotation_euler = (Vector((0, -0.2, 1.0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lo)

    world = bpy.data.worlds.new("AbandonedWorld")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.022, 0.032, 0.042, 1.0)
    bg.inputs["Strength"].default_value = 0.55
    scene.world = world

    # View management
    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 760

    # Wide hero shot
    cam_d = bpy.data.cameras.new("HeroCam")
    cam_d.lens = 28
    cam = bpy.data.objects.new("HeroCam", cam_d)
    cam.location = (0.3, -11.6, 2.85)
    cam.rotation_euler = (Vector((0.3, -0.1, 1.45)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.filepath = os.path.join(REND_DIR, "abandoned_pack_hero.png")
    bpy.ops.render.render(write_still=True)

    # Close-up hero shot (Cart + CollapsedShelf + BrokenVending shattered glass)
    cam_d.lens = 40
    cam.location = (-1.1, -6.2, 1.75)
    cam.rotation_euler = (Vector((0.2, 0.2, 1.15)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(REND_DIR, "abandoned_pack_close.png")
    bpy.ops.render.render(write_still=True)

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M = init_materials()
    pack = [
        ("AbandonedCart",  build_cart,           (-4.9, -0.4, 0)),
        ("CollapsedShelf", build_collapsed_rack, (-2.0, 0.2, 0)),
        ("BrokenVending",  build_broken_vending, (0.7, 0.5, 0)),
        ("DecayedBench",   build_decayed_bench,  (3.2, -0.2, 0)),
        ("DeadPlanter",    build_dead_planter,   (5.6, 0.1, 0)),
        ("CeilingLampRig", build_hanging_lamp,   (0.2, 0.2, 1.15)),
    ]
    all_objs = []
    manifest = {}
    for name, fn, offset in pack:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
        objs = fn(col, M)
        finalize_export(name, objs)
        for o in objs:
            o.location += Vector(offset)
        verts = sum(len(o.data.vertices) for o in objs)
        manifest[name] = {"parts": len(objs), "verts": verts}
        print(f"EXPORTED {name}: {len(objs)} parts, {verts} verts")
        all_objs.extend(objs)
    with open(os.path.join(EXP_DIR, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SRC_DIR, "AbandonedPack.blend"))
    setup_scene_and_render(all_objs)
    print("DONE AbandonedPack")

if __name__ == "__main__":
    main()
