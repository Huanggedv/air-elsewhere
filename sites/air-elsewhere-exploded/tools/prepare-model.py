"""Build the browser geometry from the assembled CAD meshes in scene.json."""
from collections import defaultdict
import json
from pathlib import Path

import numpy as np

SITE = Path(__file__).resolve().parents[1]
ROOT = SITE.parents[1]
scene = json.loads((ROOT / 'work/air_film/linework/scene.json').read_text())

parts = {}


def component(key, chinese, english, offset, side, predicate, **extras):
    shapes = [item for item in scene if predicate(item)]
    if not shapes:
        raise ValueError(english)
    parts[key] = dict(id=key, zh=chinese, en=english, offset=offset, side=side,
                      shapes=shapes, **extras)


def group(key, chinese, english, offset, side, name, **extras):
    component(key, chinese, english, offset, side, lambda p: p['group'] == name, **extras)


def named(key, chinese, english, offset, side, name, **extras):
    component(key, chinese, english, offset, side, lambda p: p['name'] == name, **extras)


named('baseLeft','左底座','Left base',[-22,0,-26],'left','Split plinth / 1')
named('baseRight','右底座','Right base',[22,0,-26],'right','Split plinth / 2')
named('floorLeft','左底板','Left bottom plate',[-22,0,-51],'left','Bottom plate / 1')
named('floorRight','右底板','Right bottom plate',[22,0,-51],'right','Bottom plate / 2')
component('feather','Feather 控制板','Feather controller',[11,-18,70],'right',
          lambda p:p['group']=='Feather and breadboard group' and p['name']!='Dry bay breadboard')
named('breadboard','面包板','Breadboard',[11,-18,47],'right','Dry bay breadboard')
group('led','LED 灯阵','LED matrix',[-36,-19,54],'left','LED matrix group',accent='blue')
group('diffuser','磨砂扩散板','Frosted diffuser',[-24,-8,88],'left','Diffuser group')
group('platform','湿区底板','Wet-bay platform',[47,18,62],'right','Wet-bay platform group')
group('tank','雾化水盒','Mist reservoir',[47,18,78],'right','Reservoir group')
group('mist','雾化头','Mist transducer',[47,18,78],'right','Transducer group',
      accent='orange',parent='tank')
group('tankLid','开孔防溅盖','Vented splash lid',[47,18,105],'right','Splash lid group')
named('bridge','轴座承重桥','Bearing bridge',[-36,1,105],'left','Mirror bearing bridge')
component('bearing','底部轴座','Lower bearing',[-27,1,117],'left',
          lambda p:p['name'] in ('Thrust bearing','Lower shaft socket'))
named('shaft','方形轴','Square shaft',[-10,10,107],'left','Square shaft')
named('fork','开槽传动叉','Slotted drive fork',[-12,5,124],'left','Slotted drive fork',accent='orange')
for i, pos in enumerate(([-47,-18,80],[11,-23,94],[-61,25,106]),1):
    group(f'mirror{i}',f'第 {i} 组镜片与支架',f'Mirror & mount {i}',pos,'left',f'Mirror {i} group')
group('glazingFront','前透明板','Front acrylic',[22,-72,24],'left','Front acrylic',pane=[100,8.5,117.8,183.6,0])
group('glazingBack','后透明板','Rear acrylic',[-26,54,46],'right','Back acrylic',pane=[100,151.5,117.8,183.6,0])
group('glazingLeft','左透明板','Left acrylic',[-73,10,26],'left','Left acrylic',pane=[6.5,80,117.8,139.4,1])
group('glazingRight','右透明板','Right acrylic',[77,12,30],'right','Right acrylic',pane=[193.5,80,117.8,139.4,1])
named('roof','平顶板','Top deck',[0,0,185],'right','Flat roof deck')
component('corners','透明板角扣 ×4','Acrylic corner clips',[0,0,170],'right',
          lambda p:p['name'].startswith('Top acrylic clip'), anchor=[187,13,184])
component('servo','MG90S 舵机','MG90S servo',[-56,-26,248],'left',
          lambda p:p['name'] in ('Servo casing (simplified)','Servo mounting ears','Servo label'))
named('servoFrame','舵机安装座','Servo mount',[-56,-26,236],'left','MG90S clamp frame')
named('horn','双臂舵盘','Double-arm horn',[-45,-24,215],'left','Double-arm horn',accent='orange')
for i,pos in enumerate(([-14,23,230],[128,13,284],[31,30,243]),1):
    group(f'laser{i}',f'第 {i} 组激光模块',f'Laser module {i}',pos,'right',f'L{i} module group')


def box(low,high):
    x,y,z=low
    X,Y,Z=high
    return dict(verts=[[x,y,z],[X,y,z],[X,Y,z],[x,Y,z],[x,y,Z],[X,y,Z],[X,Y,Z],[x,Y,Z]],
                faces=[[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],
                       [1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]])


# The tank uses the dimensions of the original CAD. Its near vertical walls
# can switch to ghost edges while the floor and far walls remain solid.
verts=np.asarray(parts['tank']['shapes'][0]['verts'])
x,y,z=verts.min(axis=0)
X,Y,Z=verts.max(axis=0)
t=2.8
parts['tank']['section']=[
    ['floor',box([x,y,z],[X,Y,z+3.2])],
    ['front',box([x,y,z+3.2],[X,y+t,Z])],
    ['rear',box([x,Y-t,z+3.2],[X,Y,Z])],
    ['left',box([x,y+t,z+3.2],[x+t,Y-t,Z])],
    ['right',box([X-t,y+t,z+3.2],[X,Y-t,Z])],
]
parts['mist']['anchor']=[148,91,56.5]
parts['tank']['anchor']=[178,111,106]


def pack(item):
    verts=np.asarray(item['verts']).round(4)
    verts,inv=np.unique(verts,axis=0,return_inverse=True)
    f=inv[np.asarray(item['faces'])]
    normals=np.cross(verts[f[:,1]]-verts[f[:,0]],verts[f[:,2]]-verts[f[:,0]])
    length=np.linalg.norm(normals,axis=1)
    keep=length>1e-6
    f=f[keep]
    normals=normals[keep]/length[keep,None]
    mesh_edges=defaultdict(list)
    for i,(a,b,c) in enumerate(f):
        for start,end in ((a,b),(b,c),(c,a)):
            mesh_edges[min(start,end),max(start,end)].append(i)
    edges=[]
    for (a,b),triangles in mesh_edges.items():
        first,*other=triangles
        second=other[0] if other else -1
        alignment=float(normals[first]@normals[second]) if other else -1
        if alignment>.99999 or np.linalg.norm(verts[b]-verts[a])<.16:
            continue
        edges.extend((int(a),int(b),first,second,int(alignment<.90)))
    return [verts.round(3).flatten().tolist(),f.flatten().tolist(),
            normals.round(4).flatten().tolist(),edges]


for part in parts.values():
    shapes=part.pop('shapes')
    if 'anchor' not in part:
        v=np.vstack([s['verts'] for s in shapes])
        part['anchor']=np.round((v.min(axis=0)+v.max(axis=0))/2,2).tolist()
    part['geometry']=[] if 'pane' in part else [pack(shape) for shape in shapes]
    if 'section' in part:
        part['section']=[[side,pack(s)] for side,s in part['section']]

dest=SITE/'dist/model.js'
dest.write_text('window.AIR_PARTS = '+json.dumps(list(parts.values()),ensure_ascii=False,separators=(',',':'))+';\n')
print(f'{len(parts)} named components, {dest.stat().st_size:,} bytes')
