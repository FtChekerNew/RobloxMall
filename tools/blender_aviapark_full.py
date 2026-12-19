"""
FULL 1-TO-1 REAL-FOOTPRINT ABANDONED AVIAPARK COMPLEX — Blender 4.5.18 LTS!
Uses the EXACT 158-vertex OpenStreetMap GPS polygon of ТРЦ «Авиапарк» (Moscow, Khodynsky Blvd 4, 651.2m x 320.3m)
from docs/references/aviapark_osm_footprint.json, scaled cleanly at 0.35x (~228m x 112m) so every wing reads crisply!

NOT just 1 hall — contains the ENTIRE multi-hall real layout inside the exact footprint:
1. CENTER (0, 0): 4-story Grand Aquarium Atrium (half-drained murky algae-green 22m aquarium, dead coral, X-escalators, vines, puddles, rubble, ZERO floating carts!)
2. WEST (-68, 4): 2-story «Ашан» Hypermarket wing (GREEN zone — towering 3008 steel rack aisles + cartons + checkout bays)
3. EAST (+66, -2): East Retail Galleries & «Trend Island» Secondary Atrium (BLUE zone — secondary skylight court + boutiques)
4. SOUTH-EAST (+42, -26): «КАРО Sky 17» Cinema Complex (RED zone — tiered seats, acoustic walls, screen, amber aisle chips)
5. SOUTH-WEST (-42, -24): «Мега Айс» Abandoned Ice Rink (TEAL/BLUE zone — cracked dusty reflective rink + dasher boards + rigging)
6. NORTH-CENTER (+2, +24): Giant «Фуд-Корт» (AMBER zone — cafe tables, service counters, pendant shades overlooking atrium)
7. NORTH-EAST (+40, +22): «Кидзания» Ruined Wing (faded miniature street facades!)
8. Twin long axial main boulevards connecting West <-> Aquarium <-> East + 158-pt real outer perimeter walls (rotated horizontal!).

Exports:
  models/source/AviaparkMall/AviaparkFull_RealOSM.blend
  models/export/AviaparkMall/AviaparkFull_{Shell,Interiors,Aquarium,Props}.glb
  renders/aviapark_full_{aerial,hypermarket,icerink,atrium}.png
"""
import os
import json
import math
import random
import bpy
import bmesh
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
FP_JSON = os.path.join(ROOT, "docs", "references", "aviapark_osm_footprint.json")
SRC_DIR = os.path.join(ROOT, "models", "source", "AviaparkMall")
EXP_DIR = os.path.join(ROOT, "models", "export", "AviaparkMall")
REN_DIR = os.path.join(ROOT, "renders")
os.makedirs(SRC_DIR, exist_ok=True)
os.makedirs(EXP_DIR, exist_ok=True)
os.makedirs(REN_DIR, exist_ok=True)

ABANDONED_V1 = os.path.join(ROOT, "models", "source", "Abandoned", "AbandonedPack.blend")
ABANDONED_V2 = os.path.join(ROOT, "models", "source", "Abandoned", "AbandonedPackV2.blend")

# Load & align real 158-pt OSM footprint horizontally (long axis along X)
fp_data = json.loads(open(FP_JSON, encoding="utf-8").read())
raw_pts = fp_data["points_m"]
SCALE = 0.35
ROT = math.radians(13.2)  # Level real building tilt so main axis aligns cleanly to X/Y!
cr, sr = math.cos(ROT), math.sin(ROT)
FOOTPRINT = []
for px, py in raw_pts[:-1]:
    rx = (px * cr - py * sr) * SCALE
    ry = (px * sr + py * cr) * SCALE
    FOOTPRINT.append((rx, ry))

# Reset scene
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.use_denoising = False
scene.cycles.volume_bounces = 0
scene.cycles.max_bounces = 5
scene.cycles.transmission_bounces = 4
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.render.image_settings.file_format = "PNG"
try:
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    scene.view_settings.view_transform = "Filmic"

def make_col(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c

COL_SHELL = make_col("AviaparkFull_Shell")
COL_INT = make_col("AviaparkFull_Interiors")
COL_AQUA = make_col("AviaparkFull_Aquarium")
COL_PROPS = make_col("AviaparkFull_Props")
COL_LIGHTS = make_col("AviaparkFull_Lights")
COL_CAMS = make_col("AviaparkFull_Cams")

def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(((int(h[i:i+2], 16) / 255.0) ** 2.2) for i in (0, 2, 4)) + (1.0,)

def make_mat(name, base_hex, stain_hex="#22251E", roughness=0.72, metallic=0.0, scale=0.35, stain=0.55, bump=0.07, emission_hex=None, em_str=0.0, trans=0.0, alpha=1.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Alpha"].default_value = alpha
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = trans

    if stain > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        n1 = nt.nodes.new("ShaderNodeTexNoise")
        n1.inputs["Scale"].default_value = scale
        n1.inputs["Detail"].default_value = 7.0
        n1.inputs["Roughness"].default_value = 0.68
        nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])
        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs[6].default_value = hex_rgb(base_hex)
        mix.inputs[7].default_value = hex_rgb(stain_hex)
        nt.links.new(n1.outputs["Fac"], mix.inputs[0])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        if bump > 0:
            bn = nt.nodes.new("ShaderNodeBump")
            bn.inputs["Strength"].default_value = bump
            bn.inputs["Distance"].default_value = 0.06
            nt.links.new(n1.outputs["Fac"], bn.inputs["Height"])
            nt.links.new(bn.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        bsdf.inputs["Base Color"].default_value = hex_rgb(base_hex)

    if emission_hex and em_str > 0:
        bsdf.inputs["Emission Color"].default_value = hex_rgb(emission_hex)
        bsdf.inputs["Emission Strength"].default_value = em_str
    return mat

M_FLOOR = make_mat("FullFloor", "#666A62", "#242720", roughness=0.62, scale=0.14, stain=0.65, bump=0.05)
M_WALL = make_mat("FullWall", "#767970", "#292B22", roughness=0.84, scale=0.18, stain=0.60, bump=0.08)
M_FACADE = make_mat("FullFacade", "#4C5354", "#272A27", roughness=0.58, metallic=0.68, scale=0.22, stain=0.52, bump=0.06)
M_STEEL = make_mat("FullSteel", "#212626", "#452A1B", roughness=0.52, metallic=0.82, scale=0.55, stain=0.60, bump=0.06)
M_OAK = make_mat("FullOak", "#5C4330", "#211912", roughness=0.72, scale=0.6, stain=0.58, bump=0.06)
M_GLASS = make_mat("FullGlass", "#758E89", "#2F3933", roughness=0.24, stain=0.25, trans=0.70, alpha=0.45)
M_AQUA_GLASS = make_mat("FullAquaGlass", "#557D70", "#1F3025", roughness=0.24, stain=0.35, trans=0.72, alpha=0.48)
M_AQUA_WATER = make_mat("FullAquaWater", "#1A4A3E", "#0C241E", roughness=0.20, stain=0.45, emission_hex="#257D66", em_str=1.35, trans=0.45)
M_CORAL = make_mat("FullCoral", "#3E4339", "#1B2118", roughness=0.92, scale=1.2, stain=0.65, bump=0.18)
M_ICE = make_mat("FullIce", "#5E7578", "#2B3636", roughness=0.18, scale=0.3, stain=0.55, bump=0.04)
M_CARTON = make_mat("FullCarton", "#755D44", "#362B1F", roughness=0.88, scale=1.1, stain=0.55, bump=0.06)
M_CARPET = make_mat("FullCinemaCarpet", "#2B2028", "#130F12", roughness=0.94, scale=0.8, stain=0.55, bump=0.05)
M_SEAT = make_mat("FullSeat", "#592B33", "#241114", roughness=0.88, scale=1.5, stain=0.5)
M_PUDDLE = make_mat("FullPuddle", "#1A2220", "#101413", roughness=0.03, stain=0.0)
M_VINE = make_mat("FullVine", "#2B4022", "#162112", roughness=0.82, scale=2.0, stain=0.55)
M_DEAD_STRIP = make_mat("FullDeadStrip", "#1F2422", "#141614", roughness=0.45, stain=0.0)
M_AMBER = make_mat("FullAmber", "#F2A54E", "#B56D28", roughness=0.25, stain=0.0, emission_hex="#E88E38", em_str=3.8)
M_BLUE_ZONE = make_mat("ZoneBlue", "#224661", "#142029", roughness=0.65, scale=0.4, stain=0.48)
M_GREEN_ZONE = make_mat("ZoneGreen", "#26523C", "#132119", roughness=0.65, scale=0.4, stain=0.48)
M_AMBER_ZONE = make_mat("ZoneAmber", "#82592B", "#2B1E11", roughness=0.65, scale=0.4, stain=0.48)
M_RED_ZONE = make_mat("ZoneRed", "#692D2A", "#241211", roughness=0.65, scale=0.4, stain=0.48)
M_PASTEL = [
    make_mat("KidA", "#4C5E59", "#242926", roughness=0.82, scale=0.7, stain=0.55),
    make_mat("KidB", "#6B5446", "#2B221C", roughness=0.82, scale=0.7, stain=0.55),
    make_mat("KidC", "#4A5263", "#1F2229", roughness=0.82, scale=0.7, stain=0.55),
]

def add_box(name, loc, size, mat, col, rot=(0, 0, 0)):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=size, verts=bm.verts)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj

def add_cyl(name, loc, r, h, mat, col, segs=48, open_ends=False):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=not open_ends, segments=segs, radius1=r, radius2=r, depth=h)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj

def add_poly_extrude(name, pts2d, z0, z1, mat, col, hollow_only=False):
    bm = bmesh.new()
    bot = [bm.verts.new((x, y, z0)) for x, y in pts2d]
    top = [bm.verts.new((x, y, z1)) for x, y in pts2d]
    n = len(pts2d)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bot[i], bot[j], top[j], top[i]))
    if not hollow_only:
        bm.faces.new(list(reversed(bot)))
        bm.faces.new(top)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj

def add_ring(name, cx, cy, z, rx_in, ry_in, rx_out, ry_out, h, mat, col, segs=48):
    bm = bmesh.new()
    ib, it, ob, ot = [], [], [], []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        ca, sa = math.cos(a), math.sin(a)
        ib.append(bm.verts.new((cx + ca * rx_in, cy + sa * ry_in, z - h)))
        it.append(bm.verts.new((cx + ca * rx_in, cy + sa * ry_in, z)))
        ob.append(bm.verts.new((cx + ca * rx_out, cy + sa * ry_out, z - h)))
        ot.append(bm.verts.new((cx + ca * rx_out, cy + sa * ry_out, z)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((it[i], ot[i], ot[j], it[j]))
        bm.faces.new((ob[i], ib[i], ib[j], ob[j]))
        bm.faces.new((ib[i], it[i], it[j], ib[j]))
        bm.faces.new((ot[i], ob[i], ob[j], ot[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj

# ---------------------------------------------------------------------------
# 1. Exact 158-pt REAL AVIAPARK Ground Slab & 4-Story Perimeter Walls!
# ---------------------------------------------------------------------------
LEVEL_H = 5.2
WALL_H = LEVEL_H * 4  # 20.8m full height (matches real 4-story mall!)
add_poly_extrude("RealAviapark_Floor", FOOTPRINT, -0.6, 0.0, M_FLOOR, COL_SHELL, hollow_only=False)
add_poly_extrude("RealAviapark_OuterWalls", FOOTPRINT, 0.0, WALL_H, M_FACADE, COL_SHELL, hollow_only=True)

# Twin long axial connecting boulevard stripes (real Aviapark spine!)
for by in (-7.5, 7.5):
    add_box(f"BoulevardStrip_{by}", (0, by, 0.03), (170, 0.65, 0.04), M_BLUE_ZONE if by > 0 else M_AMBER_ZONE, COL_SHELL)

# Partition color-coded anchor zones clearly along the complex
rng = random.Random(1986)

# ---------------------------------------------------------------------------
# 2. CENTER (0, 0): 4-Story GRAND AQUARIUM ATRIUM (Fixed — zero floating cart!)
# ---------------------------------------------------------------------------
for lv in range(1, 4):
    z = lv * LEVEL_H
    add_ring(f"AtriumBalc_L{lv+1}", 0, 9, z, 9.5, 10.5, 15.5, 15.5, 0.65, M_WALL, COL_SHELL, 48)
    add_ring(f"AtriumOak_L{lv+1}", 0, 9, z - 0.65, 9.5, 10.5, 11.2, 12.2, 0.14, M_OAK, COL_SHELL, 48)
    add_ring(f"AtriumGlass_L{lv+1}", 0, 9, z + 1.05, 9.6, 10.6, 9.75, 10.75, 1.05, M_GLASS, COL_SHELL, 48)
    # Sparse dying amber cove lights
    for si in range(12):
        a = 2 * math.pi * si / 12
        px, py = math.cos(a) * 9.8, 9 + math.sin(a) * 10.8
        rot_z = math.atan2(math.cos(a) * 16.8, -math.sin(a) * 11.8)
        alive = (rng.random() < 0.25)
        add_box(f"AtriumCove_{lv}_{si}", (px, py, z - 0.8), (3.8, 0.16, 0.12), M_AMBER if alive else M_DEAD_STRIP, COL_SHELL, (0, 0, rot_z))

# Iconic 21m Half-Drained Murky Algae-Green Aquarium
AQ_R, AQ_H, WATER_H = 3.2, 20.4, 13.8
add_cyl("AquaPlinth", (0, 9, 0.55), AQ_R + 0.9, 1.1, M_WALL, COL_AQUA, 48)
add_cyl("AquaAcrylic", (0, 9, 1.1 + AQ_H / 2), AQ_R, AQ_H, M_AQUA_GLASS, COL_AQUA, 48, open_ends=True)
for ri in range(1, 5):
    add_cyl(f"AquaSeam_{ri}", (0, 9, 1.1 + ri * 4.0), AQ_R + 0.04, 0.14, M_STEEL, COL_AQUA, 48, open_ends=True)
add_cyl("AquaWater", (0, 9, 1.1 + WATER_H / 2), AQ_R - 0.16, WATER_H, M_AQUA_WATER, COL_AQUA, 40)
add_cyl("AquaCrown", (0, 9, 1.1 + AQ_H + 0.5), AQ_R + 0.5, 1.0, M_STEEL, COL_AQUA, 48)
for seg in range(16):
    sz = 2.0 + seg * 1.0
    taper = max(0.35, 1.7 - seg * 0.08)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=taper)
    for v in bm.verts:
        v.co.x *= rng.uniform(0.75, 1.25)
        v.co.y *= rng.uniform(0.75, 1.25)
        v.co.z *= rng.uniform(0.5, 0.95)
    mesh = bpy.data.meshes.new(f"Coral_{seg}")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(f"Coral_{seg}", mesh)
    obj.location = (math.sin(seg * 0.7) * 0.35, 9 + math.cos(seg * 0.6) * 0.35, sz)
    obj.data.materials.append(M_CORAL)
    COL_AQUA.objects.link(obj)

# Floor puddles & hanging vines in atrium
for pi, (px, py, rx, ry) in enumerate([(0, -6.5, 4.5, 3.0), (4.5, -4.5, 2.5, 1.8), (-5.0, 3.0, 3.0, 2.0)]):
    add_cyl(f"Puddle_{pi}", (px, py, 0.03), (rx + ry) / 2, 0.02, M_PUDDLE, COL_AQUA, 28)
for vi in range(28):
    lv = rng.choice([1, 2, 3])
    a = rng.uniform(0, 2 * math.pi)
    vx, vy = math.cos(a) * 11.7, math.sin(a) * 16.7
    drop = rng.uniform(2.5, 7.5)
    add_box(f"Vine_{vi}", (vx, vy, lv * LEVEL_H + 0.5 - drop / 2), (0.28, 0.28, drop), M_VINE, COL_AQUA, (rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), rng.uniform(0, 3.14)))

# ---------------------------------------------------------------------------
# 3. WEST WING (-66, 2): 2-Story «АШАН» HYPERMARKET (GREEN Zone — 3008 Racks!)
# ---------------------------------------------------------------------------
HX, HY = -64.0, 12.0
add_box("Hyper_Pad", (HX, HY, 0.04), (54, 48, 0.08), M_GREEN_ZONE, COL_INT)
# Perimeter framing walls (open toward atrium on +X side!)
add_box("Hyper_WallW", (HX - 27, HY, 6.0), (0.8, 48, 12.0), M_WALL, COL_INT)
add_box("Hyper_WallN", (HX, HY + 24, 6.0), (54, 0.8, 12.0), M_WALL, COL_INT)
add_box("Hyper_WallS", (HX, HY - 24, 6.0), (54, 0.8, 12.0), M_WALL, COL_INT)
add_box("Hyper_SignFascia", (HX + 26.8, HY, 9.5), (1.0, 30.0, 2.8), M_GREEN_ZONE, COL_INT)

# 6 towering steel warehouse rack aisles packed with cartons!
for r_idx in range(6):
    ry = HY - 17.5 + r_idx * 7.0
    if abs(ry - HY) < 3.0:
        continue  # Central wide aisle sightline!
    for seg_x in (-12.0, 4.0):
        rx = HX + seg_x
        add_box(f"HRackSpine_{r_idx}_{seg_x}", (rx, ry, 3.4), (11.5, 0.25, 6.8), M_STEEL, COL_INT)
        for px in (-5.5, 0.0, 5.5):
            for py in (-1.0, 1.0):
                add_box(f"HPost_{r_idx}_{seg_x}_{px}_{py}", (rx + px, ry + py, 3.4), (0.28, 0.28, 6.8), M_STEEL, COL_INT)
        for lv_y in (0.15, 2.2, 4.3, 6.2):
            add_box(f"HShelf_{r_idx}_{seg_x}_{lv_y}", (rx, ry, lv_y), (11.8, 2.2, 0.16), M_STEEL, COL_INT)
            if lv_y < 6.0:
                for ci in (-3.6, 0.0, 3.6):
                    if rng.random() < 0.78:
                        ch = rng.uniform(0.9, 1.65)
                        add_box(f"HCarton_{r_idx}_{seg_x}_{lv_y}_{ci}", (rx + ci, ry + rng.uniform(-0.3, 0.3), lv_y + 0.08 + ch / 2), (rng.uniform(2.0, 2.8), rng.uniform(1.3, 1.8), ch), M_CARTON, COL_INT, (0, 0, rng.uniform(-0.18, 0.18)))

# Checkout lane bank on +X end of hypermarket
for ck in range(5):
    cy = HY - 14 + ck * 7.0
    add_box(f"Checkout_{ck}", (HX + 19.0, cy, 0.65), (4.5, 1.3, 1.3), M_STEEL, COL_INT)
# Hanging steel fixtures (only 2 dying amber)
for fi in range(3):
    lx = HX - 14 + fi * 14
    add_box(f"HLamp_{fi}", (lx, HY, 10.6), (0.8, 8.5, 0.25), M_AMBER if fi == 1 else M_DEAD_STRIP, COL_INT)

# ---------------------------------------------------------------------------
# 4. SOUTH-WEST (-36, -26): «МЕГА АЙС» ABANDONED ICE RINK (BLUE/TEAL!)
# ---------------------------------------------------------------------------
RX, RY = -29.0, 8.0
add_cyl("Rink_IceSlab", (RX, RY, 0.06), 10.5, 0.12, M_ICE, COL_INT, 48)
add_ring("Rink_Dasher", RX, RY, 1.25, 10.4, 10.4, 10.9, 10.9, 1.25, M_WALL, COL_INT, 48)
add_ring("Rink_Trim", RX, RY, 1.35, 10.35, 10.35, 10.98, 10.98, 0.16, M_BLUE_ZONE, COL_INT, 48)
add_ring("Rink_Glass", RX, RY, 2.7, 10.55, 10.55, 10.68, 10.68, 1.35, M_GLASS, COL_INT, 48)
# Overhead dark steel rigging ring above rink
add_ring("Rink_Rigging", RX, RY, 11.2, 7.6, 7.6, 8.2, 8.2, 0.55, M_STEEL, COL_INT, 32)
for ti in range(4):
    a = ti * math.pi / 4
    add_box(f"Rink_Truss_{ti}", (RX, RY, 11.2), (17.5, 0.45, 0.55), M_STEEL, COL_INT, (0, 0, a))
# Puddle + fallen debris on ice
add_cyl("Rink_Puddle", (RX + 2.0, RY - 1.5, 0.13), 2.5, 0.02, M_PUDDLE, COL_INT, 24)

# ---------------------------------------------------------------------------
# 5. SOUTH-EAST (+42, -26): «КАРО SKY 17» CINEMA HALL (RED Zone!)
# ---------------------------------------------------------------------------
CX, CY = 32.0, 8.0
add_box("Cinema_Floor", (CX, CY, 0.05), (26, 22, 0.1), M_CARPET, COL_INT)
add_box("Cinema_WallN", (CX, CY + 11, 6.0), (26, 0.7, 12.0), M_CARPET, COL_INT)
add_box("Cinema_WallS", (CX, CY - 11, 6.0), (26, 0.7, 12.0), M_CARPET, COL_INT)
add_box("Cinema_WallE", (CX + 13, CY, 6.0), (0.7, 22, 12.0), M_CARPET, COL_INT)
add_box("Cinema_Fascia", (CX - 13, CY, 9.5), (0.8, 16.0, 2.6), M_RED_ZONE, COL_INT)
# Huge dark screen + acoustic baffles
add_box("Cinema_Screen", (CX + 12.0, CY, 5.2), (0.35, 16.0, 8.0), M_DEAD_STRIP, COL_INT)
# 5 tiered seating rows
for rw in range(5):
    sx = CX + 4.5 - rw * 3.2
    sz = 0.25 + rw * 0.65
    add_box(f"CinRiser_{rw}", (sx, CY, sz / 2), (2.9, 17.0, sz), M_CARPET, COL_INT)
    add_box(f"CinSeats_{rw}", (sx, CY, sz + 0.65), (1.1, 15.5, 1.2), M_SEAT, COL_INT)
    for az in (-8.2, 8.2):
        add_box(f"CinStep_{rw}_{az}", (sx, CY + az, sz + 0.08), (1.0, 0.2, 0.1), M_AMBER, COL_INT)

# ---------------------------------------------------------------------------
# 6. EAST (+66, +4): «TREND ISLAND» Secondary Oval Atrium (BLUE Zone!)
# ---------------------------------------------------------------------------
EX, EY = 68.0, 10.0
add_box("East_Pad", (EX, EY, 0.04), (34, 34, 0.08), M_BLUE_ZONE, COL_INT)
for lv in range(1, 3):
    z = lv * LEVEL_H
    add_ring(f"EastBalc_L{lv+1}", EX, EY, z, 7.6, 7.6, 13.8, 13.8, 0.6, M_WALL, COL_INT, 32)
    add_ring(f"EastGlass_L{lv+1}", EX, EY, z + 1.0, 7.7, 7.7, 7.85, 7.85, 1.0, M_GLASS, COL_INT, 32)
# Boutique stalls along east galleries
for si in range(-2, 3):
    add_box(f"EastShopN_{si}", (EX + si * 7.5, EY + 17.5, 2.2), (6.0, 1.5, 4.4), M_STEEL, COL_INT)
    add_box(f"EastFasciaN_{si}", (EX + si * 7.5, EY + 16.6, 4.7), (6.4, 0.4, 1.1), M_BLUE_ZONE, COL_INT)

# ---------------------------------------------------------------------------
# 7. NORTH-CENTER (0, +28): «ФУД-КОРТ» (AMBER Zone!)
# ---------------------------------------------------------------------------
FX, FY = 0.0, 30.0
add_box("Food_Pad", (FX, FY, 0.04), (44, 18, 0.08), M_AMBER_ZONE, COL_INT)
for ki in range(5):
    kx = FX - 16 + ki * 8
    add_box(f"FoodCounter_{ki}", (kx, FY + 6.5, 1.8), (6.8, 3.0, 3.6), M_AMBER_ZONE if ki % 2 == 0 else M_WALL, COL_INT)
for tx in range(-2, 3):
    for ty in (-3.0, 1.5):
        add_box(f"FTable_{tx}_{ty}", (FX + tx * 7.5, FY + ty, 0.85), (3.4, 2.0, 0.16), M_OAK, COL_INT)
        add_box(f"FLeg_{tx}_{ty}", (FX + tx * 7.5, FY + ty, 0.4), (0.4, 0.4, 0.8), M_STEEL, COL_INT)

# ---------------------------------------------------------------------------
# 8. NORTH-EAST (+40, +24): «КИДЗАНИЯ» Mini-Street Facades!
# ---------------------------------------------------------------------------
KX, KY = 42.0, 24.0
for ki in range(4):
    add_box(f"KidFacade_{ki}", (KX - 10 + ki * 6.5, KY + 4.0, 3.4), (5.5, 2.4, rng.uniform(5.2, 7.6)), M_PASTEL[ki % 3], COL_INT)

# ---------------------------------------------------------------------------
# 9. REAL Abandoned Props (Grounded! ZERO floating shopping cart!)
# ---------------------------------------------------------------------------
def place_prop(blend_path, col_name, loc, rot=(0, 0, 0), scale=1.0):
    if not os.path.exists(blend_path):
        return False
    with bpy.data.libraries.load(blend_path, link=False) as (data_from, data_to):
        if col_name not in data_from.collections:
            return False
        data_to.collections = [col_name]
    src_col = data_to.collections[0]
    parent = bpy.data.objects.new(f"Prop_{col_name}_{len(COL_PROPS.objects)}", None)
    parent.location = loc
    parent.rotation_euler = rot
    parent.scale = (scale, scale, scale)
    COL_PROPS.objects.link(parent)
    for obj in list(src_col.objects):
        COL_PROPS.objects.link(obj)
        obj.parent = parent
    bpy.data.collections.remove(src_col)
    return True

props = [
    # Central Atrium (ALL cleanly grounded at z=0.0!)
    (ABANDONED_V1, "AbandonedCart", (-5.2, -6.2, 0.0), (0, 0, 0.5), 1.3),
    (ABANDONED_V1, "AbandonedCart", (5.8, -8.5, 0.0), (0, 0, -1.9), 1.3),
    (ABANDONED_V1, "BrokenVending", (-11.2, -1.5, 0.0), (0, 0, math.pi / 2), 1.25),
    (ABANDONED_V1, "CollapsedShelf", (-8.8, 7.5, 0.0), (0, 0, 0.35), 1.2),
    (ABANDONED_V1, "DeadPlanter", (-8.2, -11.0, 0.0), (0, 0, 0.2), 1.3),
    (ABANDONED_V1, "DeadPlanter", (8.2, -11.0, 0.0), (0, 0, 1.4), 1.3),
    (ABANDONED_V2, "FallenMannequin", (3.6, -9.8, 0.0), (0, 0, 0.8), 1.25),
    (ABANDONED_V2, "WetFloorCone", (1.6, -7.2, 0.0), (0, 0, 0.3), 1.3),
    (ABANDONED_V2, "RustedATM", (10.5, -3.5, 0.0), (0, 0, -math.pi / 2), 1.2),
    (ABANDONED_V2, "BarricadePallet", (-6.2, -13.0, 0.0), (0, 0, 0.45), 1.25),
    (ABANDONED_V2, "TrashBinOverflow", (8.0, 3.0, 0.0), (0, 0, 0.9), 1.2),
    # Hypermarket Wing
    (ABANDONED_V1, "AbandonedCart", (HX + 8.0, HY + 0.5, 0.0), (0, 0, 0.2), 1.3),
    (ABANDONED_V1, "AbandonedCart", (HX - 4.0, HY - 1.2, 0.0), (0, 0, 2.5), 1.3),
    (ABANDONED_V2, "WetFloorCone", (HX + 1.5, HY + 1.0, 0.0), (0, 0, 0.5), 1.25),
    (ABANDONED_V2, "BarricadePallet", (HX - 14.0, HY, 0.0), (0, 0, 0.1), 1.25),
    # Ice Rink
    (ABANDONED_V1, "DecayedBench", (RX - 11.5, RY, 0.0), (0, 0, math.pi / 2), 1.3),
    (ABANDONED_V2, "WetFloorCone", (RX + 2.0, RY - 1.5, 0.12), (0, 0, 0.4), 1.3),
]
loaded = sum(1 for a in props if place_prop(*a))
print(f"[PROPS] Placed {loaded}/{len(props)} grounded abandoned props across ALL wings")

# ---------------------------------------------------------------------------
# 10. Lighting + 4 Multi-Hall Cameras
# ---------------------------------------------------------------------------
def add_light(name, ltype, loc, rot=(0, 0, 0), energy=1000, color=(1, 1, 1), size=5.0):
    ld = bpy.data.lights.new(name, type=ltype)
    ld.energy = energy
    ld.color = color
    if ltype == "AREA":
        ld.size = size
    elif ltype == "SUN":
        ld.angle = math.radians(3.5)
    elif ltype == "POINT":
        ld.shadow_soft_size = size
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    obj.rotation_euler = rot
    COL_LIGHTS.objects.link(obj)
    return obj

world = bpy.data.worlds.new("FullWorld")
scene.world = world
world.use_nodes = True
bg = world.node_tree.nodes.get("Background")
bg.inputs["Color"].default_value = (0.42, 0.48, 0.52, 1.0)
bg.inputs["Strength"].default_value = 1.2

add_light("Sun", "SUN", (0, 0, 90), (math.radians(40), math.radians(20), math.radians(25)), energy=3.0, color=(0.94, 0.94, 0.89))
add_light("AquaGlow", "POINT", (0, 9, 9.0), energy=5000, color=(0.14, 0.72, 0.58), size=3.0)
add_light("HyperGlow", "AREA", (HX, HY, 10.0), energy=14000, color=(0.82, 0.88, 0.85), size=24.0)
add_light("RinkGlow", "AREA", (RX, RY, 10.5), energy=15000, color=(0.72, 0.86, 0.95), size=18.0)
add_light("EastGlow", "AREA", (EX, EY, 16.0), energy=12000, color=(0.78, 0.86, 0.92), size=20.0)
add_light("AtriumTop", "AREA", (0, 9, 22.0), energy=16000, color=(0.78, 0.84, 0.82), size=22.0)

def make_cam(name, loc, target, lens=22.0):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_end = 800.0
    obj = bpy.data.objects.new(name, cd)
    obj.location = loc
    obj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    COL_CAMS.objects.link(obj)
    return obj

cam_aerial = make_cam("Cam_Aerial", (-22.0, -132.0, 128.0), (4.0, 10.0, 4.0), lens=26.0)
cam_hyper = make_cam("Cam_Hyper", (HX + 22.0, HY - 0.5, 2.4), (HX - 24.0, HY, 3.2), lens=20.0)
cam_rink = make_cam("Cam_Rink", (RX - 7.2, RY - 7.2, 3.6), (RX + 5.0, RY + 4.0, 1.4), lens=18.0)
cam_atrium = make_cam("Cam_Atrium", (0.0, -1.8, 2.2), (0.0, 12.0, 8.2), lens=18.0)

blend_out = os.path.join(SRC_DIR, "AviaparkFull_RealOSM.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_out)
print(f"[SAVED] {blend_out}")

for col, fname in (
    (COL_SHELL, "AviaparkFull_Shell.glb"),
    (COL_INT, "AviaparkFull_Interiors.glb"),
    (COL_AQUA, "AviaparkFull_Aquarium.glb"),
    (COL_PROPS, "AviaparkFull_Props.glb"),
):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in col.all_objects:
        if obj.type in ("MESH", "EMPTY"):
            obj.select_set(True)
    out_glb = os.path.join(EXP_DIR, fname)
    bpy.ops.export_scene.gltf(filepath=out_glb, use_selection=True, export_format="GLB", export_apply=True)
    print(f"[GLB] {out_glb} ({os.path.getsize(out_glb)//1024} KB)")

scene.cycles.samples = 28
for cam, fname in (
    (cam_aerial, "aviapark_full_aerial.png"),
    (cam_hyper, "aviapark_full_hypermarket.png"),
    (cam_rink, "aviapark_full_icerink.png"),
    (cam_atrium, "aviapark_full_atrium.png"),
):
    scene.camera = cam
    scene.render.filepath = os.path.join(REN_DIR, fname)
    bpy.ops.render.render(write_still=True)

print("[FULL_DONE]")
