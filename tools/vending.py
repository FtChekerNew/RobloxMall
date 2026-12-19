"""Generate the original Orbi Sips prop, interchange files and preview."""
from pathlib import Path
import math
import bpy
from mathutils import Vector

root = Path(__file__).resolve().parents[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
asset = bpy.data.collections.new("ORBI SIPS")
scene.collection.children.link(asset)

def material(name, color, metal=0, rough=.35, emission=0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    p = mat.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (*color, 1)
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    p.inputs["Emission Color"].default_value = (*color, 1)
    p.inputs["Emission Strength"].default_value = emission
    return mat

shell = material("Midnight enamel", (.02,.058,.10), .42)
mint = material("Mint enamel", (.17,.78,.51), .24)
dark = material("Graphite ABS", (.011,.017,.024))
ivory = material("Warm white", (.89,.93,.8))
steel = material("Brushed aluminium", (.42,.49,.53), .72)
led = material("Ready indicator", (.26,.92,.6), 0,.27, .7)
glass = material("Display acrylic", (.38,.72,.68), 0,.15)
glass.node_tree.nodes.get("Principled BSDF").inputs["Alpha"].default_value = .105
glass.diffuse_color = (.38,.72,.68,.105)
glass.surface_render_method = "DITHERED"
colors = [material(n,c,.4) for n,c in [
    ("Yuzu", (.92,.49,.037)), ("Berry",(.63,.08,.19)), ("Juniper",(.09,.54,.48))]]

def assign(name, mat, owned=True):
    obj = bpy.context.object
    obj.name = name
    obj.data.materials.append(mat)
    if owned:
        for collection in list(obj.users_collection):
            collection.objects.unlink(obj)
        asset.objects.link(obj)
    return obj

def box(name, p, size, mat, radius=.02, owned=True):
    bpy.ops.mesh.primitive_cube_add(size=1, location=p)
    obj = assign(name,mat,owned)
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    bevel = obj.modifiers.new("Edge radius","BEVEL")
    bevel.width = radius
    bevel.segments = 3
    obj.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    return obj

def cylinder(name, p, radius, depth, mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24,radius=radius,depth=depth,location=p)
    return assign(name,mat)

def label(name, value, p, size, mat):
    bpy.ops.object.text_add(location=p, rotation=(math.pi/2,0,0))
    obj = assign(name,mat)
    obj.data.body = value
    obj.data.size = size
    bpy.ops.object.convert(target="MESH")
    mesh = bpy.context.object.data
    uv = mesh.uv_layers.new(name="Label UV")
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    x0,y0 = min(xs),min(ys)
    width,height = max(xs)-x0,max(ys)-y0
    for loop in mesh.loops:
        x,y,_ = mesh.vertices[loop.vertex_index].co
        uv.data[loop.index].uv=((x-x0)/width,(y-y0)/height)

# Front is -Y. Origin is centered on the ground.
box("Rear cabinet",(0,.14,1.03),(1.19,.47,1.94),shell,.055)
for sign in (-1,1):
    box("Side panel",(.559*sign,-.235,1.03),(.084,.33,1.94),shell,.032)
box("Crown",(0,-.238,1.873),(1.16,.33,.23),mint,.038)
box("Lower cabinet",(0,-.22,.365),(1.12,.32,.605),shell,.032)
box("Recessed plinth",(0,0,.033),(1.01,.60,.066),dark,.018)
box("Display enclosure",(-.157,-.076,1.217),(.76,.032,1.09),dark)
box("Payment column",(.383,-.244,1.227),(.259,.29,1.08),dark,.034)
box("Acrylic",(-.155,-.378,1.218),(.752,.011,1.071),glass,.008)
for row, h in enumerate((.753,1.082,1.411)):
    box(f"Shelf {row+1}",(-.157,-.222,h),(.729,.286,.025),steel,.008)
    for col, x in enumerate((-.431,-.256,-.081,.094)):
        canmat = colors[(col+row)%3]
        cylinder("Enamel can",(x,-.214,h+.126),.062,.224,canmat)
        cylinder("Can lid",(x,-.214,h+.242),.06,.008,steel)
        cylinder("Can band",(x,-.214,h+.126),.063,.043,ivory)
        label("Selection",f"{row+1}{'ABCD'[col]}",(x-.026,-.367,h+.003),.031,dark)
box("Display rim",(.383,-.393,1.568),(.19,.035,.16),steel,.012)
box("Display screen",(.383,-.414,1.568),(.16,.009,.124),dark,.012)
label("Status","READY",(.325,-.420,1.557),.032,led)
for row in range(3):
    for col in range(3):
        x,z = .322 + .059*col, 1.382-.058*row
        box("Key",(x,-.399,z),(.047,.031,.042),ivory,.012)
        label("Key number",str(row*3+col+1),(x-.007,-.416,z-.009),.021,dark)
box("Reader",(.38,-.398,1.052),(.165,.042,.083),steel,.015)
box("Reader status",(.38,-.422,1.057),(.107,.008,.013),led,.004)
box("Dispense trim",(-.067,-.382,.334),(.727,.075,.29),steel,.029)
box("Tray opening",(-.067,-.424,.334),(.656,.015,.216),dark,.024)
box("Tray lip",(-.067,-.452,.239),(.65,.142,.043),mint,.013)
label("Collection label","PICK UP",(-.164,-.433,.309),.048,ivory)
label("Wordmark","ORBI SIPS",(-.474,-.409,1.816),.135,shell)
label("Subtitle","CHILLED   /   SPARKLING",(-.465,-.409,1.765),.034,shell)
label("Service mark","OS / 04",(.29,-.383,.132),.038,mint)
for h in (.151,.195,.239,.283,.327,.371):
    box("Vent",(.595,.052,h),(.010,.238,.013),dark,.003)

pivot = bpy.data.objects.new("OrbiSips_Origin", None)
asset.objects.link(pivot)
for obj in list(asset.objects):
    if obj.type == "MESH":
        obj.parent = pivot
        assert obj.data.uv_layers, obj.name
bpy.ops.object.select_all(action="DESELECT")
for obj in asset.objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = pivot
bpy.ops.export_scene.fbx(filepath=str(root/"models/export/OrbiSips.fbx"),
    use_selection=True, axis_forward="-Z", axis_up="Y", bake_anim=False,
    apply_unit_scale=True, apply_scale_options="FBX_SCALE_UNITS", use_mesh_modifiers=True)
bpy.ops.export_scene.gltf(filepath=str(root/"models/export/OrbiSips.glb"),
    export_format="GLB", use_selection=True, export_apply=True)

floor = material("Studio floor", (.052,.081,.099), 0,.53)
box("Studio floor",(0,0,-.065),(200,200,.13),floor,.005,False)

def aim(obj, point):
    obj.rotation_euler = (Vector(point)-obj.location).to_track_quat("-Z","Y").to_euler()

def light(name, p, power, color, size):
    bpy.ops.object.light_add(type="AREA",location=p)
    obj = bpy.context.object
    obj.name = name
    obj.data.energy = power
    obj.data.color = color
    obj.data.shape = "DISK"
    obj.data.size = size
    aim(obj,(0,0,1))

light("Key",(-2.8,-3.6,4.4),475,(.79,.93,1),3.4)
light("Fill",(2,-2.8,2.1),160,(.98,.88,.71),2.1)
light("Rim",(1.7,1.8,3.8),440,(.37,.78,1),2.4)
bpy.ops.object.camera_add(location=(2.65,-5.75,2.35))
cam=bpy.context.object
aim(cam,(0,-.03,1.02))
cam.data.type="ORTHO"
cam.data.ortho_scale=2.57
scene.camera=cam
scene.world=bpy.data.worlds.new("Ambient")
scene.world.use_nodes=True
scene.world.node_tree.nodes.get("Background").inputs[0].default_value=(.11,.16,.22,1)
scene.world.node_tree.nodes.get("Background").inputs[1].default_value=.28
scene.render.engine="CYCLES"
scene.cycles.samples=18
scene.cycles.use_denoising=True
scene.render.resolution_x=850
scene.render.resolution_y=1000
scene.render.resolution_percentage=100
scene.render.filepath="//../../renders/OrbiSips.png"
bpy.ops.wm.save_as_mainfile(filepath=str(root/"models/source/OrbiSips.blend"))
bpy.ops.render.render(write_still=True)
