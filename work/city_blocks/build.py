import ast
import json
import struct
from itertools import product
from pathlib import Path

import bpy
import bmesh
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT/'outputs/V6_抽象层叠城市顶盖'
WALL = .96
SKIN = 1.12
DECK_Z = 189.6

# Reuse the V6 cover mesh, watertightness checks and upside-down export.
source = ROOT/'work/city_cap/build.py'
code = source.read_text()
for node in ast.parse(code).body:
    if isinstance(node,ast.FunctionDef) and node.name in {
        'inset','hollow_cap','mesh_object','solid_box','boolean',
        'validate','check_footprint','export_print_meshes'
    }:
        definition = ast.get_source_segment(code,node)
        if node.name == 'export_print_meshes':
            definition = definition.replace('(x,-y,max(q[2]', '(-x,y,max(q[2]')
        exec(compile(definition,str(source),'exec'))

# V6 top coordinates with the front at Y=0. Each major solid hides one component.
blocks = [
    ('01_Rear_Left', [22,104,67,155],68, {'right':[129,147]}),
    ('02_Rear_Center', [69,104,117,153],55, {'left':[129,147],'right':[136,150],'front':[82,97]}),
    ('03_Mid_Left', [31,58.5,101,102],40, {'front':[82,97],'rear':[82,97]}),
    ('04_Front_Center', [66.5,2,122,55.5],52, {'rear':[82,97]}),
    ('05_Front_Left', [11,9,34,43],11, {}),
    ('06_Left_Terrace', [35.5,21,64.5,55.5],24, {}),
    ('07_Mid_Right', [103,58.5,146,101],26, {}),
    ('08_Right_Edge', [148,41,178,80],13, {}),
    ('09_Rear_Right', [119,103,149,132],34, {}),
    ('10_Front_Edge', [124,10,155,38],7, {}),
]
CEILING = max(block[2] for block in blocks)

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
objects = {}
inside = {}
for name,(x,y,X,Y),height,slots in blocks:
    outline = [(x,y),(X,y),(X,Y),(x,Y)]
    ceiling = height-SKIN
    block = hollow_cap(name,outline,ceiling,SKIN,WALL)
    if slots:
        cuts = []
        for side,(lo,hi) in slots.items():
            if side == 'left':
                rect = (x-1,lo,x+WALL+1,hi)
            elif side == 'right':
                rect = (X-WALL-1,lo,X+1,hi)
            elif side == 'front':
                rect = (lo,y-1,hi,y+WALL+1)
            else:
                rect = (lo,Y-WALL-1,hi,Y+1)
            a,b,A,B = rect
            cuts.append(solid_box('Hidden wire notch',(a,b,-.3),(A,B,10)))
        boolean(block,cuts,'DIFFERENCE')
    if name.startswith(('05_','06_','07_','08_','09_','10_')):
        # Sloped 6 mm by 9 mm low rims give small pieces a flat hidden tape seat.
        seats = []
        for side,xx in ((1,x+.67),(-1,X-.67)):
            # The near-left block sits over the V6 front-left screw at (16,16).
            yy = y+21 if name.startswith('05_') else y+6
            front = [(xx,yy,0),(xx+side*5.8,yy,0),(xx,yy,5.8)]
            rear = [(qx,yy+9,z) for qx,_,z in front]
            faces = [(0,1,2),(5,4,3),(1,0,3,4),(2,1,4,5),(0,2,5,3)]
            if side == -1:
                faces = [f[::-1] for f in faces]
            seats.append(mesh_object('Hidden tape seat',front+rear,faces))
        boolean(block,seats,'UNION')
    objects[name] = block
    inside[name] = (inset(outline,WALL),ceiling)

# Verify V6 nominal hardware and top-mount footprints, including plug on each module.
spec_path = ROOT/'work/roof_v6/验证记录/尺寸与配合检查_V6.json'
specs = json.loads(spec_path.read_text())['laser_data']
mount_map = {'L1':'01_Rear_Left','L2':'04_Front_Center','L3':'02_Rear_Center'}
audits = []
def verify(label,name,bounds):
    lo,hi = bounds
    inner,ceiling = inside[name]
    # The helper checks XY and a separate exact test uses this part's ceiling.
    check_footprint(label,(*lo[:2],0),(*hi[:2],0),inner)
    margin = ceiling-hi[2]
    assert margin > 1,(label,margin)
    audits.append({'block':name,'check':label,'hardware_height_mm':round(hi[2],2),
                   'height_margin_mm':round(margin,2)})
for spec in specs:
    name = spec['id']
    x,y,w,d,_ = spec['host_mm']
    vertices = [tuple(sum(a*b for a,b in zip(row,(*p,1))) for row in spec['matrix'])
                for p in product((-.5,44),(-8.5,8.5),(-5.5,5.5))]
    low,high = [tuple(f(q) for q in zip(*vertices)) for f in (min,max)]
    high = (*high[:2],high[2]-DECK_Z)
    verify(name+' board and plug',mount_map[name],(low,high))
    verify(name+' mounting foot',mount_map[name],((x+1,y+1,0),(x+w-1,y+d-1,4)))
verify('MG90S body and frame','03_Mid_Left',((37,61,0),(95,99,33)))

for i,(_,a,_,_) in enumerate(blocks):
    for _,b,_,_ in blocks[i+1:]:
        separation = max(b[0]-a[2],a[0]-b[2],b[1]-a[3],a[1]-b[3])
        assert separation >= 1.5,(a,b,separation)

export_print_meshes(list(objects.values()))
(HERE/'layout.json').write_text(json.dumps({'blocks':blocks,'audit':audits},indent=2))
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'blocks.blend'))
print(audits)
