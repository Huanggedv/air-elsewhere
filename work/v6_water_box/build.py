"""Build the floor-mounted V6 mist cup and splash baffle as closed meshes."""
import ast
from collections import Counter
from pathlib import Path
from types import SimpleNamespace
import json
import math
import struct
import uuid
import xml.etree.ElementTree as E
import zipfile

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'outputs/V6_湿区高水盒'
N = 144

def polar_mesh(radii, levels, solid):
    """Extract faces on boundaries of occupied polar prisms, merging the axis."""
    nr, nz = len(radii) - 1, len(levels) - 1
    cells = {(i,j,k) for i in range(nr) for j in range(N) for k in range(nz)
             if solid(i,(j+.5)*360/N,k)}
    vertices, faces, index = [], [], {}
    def vertex(r,a,z):
        key = (r,a % N if radii[r] else 0,z)
        if key not in index:
            theta = key[1] * math.tau / N
            index[key] = len(vertices)
            vertices.append((radii[r]*math.cos(theta),radii[r]*math.sin(theta),levels[z]))
        return index[key]
    for i,j,k in sorted(cells):
        a,b,c,d = [vertex(*p) for p in [(i,j,k),(i+1,j,k),(i+1,j+1,k),(i,j+1,k)]]
        A,B,C,D = [vertex(*p) for p in [(i,j,k+1),(i+1,j,k+1),(i+1,j+1,k+1),(i,j+1,k+1)]]
        boundaries = (
            ((i,j,k-1),(d,c,b,a)), ((i,j,k+1),(A,B,C,D)),
            ((i-1,j,k),(a,A,D,d)), ((i+1,j,k),(b,c,C,B)),
            ((i,(j-1)%N,k),(a,b,B,A)), ((i,(j+1)%N,k),(c,d,D,C)),
        )
        for neighbor, q in boundaries:
            if neighbor not in cells:
                for t in ((q[0],q[1],q[2]),(q[0],q[2],q[3])):
                    if len(set(t)) == 3:
                        faces.append(t)
    # Omit any interior-only vertices. Check directed edges and single component.
    used = sorted(set(v for f in faces for v in f))
    remap = {old:new for new,old in enumerate(used)}
    v = np.array([vertices[old] for old in used])
    f = np.array([[remap[old] for old in t] for t in faces])
    one_way = Counter((a,b) for t in f for a,b in zip(t,np.roll(t,-1)))
    assert all(n==1 and one_way[b,a]==1 for (a,b),n in one_way.items())
    graph = {}
    for a,b in one_way:
        graph.setdefault(a,[]).append(b)
    seen, todo = {0}, [0]
    while todo:
        for adjacent in graph[todo.pop()]:
            if adjacent not in seen:
                seen.add(adjacent)
                todo.append(adjacent)
    assert len(seen) == len(v)
    triangles = v[f]
    normals = np.cross(triangles[:,1]-triangles[:,0],triangles[:,2]-triangles[:,0])
    assert (np.linalg.norm(normals,axis=1) > 1e-6).all()
    volume = np.einsum('ij,ij->i',triangles[:,0],normals).sum()/6
    assert volume > 0
    bounds = np.vstack((v.min(0),v.max(0)))
    return SimpleNamespace(vertices=v,faces=f,bounds=bounds,extents=bounds[1]-bounds[0],volume=volume)

def baffle_material(band, angle, layer):
    # The cable can enter the slot from the rim before the cap is placed.
    cable_slot = band >= 2 and 80 <= angle < 100
    if layer == 1:
        return band == 5 and not cable_slot
    # Four large vents surround an uninterrupted central splash shield.
    vents = 1 <= band <= 3 and any(lo <= angle < hi for lo,hi in
                                  [(12.5,70),(110,167.5),(192.5,250),(290,347.5)])
    return not (cable_slot or vents)

def stl(mesh,path):
    tris=mesh.vertices[mesh.faces]
    with path.open('wb') as f:
        f.write(b'V6 wet bay | dimensions in millimetres'.ljust(80,b' '))
        f.write(struct.pack('<I',len(tris)))
        for a,b,c in tris:
            normal=np.cross(b-a,c-a)
            normal/=np.linalg.norm(normal)
            f.write(struct.pack('<12fH',*normal,*a,*b,*c,0))

cup = polar_mesh([0,31,34],[0,3.2,110],lambda i,j,k:k==0 or i==1)
cap = polar_mesh([0,18,25,27.5,28,28.5,30.25,35],[0,2.4,7.4],baffle_material)
assert np.allclose(cup.extents,[68,68,110])
assert np.allclose(cap.extents[[0,2]],[70,7.4]) and 69 < cap.extents[1] < 70
assert 2*31 > 46 and 30.25 < 31
meshes = {'Mist_cup_68x110':cup,'Vented_splash_cap':cap}
for name,mesh in meshes.items():
    stl(mesh,OUT/(name+'.stl'))

# Conservative package bounds in the existing V6 assembly coordinate system.
x,y,z = 146.5,106.0,0
r = 35.0   # Cap envelope includes the 34 mm outer radius of the cup.
assert 110 < x-r and x+r < 186              # internal divider and right glazing ledge
assert 14 < y-r and y+r < 146               # front and rear glazing ledges
assert math.hypot(x-110,y-95) > r             # whole bridge footprint
assert math.hypot(x-60,y-80) > 42+r          # bounding swept rotor including fixtures
assert z+110+2.4 < 180                      # conservative lower bound of cap clearance
assert x-r > 20+90                          # shortened diffuser ends at the divider
assert math.hypot(x-192,y-152) > r+9         # the nearest floor fastener and washer

# Reuse the validated native Bambu X2D packing machinery for a single plate.
def use_petg(settings):
    directory = Path('/Applications/BambuStudio.app/Contents/Resources/profiles/BBL/filament')
    name = 'Generic PETG @BBL X2D 0.4 nozzle'

    def inherit(preset):
        current = json.loads((directory/(preset+'.json')).read_text())
        parent = inherit(current['inherits']) if 'inherits' in current else {}
        return {**parent, **current}

    filament = inherit(name)
    for key, value in filament.items():
        if isinstance(value,list) and key in settings and key != 'different_settings_to_system':
            settings[key] = value
    settings['filament_settings_id'] = [name]
    settings['filament_ids'] = [filament['filament_id']]
    settings['filament_colour'] = ['#497985']


writer = ROOT/'work/compact_v4/build_arranged.py'
source = writer.read_text()
ns = dict(ROOT=ROOT,meshes=meshes,E=E,np=np,json=json,zipfile=zipfile,uuid=uuid,use_petg=use_petg,
          NS='http://schemas.microsoft.com/3dmanufacturing/core/2015/02',
          PN='http://schemas.microsoft.com/3dmanufacturing/production/2015/06',
          RN='http://schemas.openxmlformats.org/package/2006/relationships')
E.register_namespace('',ns['NS'])
E.register_namespace('p',ns['PN'])
for function in [n for n in ast.parse(source).body if isinstance(n,ast.FunctionDef)]:
    code = ast.get_source_segment(source,function)
    if function.name == 'make':
        code = code.replace("if code not in ['C01_base_open_floor','C02_city_roof']:",
                            "if code == 'Vented_splash_cap':")
        code = code.replace('Ambient Compact V4 X2D 0.4 - 0.28 Shell','V6 Mist Cup X2D 0.4 - 0.20')
        mark="    settings['different_settings_to_system']"
        code=code.replace(mark,"    use_petg(settings)\n    settings.update(layer_height='0.2', initial_layer_print_height='0.2', wall_loops='5', bottom_shell_layers='16', top_shell_layers='5', sparse_infill_density='15%', enable_support='0', brim_width='4')\n"+mark)
    exec(compile(code,str(writer),'exec'),ns)
layout=[('Mist_cup_68x110',0,52,85),('Vented_splash_cap',0,133,85)]
path=OUT/'V6_湿区防溅水盒_X2D一盘.3mf'
manifest=ns['make'](path,layout,['下沉式水盒＋防溅盖'])
with zipfile.ZipFile(path) as z:
    assert z.testzip() is None
    config=json.loads(z.read('Metadata/project_settings.config'))
    assert config['printer_settings_id']=='Bambu Lab X2D 0.4 nozzle'
    assert config['filament_type']==['PETG']
    assert config['wall_loops']=='5' and config['bottom_shell_layers']=='16'
    print({k:config.get(k) for k in ('filament_settings_id','filament_type','layer_height')})
print(manifest)
print('Nominal bridge gap, mm:',round(math.hypot(x-110,y-95)-r,2))
