import bpy
from mathutils import Vector
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1]/'outputs/V6_抽象层叠城市顶盖'
scene = bpy.context.scene

def material(name, color, roughness):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color,1)
    m.use_nodes = True
    node = m.node_tree.nodes.get('Principled BSDF')
    node.inputs['Base Color'].default_value = (*color,1)
    node.inputs['Roughness'].default_value = roughness
    return m

graphite = material('Graphite matte PLA',(.042,.049,.054),.62)
deck_mat = material('Black printed deck',(.037,.044,.055),.45)
pane = material('Tinted display enclosure',(.19,.29,.33),.26)
bsdf = pane.node_tree.nodes.get('Principled BSDF')
bsdf.inputs['Transmission Weight'].default_value = .73
bsdf.inputs['IOR'].default_value = 1.46
floor = material('Warm white backdrop',(.74,.72,.68),.73)
inside = material('Frosted light plane',(.24,.39,.49),.5)
shader = inside.node_tree.nodes.get('Principled BSDF')
shader.inputs['Emission Color'].default_value = (.15,.44,.73,1)
shader.inputs['Emission Strength'].default_value = .55

def bevel(obj, width):
    mod = obj.modifiers.new('Edge highlights', 'BEVEL')
    mod.width = width
    mod.segments = 3
    mod.limit_method = 'ANGLE'
    norm = obj.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    norm.keep_sharp = True

def box(name, center, size, mat, edge):
    bpy.ops.mesh.primitive_cube_add(size=1,location=center)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = size
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    obj.data.materials.append(mat)
    if edge:
        bevel(obj, edge)
    return obj

for obj in list(scene.objects):
    obj.data.materials.clear()
    obj.data.materials.append(graphite)
    bevel(obj, .12)
box('V6 existing flat top',(100,80,-1.5),(200,160,3),deck_mat,.35)
box('V6 base',(100,80,-164),(200,160,37),deck_mat,.8)
for x in (5.5,194.5):
    box('Side panel',(x,80,-74),(3,142,143),pane,.12)
for y in (7,153):
    box('Side panel',(100,y,-74),(185,3,143),pane,.12)
for x in (8,192):
    for y in (8,152):
        box('Frame corner',(x,y,-73),(7,7,144),deck_mat,.45)
box('Diffuser',(97,79,-139),(164,130,3),inside,.1)
box('Studio floor',(0,0,-184),(2400,2400,2),floor,0)

def aim(obj, point):
    obj.rotation_euler = (Vector(point)-obj.location).to_track_quat('-Z','Y').to_euler()

def light(name, location, target, energy, size, color):
    bpy.ops.object.light_add(type='AREA',location=location)
    obj = bpy.context.object
    obj.name = name
    obj.data.energy = energy
    obj.data.shape = 'DISK'
    obj.data.size = size
    obj.data.color = color
    aim(obj,target)

light('Large softbox',(-235,-265,385),(80,72,-32),6800000,245,(1,.93,.85))
light('Fill',(330,-80,210),(82,79,12),3100000,190,(.84,.93,1))
light('Back rim',(-40,340,290),(71,88,24),5900000,180,(1,.96,.9))
scene.world.color = (.34,.34,.34)

bpy.ops.object.camera_add(location=(333,-445,283))
camera = bpy.context.object
camera.data.type = 'ORTHO'
camera.data.ortho_scale = 399
camera.data.clip_end = 3000
aim(camera,(97,80,-43))
scene.camera = camera
scene.render.engine = 'CYCLES'
scene.cycles.samples = 25
scene.cycles.use_denoising = True
scene.view_settings.view_transform = 'AgX'
scene.render.resolution_x = 1240
scene.render.resolution_y = 1200
scene.render.resolution_percentage = 100
scene.render.filepath = str(OUT/'City_Blocks_on_V6.jpg')
scene.render.image_settings.file_format = 'JPEG'
scene.render.image_settings.quality = 92
bpy.ops.render.render(write_still=True)
