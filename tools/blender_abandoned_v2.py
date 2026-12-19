import json
import math
import os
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

def hex_lin(hx):
    hx = hx.lstrip("#")
    r, g, b = [int(hx[i:i+2], 16) / 255.0 for i in (0, 2, 4)]
    f = lambda c: c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    return (f(r), f(g), f(b), 1.0)

def make_ao_grime_mat(name, col_a, col_b, metal=0.0, r_min=0.45, r_max=0.92, scale=9.0, bump_str=0.18, emit=None, emit_str=0.0, alpha=1.0, ao_dark=0.55):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name=name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])

    coord = nt.nodes.new("ShaderNodeTexCoord")
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 9.0
    noise.inputs["Roughness"].default_value = 0.68
    nt.links.new(coord.outputs["Object"], noise.inputs["Vector"])

    # Layered organic grime (coarse stains + fine dust, zero polka-dot Voronoi!).
    noise_fine = nt.nodes.new("ShaderNodeTexNoise")
    noise_fine.inputs["Scale"].default_value = scale * 2.8
    noise_fine.inputs["Detail"].default_value = 8.0
    noise_fine.inputs["Roughness"].default_value = 0.72
    nt.links.new(coord.outputs["Object"], noise_fine.inputs["Vector"])

    comb = nt.nodes.new("ShaderNodeMix")
    comb.data_type = "FLOAT"
    comb.inputs["Factor"].default_value = 0.35
    nt.links.new(noise.outputs["Fac"], comb.inputs["A"])
    nt.links.new(noise_fine.outputs["Fac"], comb.inputs["B"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.32
    ramp.color_ramp.elements[1].position = 0.70
    nt.links.new(comb.outputs["Result"], ramp.inputs["Fac"])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = hex_lin(col_a)
    mix.inputs["B"].default_value = hex_lin(col_b)
    nt.links.new(ramp.outputs["Color"], mix.inputs["Factor"])

    # Ambient Occlusion crevice darkening (makes abandoned corners pop!)
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 0.38
    nt.links.new(mix.outputs["Result"], ao.inputs["Color"])

    ao_mix = nt.nodes.new("ShaderNodeMix")
    ao_mix.data_type = "RGBA"
    ao_mix.blend_type = "MULTIPLY"
    ao_mix.inputs["Factor"].default_value = ao_dark
    nt.links.new(mix.outputs["Result"], ao_mix.inputs["A"])
    nt.links.new(ao.outputs["AO"], ao_mix.inputs["B"])
    nt.links.new(ao_mix.outputs["Result"], bsdf.inputs["Base Color"])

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
        bump.inputs["Distance"].default_value = 0.025
        nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    if emit and emit_str > 0:
        bsdf.inputs["Emission Color"].default_value = hex_lin(emit)
        bsdf.inputs["Emission Strength"].default_value = emit_str
    return m

def init_mats():
    return {
        "rust_steel":   make_ao_grime_mat("rust_steel",   "394042", "6F3A22", metal=0.72, r_min=0.45, r_max=0.92, scale=8.5, bump_str=0.22),
        "stainless":    make_ao_grime_mat("stainless",    "7E8587", "4E3D30", metal=0.88, r_min=0.26, r_max=0.72, scale=11.0, bump_str=0.10),
        "faded_teal":   make_ao_grime_mat("faded_teal",   "1E5459", "3D3E35", metal=0.16, r_min=0.52, r_max=0.92, scale=6.2, bump_str=0.16),
        "aged_plaster": make_ao_grime_mat("aged_plaster", "BFB6A3", "6D6352", metal=0.02, r_min=0.68, r_max=0.95, scale=8.0, bump_str=0.15),
        "mannequin":    make_ao_grime_mat("mannequin",    "B8AE9D", "695F50", metal=0.04, r_min=0.42, r_max=0.82, scale=7.0, bump_str=0.12),
        "drape":        make_ao_grime_mat("drape",        "59333C", "2E2023", metal=0.00, r_min=0.84, r_max=0.98, scale=10.0, bump_str=0.18),
        "pallet_wood":  make_ao_grime_mat("pallet_wood",  "78583D", "3B2D20", metal=0.00, r_min=0.76, r_max=0.96, scale=10.0, bump_str=0.26),
        "crt_plastic":  make_ao_grime_mat("crt_plastic",  "343633", "1E1F1D", metal=0.08, r_min=0.48, r_max=0.86, scale=9.0, bump_str=0.10),
        "crt_screen":   make_ao_grime_mat("crt_screen",   "1B2829", "0F1617", metal=0.15, r_min=0.08, r_max=0.42, scale=6.0, bump_str=0.05),
        "yellow_worn":  make_ao_grime_mat("yellow_worn",  "B89336", "574824", metal=0.05, r_min=0.48, r_max=0.88, scale=9.0, bump_str=0.14),
        "barrel_red":   make_ao_grime_mat("barrel_red",   "752E28", "3B241D", metal=0.62, r_min=0.45, r_max=0.90, scale=7.5, bump_str=0.22),
        "cardboard":    make_ao_grime_mat("cardboard",    "876A48", "4D3C2A", metal=0.00, r_min=0.85, r_max=0.98, scale=8.5, bump_str=0.20),
        "rubber":       make_ao_grime_mat("rubber",       "17191A", "2B2622", metal=0.04, r_min=0.72, r_max=0.96, scale=12.0, bump_str=0.14),
        "cup_white":    make_ao_grime_mat("cup_white",    "B8B09E", "6E6555", metal=0.00, r_min=0.68, r_max=0.94, scale=12.0, bump_str=0.08),
        "dirty_glass":  make_ao_grime_mat("dirty_glass",  "6E8A8E", "363E3A", metal=0.04, r_min=0.16, r_max=0.62, scale=8.0, bump_str=0.08, alpha=0.36),
        "puddle":       make_ao_grime_mat("puddle",       "182226", "0E1417", metal=0.00, r_min=0.03, r_max=0.12, scale=5.0, bump_str=0.04, alpha=0.78),
        "led_dead":     make_ao_grime_mat("led_dead",     "8C2B1E", "521911", metal=0.10, r_min=0.25, r_max=0.45, scale=4.0, bump_str=0.0, emit="B83524", emit_str=2.2),
        "wet_tile":     make_ao_grime_mat("wet_tile",     "242B2D", "151A1C", metal=0.10, r_min=0.20, r_max=0.76, scale=2.2, bump_str=0.14, ao_dark=0.65),
    }

def box(name, size, loc, mat, rot=(0, 0, 0), bevel=0.02, segs=2, col=None):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, min(size)*0.22), segments=segs, affect="EDGES", clamp_overlap=True)
    bm.to_mesh(mesh); bm.free()
    o = bpy.data.objects.new(name, mesh)
    o.location = Vector(loc); o.rotation_euler = Euler(rot, "XYZ")
    o.data.materials.append(mat)
    (col or bpy.context.scene.collection).objects.link(o)
    return o

def cyl(name, r1, r2, depth, loc, mat, verts=18, rot=(0, 0, 0), bevel=0.0, col=None):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=verts, radius1=r1, radius2=r2, depth=depth)
    if bevel > 0:
        bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=2, affect="EDGES", clamp_overlap=True)
    bm.to_mesh(mesh); bm.free()
    o = bpy.data.objects.new(name, mesh)
    o.location = Vector(loc); o.rotation_euler = Euler(rot, "XYZ")
    o.data.materials.append(mat)
    (col or bpy.context.scene.collection).objects.link(o)
    return o

def sphere(name, r, scale, loc, mat, rot=(0, 0, 0), segs=20, col=None):
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=max(10, segs//2), radius=r)
    for v in bm.verts:
        v.co.x *= scale[0]; v.co.y *= scale[1]; v.co.z *= scale[2]
    bm.to_mesh(mesh); bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, mesh)
    o.location = Vector(loc); o.rotation_euler = Euler(rot, "XYZ")
    o.data.materials.append(mat)
    (col or bpy.context.scene.collection).objects.link(o)
    return o

def rod(name, p1, p2, r, mat, verts=10, col=None):
    a, b = Vector(p1), Vector(p2)
    vec = b - a
    o = cyl(name, r, r, vec.length, (a+b)*0.5, mat, verts=verts, col=col)
    o.rotation_euler = vec.to_track_quat("Z", "Y").to_euler()
    return o

def export_glb(name, objs):
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    for o in objs:
        if o.type != "MESH": continue
        bpy.ops.object.select_all(action="DESELECT")
        o.select_set(True); bpy.context.view_layer.objects.active = o
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
        bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs: o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=os.path.join(EXP_DIR, f"{name}.glb"),
        use_selection=True, export_format="GLB", export_yup=True,
        export_apply=True, export_texcoords=True, export_normals=True, export_materials="EXPORT",
    )

# 1. Rusted pried-open ATM kiosk
def build_atm(col, M):
    o = []
    o.append(box("ATM_Base", (0.98, 0.78, 0.14), (0, 0, 0.07), M["rust_steel"], bevel=0.02, col=col))
    o.append(box("ATM_Body", (0.86, 0.68, 1.88), (0, 0.02, 1.08), M["faded_teal"], bevel=0.04, col=col))
    o.append(box("ATM_Hood", (0.96, 0.90, 0.28), (0, -0.06, 2.12), M["rust_steel"], bevel=0.035, col=col))
    o.append(box("ATM_Bezel", (0.70, 0.14, 0.56), (0, -0.34, 1.56), M["crt_plastic"], bevel=0.02, col=col))
    o.append(box("ATM_Screen", (0.56, 0.06, 0.40), (0, -0.39, 1.56), M["crt_screen"], bevel=0.008, col=col))
    # Cracked diagonal glass shard over dead screen
    o.append(box("ATM_Crack", (0.34, 0.02, 0.28), (-0.08, -0.43, 1.50), M["dirty_glass"], rot=(0.05, 0.18, 0), bevel=0.002, col=col))
    # Angled keypad tray + card slot + LED
    o.append(box("ATM_Desk", (0.78, 0.26, 0.08), (0, -0.42, 1.14), M["stainless"], rot=(0.24, 0, 0), bevel=0.015, col=col))
    for i in range(3):
        for j in range(3):
            o.append(box(f"ATM_Key_{i}_{j}", (0.055, 0.055, 0.03), (-0.18 + i*0.075, -0.42 + j*0.06, 1.19 - j*0.015), M["crt_plastic"], rot=(0.24, 0, 0), bevel=0.005, col=col))
    o.append(box("ATM_Slot", (0.14, 0.06, 0.05), (0.20, -0.36, 1.32), M["led_dead"], bevel=0.005, col=col))
    # Pried-open lower safe door hanging crooked!
    o.append(box("ATM_SafeGap", (0.64, 0.18, 0.62), (0, -0.28, 0.54), M["rubber"], bevel=0.01, col=col))
    o.append(box("ATM_SafeDoor", (0.64, 0.05, 0.62), (-0.28, -0.50, 0.52), M["rust_steel"], rot=(0.08, 0.0, -0.68), bevel=0.015, col=col))
    o.append(rod("ATM_Wire", (0.04, -0.26, 0.56), (0.22, -0.68, 0.04), 0.018, M["rubber"], col=col))
    return o

def loft_profile(name, rings, loc, mat, rot=(0, 0, 0), segs=28, col=None, cap_bot=True, cap_top=True):
    """Build a smooth organic lofted mesh from [(z, rx, ry, ox, oy), ...]."""
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    loops = []
    for z, rx, ry, ox, oy in rings:
        ring = []
        for i in range(segs):
            a = i * (2 * math.pi / segs)
            ring.append(bm.verts.new((ox + math.cos(a) * rx, oy + math.sin(a) * ry, z)))
        loops.append(ring)
    for k in range(len(loops) - 1):
        a, b = loops[k], loops[k + 1]
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((a[i], a[ni], b[ni], b[i]))
    if cap_bot:
        bm.faces.new(list(reversed(loops[0])))
    if cap_top:
        bm.faces.new(loops[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(mesh); bm.free()
    for p in mesh.polygons:
        p.use_smooth = True
    o = bpy.data.objects.new(name, mesh)
    o.location = Vector(loc); o.rotation_euler = Euler(rot, "XYZ")
    o.data.materials.append(mat)
    (col or bpy.context.scene.collection).objects.link(o)
    return o

def smooth_cyl(name, r1, r2, depth, loc, mat, verts=20, rot=(0, 0, 0), col=None):
    o = cyl(name, r1, r2, depth, loc, mat, verts=verts, rot=rot, col=col)
    for p in o.data.polygons:
        p.use_smooth = True
    return o

# 2. Cleanly sculpted, eerie retro-mall clothing mannequin (single lofted torso, smooth limbs, zero clipping)
def build_mannequin(col, M):
    o = []
    # Heavy circular brushed-steel base + upright mount rod behind legs
    o.append(smooth_cyl("M_Base", 0.34, 0.31, 0.045, (0, 0, 0.0225), M["rust_steel"], verts=28, col=col))
    o.append(smooth_cyl("M_Pole", 0.020, 0.020, 0.90, (0, 0.14, 0.48), M["stainless"], verts=16, col=col))
    o.append(rod("M_Clamp", (0, 0.14, 0.90), (0, 0.04, 0.92), 0.020, M["stainless"], col=col))

    # Sculpted smooth legs (exact hip -> knee -> ankle -> foot joint continuity)
    for s in (-1, 1):
        lx = s * 0.125
        # Thigh loft (hip at z=0.92 down to knee at z=0.49)
        o.append(loft_profile(f"M_Thigh_{s}", [
            (0.49, 0.064, 0.068, 0, -0.005),
            (0.62, 0.078, 0.084, 0, 0.0),
            (0.78, 0.095, 0.098, 0, 0.005),
            (0.92, 0.096, 0.096, 0, 0.0),
        ], (lx, 0, 0), M["mannequin"], segs=24, col=col))
        o.append(sphere(f"M_Knee_{s}", 0.063, (1, 1.02, 1), (lx, -0.005, 0.49), M["mannequin"], segs=20, col=col))
        # Calf loft (ankle at z=0.08 up to knee at z=0.49)
        o.append(loft_profile(f"M_Shin_{s}", [
            (0.08, 0.042, 0.046, 0, 0.0),
            (0.22, 0.056, 0.062, 0, 0.012),
            (0.35, 0.068, 0.076, 0, 0.016),
            (0.49, 0.061, 0.063, 0, -0.005),
        ], (lx, 0, 0), M["mannequin"], segs=24, col=col))
        # Sculpted mannequin foot seated flush on base (z=0.045)
        o.append(loft_profile(f"M_Foot_{s}", [
            (0.045, 0.048, 0.115, 0, -0.055),
            (0.080, 0.046, 0.100, 0, -0.045),
            (0.110, 0.042, 0.052, 0, -0.005),
        ], (lx, 0, 0), M["mannequin"], segs=20, col=col))

    # Single continuous anatomical torso (pelvis -> waist -> chest -> shoulders -> neck)
    o.append(loft_profile("M_TorsoFull", [
        (0.88, 0.165, 0.115, 0, 0.0),
        (0.98, 0.205, 0.132, 0, 0.0),
        (1.10, 0.162, 0.110, 0, -0.008),
        (1.22, 0.148, 0.106, 0, -0.010),
        (1.36, 0.184, 0.128, 0, -0.016),
        (1.50, 0.228, 0.138, 0, -0.012),
        (1.60, 0.242, 0.118, 0, 0.0),
        (1.66, 0.145, 0.085, 0, 0.004),
        (1.70, 0.066, 0.066, 0, 0.004),
        (1.80, 0.062, 0.062, 0, 0.002),
    ], (0, 0, 0), M["mannequin"], segs=32, col=col))

    # Smooth oval blank mannequin head seated directly onto neck top (subtle eerie tilt)
    o.append(sphere("M_Head", 0.130, (0.86, 0.96, 1.18), (0.01, -0.01, 1.92), M["mannequin"], rot=(0.10, 0.14, -0.10), segs=28, col=col))

    # Intact posed LEFT arm (connected sphere joints: shoulder -> upper -> elbow -> forearm -> hand)
    sh_l = Vector((-0.245, 0.0, 1.56))
    el_l = Vector((-0.305, -0.04, 1.24))
    wr_l = Vector((-0.275, -0.12, 0.93))
    o.append(sphere("M_ShJointL", 0.068, (1, 1, 1), sh_l, M["mannequin"], segs=20, col=col))
    arm_l = rod("M_UpperArmL", sh_l, el_l, 0.052, M["mannequin"], verts=20, col=col)
    for p in arm_l.data.polygons: p.use_smooth = True
    o.append(arm_l)
    o.append(sphere("M_ElJointL", 0.048, (1, 1, 1), el_l, M["mannequin"], segs=18, col=col))
    fore_l = rod("M_ForeArmL", el_l, wr_l, 0.042, M["mannequin"], verts=20, col=col)
    for p in fore_l.data.polygons: p.use_smooth = True
    o.append(fore_l)
    o.append(sphere("M_HandL", 0.042, (0.75, 0.55, 1.55), wr_l + Vector((0, -0.01, -0.05)), M["mannequin"], rot=(0.15, 0, 0), segs=16, col=col))

    # Missing RIGHT arm socket (recessed dark metal mannequin peg!) + detached forearm lying on floor
    o.append(smooth_cyl("M_SocketR", 0.064, 0.058, 0.04, (0.245, 0, 1.56), M["rust_steel"], verts=20, rot=(0, math.pi/2, 0), col=col))
    o.append(smooth_cyl("M_PegR", 0.022, 0.022, 0.07, (0.28, 0, 1.56), M["stainless"], verts=14, rot=(0, math.pi/2, 0), col=col))
    sev = rod("M_SeveredArm", (0.38, -0.26, 0.042), (0.72, -0.44, 0.042), 0.042, M["mannequin"], verts=20, col=col)
    for p in sev.data.polygons: p.use_smooth = True
    o.append(sev)
    o.append(sphere("M_SevHand", 0.040, (0.75, 0.55, 1.5), (0.76, -0.46, 0.040), M["mannequin"], rot=(0, 1.57, -0.48), segs=16, col=col))

    # Draped curved cloth collar hugging the neck smoothly (no stiff floating blocks)
    o.append(loft_profile("M_ScarfCollar", [
        (1.62, 0.165, 0.115, 0, -0.005),
        (1.67, 0.118, 0.098, 0, 0.002),
        (1.73, 0.096, 0.090, 0, 0.002),
    ], (0, 0, 0), M["drape"], segs=28, col=col))
    return o

# 3. 1986 Payphone booth (stainless steel hood, cracked side glass, dangling handset)
def build_payphone(col, M):
    o = []
    o.append(cyl("PH_Post", 0.055, 0.06, 1.32, (0, 0, 0.66), M["rust_steel"], verts=14, col=col))
    o.append(cyl("PH_Base", 0.24, 0.22, 0.06, (0, 0, 0.03), M["rust_steel"], verts=16, col=col))
    o.append(box("PH_Back", (0.68, 0.06, 0.92), (0, 0.24, 1.54), M["stainless"], bevel=0.015, col=col))
    o.append(box("PH_Top", (0.72, 0.56, 0.14), (0, 0.0, 2.02), M["faded_teal"], bevel=0.025, col=col))
    o.append(box("PH_GlassL", (0.03, 0.48, 0.86), (-0.33, 0.0, 1.54), M["dirty_glass"], bevel=0.005, col=col))
    o.append(box("PH_GlassR_Cracked", (0.03, 0.34, 0.58), (0.33, 0.05, 1.66), M["dirty_glass"], rot=(0.08, 0.06, 0.04), bevel=0.005, col=col))
    # Phone box + keypad + dangling handset on cord
    o.append(box("PH_Unit", (0.32, 0.18, 0.48), (0, 0.12, 1.54), M["crt_plastic"], bevel=0.02, col=col))
    o.append(box("PH_Plate", (0.20, 0.03, 0.18), (0, 0.02, 1.58), M["stainless"], bevel=0.005, col=col))
    o.append(rod("PH_Cord1", (-0.12, 0.06, 1.32), (-0.22, -0.02, 0.96), 0.016, M["rubber"], col=col))
    o.append(rod("PH_Cord2", (-0.22, -0.02, 0.96), (-0.14, 0.02, 0.72), 0.016, M["rubber"], col=col))
    o.append(box("PH_Handset", (0.08, 0.08, 0.28), (-0.14, 0.02, 0.62), M["crt_plastic"], rot=(0.18, 0.35, 0.22), bevel=0.02, col=col))
    return o

# 4. Overflowing retro trash bin with spilled cups & litter
def build_trash_bin(col, M):
    o = []
    o.append(cyl("TB_Body", 0.32, 0.36, 0.88, (0, 0, 0.44), M["faded_teal"], verts=20, bevel=0.015, col=col))
    o.append(cyl("TB_Rim", 0.38, 0.38, 0.08, (0, 0, 0.88), M["rust_steel"], verts=20, col=col))
    o.append(cyl("TB_Inside", 0.31, 0.31, 0.06, (0, 0, 0.89), M["rubber"], verts=18, col=col))
    # Crooked knocked-off dome lid resting beside bin
    o.append(sphere("TB_Lid", 0.36, (1, 1, 0.55), (0.64, -0.22, 0.16), M["rust_steel"], rot=(0.65, 0.35, 0.4), segs=18, col=col))
    # Overflowing litter & cups around base
    for i, (x, y, z, rx, rz, mat) in enumerate([
        (-0.18, -0.44, 0.06, 1.5, 0.4, "cup_white"),
        (0.24, -0.52, 0.06, 1.5, -0.8, "barrel_red"),
        (-0.46, -0.18, 0.06, 1.5, 1.2, "cup_white"),
        (0.08, 0.02, 0.96, 0.4, 0.5, "cardboard"),
        (-0.12, -0.06, 0.98, 0.6, -0.3, "cup_white"),
    ]):
        if mat == "cardboard":
            o.append(box(f"TB_Trash_{i}", (0.24, 0.20, 0.18), (x, y, z), M[mat], rot=(rx, 0.2, rz), bevel=0.015, col=col))
        else:
            o.append(cyl(f"TB_Cup_{i}", 0.045, 0.062, 0.14, (x, y, z), M[mat], verts=12, rot=(rx, 0, rz), col=col))
    return o

# 5. Wet floor cone + reflective puddle + mop bucket
def build_wet_floor(col, M):
    o = []
    # Dark mirror-like puddle on floor
    o.append(cyl("WF_Puddle", 0.96, 0.96, 0.012, (0, -0.12, 0.006), M["puddle"], verts=24, col=col))
    # Knocked-over yellowed A-frame sign
    o.append(box("WF_SignA", (0.34, 0.03, 0.62), (-0.42, -0.26, 0.08), M["yellow_worn"], rot=(1.38, 0.10, 0.42), bevel=0.01, col=col))
    o.append(box("WF_SignB", (0.34, 0.03, 0.62), (-0.36, -0.12, 0.16), M["yellow_worn"], rot=(1.12, 0.10, 0.42), bevel=0.01, col=col))
    # Mop bucket on casters + wooden mop leaning out
    bx, by = 0.44, 0.14
    o.append(box("WF_Bucket", (0.48, 0.36, 0.38), (bx, by, 0.25), M["yellow_worn"], rot=(0, 0, -0.35), bevel=0.025, col=col))
    o.append(box("WF_Wringer", (0.28, 0.28, 0.22), (bx - 0.06, by + 0.04, 0.50), M["rust_steel"], rot=(0, 0, -0.35), bevel=0.015, col=col))
    for sx in (-0.18, 0.18):
        for sy in (-0.12, 0.12):
            o.append(cyl(f"WF_Wh_{sx}_{sy}", 0.038, 0.038, 0.03, (bx + sx, by + sy, 0.038), M["rubber"], verts=10, rot=(0, math.pi/2, 0), col=col))
    o.append(rod("WF_MopHandle", (bx + 0.08, by - 0.04, 0.24), (bx + 0.42, by + 0.32, 1.56), 0.02, M["pallet_wood"], col=col))
    return o

# 6. Cracked stacked CRT TVs (electronics store remnant)
def build_tv_stack(col, M):
    o = []
    # Low weathered wooden TV console cabinet
    o.append(box("TV_Cab", (1.68, 0.78, 0.64), (0, 0, 0.32), M["pallet_wood"], bevel=0.025, col=col))
    o.append(box("TV_ShelfRecess", (1.46, 0.64, 0.22), (0, -0.08, 0.30), M["rubber"], bevel=0.01, col=col))
    o.append(box("TV_VCR", (0.52, 0.42, 0.12), (-0.34, -0.14, 0.26), M["crt_plastic"], rot=(0, 0, 0.06), bevel=0.012, col=col))
    # Bottom big CRT TV
    o.append(box("TV_A_Body", (0.96, 0.66, 0.72), (-0.24, 0.02, 1.00), M["crt_plastic"], rot=(0, 0, -0.08), bevel=0.04, col=col))
    o.append(box("TV_A_Glass", (0.76, 0.05, 0.52), (-0.24, -0.32, 1.02), M["crt_screen"], rot=(0, 0, -0.08), bevel=0.015, col=col))
    # Second CRT angled beside it
    o.append(box("TV_B_Body", (0.64, 0.54, 0.52), (0.52, 0.06, 0.90), M["crt_plastic"], rot=(0, 0, 0.28), bevel=0.035, col=col))
    o.append(box("TV_B_Glass", (0.48, 0.04, 0.36), (0.46, -0.21, 0.91), M["crt_screen"], rot=(0, 0, 0.28), bevel=0.012, col=col))
    # Top crooked small CRT with dangling cable
    o.append(box("TV_C_Body", (0.58, 0.46, 0.46), (-0.18, 0.02, 1.59), M["crt_plastic"], rot=(0.04, 0.05, 0.34), bevel=0.03, col=col))
    o.append(box("TV_C_Glass", (0.42, 0.04, 0.32), (-0.10, -0.21, 1.60), M["crt_screen"], rot=(0.04, 0.05, 0.34), bevel=0.01, col=col))
    o.append(rod("TV_Cord", (0.12, 0.22, 1.48), (0.46, 0.36, 0.64), 0.018, M["rubber"], col=col))
    return o

# 7. Barricade pallets + rusted oil drum + strapped cargo boxes
def build_barricade(col, M):
    o = []
    # Two stacked flat pallets + one leaning diagonally
    for pz in (0.06, 0.22):
        for sx in (-0.52, 0, 0.52):
            o.append(box(f"PalRun_{pz}_{sx}", (0.10, 1.18, 0.09), (sx - 0.3, 0, pz), M["pallet_wood"], bevel=0.01, col=col))
        for i in range(5):
            o.append(box(f"PalSlat_{pz}_{i}", (1.28, 0.14, 0.03), (-0.3, -0.48 + i*0.24, pz + 0.06), M["pallet_wood"], bevel=0.006, col=col))
    # Leaning wooden pallet barricade
    for i in range(5):
        o.append(box(f"LeanSlat_{i}", (1.24, 0.13, 0.035), (-0.28, 0.38 - i*0.04, 0.42 + i*0.22), M["pallet_wood"], rot=(1.22, 0.04, 0.18), bevel=0.006, col=col))
    # Rusted corrugated oil drum beside pallet
    dx, dy = 0.72, -0.10
    o.append(cyl("Drum_Body", 0.31, 0.31, 0.94, (dx, dy, 0.47), M["barrel_red"], verts=20, bevel=0.015, col=col))
    for rz in (0.28, 0.62, 0.93):
        o.append(cyl(f"Drum_Rib_{rz}", 0.325, 0.325, 0.04, (dx, dy, rz), M["rust_steel"], verts=20, col=col))
    # Boxes strapped behind
    o.append(box("Bar_BoxA", (0.58, 0.52, 0.46), (-0.52, -0.06, 0.52), M["cardboard"], rot=(0, 0, 0.22), bevel=0.02, col=col))
    o.append(box("Bar_BoxB", (0.48, 0.44, 0.40), (0.04, -0.10, 0.49), M["cardboard"], rot=(0, 0, -0.18), bevel=0.02, col=col))
    o.append(box("Bar_Tape", (1.22, 0.06, 0.06), (-0.24, -0.34, 0.68), M["yellow_worn"], rot=(0, 0.05, 0.14), bevel=0.005, col=col))
    return o

# 8. Broken wall-mounted CCTV camera rig
def build_camera(col, M):
    o = []
    # Wall plate + rusted gooseneck arm + tilted camera box + dead red LED + hanging conduit
    o.append(box("Cam_Plate", (0.28, 0.06, 0.34), (0, 0.30, 1.85), M["rust_steel"], bevel=0.015, col=col))
    o.append(rod("Cam_Arm", (0, 0.28, 1.85), (0, -0.18, 1.98), 0.042, M["rust_steel"], col=col))
    o.append(box("Cam_Body", (0.26, 0.58, 0.24), (0, -0.34, 1.96), M["aged_plaster"], rot=(-0.38, 0.0, 0.14), bevel=0.025, col=col))
    o.append(box("Cam_Hood", (0.30, 0.22, 0.22), (0.03, -0.60, 1.86), M["rust_steel"], rot=(-0.38, 0.0, 0.14), bevel=0.015, col=col))
    o.append(cyl("Cam_Lens", 0.07, 0.07, 0.08, (0.03, -0.58, 1.86), M["crt_screen"], verts=14, rot=(1.18, 0.0, 0.14), col=col))
    o.append(box("Cam_LED", (0.045, 0.03, 0.045), (-0.08, -0.57, 1.93), M["led_dead"], rot=(-0.38, 0.0, 0.14), bevel=0.005, col=col))
    o.append(rod("Cam_WireA", (-0.08, 0.28, 1.72), (-0.18, 0.12, 1.24), 0.016, M["rubber"], col=col))
    o.append(rod("Cam_WireB", (-0.18, 0.12, 1.24), (-0.06, 0.20, 0.78), 0.016, M["rubber"], col=col))
    return o

def render_shots():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [i.identifier for i in scene.render.bl_rna.properties["engine"].enum_items] else "CYCLES"
    M = init_mats()
    box("Floor", (32, 18, 0.12), (0, -0.5, -0.06), M["wet_tile"], bevel=0)
    box("BackWall", (32, 0.3, 8.0), (0, 3.6, 4.0), M["aged_plaster"], bevel=0)
    box("BackDado", (32, 0.34, 1.2), (0, 3.56, 0.6), M["faded_teal"], bevel=0)

    for nm, loc, energy, size, col in [
        ("WarmKey",    (2.4, -5.2, 5.4), 2100, 5.0, (1.0, 0.82, 0.56)),
        ("ColdFill",   (-7.2, -5.6, 4.8), 900, 6.5, (0.48, 0.68, 0.84)),
        ("BackRim",    (0.0, 2.2, 5.2),   950, 6.0, (0.66, 0.78, 0.86)),
    ]:
        ld = bpy.data.lights.new(nm, type="AREA")
        ld.energy = energy; ld.size = size; ld.color = col
        lo = bpy.data.objects.new(nm, ld)
        lo.location = loc
        lo.rotation_euler = (Vector((0, 0, 1.0)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.collection.objects.link(lo)

    world = bpy.data.worlds.new("W")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.022, 0.032, 0.042, 1.0)
    bg.inputs["Strength"].default_value = 0.55
    scene.world = world
    scene.view_settings.view_transform = "AgX" if "AgX" in [i.identifier for i in scene.view_settings.bl_rna.properties["view_transform"].enum_items] else "Filmic"
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 760

    cam_d = bpy.data.cameras.new("Cam")
    cam_d.lens = 28
    cam = bpy.data.objects.new("Cam", cam_d)
    cam.location = (0.2, -11.4, 2.65)
    cam.rotation_euler = (Vector((0.2, 0.0, 1.15)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.filepath = os.path.join(REND_DIR, "abandoned_v2_hero.png")
    bpy.ops.render.render(write_still=True)

    # Close-up hero shot: ATM + FallenMannequin + Payphone
    cam_d.lens = 42
    cam.location = (-3.6, -5.6, 1.55)
    cam.rotation_euler = (Vector((-3.4, 0.1, 1.10)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(REND_DIR, "abandoned_v2_close.png")
    bpy.ops.render.render(write_still=True)

def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    M = init_mats()
    items = [
        ("RustedATM",         build_atm,         (-5.6, 0.2, 0)),
        ("FallenMannequin",   build_mannequin,   (-3.4, 0.1, 0)),
        ("BrokenPayphone",    build_payphone,    (-1.4, 0.2, 0)),
        ("TrashBinOverflow",  build_trash_bin,   (0.2, 0.1, 0)),
        ("WetFloorCone",      build_wet_floor,   (2.0, 0.0, 0)),
        ("CrackedTVStack",    build_tv_stack,    (4.2, 0.3, 0)),
        ("BarricadePallet",   build_barricade,   (6.6, 0.2, 0)),
        ("SecurityCameraRig", build_camera,      (-1.4, 3.2, 1.25)),
    ]
    manifest = {}
    for name, fn, offset in items:
        col = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(col)
        objs = fn(col, M)
        export_glb(name, objs)
        for o in objs: o.location += Vector(offset)
        verts = sum(len(o.data.vertices) for o in objs)
        manifest[name] = {"parts": len(objs), "verts": verts}
        print(f"EXPORTED {name}: {len(objs)} parts, {verts} verts")
    with open(os.path.join(EXP_DIR, "manifest_v2.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SRC_DIR, "AbandonedPackV2.blend"))
    render_shots()
    print("DONE AbandonedPackV2")

if __name__ == "__main__":
    main()
