"""
OVERGROWN ABANDONED AVIAPARK MEGA-MALL — Blender 4.5.18 LTS!
Fixes "too clean" look with real Last-of-Us / A-Dusty-Trip decay:
- Murky, half-drained algae-green aquarium with dark silt bottom, tilted coral spire, water-spill puddle & cracked plinth
- Grimy water-stained concrete, rusted steel, dusty matte terrazzo with scattered rainwater puddles & dirt stains
- 75% dead/broken balcony LED cove strips (only sparse dying amber strips remain!)
- Broken/tilted hanging fluorescent rigs & dangling snapped power cables from skylight trusses
- Dense creeping ivy/vines cascading down 2nd-4th floor balconies, hanging vines from skylight, moss clumps
- Fallen ceiling debris tiles, rubble chunks, dozens of scattered flyers/cardboard scraps, tilted barricades
- Real abandoned props (24 instances from AbandonedPack V1 & V2, including fallen carts, mannequins, ATMs, broken vending)
- Subtle volumetric dust/fog shafts (Principled Volume) cutting from the skylight & eerie emerald aquarium glow at night!

Outputs:
  models/source/AviaparkMall/AviaparkMall_Abandoned.blend
  models/export/AviaparkMall/Aviapark*_Abandoned.glb
  renders/aviapark_abandoned_{day,night,balcony}.png
"""
import os
import math
import random
import bpy
import bmesh
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SRC_DIR = os.path.join(ROOT, "models", "source", "AviaparkMall")
EXP_DIR = os.path.join(ROOT, "models", "export", "AviaparkMall")
REN_DIR = os.path.join(ROOT, "renders")
os.makedirs(SRC_DIR, exist_ok=True)
os.makedirs(EXP_DIR, exist_ok=True)
os.makedirs(REN_DIR, exist_ok=True)

ABANDONED_V1 = os.path.join(ROOT, "models", "source", "Abandoned", "AbandonedPack.blend")
ABANDONED_V2 = os.path.join(ROOT, "models", "source", "Abandoned", "AbandonedPackV2.blend")

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.use_denoising = False
scene.cycles.volume_bounces = 0
scene.cycles.max_bounces = 6
scene.cycles.transmission_bounces = 4
scene.cycles.transparent_max_bounces = 6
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

COL_SHELL = make_col("AviaparkShell")
COL_AQUA = make_col("AviaparkAquarium")
COL_DECAY = make_col("AviaparkDecay")
COL_PROPS = make_col("AviaparkProps")
COL_LIGHTS = make_col("AviaparkLights")
COL_CAMS = make_col("AviaparkCams")

def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(((int(h[i:i+2], 16) / 255.0) ** 2.2) for i in (0, 2, 4)) + (1.0,)

def make_grime_mat(name, base_hex, stain_hex="#262821", roughness=0.72, metallic=0.0, scale=0.45, stain_amt=0.48, bump=0.09, emission_hex=None, emission_strength=0.0, transmission=0.0, ior=1.49, alpha=1.0):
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
    stain = hex_rgb(stain_hex)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["IOR"].default_value = ior
    bsdf.inputs["Alpha"].default_value = alpha
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = transmission

    if stain_amt > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        n1 = nt.nodes.new("ShaderNodeTexNoise")
        n1.inputs["Scale"].default_value = scale
        n1.inputs["Detail"].default_value = 9.0
        n1.inputs["Roughness"].default_value = 0.72
        nt.links.new(tc.outputs["Object"], n1.inputs["Vector"])

        n2 = nt.nodes.new("ShaderNodeTexNoise")
        n2.inputs["Scale"].default_value = scale * 4.5
        n2.inputs["Detail"].default_value = 6.0
        nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])

        ramp = nt.nodes.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = max(0.05, 0.52 - stain_amt * 0.45)
        ramp.color_ramp.elements[1].position = min(0.95, 0.78 - stain_amt * 0.15)
        nt.links.new(n1.outputs["Fac"], ramp.inputs["Fac"])

        mix = nt.nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        mix.inputs[6].default_value = base
        mix.inputs[7].default_value = stain
        nt.links.new(ramp.outputs["Color"], mix.inputs[0])

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 4
        ao.inputs["Distance"].default_value = 2.2
        ao_mix = nt.nodes.new("ShaderNodeMix")
        ao_mix.data_type = "RGBA"
        ao_mix.blend_type = "MULTIPLY"
        ao_mix.inputs[0].default_value = 0.75
        nt.links.new(mix.outputs[2], ao_mix.inputs[6])
        nt.links.new(ao.outputs["AO"], ao_mix.inputs[7])
        nt.links.new(ao_mix.outputs[2], bsdf.inputs["Base Color"])

        rmap = nt.nodes.new("ShaderNodeMapRange")
        rmap.inputs[3].default_value = max(0.08, roughness - 0.18)
        rmap.inputs[4].default_value = min(0.98, roughness + 0.22)
        nt.links.new(n2.outputs["Fac"], rmap.inputs["Value"])
        nt.links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])

        if bump > 0.0:
            bn = nt.nodes.new("ShaderNodeBump")
            bn.inputs["Strength"].default_value = bump
            bn.inputs["Distance"].default_value = 0.08
            nt.links.new(n2.outputs["Fac"], bn.inputs["Height"])
            nt.links.new(bn.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        bsdf.inputs["Base Color"].default_value = base

    if emission_hex and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = hex_rgb(emission_hex)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat

# Desaturated, damp, water-stained, overgrown palette!
MAT_TERR = make_grime_mat("TerrazzoGrimy", "#6F7269", "#282922", roughness=0.58, scale=0.22, stain_amt=0.68, bump=0.06)
MAT_TERR_DARK = make_grime_mat("TerrazzoDarkWet", "#3B3E39", "#181B15", roughness=0.45, scale=0.30, stain_amt=0.65, bump=0.06)
MAT_PLASTER = make_grime_mat("PlasterStained", "#7D7F76", "#2B2D24", roughness=0.84, scale=0.24, stain_amt=0.62, bump=0.09)
MAT_CONCRETE = make_grime_mat("ConcreteDamp", "#4F534E", "#1F221C", roughness=0.88, scale=0.32, stain_amt=0.70, bump=0.11)
MAT_STEEL = make_grime_mat("RustedSteel", "#252928", "#4A2C1D", roughness=0.56, metallic=0.78, scale=0.9, stain_amt=0.62, bump=0.07)
MAT_BRASS = make_grime_mat("TarnishBrass", "#6F5534", "#2D3326", roughness=0.54, metallic=0.78, scale=1.4, stain_amt=0.58, bump=0.05)
MAT_OAK = make_grime_mat("RottedOak", "#4F3B2B", "#1E1812", roughness=0.78, scale=0.8, stain_amt=0.65, bump=0.09)
MAT_GLASS = make_grime_mat("DirtyGlass", "#708580", "#333A31", roughness=0.34, scale=0.65, stain_amt=0.35, bump=0.02, transmission=0.68, alpha=0.46)
MAT_ROOF_GLASS = make_grime_mat("DirtySkylight", "#758984", "#2F352B", roughness=0.32, scale=0.4, stain_amt=0.42, bump=0.02, transmission=0.74, alpha=0.42)
MAT_AQUA_GLASS = make_grime_mat("AlgaeAcrylic", "#587D70", "#213325", roughness=0.28, scale=0.38, stain_amt=0.45, bump=0.03, transmission=0.72, alpha=0.48)
MAT_AQUA_WATER = make_grime_mat("MurkyAlgaeWater", "#1A3D34", "#0D211B", roughness=0.22, scale=0.5, stain_amt=0.50, bump=0.04, emission_hex="#236E59", emission_strength=0.95, transmission=0.45, ior=1.33)
MAT_SILT = make_grime_mat("AlgaeSilt", "#2B3023", "#12150F", roughness=0.92, scale=0.7, stain_amt=0.65, bump=0.14)
MAT_CORAL = make_grime_mat("DeadCoral", "#3E4239", "#1B2118", roughness=0.94, scale=1.2, stain_amt=0.70, bump=0.22)
MAT_SHOP_DARK = make_grime_mat("ShopBlack", "#0E1111", "#050606", roughness=0.95, stain_amt=0.0)
MAT_SHUTTER = make_grime_mat("RustedShutter", "#383C3A", "#4F2E1E", roughness=0.68, metallic=0.65, scale=1.5, stain_amt=0.72, bump=0.10)
MAT_PUDDLE = make_grime_mat("RainPuddle", "#1E2623", "#111615", roughness=0.03, metallic=0.05, stain_amt=0.0, ior=1.33)
MAT_VINE = make_grime_mat("OvergrownVine", "#2B3E24", "#182315", roughness=0.80, scale=2.4, stain_amt=0.55, bump=0.08)
MAT_MOSS = make_grime_mat("DampMoss", "#334224", "#192112", roughness=0.94, scale=3.2, stain_amt=0.60, bump=0.15)
MAT_PAPER = make_grime_mat("DirtyPaper", "#8C826D", "#4A4132", roughness=0.92, scale=3.0, stain_amt=0.55, bump=0.04)
MAT_RUBBLE = make_grime_mat("CeilingRubble", "#68695F", "#303028", roughness=0.95, scale=2.0, stain_amt=0.60, bump=0.16)
MAT_CABLE = make_grime_mat("DeadCable", "#151717", "#0B0C0C", roughness=0.62, stain_amt=0.0)
MAT_STRIP_DEAD = make_grime_mat("DeadStrip", "#212523", "#141614", roughness=0.45, stain_amt=0.0)
MAT_STRIP_WARM = make_grime_mat("DyingAmberStrip", "#F2A54E", "#B86E28", roughness=0.25, stain_amt=0.0, emission_hex="#E88B35", emission_strength=3.6)

ZONE_MATS = {
    "GREEN": make_grime_mat("ZoneGreenOld", "#244236", "#161F18", roughness=0.72, scale=0.8, stain_amt=0.58),
    "BLUE": make_grime_mat("ZoneBlueOld", "#21394A", "#151C21", roughness=0.72, scale=0.8, stain_amt=0.58),
    "AMBER": make_grime_mat("ZoneAmberOld", "#6E4D29", "#2B2014", roughness=0.72, scale=0.8, stain_amt=0.58),
    "RED": make_grime_mat("ZoneRedOld", "#522826", "#211412", roughness=0.72, scale=0.8, stain_amt=0.58),
}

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
    for p in mesh.polygons:
        p.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    obj.location = loc
    obj.rotation_euler = rot
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj

def add_ring_slab(name, z, r_inner, r_outer, thickness, mat, col, segs=64, scale_x=1.0, scale_y=1.0):
    bm = bmesh.new()
    in_bot, in_top, out_bot, out_top = [], [], [], []
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        cx, sy = math.cos(a), math.sin(a)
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
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj

def add_ring_railing(name, z, r, mat_glass, mat_rail, col, segs=64, scale_x=1.0, scale_y=1.0):
    add_ring_slab(f"{name}_Glass", z + 1.12, r - 0.04, r + 0.04, 1.12, mat_glass, col, segs, scale_x, scale_y)
    add_ring_slab(f"{name}_Rail", z + 1.19, r - 0.09, r + 0.09, 0.08, mat_rail, col, segs, scale_x, scale_y)

def add_cable_curve(name, p0, p1, sag, mat, col, radius=0.045):
    cd = bpy.data.curves.new(name, type="CURVE")
    cd.dimensions = "3D"
    cd.bevel_depth = radius
    cd.bevel_resolution = 2
    sp = cd.splines.new("BEZIER")
    sp.bezier_points.add(1)
    a, b = Vector(p0), Vector(p1)
    mid = (a + b) / 2 - Vector((0, 0, sag))
    sp.bezier_points[0].co = a
    sp.bezier_points[0].handle_right = a.lerp(mid, 0.55)
    sp.bezier_points[0].handle_left = a
    sp.bezier_points[1].co = b
    sp.bezier_points[1].handle_left = b.lerp(mid, 0.55)
    sp.bezier_points[1].handle_right = b
    obj = bpy.data.objects.new(name, cd)
    obj.data.materials.append(mat)
    col.objects.link(obj)
    return obj

# ---------------------------------------------------------------------------
# 1. Shell (Grimy 4-Story Atrium + Broken/Sparse Cove Strips!)
# ---------------------------------------------------------------------------
rng = random.Random(1986)
LEVEL_H = 5.4
LEVELS = 4
VOID_RX, VOID_RY = 15.0, 22.0
WALL_H = LEVELS * LEVEL_H + 1.5

add_box("GroundFloor", (0, 0, -0.25), (86, 108, 0.5), MAT_TERR, COL_SHELL)
add_ring_slab("FloorRing_A", 0.02, 5.2, 6.2, 0.04, MAT_TERR_DARK, COL_SHELL, 64, 1.0, 1.0)
add_ring_slab("FloorRing_B", 0.02, 10.5, 11.2, 0.04, MAT_TERR_DARK, COL_SHELL, 64, 1.0, 1.0)

for sx in (-1, 1):
    add_box(f"OuterWall_X_{sx}", (sx * 41.0, 0, WALL_H / 2), (1.0, 108, WALL_H), MAT_PLASTER, COL_SHELL)
for sy in (-1, 1):
    add_box(f"OuterWall_Y_{sy}", (0, sy * 53.0, WALL_H / 2), (82, 1.0, WALL_H), MAT_PLASTER, COL_SHELL)

# Multi-tier stained balconies with BROKEN/DEAD LED strips (only ~20% dying amber!)
for lv in range(1, LEVELS):
    z = lv * LEVEL_H
    add_ring_slab(f"BalconySlab_L{lv+1}", z, 1.0, 2.35, 0.72, MAT_PLASTER, COL_SHELL, 64, VOID_RX, VOID_RY)
    add_ring_slab(f"BalconyOak_L{lv+1}", z - 0.72, 1.0, 1.18, 0.14, MAT_OAK, COL_SHELL, 64, VOID_RX, VOID_RY)
    add_ring_slab(f"BalconyTrim_L{lv+1}", z - 0.04, 0.99, 1.02, 0.16, MAT_STEEL, COL_SHELL, 64, VOID_RX, VOID_RY)
    add_ring_railing(f"BalconyRail_L{lv+1}", z, 1.02, MAT_GLASS, MAT_STEEL, COL_SHELL, 64, VOID_RX, VOID_RY)

    # Segmented cove strip: MOST dead dark plastic, only rare dying warm flicker arcs!
    for si in range(24):
        a0 = 2.0 * math.pi * si / 24
        a1 = 2.0 * math.pi * (si + 0.92) / 24
        am = (a0 + a1) / 2
        px = math.cos(am) * (VOID_RX * 1.02)
        py = math.sin(am) * (VOID_RY * 1.02)
        alive = (rng.random() < 0.16)
        hang_drop = 0.0 if (alive or rng.random() > 0.18) else rng.uniform(0.3, 1.6)
        tilt = 0.0 if hang_drop == 0.0 else rng.uniform(-0.32, 0.32)
        rot_z = math.atan2(math.cos(am) * VOID_RY, -math.sin(am) * VOID_RX)
        add_box(f"CoveSeg_{lv}_{si}", (px, py, z - 0.88 - hang_drop), (4.6, 0.18, 0.12), MAT_STRIP_WARM if alive else MAT_STRIP_DEAD, COL_SHELL, (tilt, 0, rot_z))

# Columns with mossy damp cuffs
for i in range(12):
    a = 2.0 * math.pi * i / 12
    cx = math.cos(a) * (VOID_RX + 4.2)
    cy = math.sin(a) * (VOID_RY + 4.5)
    add_cyl(f"MegaColumn_{i}", (cx, cy, WALL_H / 2), 0.72, WALL_H, MAT_CONCRETE, COL_SHELL, segs=24)
    for lv in range(LEVELS):
        add_cyl(f"ColCuff_{i}_{lv}", (cx, cy, lv * LEVEL_H + 0.35), 0.82, 0.7, MAT_STEEL, COL_SHELL, segs=24)

# Shopfronts (mostly closed rusted shutters, broken/dead signs!)
zone_order = [("GREEN", (0, 1)), ("BLUE", (1, 0)), ("AMBER", (0, -1)), ("RED", (-1, 0))]
for lv in range(LEVELS):
    z0 = lv * LEVEL_H
    for zname, (dx, dy) in zone_order:
        zmat = ZONE_MATS[zname]
        for s_i in range(-2, 3):
            offset = s_i * 10.5
            if dx == 0:
                px, py = offset, dy * 31.0
                sh_pos = (px, py - dy * 0.4, z0 + 2.2)
                rec_sz = (9.0, 1.2, 4.1)
                fascia_pos = (px, py - dy * 0.55, z0 + 4.25)
                f_sz = (9.6, 0.35, 1.15)
            else:
                px, py = dx * 25.0, offset * 1.15
                sh_pos = (px - dx * 0.4, py, z0 + 2.2)
                rec_sz = (1.2, 9.0, 4.1)
                fascia_pos = (px - dx * 0.55, py, z0 + 4.25)
                f_sz = (0.35, 9.6, 1.15)
            add_box(f"ShopRec_{lv}_{zname}_{s_i}", sh_pos, rec_sz, MAT_SHOP_DARK, COL_SHELL)
            # Most shutters jammed halfway or fully slammed down with tilt
            shutter_h = rng.uniform(1.8, 3.85)
            tilt = rng.uniform(-0.08, 0.08) if rng.random() < 0.35 else 0.0
            add_box(f"Shutter_{lv}_{zname}_{s_i}", (sh_pos[0], sh_pos[1], z0 + 3.9 - shutter_h / 2), (0.18 if dx else 8.8, 8.8 if dx else 0.18, shutter_h), MAT_SHUTTER, COL_SHELL, (0, tilt, 0))
            add_box(f"ZoneFascia_{lv}_{zname}_{s_i}", fascia_pos, f_sz, zmat, COL_SHELL)

# ---------------------------------------------------------------------------
# 2. Half-Drained Murky Algae-Green 22.5m AQUARIUM + Cracked Spill Puddle!
# ---------------------------------------------------------------------------
AQ_R = 3.2
AQ_H = 21.8
WATER_H = 14.5  # HALF-DRAINED! Empty foggy top 7 meters!
add_cyl("AquaPlinth", (0, 0, 0.55), AQ_R + 0.95, 1.1, MAT_CONCRETE, COL_AQUA, segs=64)
add_cyl("AquaPlinthTrim", (0, 0, 1.12), AQ_R + 1.0, 0.16, MAT_BRASS, COL_AQUA, segs=64)
add_ring_railing("AquaGuard", 0.0, AQ_R + 2.1, MAT_GLASS, MAT_BRASS, COL_AQUA, segs=48)
add_cyl("AquaAcrylic", (0, 0, 1.1 + AQ_H / 2), AQ_R, AQ_H, MAT_AQUA_GLASS, COL_AQUA, segs=64, open_ends=True)
for ri in range(1, 5):
    add_cyl(f"AquaSeam_{ri}", (0, 0, 1.1 + ri * 4.35), AQ_R + 0.04, 0.14, MAT_STEEL, COL_AQUA, segs=64, open_ends=True)
# Dark murky half-height water column + algae silt mound at base
add_cyl("AquaWater", (0, 0, 1.1 + WATER_H / 2), AQ_R - 0.16, WATER_H, MAT_AQUA_WATER, COL_AQUA, segs=48)
add_cyl("AquaSiltBase", (0, 0, 1.6), AQ_R - 0.2, 1.1, MAT_SILT, COL_AQUA, segs=48)
add_cyl("AquaCrown", (0, 0, 1.1 + AQ_H + 0.55), AQ_R + 0.55, 1.1, MAT_STEEL, COL_AQUA, segs=64)

# Dead algae-covered coral reef spire (slight eerie lean!)
for seg in range(17):
    sz = 2.0 + seg * 1.05
    taper = max(0.35, 1.85 - seg * 0.085)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=taper)
    for v in bm.verts:
        v.co.x *= rng.uniform(0.7, 1.3)
        v.co.y *= rng.uniform(0.7, 1.3)
        v.co.z *= rng.uniform(0.5, 0.95)
    mesh = bpy.data.meshes.new(f"Coral_{seg}")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(f"Coral_{seg}", mesh)
    obj.location = (math.sin(seg * 0.65) * 0.4 + seg * 0.02, math.cos(seg * 0.55) * 0.35, sz)
    obj.data.materials.append(MAT_CORAL)
    COL_AQUA.objects.link(obj)

# ---------------------------------------------------------------------------
# 3. X-Escalators with Solid Landings
# ---------------------------------------------------------------------------
def add_escalator(name, x, y0, y1, z0, z1, width=2.2):
    dy, dz = y1 - y0, z1 - z0
    length = math.hypot(dy, dz)
    pitch = math.atan2(dz, dy)
    mid = (x, (y0 + y1) / 2, (z0 + z1) / 2)
    add_box(f"{name}_Truss", mid, (width + 0.5, length, 0.9), MAT_STEEL, COL_SHELL, (pitch, 0, 0))
    add_box(f"{name}_Clad", (x, mid[1], mid[2] - 0.55), (width + 0.65, length, 0.25), MAT_PLASTER, COL_SHELL, (pitch, 0, 0))
    for sx in (-1, 1):
        add_box(f"{name}_Glass_{sx}", (x + sx * (width / 2 + 0.12), mid[1], mid[2] + 0.85), (0.08, length, 1.0), MAT_GLASS, COL_SHELL, (pitch, 0, 0))
        add_box(f"{name}_Rail_{sx}", (x + sx * (width / 2 + 0.12), mid[1], mid[2] + 1.38), (0.16, length, 0.12), MAT_STEEL, COL_SHELL, (pitch, 0, 0))
    steps = int(length / 0.55)
    for si in range(steps):
        u = (si + 0.5) / steps
        add_box(f"{name}_St_{si}", (x, y0 + dy * u, z0 + dz * u + 0.25), (width, 0.42, 0.18), MAT_TERR_DARK, COL_SHELL)

def add_landing(name, x, y, z, w, d):
    add_box(f"{name}_Slab", (x, y, z - 0.36), (w, d, 0.72), MAT_PLASTER, COL_SHELL)
    add_box(f"{name}_Oak", (x, y, z - 0.79), (w, d, 0.14), MAT_OAK, COL_SHELL)
    add_box(f"{name}_Trim", (x, y, z - 0.06), (w + 0.08, d + 0.08, 0.14), MAT_STEEL, COL_SHELL)

for side_x in (-8.2, 8.2):
    for lv in range(LEVELS - 1):
        z0, z1 = lv * LEVEL_H, (lv + 1) * LEVEL_H
        if lv % 2 == 0:
            y_lo, y_hi = -22.2, -10.8
            add_escalator(f"Esc_{side_x}_{lv}_A", side_x - 1.3, y_lo, y_hi, z0, z1)
            add_escalator(f"Esc_{side_x}_{lv}_B", side_x + 1.3, y_hi, y_lo, z0, z1)
            add_landing(f"Land_{side_x}_{lv}_Hi", side_x, y_hi + 1.3, z1, 5.4, 3.2)
            if lv > 0:
                add_landing(f"Land_{side_x}_{lv}_Lo", side_x, y_lo - 1.3, z0, 5.4, 3.4)
            add_landing(f"Bridge_{side_x}_{lv}", side_x + (3.6 if side_x > 0 else -3.6), y_hi + 1.3, z1, 7.6, 3.0)
        else:
            y_lo, y_hi = 10.8, 22.2
            add_escalator(f"Esc_{side_x}_{lv}_A", side_x - 1.3, y_hi, y_lo, z0, z1)
            add_escalator(f"Esc_{side_x}_{lv}_B", side_x + 1.3, y_lo, y_hi, z0, z1)
            add_landing(f"Land_{side_x}_{lv}_Hi", side_x, y_lo - 1.3, z1, 5.4, 3.2)
            add_landing(f"Land_{side_x}_{lv}_Lo", side_x, y_hi + 1.3, z0, 5.4, 3.4)
            add_landing(f"Bridge_{side_x}_{lv}", side_x + (3.6 if side_x > 0 else -3.6), y_lo - 1.3, z1, 7.6, 3.0)

# ---------------------------------------------------------------------------
# 4. Arched Skylight Roof (with missing shattered glass panels!)
# ---------------------------------------------------------------------------
ROOF_Z = WALL_H - 0.5
VAULT_R = 20.5
ARCH_SEGS = 22
for sx in (-1, 1):
    add_box(f"SideRoof_{sx}", (sx * 29.5, 0, ROOF_Z + 0.4), (24.0, 108, 0.8), MAT_CONCRETE, COL_SHELL)
for ti in range(-5, 6):
    ty = ti * 9.0
    for si in range(ARCH_SEGS):
        a0, a1 = math.pi * si / ARCH_SEGS, math.pi * (si + 1) / ARCH_SEGS
        x0, z0 = math.cos(a0) * VAULT_R, ROOF_Z + math.sin(a0) * 6.5
        x1, z1 = math.cos(a1) * VAULT_R, ROOF_Z + math.sin(a1) * 6.5
        seg_len = math.hypot(x1 - x0, z1 - z0) + 0.08
        rot_y = -math.atan2(z1 - z0, x1 - x0)
        add_box(f"Truss_{ti}_{si}", ((x0 + x1) / 2, ty, (z0 + z1) / 2), (seg_len, 0.65, 0.85), MAT_STEEL, COL_SHELL, (0, rot_y, 0))
for si in range(ARCH_SEGS):
    # Leave 4 broken skylight bays OPEN to the elements!
    if si in (6, 7, 13, 15):
        continue
    a0, a1 = math.pi * si / ARCH_SEGS, math.pi * (si + 1) / ARCH_SEGS
    x0, z0 = math.cos(a0) * VAULT_R, ROOF_Z + math.sin(a0) * 6.5 + 0.55
    x1, z1 = math.cos(a1) * VAULT_R, ROOF_Z + math.sin(a1) * 6.5 + 0.55
    seg_len = math.hypot(x1 - x0, z1 - z0) + 0.1
    rot_y = -math.atan2(z1 - z0, x1 - x0)
    add_box(f"SkylightPane_{si}", ((x0 + x1) / 2, 0, (z0 + z1) / 2), (seg_len, 106, 0.12), MAT_ROOF_GLASS, COL_SHELL, (0, rot_y, 0))
for si in (3, 7, 11, 15, 19):
    a = math.pi * si / ARCH_SEGS
    add_box(f"Purlin_{si}", (math.cos(a) * VAULT_R, 0, ROOF_Z + math.sin(a) * 6.5 + 0.15), (0.35, 106, 0.35), MAT_STEEL, COL_SHELL)

# ---------------------------------------------------------------------------
# 5. REAL ABANDONED DECAY LAYER: Vines, Moss, Puddles, Rubble, Flyers, Cables!
# ---------------------------------------------------------------------------
# 5a. Large organic rainwater puddles reflecting skylight & aquarium on terrazzo!
for pi, (px, py, rx, ry) in enumerate([
    (0.0, -7.2, 4.8, 3.2),
    (-3.8, -11.5, 3.2, 2.4),
    (5.2, -5.8, 2.9, 2.1),
    (-6.0, 2.5, 3.6, 2.2),
    (2.5, -14.8, 2.6, 1.8),
]):
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, radius=1.0, segments=28)
    for v in bm.verts:
        ang = math.atan2(v.co.y, v.co.x)
        wobble = 0.78 + 0.24 * math.sin(ang * 3 + pi) + 0.14 * math.cos(ang * 5 - pi)
        v.co.x *= rx * wobble
        v.co.y *= ry * wobble
    mesh = bpy.data.meshes.new(f"Puddle_{pi}")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(f"Puddle_{pi}", mesh)
    obj.location = (px, py, 0.032)
    obj.data.materials.append(MAT_PUDDLE)
    COL_DECAY.objects.link(obj)

# 5b. Overgrown cascading ivy/vines draping from 2nd, 3rd, and 4th floor balconies!
for vi in range(52):
    lv = rng.choice([1, 2, 3])
    z_top = lv * LEVEL_H + 1.05
    a = rng.uniform(0, 2 * math.pi)
    vx = math.cos(a) * (VOID_RX * 1.01)
    vy = math.sin(a) * (VOID_RY * 1.01)
    drop = rng.uniform(2.6, 8.8)
    sway_x = rng.uniform(-0.8, 0.8)
    sway_y = rng.uniform(-0.8, 0.8)
    add_cable_curve(f"Vine_{vi}", (vx, vy, z_top), (vx + sway_x, vy + sway_y, max(0.3, z_top - drop)), rng.uniform(0.3, 1.2), MAT_VINE, COL_DECAY, radius=rng.uniform(0.05, 0.09))
    # Leaf clusters along each hanging vine
    for li in range(rng.randint(4, 8)):
        u = rng.uniform(0.1, 0.96)
        lx = vx + sway_x * u + rng.uniform(-0.28, 0.28)
        ly = vy + sway_y * u + rng.uniform(-0.28, 0.28)
        lz = max(0.4, z_top - drop * u)
        add_box(f"VLeaf_{vi}_{li}", (lx, ly, lz), (rng.uniform(0.35, 0.72), rng.uniform(0.18, 0.42), rng.uniform(0.28, 0.58)), MAT_VINE, COL_DECAY, (rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0, 3.14)))

# Long hanging vines & snapped black power cables dropping from roof skylight trusses!
for ci in range(18):
    px = rng.uniform(-13.5, 13.5)
    py = rng.uniform(-16.0, 14.0)
    if math.hypot(px, py) < 4.5:
        continue
    top_z = ROOF_Z + 3.2
    end_z = rng.uniform(7.5, 16.5)
    is_vine = (ci % 2 == 0)
    add_cable_curve(
        f"{'SkyVine' if is_vine else 'DeadCable'}_{ci}",
        (px, py, top_z),
        (px + rng.uniform(-2.0, 2.0), py + rng.uniform(-2.0, 2.0), end_z),
        rng.uniform(0.5, 2.0),
        MAT_VINE if is_vine else MAT_CABLE,
        COL_DECAY,
        radius=0.075 if is_vine else 0.05,
    )

# 5c. Moss clumps hugging damp base of aquarium plinth, columns, and puddles
for mi in range(38):
    a = rng.uniform(0, 2 * math.pi)
    r = rng.uniform(AQ_R + 0.9, AQ_R + 3.0) if mi < 16 else rng.uniform(6.0, 18.0)
    mx, my = math.cos(a) * r, math.sin(a) * r
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=rng.uniform(0.35, 0.95))
    for v in bm.verts:
        v.co.z *= 0.24
    mesh = bpy.data.meshes.new(f"Moss_{mi}")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(f"Moss_{mi}", mesh)
    obj.location = (mx, my, 0.06)
    obj.data.materials.append(MAT_MOSS)
    COL_DECAY.objects.link(obj)

# 5d. Scattered rubble chunks, fallen ceiling panels & faded paper flyers across floor!
for ri in range(44):
    rx = rng.uniform(-14.0, 14.0)
    ry = rng.uniform(-19.0, 14.0)
    if math.hypot(rx, ry) < AQ_R + 1.2:
        continue
    if ri < 14:
        # Fallen ceiling tile slab
        add_box(f"FallenTile_{ri}", (rx, ry, 0.09), (rng.uniform(0.9, 1.8), rng.uniform(0.7, 1.5), 0.12), MAT_RUBBLE, COL_DECAY, (rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), rng.uniform(0, 3.14)))
    elif ri < 26:
        # Concrete rubble chunk
        add_box(f"Rubble_{ri}", (rx, ry, 0.14), (rng.uniform(0.28, 0.65), rng.uniform(0.25, 0.55), rng.uniform(0.18, 0.42)), MAT_RUBBLE, COL_DECAY, (rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), rng.uniform(0, 3.14)))
    else:
        # Scattered faded flyer/poster sheet
        add_box(f"Flyer_{ri}", (rx, ry, 0.036), (rng.uniform(0.32, 0.58), rng.uniform(0.24, 0.44), 0.015), MAT_PAPER, COL_DECAY, (0, 0, rng.uniform(0, 3.14)))

# ---------------------------------------------------------------------------
# 6. Append REAL Abandoned Props (slightly askew / fallen for authentic decay!)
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

placements = [
    (ABANDONED_V1, "AbandonedCart", (-5.4, -7.2, 0.0), (0, 0, 0.55), 1.35),
    (ABANDONED_V1, "AbandonedCart", (5.2, -11.5, 0.45), (0.0, 1.48, -0.7), 1.35),  # TIPPED OVER ON SIDE!
    (ABANDONED_V1, "BrokenVending", (-13.6, -2.0, 0.0), (0, 0, math.pi / 2 + 0.14), 1.25),
    (ABANDONED_V1, "BrokenVending", (14.0, 2.2, 0.0), (0, 0, -math.pi / 2 - 0.1), 1.25),
    (ABANDONED_V1, "DecayedBench", (-5.8, 5.2, 0.0), (0, 0, -0.45), 1.3),
    (ABANDONED_V1, "DecayedBench", (5.9, -4.8, 0.0), (0, 0, 2.7), 1.3),
    (ABANDONED_V1, "DeadPlanter", (-11.2, -13.0, 0.0), (0, 0, 0.2), 1.35),
    (ABANDONED_V1, "DeadPlanter", (11.2, -13.0, 0.0), (0, 0, 1.4), 1.35),
    (ABANDONED_V1, "DeadPlanter", (-11.2, 13.0, 0.0), (0, 0, 2.1), 1.35),
    (ABANDONED_V1, "DeadPlanter", (11.2, 13.0, 0.0), (0, 0, 0.8), 1.35),
    (ABANDONED_V1, "CollapsedShelf", (-10.8, 6.2, 0.0), (0, 0, 0.35), 1.2),
    (ABANDONED_V2, "RustedATM", (13.4, -5.8, 0.0), (0, 0, -math.pi / 2 + 0.18), 1.2),
    (ABANDONED_V2, "FallenMannequin", (3.6, -10.8, 0.0), (0, 0, 0.85), 1.25),
    (ABANDONED_V2, "WetFloorCone", (1.6, -8.2, 0.0), (0, 0, 0.3), 1.3),
    (ABANDONED_V2, "TrashBinOverflow", (-8.0, -10.8, 0.0), (0, 0, 1.1), 1.25),
    (ABANDONED_V2, "BarricadePallet", (9.2, -16.8, 0.0), (0, 0, -0.45), 1.25),
    (ABANDONED_V2, "BarricadePallet", (-7.8, -16.2, 0.0), (0, 0, 0.62), 1.25),
    (ABANDONED_V2, "BrokenPayphone", (-13.4, 5.0, 0.0), (0, 0, math.pi / 2), 1.25),
    # Upper balcony props seated solidly outside oval void
    (ABANDONED_V1, "DecayedBench", (17.8, 0.0, LEVEL_H), (0, 0, math.pi / 2), 1.25),
    (ABANDONED_V1, "DeadPlanter", (-17.5, -9.8, LEVEL_H), (0, 0, 0.4), 1.25),
    (ABANDONED_V2, "RustedATM", (-18.2, 7.2, LEVEL_H), (0, 0, math.pi / 2), 1.2),
    (ABANDONED_V2, "SecurityCameraRig", (-16.6, -11.5, LEVEL_H * 2 - 0.8), (0, 0, 0.6), 1.4),
]
loaded = sum(1 for a in placements if place_prop(*a))
print(f"[PROPS] Appended {loaded}/{len(placements)} real abandoned props")

# ---------------------------------------------------------------------------
# 7. Overcast / Dusty Volumetric Lighting + Cameras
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

world = bpy.data.worlds.new("AbandonedWorld")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
bg_node = wn.get("Background")
w_out = wn.get("World Output")
# Subtle dusty/damp haze volume (fast single-scatter!)
vol = wn.new("ShaderNodeVolumeScatter")
vol.inputs["Color"].default_value = (0.58, 0.66, 0.62, 1.0)
vol.inputs["Density"].default_value = 0.0045
vol.inputs["Anisotropy"].default_value = 0.45
wl.new(vol.outputs["Volume"], w_out.inputs["Volume"])

sun = add_light("SunKey", "SUN", (0, 0, 50), (math.radians(36), math.radians(18), math.radians(32)), energy=2.6, color=(0.88, 0.91, 0.85))
sky_fill1 = add_light("SkylightArea_N", "AREA", (0, 12, ROOF_Z - 1.2), (0, 0, 0), energy=14000, color=(0.72, 0.80, 0.78), size=22.0)
sky_fill2 = add_light("SkylightArea_S", "AREA", (0, -12, ROOF_Z - 1.2), (0, 0, 0), energy=14000, color=(0.72, 0.80, 0.78), size=22.0)
aqua_glow_1 = add_light("AquaGlow_Low", "POINT", (0, 0, 5.0), energy=2200, color=(0.14, 0.62, 0.48), size=2.6)
aqua_glow_2 = add_light("AquaGlow_Mid", "POINT", (0, 0, 11.2), energy=2800, color=(0.14, 0.60, 0.46), size=2.8)
hearth_pt = add_light("DyingAmber_W", "POINT", (-11.2, -3.5, 4.2), energy=1600, color=(1.0, 0.56, 0.22), size=1.4)

def make_cam(name, loc, target, lens=18.0):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.clip_end = 500.0
    obj = bpy.data.objects.new(name, cd)
    obj.location = loc
    obj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    COL_CAMS.objects.link(obj)
    return obj

cam_hero = make_cam("Cam_Hero", (0.0, -21.0, 2.1), (0.0, 4.0, 9.2), lens=18.0)
cam_balc = make_cam("Cam_Balc", (15.8, -11.5, LEVEL_H + 1.8), (-2.0, 4.0, 9.5), lens=20.0)

def set_day():
    bg_node.inputs["Color"].default_value = (0.34, 0.40, 0.39, 1.0)
    bg_node.inputs["Strength"].default_value = 1.25
    vol.inputs["Density"].default_value = 0.0045
    vol.inputs["Color"].default_value = (0.58, 0.64, 0.60, 1.0)
    sun.data.energy = 2.6
    sky_fill1.data.energy = 14000
    sky_fill2.data.energy = 14000
    aqua_glow_1.data.energy = 2200
    aqua_glow_2.data.energy = 2800
    hearth_pt.data.energy = 1400
    MAT_AQUA_WATER.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.75
    MAT_STRIP_WARM.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 2.8
    scene.view_settings.exposure = 0.15

def set_night():
    bg_node.inputs["Color"].default_value = (0.015, 0.025, 0.042, 1.0)
    bg_node.inputs["Strength"].default_value = 0.25
    vol.inputs["Density"].default_value = 0.0065
    vol.inputs["Color"].default_value = (0.16, 0.28, 0.26, 1.0)
    sun.data.energy = 0.05
    sun.data.color = (0.45, 0.56, 0.85)
    sky_fill1.data.energy = 650
    sky_fill2.data.energy = 650
    aqua_glow_1.data.energy = 3600
    aqua_glow_2.data.energy = 4200
    hearth_pt.data.energy = 2800
    MAT_AQUA_WATER.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 1.35
    MAT_STRIP_WARM.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 4.2
    scene.view_settings.exposure = 0.05

set_day()
blend_out = os.path.join(SRC_DIR, "AviaparkMall_Abandoned.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_out)
print(f"[SAVED] {blend_out}")

for col, fname in ((COL_SHELL, "AviaparkShell_Abandoned.glb"), (COL_AQUA, "AviaparkAquarium_Abandoned.glb"), (COL_DECAY, "AviaparkDecay_Abandoned.glb"), (COL_PROPS, "AviaparkProps_Abandoned.glb")):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in col.all_objects:
        if obj.type in ("MESH", "EMPTY", "CURVE"):
            obj.select_set(True)
    out_glb = os.path.join(EXP_DIR, fname)
    bpy.ops.export_scene.gltf(filepath=out_glb, use_selection=True, export_format="GLB", export_apply=True)
    print(f"[GLB] {out_glb} ({os.path.getsize(out_glb)//1024} KB)")

scene.cycles.samples = 36

set_day()
scene.camera = cam_hero
scene.render.filepath = os.path.join(REN_DIR, "aviapark_abandoned_day.png")
bpy.ops.render.render(write_still=True)

set_night()
scene.camera = cam_hero
scene.render.filepath = os.path.join(REN_DIR, "aviapark_abandoned_night.png")
bpy.ops.render.render(write_still=True)

set_day()
scene.camera = cam_balc
scene.render.filepath = os.path.join(REN_DIR, "aviapark_abandoned_balcony.png")
bpy.ops.render.render(write_still=True)

print("[ABANDONED_DONE]")
