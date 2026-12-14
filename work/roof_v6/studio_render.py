from pathlib import Path
import json
import bpy
from mathutils import Vector

root=Path(__file__).resolve().parents[2]
work=root/'work/roof_v6'
out=root/'outputs/V6_抽象方块顶盖'
g=json.loads((work/'render.json').read_text())
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.samples=28
scene.cycles.use_denoising=True
scene.render.resolution_x=1540
scene.render.resolution_y=1060
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='AgX'
scene.world=bpy.data.worlds.new('Studio ambient')
scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(0.52,0.59,0.65,1)
scene.world.node_tree.nodes['Background'].inputs[1].default_value=.28

def material(name,color,roughness):
    mat=bpy.data.materials.new(name)
    mat.use_nodes=True
    shader=mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*color,1)
    shader.inputs['Roughness'].default_value=roughness
    return mat

charcoal=material('Matte dark graphite',(.027,.032,.039),.49)
floor_mat=material('Matte warm-grey background',(.39,.41,.43),.83)
model_codes=['C02_city_roof_V5','C03_service_hat_V5','C06_L1_service_cap','C06_L2_service_cap','C06_L3_service_cap','C10_top_wire_cover']
for code in model_codes:
    d=g[code]
    mesh=bpy.data.meshes.new(code)
    vertices=[((x-100)/100,(y-80)/100,(z-180)/100) for x,y,z in d['v']]
    mesh.from_pydata(vertices,[],d['f'])
    mesh.update()
    obj=bpy.data.objects.new(code,mesh)
    scene.collection.objects.link(obj)
    obj.data.materials.append(charcoal)
    bevel=obj.modifiers.new('Sub-millimetre light catch for preview','BEVEL')
    bevel.width=.0014
    bevel.segments=2
    obj.modifiers.new('Keep broad faces flat','WEIGHTED_NORMAL')

bpy.ops.mesh.primitive_plane_add(size=200, location=(0,0,-.004))
bpy.context.object.data.materials.append(floor_mat)

def point(obj,pos):
    obj.rotation_euler=(Vector(pos)-obj.location).to_track_quat('-Z','Y').to_euler()

def area(name,pos,energy,size,color):
    light=bpy.data.lights.new(name,'AREA')
    light.energy=energy
    light.shape='DISK'
    light.size=size
    light.color=color
    obj=bpy.data.objects.new(name,light)
    scene.collection.objects.link(obj)
    obj.location=pos
    point(obj,(0,0,.22))

area('Softbox left',(-2.0,-2.1,3.8),450,3.5,(1,.93,.86))
area('Fill right',(2.3,-.9,2.7),180,2.5,(.84,.92,1))
area('Rear edge',(-.2,2.0,3.3),340,2.5,(.9,.94,1))
cam_data=bpy.data.cameras.new('Orthographic')
cam_data.type='ORTHO'
cam_data.ortho_scale=2.78
cam=bpy.data.objects.new('Orthographic',cam_data)
scene.collection.objects.link(cam)
scene.camera=cam
cam.location=(2.42,-3.32,2.70)
point(cam,(0,0,.28))
scene.render.filepath=str(out/'V6_方块顶盖预览.png')
bpy.ops.render.render(write_still=True)
