import bpy, json, math
from pathlib import Path
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs'/'光雾装置_首批试打_V1'
geo=json.loads((ROOT/'work/cad_v1/render_geometry.json').read_text())
assembly=json.loads((ROOT/'work/cad_v1/assembly.json').read_text())
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
scene=bpy.context.scene
scene.render.engine='CYCLES';scene.cycles.samples=32
scene.cycles.use_denoising=True
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.world.color=(.8,.8,.8)
scene.view_settings.view_transform='AgX'
def mat(name,color,metal=0,rough=.4):
    a=bpy.data.materials.new(name);a.use_nodes=True;p=a.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=(*color,1);p.inputs['Metallic'].default_value=metal;p.inputs['Roughness'].default_value=rough
    return a
dark=mat('Black printed prototype',(.045,.052,.060),0,.36)
mirror=mat('Purchased mirror, NOT PRINTED',(.62,.68,.72),.86,.14)
floor=mat('Paper background',(.91,.925,.94),0,.8)
made=[]
def make_part(code,offset,rotation=(0,0,0)):
    d=geo[code];me=bpy.data.meshes.new(code);me.from_pydata([[x*.01 for x in v] for v in d['v']],[],d['f']);me.update()
    ob=bpy.data.objects.new(code,me);scene.collection.objects.link(ob);ob.data.materials.append(dark)
    ob.location=Vector([x*.01 for x in offset]);ob.rotation_euler=[math.radians(a) for a in rotation]
    made.append(ob);return ob
def cube(name,dim,loc,material):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);ob=bpy.context.object;ob.name=name;ob.dimensions=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);ob.data.materials.append(material);made.append(ob);return ob
def light(loc,power,size):
    bpy.ops.object.light_add(type='AREA',location=loc);ob=bpy.context.object;ob.data.energy=power;ob.data.shape='DISK';ob.data.size=size
    ob.rotation_euler=(Vector((.3,0,.4))-ob.location).to_track_quat('-Z','Y').to_euler()
light((1.8,-3,5),650,5);light((-3,1,3),550,4);light((0,4,4),750,3)
bpy.ops.object.camera_add();camera=bpy.context.object;scene.camera=camera;camera.data.type='ORTHO';camera.data.lens=50
def render(name,offsets,camera_pos,target,scale,w,h,include_mirror=False):
    for ob in list(made):bpy.data.objects.remove(ob,do_unlink=True)
    made.clear()
    for spec in assembly:
        k=spec['code'];off=list(spec['offset_mm'])
        extra=offsets.get(k,(0,0,0));off=[off[i]+extra[i] for i in range(3)]
        make_part(k,off,spec['rotation_deg'])
    if include_mirror:
        extra=offsets.get('05_mirror_tray_50p8',(0,0,0))
        cube('Purchased 50.8 mm mirror',(.508,.0102,.508),(.01*extra[0],.01*(21.0+extra[1]),.01*(57+extra[2])),mirror)
    cube('Ground',(200,200,.025),(0,0,-.013),floor)
    camera.location=Vector(camera_pos);camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler();camera.data.ortho_scale=scale
    scene.render.resolution_x=w;scene.render.resolution_y=h;scene.render.filepath=str(OUT/name)
    bpy.context.view_layer.update();bpy.ops.render.render(write_still=True)
    coords={}
    for code in offsets:
        # Assembly-space part centres are used for honest callout leaders.
        original=next(q for q in assembly if q['code']==code)
        pts=[Vector([x*.01 for x in v]) for v in geo[code]['v']]
        centre=sum(pts,Vector())/len(pts)
        from mathutils import Euler
        centre=Euler(tuple(math.radians(a) for a in original['rotation_deg'])).to_matrix()@centre
        centre+=Vector([(original['offset_mm'][i]+offsets[code][i])*.01 for i in range(3)])
        p=world_to_camera_view(scene,camera,centre);coords[code]=[p.x*w,(1-p.y)*h]
    (OUT/(name+'.points.json')).write_text(json.dumps(coords))

render('组装原始渲染.png',{},(1.8,3.4,2.1),(0,.06,.53),1.55,1100,1200,True)
exploded={'08_plain_thrust_seat':(0,0,0),'07_journal_square_socket':(0,0,11),'06_square_shaft_TEST_90mm':(0,0,25),
          '04_square_shaft_clamp_back':(-40,0,30),'03_square_shaft_clamp_front':(40,0,30),'05_mirror_tray_50p8':(100,0,30)}
render('拆解原始渲染.png',exploded,(3.0,-5,3.1),(.45,.0,.68),2.65,1600,1200,False)
