from pathlib import Path
import ast
import json
import math
import uuid
import xml.etree.ElementTree as ET
import zipfile

import manifold3d as mf
import numpy as np
import trimesh
from laser_mounts import create_laser_mounts

root = Path(__file__).resolve().parents[2]
work = root/'work/plain_box'
out = root/'outputs/V6_简装方盒'
reference = root/'outputs/城市顶盖_V5_含三激光槽/STL'


def box(low, high):
    return mf.Manifold.cube(np.subtract(high, low)).translate(low)


def cylinder(diameter, low, high, x, y, sides=64):
    return mf.Manifold.cylinder(high-low, diameter/2, circular_segments=sides).translate((x,y,low))


def cut(part, holes):
    return mf.Manifold.batch_boolean([part,*holes],mf.OpType.Subtract)


def join(parts):
    return mf.Manifold.batch_boolean(parts,mf.OpType.Add)


def to_mesh(part):
    d = part.to_mesh64()
    return trimesh.Trimesh(np.array(d.vert_properties)[:,:3],np.array(d.tri_verts),process=True)


def clearance(first, second):
    return abs((first ^ second).volume())


# A corner slides down onto two glazing edges. The lid clamps it from above.
corner_blanks = [box((0,0,178.6),(26,13,186.6)),box((0,0,178.6),(12,26,186.6)),
                 box((10,11,178.6),(21,21,186.6))]
corner = cut(join(corner_blanks),[
    box((7.8,6.8,178.5),(26.1,10.2,185.6)),
    box((4.8,9.8,178.5),(8.2,26.1,185.6)),
    cylinder(3.4,178.4,186.8,16,16),
    cylinder(5.8*2/math.sqrt(3),178.5,181.5,16,16,sides=6),
])

def symmetric(part, sx, sy):
    return part.transform([[sx,0,0,0 if sx==1 else 200],
                           [0,sy,0,0 if sy==1 else 160],[0,0,1,0]])

corners = [symmetric(corner,sx,sy) for sy in [1,-1] for sx in [1,-1]]
corner_xy = [(x,y) for x in [16,184] for y in [16,144]]
servo_xy = [(x,y) for x in [42,90] for y in [66,94]]


def slot(x,y):
    return join([cylinder(3.4,186.4,189.8,x-1,y),
                 cylinder(3.4,186.4,189.8,x+1,y),
                 box((x-1,y-1.7,186.4),(x+1,y+1.7,189.8))])


notch = box((151,136,186.4),(163,161,189.8))
rotor_opening = join([cylinder(36,186.4,189.8,60,80),box((54,73,186.4),(78,87,189.8))])
lid = cut(box((0,0,186.6),(200,160,189.6)),[notch,rotor_opening,*[slot(x,y) for x,y in servo_xy],
                                       *[cylinder(3.4,186.4,189.8,x,y) for x,y in corner_xy]])

# Reuse the glazing dimensions from the verified Illustrator cut pattern.
for thick in (3.,3.175):
    panes = [box((8.2,y-thick/2,50),(191.8,y+thick/2,185.6)) for y in [8.5,151.5]]
    panes += [box((x-thick/2,10.3,50),(x+thick/2,149.7,185.6)) for x in [6.5,193.5]]
    for step in np.linspace(0,14,29):
        for block in corners:
            for pane in panes:
                assert clearance(block.translate((0,0,float(step))),pane) < .005
    assert all(clearance(lid,pane)<.005 for pane in panes)
assert all(clearance(lid,block)<.005 for block in corners)

assembly = json.loads((root/'work/roof_v6/render.json').read_text())
def from_scene(name):
    d = assembly[name]
    return mf.Manifold(mf.Mesh(np.array(d['v'],np.float32),np.array(d['f'],np.uint32)))

rotor = from_scene('rotor')
frame = from_scene('original_MG90S_frame')
assert clearance(lid,frame)<.003
laser_mounts,laser_holes,laser_drawing,beam_gauges=create_laser_mounts(root,189.6,frame,corners,rotor)
lid=cut(lid,laser_holes)
for name,gauge in beam_gauges:
    assert clearance(lid,gauge)<.005,(name,'deck light passage')
for name,mount in laser_mounts:
    assert clearance(lid,mount)<.005,(name,'deck interface')
screws = join([cylinder(3,183.6,195.6,x,y) for x,y in servo_xy])
for angle in np.linspace(-20,20,41):
    rotated = rotor.translate((-60,-80,0)).rotate((0,0,float(angle))).translate((60,80,0))
    assert clearance(rotated,lid)<.006
    assert clearance(rotated,screws)<.006
    assert all(clearance(rotated,block)<.006 for block in corners)

# A 3 mm gauge passes through the lid and through the pre-existing mounting frame.
for x,y in servo_xy:
    pin = cylinder(3,183.6,195.6,x,y)
    assert clearance(pin,lid)<.001 and clearance(pin,frame)<.001

meshes={}
for i, block in enumerate(corners,1):
    part = to_mesh(block.rotate((180,0,0)))
    part.vertices -= part.bounds[0]
    assert part.is_watertight and part.is_winding_consistent
    name=f'Q{i:02d}_lid_corner'
    part.export(work/(name+'.stl'))
    meshes[name]=part
for name,mount in laser_mounts:
    part=to_mesh(mount)
    part.vertices -= part.bounds[0]
    assert part.is_watertight and part.is_winding_consistent and len(part.split(only_watertight=False))==1,(name,part.is_watertight,part.is_winding_consistent,[(float(a.volume),a.bounds.tolist()) for a in part.split(only_watertight=False)])
    part.export(work/(name+'.stl'))
    meshes[name]=part
meshes['C17_MG90S_captive_nut_frame']=trimesh.load_mesh(reference/'C17_MG90S_captive_nut_frame.stl')
meshes['02_MG90S_ear_clamp_bar']=trimesh.load_mesh(reference/'02_MG90S_ear_clamp_bar.stl')

writer=root/'work/compact_v4/build_arranged.py'
source=writer.read_text()
ns=dict(ROOT=root, meshes=meshes, np=np, E=ET, json=json, zipfile=zipfile, uuid=uuid,
        NS='http://schemas.microsoft.com/3dmanufacturing/core/2015/02',
        PN='http://schemas.microsoft.com/3dmanufacturing/production/2015/06',
        RN='http://schemas.openxmlformats.org/package/2006/relationships')
ET.register_namespace('',ns['NS']); ET.register_namespace('p',ns['PN'])
for decl in ast.parse(source).body:
    if isinstance(decl,ast.FunctionDef):
        function=ast.get_source_segment(source,decl)
        function=function.replace('Ambient Compact V4 X2D 0.4 - 0.28 Shell','Plain Box X2D 0.4')
        exec(compile(function,str(writer),'exec'),ns)

items=[(f'Q{i:02d}_lid_corner',0,34+42*((i-1)%2),55+42*((i-1)//2)) for i in range(1,5)]
items += [('C17_MG90S_captive_nut_frame',0,125,67),('02_MG90S_ear_clamp_bar',0,132,118),
          ('02_MG90S_ear_clamp_bar',0,161,118)]
items += [(name,0,36+48*i,164) for i,(name,_) in enumerate(laser_mounts)]
manifest=ns['make'](out/'V6_平顶角扣_舵机与激光支架_X2D.3mf',items,['平顶角扣、舵机框及三个激光支架'])
(work/'manifest.json').write_text(json.dumps(manifest,indent=2))

# Nominal 1:1 PMMA paths with a visible red stroke for editing.
start=60+math.sqrt(18**2-7**2)
paths=[f'<path d="M {start:.5f} 73 A 18 18 0 1 0 {start:.5f} 87 H 78 V 73 Z"/>']
for x,y in servo_xy:
    left,right=x-1,x+1
    paths.append(f'<path d="M {left} {y-1.7} H {right} A 1.7 1.7 0 0 1 {right} {y+1.7} H {left} A 1.7 1.7 0 0 1 {left} {y-1.7} Z"/>')
for x,y in corner_xy:
    paths.append(f'<circle cx="{x}" cy="{y}" r="1.7"/>')
for name,(lx,ly),screws in laser_drawing:
    paths.append(f'<circle id="{name}_light" cx="{lx:.5f}" cy="{ly:.5f}" r="3.2"/>')
    for i,(x,y) in enumerate(screws,1):
        paths.append(f'<circle id="{name}_M3_{i}" cx="{x}" cy="{y}" r="1.7"/>')
paths.append('<path d="M 0 0 H 200 V 160 H 163 V 136 H 151 V 160 H 0 Z"/>')
svg='<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="170mm" viewBox="0 0 210 170">\n'
svg+='<g transform="translate(5 165) scale(1 -1)" fill="none" stroke="#ff0000" stroke-width="0.20">\n'
svg+='\n'.join(paths)+'\n</g>\n</svg>\n'
(out/'V6_带激光孔平顶_1比1.svg').write_text(svg)
(work/'laser_layout.json').write_text(json.dumps(laser_drawing,indent=2))
print('Fit checked at nominal 3mm roof thickness and two supported glazing thicknesses.')
