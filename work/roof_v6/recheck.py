from pathlib import Path
import json
import numpy as np
import manifold3d as mf
import trimesh

root = Path(__file__).resolve().parents[2]
work = root/'work/roof_v6'
out = root/'outputs/V6_抽象方块顶盖'
old = root/'outputs/城市顶盖_V5_含三激光槽'
new_geometry = json.loads((work/'render.json').read_text())
old_geometry = json.loads((root/'work/roof_v5/render.json').read_text())
new_config = json.loads((out/'尺寸与配合检查_V6.json').read_text())
old_config = json.loads((old/'尺寸与配合检查_V5.json').read_text())
roof_code = 'C02_city_roof_V5'
covers = ['C06_L1_service_cap','C06_L2_service_cap','C06_L3_service_cap','C03_service_hat_V5','C10_top_wire_cover']
updated = {roof_code,*covers[:-1]}

def m(g, name):
    p = g[name]
    return mf.Manifold(mf.Mesh64(np.array(p['v'],np.float64),np.array(p['f'],np.uint64)))

def box(low,high):
    return mf.Manifold.cube(np.array(high)-np.array(low)).translate(low)

def difference(a,b):
    return abs((a-b).volume()) + abs((b-a).volume())

assert new_config['laser_data'] == old_config['laser_data']
for p in new_config['parts']:
    a, b = out/f'STL/{p}.stl',old/f'STL/{p}.stl'
    if p not in updated:
        assert a.read_bytes() == b.read_bytes(),p
    else:
        mesh=trimesh.load_mesh(a)
        assert mesh.is_watertight and mesh.is_winding_consistent

# Plate interface and all structure below the upper deck are identical.
new_roof,old_roof = m(new_geometry,roof_code),m(old_geometry,roof_code)
common_base_deck=box((-1,-1,179),(201,161,189.55))
assert difference(new_roof^common_base_deck, old_roof^common_base_deck) < .01

# Lids can be lifted while every neighboring lid remains fitted.
fixed = {name:m(new_geometry,name) for name in covers}
for name in covers:
    for dz in [0,.25,.5,1,2,3,4,6,10,15,25,50,80]:
        cover = fixed[name].translate((0,0,dz))
        assert abs((cover^new_roof).volume()) < .03,(name,dz,'cover vs roof')
        for other in set(covers)-{name}:
            assert abs((cover^fixed[other]).volume()) < .03,(name,other,dz,'cover vs other cover')

# Use the original assembly tooling and branch routes plus the exact closed-cover exit audit.
for old_script in ['audit_v5.py']:
    s=(root/'work/roof_v5'/old_script).read_text().replace('work/roof_v5','work/roof_v6').replace('outputs/城市顶盖_V5_含三激光槽','outputs/V6_抽象方块顶盖').replace('尺寸与配合检查_V5','尺寸与配合检查_V6')
    (work/'audit_v6.py').write_text(s)
print('All five replacement STLs are closed. Back channel and other components match V5 byte-for-byte.')
print('Four independent cover lifts and the wiring cover removal checked with neighboring covers fitted.')
print('Mounting deck and slot geometry match V5. All three laser-module mounting definitions match exactly.')
print('Closed top assembly peak:',max(m(new_geometry,name).bounding_box()[-1] for name in [roof_code,*covers]),'mm in CAD coordinates')
