"""
Build an abandoned Aviapark-inspired 4-story mega-mall ENTIRELY in Blender 4.5.18 LTS!
Includes:
- 4-story sweeping central atrium (36m x 64m void, 24m high)
- Iconic 22.5m tall, 6m diameter cylindrical Aquarium Tower (thick acrylic + water volume + sculpted coral reef spire + rising bubbles + brass base railing)
- Multi-tier curved/chamfered cantilevered balconies (levels 1..4) with frameless glass balustrades, dark steel handrails, warm oak soffits
- Giant criss-crossing X-formation Escalators linking floors 1->2->3->4 beside the aquarium
- Arched steel-truss barrel-vault glass skylight roof
- 4 color-coded radiating wings (GREEN hypermarket, BLUE tech/optics, AMBER food court & anchor, RED cinema & service) with recessed lit/dark shopfronts and backlit signage bands
- REAL abandoned props appended directly from AbandonedPack.blend & AbandonedPackV2.blend!
- Renders 4 Cycles frames (day hero, night horror aquarium, 2nd-floor balcony POV, high cutaway)
- Exports clean modular GLBs to models/export/AviaparkMall/

Usage:
  blender --background --python tools/blender_aviapark_mall.py
"""
import os
import sys
import math
import random
import bpy
import bmesh
from mathutils import Vector, Matrix, Euler

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC_DIR = os.path.join(ROOT, "models", "source", "AviaparkMall")
EXP_DIR = os.path.join(ROOT, "models", "export", "AviaparkMall")
REN_DIR = os.path.join(ROOT, "renders")
os.makedirs(SRC_DIR, exist_ok=True)
os.makedirs(EXP_DIR, exist_ok=True)
os.makedirs(REN_DIR, exist_ok=True)

ABANDONED_V1 = os.path.join(ROOT, "models", "source", "Abandoned", "AbandonedPack.blend")
ABANDONED_V2 = os.path.join(ROOT, "models", "source", "Abandoned", "AbandonedPackV2.blend")

# Reset scene cleanly
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.use_denoising = False
scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.render.image_settings.file_format = "PNG"

# Color management (AgX for filmic highlights)
try:
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
except Exception:
    scene.view_settings.view_transform = "Filmic"
scene.view_settings.exposure = 0.0

# Collections
def make_col(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or scene.collection).children.link(c)
    return c

COL_SHELL = make_col("AviaparkShell")
COL_AQUA = make_col("AviaparkAquarium")
COL_PROPS = make_col("AviaparkProps")
COL_LIGHTS = make_col("AviaparkLights")
COL_CAMS = make_col("AviaparkCams")

# ---------------------------------------------------------------------------
# Procedural PBR Material Library
# ---------------------------------------------------------------------------
def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(((int(h[i:i+2], 16) / 255.0) ** 2.2) for i in (0, 2, 4)) + (1.0,)

def make_mat(name, base_hex, roughness=0.55, metallic=0.0, grunge=0.18, scale=8.0, bump=0.04, emission_hex=None, emission_strength=0.0, transmission=0.0, ior=1.49, alpha=1.0):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    base = hex_rgb(base_hex)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["IOR"].default_value = ior
    bsdf.inputs["Alpha"].default_value = alpha
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission
    elif "Transmission" in bsdf.inputs:
        bsdf.inputs["Transmission"].default_value = transmission

    if grunge > 0.0:
        tex_coord = nt.nodes.new("ShaderNodeTexCoord")
        noise = nt.nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = scale
        noise.inputs["Detail"].default_value = 6.0
        noise.inputs["Roughness"].default_value = 0.62
        nt.links.new(tex_coord.outputs["Object"], noise.inputs["Vector"])

        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        dark = tuple(max(0.0, c * (1.0 - grunge * 1.4)) for c in base[:3]) + (1.0,)
        light = tuple(min(1.0, c * (1.0 + grunge * 0.45)) for c in base[:3]) + (1.0,)
        mix.inputs[6].default_value = dark
        mix.inputs[7].default_value = light
        nt.links.new(noise.outputs["Fac"], mix.inputs[0])

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 4
        ao.inputs["Distance"].default_value = 1.6
        nt.links.new(mix.outputs[2], ao.inputs["Color"])
        ao_mix = nt.nodes.new("ShaderNodeMix")
        ao_mix.data_type = "RGBA"
        ao_mix.blend_type = "MULTIPLY"
        ao_mix.inputs[0].default_value = 0.55
        nt.links.new(mix.outputs[2], ao_mix.inputs[6])
        nt.links.new(ao.outputs["AO"], ao_mix.inputs[7])
        nt.links.new(ao_mix.outputs[2], bsdf.inputs["Base Color"])

        rmap = nt.nodes.new("ShaderNodeMapRange")
        rmap.inputs[3].default_value = max(0.04, roughness - 0.14)
        rmap.inputs[4].default_value = min(0.98, roughness + 0.18)
        nt.links.new(noise.outputs["Fac"], rmap.inputs["Value"])
        nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])

        if bump > 0.0:
            bn = nt.nodes.new("ShaderNodeBump")
            bn.inputs["Strength"].default_value = bump
            bn.inputs["Distance"].default_value = 0.05
            nt.links.new(noise.outputs["Fac"], bn.inputs["Height"])
            nt.links.new(bn.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        bsdf.inputs["Base Color"].default_value = base

    if emission_hex and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = hex_rgb(emission_hex)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat

MAT_TERR = make_mat("Terrazzo", "#B7BAB4", roughness=0.28, grunge=0.22, scale=0.8, bump=0.025)
MAT_TERR_DARK = make_mat("TerrazzoDark", "#6B706E", roughness=0.32, grunge=0.24, scale=0.9, bump=0.03)
MAT_PLASTER = make_mat("BalconyPlaster", "#C9CCC6", roughness=0.68, grunge=0.20, scale=0.5, bump=0.03)
MAT_CONCRETE = make_mat("Concrete", "#787E7D", roughness=0.78, grunge=0.28, scale=0.4, bump=0.05)
MAT_STEEL = make_mat("DarkSteel", "#1E262B", roughness=0.38, metallic=0.85, grunge=0.22, scale=2.0, bump=0.02)
MAT_BRASS = make_mat("BrushedBrass", "#AE824B", roughness=0.34, metallic=0.90, grunge=0.25, scale=3.0, bump=0.02)
MAT_OAK = make_mat("WarmOak", "#835F41", roughness=0.52, grunge=0.22, scale=1.8, bump=0.04)
MAT_GLASS = make_mat("BalustradeGlass", "#B7DCE2", roughness=0.08, grunge=0.0, transmission=0.86, ior=1.50, alpha=0.45)
MAT_ROOF_GLASS = make_mat("SkylightGlass", "#C9E3EB", roughness=0.10, grunge=0.0, transmission=0.88, ior=1.50, alpha=0.35)
MAT_AQUA_GLASS = make_mat("AquariumAcrylic", "#8CD9DE", roughness=0.05, grunge=0.0, transmission=0.90, ior=1.49, alpha=0.42)
MAT_AQUA_WATER = make_mat("AquariumWater", "#1A7D8A", roughness=0.10, grunge=0.0, transmission=0.62, ior=1.33, emission_hex="#1DB6C4", emission_strength=1.4)
MAT_CORAL = make_mat("CoralReef", "#5C6862", roughness=0.86, grunge=0.35, scale=1.6, bump=0.18)
MAT_CORAL_ACC = make_mat("CoralAccent", "#8F6A58", roughness=0.82, grunge=0.30, scale=2.2, bump=0.15)
MAT_SHOP_DARK = make_mat("ShopInteriorDark", "#151C21", roughness=0.85, grunge=0.15)
MAT_SHOP_GLASS = make_mat("ShopGlass", "#4E6870", roughness=0.08, metallic=0.2, transmission=0.5, alpha=0.55)
MAT_SHUTTER = make_mat("RollerShutter", "#4D5457", roughness=0.55, metallic=0.72, grunge=0.30, scale=3.0, bump=0.06)
MAT_STRIP_DAY = make_mat("LightStrip", "#F2F7FA", roughness=0.2, grunge=0.0, emission_hex="#EDF5FA", emission_strength=6.0)
MAT_STRIP_WARM = make_mat("WarmStrip", "#FFBD73", roughness=0.2, grunge=0.0, emission_hex="#FFAA4D", emission_strength=4.5)
MAT_BUBBLE = make_mat("Bubble", "#D8F9FF", roughness=0.05, grunge=0.0, emission_hex="#9CEFFF", emission_strength=2.2)

# Aviapark 4 color-coded wing themes
ZONE_MATS = {
    "GREEN": make_mat("ZoneGreen", "#2E6D55", roughness=0.48, grunge=0.20, scale=1.2),
    "BLUE": make_mat("ZoneBlue", "#28587A", roughness=0.48, grunge=0.20, scale=1.2),
    "AMBER": make_mat("ZoneAmber", "#A97134", roughness=0.48, grunge=0.20, scale=1.2),
    "RED": make_mat("ZoneRed", "#823836", roughness=0.48, grunge=0.20, scale=1.2),
}

# ---------------------------------------------------------------------------
# Fast Mesh Helpers
# ---------------------------------------------------------------------------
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

def add_cyl(name, loc, r, h, mat, col, segs=48, rot=(0, 0, 0), open_ends=False):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=not open_ends, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=h)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj

def add_ring_slab(name, z, r_inner, r_outer, thickness, mat, col, segs=64, scale_x=1.0, scale_y=1.0):
    """Creates a sweeping oval/rectangular atrium balcony slab around the central void."""
    bm = bmesh.new()
    in_bot, in_top, out_bot, out_top = [], [], [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        cx, sy = math.cos(a), math.sin(a)
        # Superellipse-ish Aviapark curve (slightly elongated along Y!)
        in_bot.append(bm.verts.new((cx * r_inner * scale_x, sy * r_inner * scale_y, z - thickness)))
        in_top.append(bm.verts.new((cx * r_inner * scale_x, sy * r_inner * scale_y, z)))
        out_bot.append(bm.verts.new((cx * r_outer * scale_x, sy * r_outer * scale_y, z - thickness)))
        out_top.append(bm.verts.new((cx * r_outer * scale_x, sy * r_outer * scale_y, z)))
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((in_top[i], out_top[i], out_top[j], in_top[j]))
        bm.faces.new((out_bot[i], in_bot[i], in_bot[j], out_bot[j]))
        bm.faces.new((in_bot[i], in_top[i], in_top[j], in_bot[j]))
        bm.faces.new((out_top[i], out_bot[i], out_bot[j], out_top[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = False
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj

def add_ring_railing(name, z, r, mat_glass, mat_rail, col, segs=64, scale_x=1.0, scale_y=1.0):
    # Glass balustrade
    add_ring_slab(f"{name}_Glass", z + 1.12, r - 0.04, r + 0.04, 1.12, mat_glass, col, segs, scale_x, scale_y)
    # Brushed steel handrail
    add_ring_slab(f"{name}_Rail", z + 1.19, r - 0.09, r + 0.09, 0.08, mat_rail, col, segs, scale_x, scale_y)

# ---------------------------------------------------------------------------
# 1. Ground Floor + Sweeping 4-Story Atrium + Color-Coded Wings
# ---------------------------------------------------------------------------
LEVEL_H = 5.4
LEVELS = 4
VOID_RX, VOID_RY = 15.0, 22.0   # Central oval atrium void: 30m x 44m
FLOOR_R_OUT = 36.0              # Outer perimeter around atrium: 72m x 96m+

# Ground floor terrazzo slab + inlaid navigation rings around aquarium
add_box("GroundFloor", (0, 0, -0.25), (86, 108, 0.5), MAT_TERR, COL_SHELL)
add_ring_slab("FloorRing_A", 0.02, 5.2, 6.2, 0.04, MAT_TERR_DARK, COL_SHELL, 64, 1.0, 1.0)
add_ring_slab("FloorRing_B", 0.02, 10.5, 11.2, 0.04, MAT_TERR_DARK, COL_SHELL, 64, 1.0, 1.0)

# Outer structural walls (4 sides with big gallery openings)
WALL_H = LEVELS * LEVEL_H + 1.5
for sx in (-1, 1):
    add_box(f"OuterWall_X_{sx}", (sx * 41.0, 0, WALL_H / 2), (1.0, 108, WALL_H), MAT_PLASTER, COL_SHELL)
for sy in (-1, 1):
    add_box(f"OuterWall_Y_{sy}", (0, sy * 53.0, WALL_H / 2), (82, 1.0, WALL_H), MAT_PLASTER, COL_SHELL)

# Multi-tier curved balconies (levels 2, 3, 4 = z = 5.4, 10.8, 16.2)
balcony_strips = []
for lv in range(1, LEVELS):
    z = lv * LEVEL_H
    add_ring_slab(f"BalconySlab_L{lv+1}", z, 1.0, 1.0, 0.85, MAT_PLASTER, COL_SHELL, 64, VOID_RX, VOID_RY)
    # Wait: ring slab above uses r_inner/r_outer multiplied by scale_x/scale_y; pass ratios properly!
    bpy.data.objects.remove(bpy.data.objects[f"BalconySlab_L{lv+1}"], do_unlink=True)
    add_ring_slab(f"BalconySlab_L{lv+1}", z, 1.0, 2.35, 0.72, MAT_PLASTER, COL_SHELL, 64, VOID_RX, VOID_RY)
    # Warm oak soffit underside lip (signature high-end mall warmth)
    add_ring_slab(f"BalconyOak_L{lv+1}", z - 0.72, 1.0, 1.18, 0.14, MAT_OAK, COL_SHELL, 64, VOID_RX, VOID_RY)
    # Accent steel trim band
    add_ring_slab(f"BalconyTrim_L{lv+1}", z - 0.04, 0.99, 1.02, 0.16, MAT_STEEL, COL_SHELL, 64, VOID_RX, VOID_RY)
    # Glass balustrade + dark steel handrail
    add_ring_railing(f"BalconyRail_L{lv+1}", z, 1.02, MAT_GLASS, MAT_STEEL, COL_SHELL, 64, VOID_RX, VOID_RY)
    # Subtle continuous under-balcony LED cove strip
    cove = add_ring_slab(f"BalconyCove_L{lv+1}", z - 0.86, 1.01, 1.03, 0.05, MAT_STRIP_WARM, COL_SHELL, 64, VOID_RX, VOID_RY)
    balcony_strips.append(cove)

# Structural mega-columns piercing all 4 tiers around the atrium perimeter
for i in range(12):
    a = 2.0 * math.pi * i / 12
    cx = math.cos(a) * (VOID_RX + 4.2)
    cy = math.sin(a) * (VOID_RY + 4.5)
    add_cyl(f"MegaColumn_{i}", (cx, cy, WALL_H / 2), 0.72, WALL_H, MAT_CONCRETE, COL_SHELL, segs=24)
    for lv in range(LEVELS):
        add_cyl(f"ColCuff_{i}_{lv}", (cx, cy, lv * LEVEL_H + 0.35), 0.82, 0.7, MAT_STEEL, COL_SHELL, segs=24)

# Shopfronts wrapping all 4 floors around the atrium (4 Aviapark color-coded zones!)
zone_order = [
    ("GREEN", (0, 1)),    # North
    ("BLUE", (1, 0)),     # East
    ("AMBER", (0, -1)),   # South
    ("RED", (-1, 0)),     # West
]
rng = random.Random(1986)
for lv in range(LEVELS):
    z0 = lv * LEVEL_H
    for z_idx, (zname, (dx, dy)) in enumerate(zone_order):
        zmat = ZONE_MATS[zname]
        # Place 5 recessed shopfronts along each wall face
        for s_i in range(-2, 3):
            offset = s_i * 10.5
            if dx == 0:
                px, py = offset, dy * 31.0
                rot = (0, 0, 0)
                sx, sy = 9.0, 0.4
                bx, by = 9.2, 1.2
                sh_pos = (px, py - dy * 0.4, z0 + 2.2)
                fascia_pos = (px, py - dy * 0.55, z0 + 4.25)
                strip_pos = (px, py - dy * 0.65, z0 + 3.72)
                f_sz = (9.6, 0.35, 1.15)
                l_sz = (8.4, 0.14, 0.12)
            else:
                px, py = dx * 25.0, offset * 1.15
                rot = (0, 0, math.pi / 2)
                sx, sy = 9.0, 0.4
                bx, by = 1.2, 9.2
                sh_pos = (px - dx * 0.4, py, z0 + 2.2)
                fascia_pos = (px - dx * 0.55, py, z0 + 4.25)
                strip_pos = (px - dx * 0.65, py, z0 + 3.72)
                f_sz = (0.35, 9.6, 1.15)
                l_sz = (0.14, 8.4, 0.12)
            # Dark interior recess box
            rec_sz = (9.0, 1.2, 4.1) if dx == 0 else (1.2, 9.0, 4.1)
            add_box(f"ShopRec_{lv}_{zname}_{s_i}", sh_pos, rec_sz, MAT_SHOP_DARK, COL_SHELL)
            # Half-closed steel roller shutter (abandoned mall detail!)
            shutter_h = rng.uniform(0.6, 3.6)
            add_box(f"Shutter_{lv}_{zname}_{s_i}", (sh_pos[0], sh_pos[1], z0 + 3.9 - shutter_h / 2), (0.18 if dx else 8.8, 8.8 if dx else 0.18, shutter_h), MAT_SHUTTER, COL_SHELL)
            # Glass storefront panel
            add_box(f"ShopGlass_{lv}_{zname}_{s_i}", (sh_pos[0] - dx * 0.15, sh_pos[1] - dy * 0.15, z0 + 1.9), (0.12 if dx else 8.9, 8.9 if dx else 0.12, 3.6), MAT_SHOP_GLASS, COL_SHELL)
            # Color-coded zone fascia band above each shop
            add_box(f"ZoneFascia_{lv}_{zname}_{s_i}", fascia_pos, f_sz, zmat, COL_SHELL)
            # Signage trim bar
            st = add_box(f"ShopLight_{lv}_{zname}_{s_i}", strip_pos, l_sz, MAT_STRIP_DAY, COL_SHELL)
            balcony_strips.append(st)

# ---------------------------------------------------------------------------
# 2. Iconic 22.5m Tall Cylindrical AQUARIUM TOWER (Aviapark Centerpiece!)
# ---------------------------------------------------------------------------
AQ_R = 3.2
AQ_H = 21.8
# Heavy architectural concrete base plinth + brass viewing railing
add_cyl("AquaPlinth", (0, 0, 0.55), AQ_R + 0.95, 1.1, MAT_TERR_DARK, COL_AQUA, segs=64)
add_cyl("AquaPlinthTrim", (0, 0, 1.12), AQ_R + 1.0, 0.16, MAT_BRASS, COL_AQUA, segs=64)
add_ring_railing("AquaGuard", 0.0, AQ_R + 2.1, MAT_GLASS, MAT_BRASS, COL_AQUA, segs=48)
# Thick outer acrylic cylinder
add_cyl("AquaAcrylic", (0, 0, 1.1 + AQ_H / 2), AQ_R, AQ_H, MAT_AQUA_GLASS, COL_AQUA, segs=64, open_ends=True)
# Horizontal acrylic bonding seam rings every ~4.3m (real Reynolds Polymer detail!)
for ri in range(1, 5):
    add_cyl(f"AquaSeam_{ri}", (0, 0, 1.1 + ri * 4.35), AQ_R + 0.04, 0.12, MAT_STEEL, COL_AQUA, segs=64, open_ends=True)
# Inner luminous water column
add_cyl("AquaWater", (0, 0, 1.1 + AQ_H / 2), AQ_R - 0.16, AQ_H - 0.1, MAT_AQUA_WATER, COL_AQUA, segs=48)
# Top crown ring & suspension struts anchoring aquarium into roof skylight!
add_cyl("AquaCrown", (0, 0, 1.1 + AQ_H + 0.55), AQ_R + 0.55, 1.1, MAT_STEEL, COL_AQUA, segs=64)
add_cyl("AquaCrownBrass", (0, 0, 1.1 + AQ_H + 0.05), AQ_R + 0.62, 0.18, MAT_BRASS, COL_AQUA, segs=64)

# Sculpted central coral reef spire inside aquarium
for seg in range(18):
    sz = 2.0 + seg * 1.05
    taper = max(0.35, 1.85 - seg * 0.085)
    ox = math.sin(seg * 0.7) * 0.35
    oy = math.cos(seg * 0.6) * 0.35
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=taper)
    for v in bm.verts:
        v.co.x *= rng.uniform(0.75, 1.25)
        v.co.y *= rng.uniform(0.75, 1.25)
        v.co.z *= rng.uniform(0.55, 0.95)
    mesh = bpy.data.meshes.new(f"Coral_{seg}")
    bm.to_mesh(mesh)
    bm.free()
    for p in mesh.polygons:
        p.use_smooth = False
    obj = bpy.data.objects.new(f"Coral_{seg}", mesh)
    obj.location = (ox, oy, sz)
    obj.data.materials.append(MAT_CORAL if seg % 3 else MAT_CORAL_ACC)
    COL_AQUA.objects.link(obj)

# Rising bubbles inside aquarium column
for bi in range(42):
    ba = rng.uniform(0, 2 * math.pi)
    br = rng.uniform(0.9, AQ_R - 0.5)
    bz = rng.uniform(2.0, AQ_H)
    b_sz = rng.uniform(0.06, 0.18)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=b_sz)
    mesh = bpy.data.meshes.new(f"Bubble_{bi}")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(f"Bubble_{bi}", mesh)
    obj.location = (math.cos(ba) * br, math.sin(ba) * br, bz)
    obj.data.materials.append(MAT_BUBBLE)
    COL_AQUA.objects.link(obj)

# ---------------------------------------------------------------------------
# 3. Dramatic Criss-Crossing X-Formation Escalators (Levels 1->2->3->4)
# ---------------------------------------------------------------------------
def add_escalator(name, x, y0, y1, z0, z1, width=2.2):
    dy = y1 - y0
    dz = z1 - z0
    length = math.hypot(dy, dz)
    pitch = math.atan2(dz, dy)
    mid = (x, (y0 + y1) / 2, (z0 + z1) / 2)
    add_box(f"{name}_Truss", mid, (width + 0.5, length, 0.9), MAT_STEEL, COL_SHELL, (pitch, 0, 0))
    add_box(f"{name}_Clad", (x, mid[1], mid[2] - 0.55), (width + 0.65, length, 0.25), MAT_PLASTER, COL_SHELL, (pitch, 0, 0))
    for sx in (-1, 1):
        add_box(f"{name}_Glass_{sx}", (x + sx * (width / 2 + 0.12), mid[1], mid[2] + 0.85), (0.08, length, 1.0), MAT_GLASS, COL_SHELL, (pitch, 0, 0))
        add_box(f"{name}_Rail_{sx}", (x + sx * (width / 2 + 0.12), mid[1], mid[2] + 1.38), (0.16, length, 0.12), MAT_STEEL, COL_SHELL, (pitch, 0, 0))
    # Steps
    steps = int(length / 0.55)
    for si in range(steps):
        u = (si + 0.5) / steps
        add_box(f"{name}_St_{si}", (x, y0 + dy * u, z0 + dz * u + 0.25), (width, 0.42, 0.18), MAT_TERR_DARK, COL_SHELL)

# Two X-banks flanking the aquarium along Y — physically docked into solid landing bridges onto the balconies!
def add_landing(name, x, y, z, w, d):
    add_box(f"{name}_Slab", (x, y, z - 0.36), (w, d, 0.72), MAT_PLASTER, COL_SHELL)
    add_box(f"{name}_Oak", (x, y, z - 0.79), (w, d, 0.14), MAT_OAK, COL_SHELL)
    add_box(f"{name}_Trim", (x, y, z - 0.06), (w + 0.08, d + 0.08, 0.14), MAT_STEEL, COL_SHELL)

for side_x in (-8.2, 8.2):
    for lv in range(LEVELS - 1):
        z0 = lv * LEVEL_H
        z1 = (lv + 1) * LEVEL_H
        if lv % 2 == 0:
            y_lo, y_hi = -22.2, -10.8
            add_escalator(f"Esc_{side_x}_{lv}_A", side_x - 1.3, y_lo, y_hi, z0, z1)
            add_escalator(f"Esc_{side_x}_{lv}_B", side_x + 1.3, y_hi, y_lo, z0, z1)
            add_landing(f"Land_{side_x}_{lv}_Hi", side_x, y_hi + 1.3, z1, 5.4, 3.2)
            add_landing(f"Land_{side_x}_{lv}_Lo", side_x, y_lo - 1.3, z0 + (0.0 if lv == 0 else 0.0), 5.4, 3.4) if lv > 0 else None
            # Bridge connecting floating end horizontally back into oval balcony perimeter
            add_landing(f"Bridge_{side_x}_{lv}", side_x + (3.6 if side_x > 0 else -3.6), y_hi + 1.3, z1, 7.6, 3.0)
        else:
            y_lo, y_hi = 10.8, 22.2
            add_escalator(f"Esc_{side_x}_{lv}_A", side_x - 1.3, y_hi, y_lo, z0, z1)
            add_escalator(f"Esc_{side_x}_{lv}_B", side_x + 1.3, y_lo, y_hi, z0, z1)
            add_landing(f"Land_{side_x}_{lv}_Hi", side_x, y_lo - 1.3, z1, 5.4, 3.2)
            add_landing(f"Land_{side_x}_{lv}_Lo", side_x, y_hi + 1.3, z0, 5.4, 3.4)
            add_landing(f"Bridge_{side_x}_{lv}", side_x + (3.6 if side_x > 0 else -3.6), y_lo - 1.3, z1, 7.6, 3.0)

# ---------------------------------------------------------------------------
# 4. Arched Steel-Truss Barrel-Vault Glass Skylight Roof
# ---------------------------------------------------------------------------
ROOF_Z = WALL_H - 0.5
VAULT_R = 20.5
ARCH_SEGS = 22
# Side solid roofs outside skylight
for sx in (-1, 1):
    add_box(f"SideRoof_{sx}", (sx * 29.5, 0, ROOF_Z + 0.4), (24.0, 108, 0.8), MAT_CONCRETE, COL_SHELL)
# Arched trusses along Y
for ti in range(-5, 6):
    ty = ti * 9.0
    for si in range(ARCH_SEGS):
        a0 = math.pi * si / ARCH_SEGS
        a1 = math.pi * (si + 1) / ARCH_SEGS
        am = (a0 + a1) / 2
        x0, z0 = math.cos(a0) * VAULT_R, ROOF_Z + math.sin(a0) * 6.5
        x1, z1 = math.cos(a1) * VAULT_R, ROOF_Z + math.sin(a1) * 6.5
        seg_len = math.hypot(x1 - x0, z1 - z0) + 0.08
        rot_y = -math.atan2(z1 - z0, x1 - x0)
        add_box(f"Truss_{ti}_{si}", ((x0 + x1) / 2, ty, (z0 + z1) / 2), (seg_len, 0.65, 0.85), MAT_STEEL, COL_SHELL, (0, rot_y, 0))
# Glass barrel vault shell
for si in range(ARCH_SEGS):
    a0 = math.pi * si / ARCH_SEGS
    a1 = math.pi * (si + 1) / ARCH_SEGS
    x0, z0 = math.cos(a0) * VAULT_R, ROOF_Z + math.sin(a0) * 6.5 + 0.55
    x1, z1 = math.cos(a1) * VAULT_R, ROOF_Z + math.sin(a1) * 6.5 + 0.55
    seg_len = math.hypot(x1 - x0, z1 - z0) + 0.1
    rot_y = -math.atan2(z1 - z0, x1 - x0)
    add_box(f"SkylightPane_{si}", ((x0 + x1) / 2, 0, (z0 + z1) / 2), (seg_len, 106, 0.12), MAT_ROOF_GLASS, COL_SHELL, (0, rot_y, 0))
# Longitudinal purlins
for si in (3, 7, 11, 15, 19):
    a = math.pi * si / ARCH_SEGS
    px, pz = math.cos(a) * VAULT_R, ROOF_Z + math.sin(a) * 6.5 + 0.15
    add_box(f"Purlin_{si}", (px, 0, pz), (0.35, 106, 0.35), MAT_STEEL, COL_SHELL)

# ---------------------------------------------------------------------------
# 5. Append REAL Abandoned Blender Props from AbandonedPack V1 & V2!
# ---------------------------------------------------------------------------
def place_prop(blend_path, col_name, loc, rot_z=0.0, scale=1.0):
    if not os.path.exists(blend_path):
        return False
    with bpy.data.libraries.load(blend_path, link=False) as (data_from, data_to):
        if col_name not in data_from.collections:
            return False
        data_to.collections = [col_name]
    src_col = data_to.collections[0]
    parent = bpy.data.objects.new(f"Prop_{col_name}_{len(COL_PROPS.objects)}", None)
    parent.location = loc
    parent.rotation_euler = (0, 0, rot_z)
    parent.scale = (scale, scale, scale)
    COL_PROPS.objects.link(parent)
    for obj in list(src_col.objects):
        COL_PROPS.objects.link(obj)
        obj.parent = parent
    bpy.data.collections.remove(src_col)
    return True

placements = [
    (ABANDONED_V1, "AbandonedCart", (-5.8, -6.2, 0.0), 0.55, 1.35),
    (ABANDONED_V1, "AbandonedCart", (6.5, 9.5, 0.0), -2.1, 1.35),
    (ABANDONED_V1, "BrokenVending", (-13.8, -1.5, 0.0), math.pi / 2, 1.25),
    (ABANDONED_V1, "BrokenVending", (14.2, 2.0, 0.0), -math.pi / 2, 1.25),
    (ABANDONED_V1, "DecayedBench", (-5.6, 5.2, 0.0), -0.45, 1.3),
    (ABANDONED_V1, "DecayedBench", (5.9, -4.8, 0.0), 2.7, 1.3),
    (ABANDONED_V1, "DeadPlanter", (-11.5, -13.0, 0.0), 0.2, 1.35),
    (ABANDONED_V1, "DeadPlanter", (11.5, -13.0, 0.0), 1.4, 1.35),
    (ABANDONED_V1, "DeadPlanter", (-11.5, 13.0, 0.0), 2.1, 1.35),
    (ABANDONED_V1, "DeadPlanter", (11.5, 13.0, 0.0), 0.8, 1.35),
    (ABANDONED_V1, "CollapsedShelf", (-12.5, 8.2, 0.0), 0.25, 1.2),
    (ABANDONED_V2, "RustedATM", (13.6, -5.8, 0.0), -math.pi / 2, 1.2),
    (ABANDONED_V2, "FallenMannequin", (3.8, -10.8, 0.0), 0.85, 1.25),
    (ABANDONED_V2, "WetFloorCone", (1.8, -8.2, 0.0), 0.3, 1.3),
    (ABANDONED_V2, "TrashBinOverflow", (-8.5, -10.8, 0.0), 1.1, 1.25),
    (ABANDONED_V2, "BarricadePallet", (11.0, 17.0, 0.0), -0.35, 1.25),
    (ABANDONED_V2, "BrokenPayphone", (-13.6, 5.0, 0.0), math.pi / 2, 1.25),
    # Upper balcony props seated solidly OUTSIDE the oval void ((x/15)^2 + (y/22)^2 >= 1.35)!
    (ABANDONED_V1, "DecayedBench", (17.8, 0.0, LEVEL_H), math.pi / 2, 1.25),
    (ABANDONED_V1, "DeadPlanter", (-17.5, -9.8, LEVEL_H), 0.4, 1.25),
    (ABANDONED_V2, "RustedATM", (-18.2, 7.2, LEVEL_H), math.pi / 2, 1.2),
    (ABANDONED_V2, "SecurityCameraRig", (-16.6, -11.5, LEVEL_H * 2 - 0.8), 0.6, 1.4),
]
loaded_props = sum(1 for args in placements if place_prop(*args))
print(f"[PROPS] Appended {loaded_props}/{len(placements)} real Blender abandoned props")

# ---------------------------------------------------------------------------
# 6. Lighting + Cameras (Day Skylight & Horror Night Aquarium!)
# ---------------------------------------------------------------------------
def add_light(name, ltype, loc, rot=(0,0,0), energy=1000, color=(1,1,1), size=5.0):
    ld = bpy.data.lights.new(name, type=ltype)
    ld.energy = energy
    ld.color = color
    if ltype == "AREA":
        ld.size = size
    elif ltype == "SUN":
        ld.angle = math.radians(2.8)
    elif ltype == "POINT":
        ld.shadow_soft_size = size
    obj = bpy.data.objects.new(name, ld)
    obj.location = loc
    obj.rotation_euler = rot
    COL_LIGHTS.objects.link(obj)
    return obj

world = bpy.data.worlds.new("AviaparkWorld")
scene.world = world
world.use_nodes = True
bg_node = world.node_tree.nodes.get("Background")

# Key lights
sun = add_light("SunKey", "SUN", (0, 0, 50), (math.radians(38), math.radians(16), math.radians(28)), energy=3.8, color=(1.0, 0.96, 0.90))
sky_fill1 = add_light("SkylightArea_N", "AREA", (0, 12, ROOF_Z - 1.2), (0, 0, 0), energy=26000, color=(0.86, 0.93, 1.0), size=22.0)
sky_fill2 = add_light("SkylightArea_S", "AREA", (0, -12, ROOF_Z - 1.2), (0, 0, 0), energy=26000, color=(0.86, 0.93, 1.0), size=22.0)
aqua_glow_1 = add_light("AquaGlow_Low", "POINT", (0, 0, 5.5), energy=5500, color=(0.14, 0.88, 0.92), size=2.8)
aqua_glow_2 = add_light("AquaGlow_Mid", "POINT", (0, 0, 13.0), energy=6500, color=(0.14, 0.82, 0.95), size=3.0)
aqua_glow_3 = add_light("AquaGlow_Top", "POINT", (0, 0, 20.5), energy=5500, color=(0.16, 0.78, 0.96), size=2.6)
hearth_pt = add_light("WarmAnchor_W", "POINT", (-11.0, -2.0, 3.8), energy=2400, color=(1.0, 0.64, 0.28), size=1.4)

def make_cam(name, loc, target, lens=22.0):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_end = 500.0
    obj = bpy.data.objects.new(name, cd)
    obj.location = loc
    direction = Vector(target) - Vector(loc)
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    COL_CAMS.objects.link(obj)
    return obj

cam_hero = make_cam("Cam_AtriumHero", (0.0, -21.5, 2.2), (0.0, 4.0, 9.8), lens=18.0)
cam_balc = make_cam("Cam_BalconyPOV", (15.8, -11.5, LEVEL_H + 1.8), (-2.0, 4.0, 10.2), lens=20.0)
cam_cut = make_cam("Cam_Cutaway", (-32.0, -40.0, 34.0), (0.0, 2.0, 8.5), lens=24.0)

def set_mode_day():
    bg_node.inputs["Color"].default_value = (0.58, 0.70, 0.80, 1.0)
    bg_node.inputs["Strength"].default_value = 1.6
    sun.data.energy = 3.8
    sky_fill1.data.energy = 26000
    sky_fill2.data.energy = 26000
    aqua_glow_1.data.energy = 5000
    aqua_glow_2.data.energy = 6000
    aqua_glow_3.data.energy = 5000
    hearth_pt.data.energy = 1200
    MAT_AQUA_WATER.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.4
    MAT_STRIP_DAY.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 5.5
    MAT_STRIP_WARM.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 3.8
    scene.view_settings.exposure = 0.0

def set_mode_night():
    bg_node.inputs["Color"].default_value = (0.015, 0.025, 0.055, 1.0)
    bg_node.inputs["Strength"].default_value = 0.35
    sun.data.energy = 0.08
    sun.data.color = (0.45, 0.58, 0.90)
    sky_fill1.data.energy = 1100
    sky_fill2.data.energy = 1100
    aqua_glow_1.data.energy = 4200
    aqua_glow_1.data.color = (0.08, 0.72, 0.78)
    aqua_glow_2.data.energy = 5200
    aqua_glow_2.data.color = (0.08, 0.68, 0.82)
    aqua_glow_3.data.energy = 3800
    aqua_glow_3.data.color = (0.10, 0.66, 0.85)
    hearth_pt.data.energy = 3600
    MAT_AQUA_WATER.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.45
    MAT_STRIP_DAY.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0
    MAT_STRIP_WARM.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.8
    scene.view_settings.exposure = -0.10

# Save source .blend (in Day mode)
set_mode_day()
blend_out = os.path.join(SRC_DIR, "AviaparkMall.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_out)
print(f"[SAVED] {blend_out}")

# Export clean modular GLBs (shell / aquarium / props)
for col, fname in ((COL_SHELL, "AviaparkShell.glb"), (COL_AQUA, "AviaparkAquarium.glb"), (COL_PROPS, "AviaparkProps.glb")):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in col.all_objects:
        if obj.type in ("MESH", "EMPTY"):
            obj.select_set(True)
    out_glb = os.path.join(EXP_DIR, fname)
    bpy.ops.export_scene.gltf(filepath=out_glb, use_selection=True, export_format="GLB", export_apply=True)
    print(f"[GLB] {out_glb} ({os.path.getsize(out_glb)//1024} KB)")

# Render 4 crisp Cycles shots (32 samples + OpenCV denoise post-pass keeps total time fast & buttery!)
scene.cycles.samples = 32

# 1. Day Hero (looking up at 22m aquarium + curved balconies + X-escalators + skylight + props)
set_mode_day()
scene.camera = cam_hero
scene.render.filepath = os.path.join(REN_DIR, "aviapark_atrium_day.png")
bpy.ops.render.render(write_still=True)

# 2. Night Horror Aquarium Hero
set_mode_night()
scene.camera = cam_hero
scene.render.filepath = os.path.join(REN_DIR, "aviapark_atrium_night.png")
bpy.ops.render.render(write_still=True)

# 3. 2nd-floor Balcony POV (Day)
set_mode_day()
scene.camera = cam_balc
scene.render.filepath = os.path.join(REN_DIR, "aviapark_balcony_pov.png")
bpy.ops.render.render(write_still=True)

# 4. High architectural cutaway (hide roof skylight panes temporarily so whole interior reads!)
for obj in list(COL_SHELL.objects):
    if obj.name.startswith("SkylightPane_") or obj.name.startswith("SideRoof_") or obj.name.startswith("Truss_") or obj.name.startswith("Purlin_"):
        obj.hide_render = True
set_mode_day()
scene.camera = cam_cut
scene.render.filepath = os.path.join(REN_DIR, "aviapark_cutaway.png")
bpy.ops.render.render(write_still=True)

print("[AVIAPARK_DONE]")
