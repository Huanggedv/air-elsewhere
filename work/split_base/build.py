from pathlib import Path
import ast
import json
import xml.etree.ElementTree as ET
import uuid
import zipfile

import manifold3d as mf
import numpy as np
import trimesh

root = Path(__file__).resolve().parents[2]
work = root / 'work/split_base'
out = root / 'outputs/V6_分体底座'
original_file = root / 'outputs/城市顶盖_V5_含三激光槽/STL/C01_base_open_floor.stl'
source = trimesh.load_mesh(original_file)
original = mf.Manifold(mf.Mesh(np.array(source.vertices, np.float32), np.array(source.faces, np.uint32)))
assert original.status() == mf.Error.NoError


def box(low, high):
    return mf.Manifold.cube(np.subtract(high, low)).translate(low)


def horizontal_hole(diameter, length, start, sides=64):
    return mf.Manifold.cylinder(length, diameter / 2, circular_segments=sides).rotate((0,90,0)).translate(start)


def volume(solid):
    return abs(solid.volume())


# Pads connect to the front/rear shell walls. All joinery stays below the diffuser.
cut_x = 96.0
pads = [box((88,0,0),(104,12,34)), box((88,148,0),(104,160,34))]
fasteners = [(y,z) for y in [7,153] for z in [8,26]]
subtract = []
for y, z in fasteners:
    subtract += [horizontal_hole(3.4, 16.6, (87.7,y,z)),
                 horizontal_hole(6.6, 3.2, (87.6,y,z)),
                 horizontal_hole(5.8 * 2/np.sqrt(3), 3.3, (101.0,y,z), 6)]
combined = mf.Manifold.batch_boolean([original,*pads], mf.OpType.Add)
combined = mf.Manifold.batch_boolean([combined,*subtract], mf.OpType.Subtract)
left = combined ^ box((-1,-1,-1),(cut_x,161,57))
right = combined ^ box((cut_x,-1,-1),(201,161,57))
assert volume(left ^ right) < .001
assert abs(volume(left)+volume(right)-volume(combined)) < .01
# Check the entire lower glazing ring, upper bridge contact and acrylic mounting zones.
interface = box((-1,-1,34.1),(201,161,57))
assert volume((left+right)^interface) - volume(original^interface) < .01
assert volume(((left+right)^interface) - (original^interface)) < .01
assert volume((original^interface) - ((left+right)^interface)) < .01
for x, y in [(8,8),(192,8),(8,152),(192,152)]:
    region = box((x-7,y-7,-1),(x+7,y+7,9))
    assert volume(((left+right)^region) - (original^region)) < .01
for y,z in fasteners:
    screw = horizontal_hole(3,16,(90.8,y,z))
    assert volume(screw^left) < .001 and volume(screw^right) < .001
    # Verify the nominal nut can enter its pocket from the inner right side.
    true_nut = horizontal_hole(5.5*2/np.sqrt(3),2.4,(101.1,y,z),6)
    for offset in np.linspace(0,3.5,21):
        assert volume(true_nut.translate((float(offset),0,0))^right) < .001
    inside = 1 if y < 80 else -1
    for offset in np.linspace(0,12,25):
        assert volume(true_nut.translate((3.5,inside*float(offset),0))^right) < .001

meshes = {}
for name, solid in [('V6_base_left_96mm', left),('V6_base_right_104mm',right)]:
    mesh = solid.to_mesh64()
    vertices = np.round(np.asarray(mesh.vert_properties)[:,:3],5)
    shape = trimesh.Trimesh(vertices - vertices.min(0), np.array(mesh.tri_verts),process=True)
    shape.update_faces(shape.nondegenerate_faces(height=1e-9))
    shape.update_faces(shape.unique_faces())
    shape.remove_unreferenced_vertices()
    assert shape.is_watertight and shape.is_winding_consistent and len(shape.split()) == 1, name
    shape.export(work / (name+'.stl'))
    meshes[name] = shape

# Reuse the X2D profile and native multi-plate format from the complete project.
script = root/'work/compact_v4/build_arranged.py'
text = script.read_text()
functions = [node for node in ast.parse(text).body if isinstance(node,ast.FunctionDef)]
namespace = dict(ROOT=root, meshes=meshes, np=np, E=ET, json=json, zipfile=zipfile,
                 uuid=uuid, NS='http://schemas.microsoft.com/3dmanufacturing/core/2015/02',
                 PN='http://schemas.microsoft.com/3dmanufacturing/production/2015/06',
                 RN='http://schemas.openxmlformats.org/package/2006/relationships')
ET.register_namespace('',namespace['NS'])
ET.register_namespace('p',namespace['PN'])
for node in functions:
    definition = ast.get_source_segment(text,node)
    if node.name == 'make':
        definition = definition.replace("if code not in ['C01_base_open_floor','C02_city_roof']:", "if not code.startswith('V6_base_'):")
        definition = definition.replace('Ambient Compact V4 X2D 0.4 - 0.28 Shell','Ambient Split Base X2D 0.4 - 0.28 Shell')
    exec(compile(definition,str(script),'exec'),namespace)
plan = [('V6_base_left_96mm',0,80,48),('V6_base_right_104mm',1,76,48)]
data = namespace['make'](out/'V6_分体底座_两盘_X2D.3mf',plan,['01 底座左半 96×160','02 底座右半 104×160'])
(out/'V6_分体底座_两盘_X2D.3mf').stat()
(work/'manifest.json').write_text(json.dumps(data,indent=2))
print(data)
