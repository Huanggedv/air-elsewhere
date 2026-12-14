"""Package the checked V6 tank and lid in one standard 3MF build."""
from pathlib import Path
import struct
from xml.etree import ElementTree as ET
from zipfile import ZIP_DEFLATED, ZipFile


OUT = Path(__file__).resolve().parents[2] / 'outputs/V6_方形湿区水盒'
CORE = 'http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
ET.register_namespace('', CORE)


def add(parent, tag, **attributes):
    return ET.SubElement(parent, f'{{{CORE}}}{tag}', attributes)


root = ET.Element(f'{{{CORE}}}model', unit='millimeter')
resources = add(root, 'resources')
build = add(root, 'build')
parts = [
    ('V6_square_tank_70x76x110.stl', 'Water tank', 44, 82, (70,76,110)),
    ('V6_wide_vent_lid.stl', 'Wide vent lid', 132, 82, (70,76,6.4)),
]
for number, (file, name, x, y, size) in enumerate(parts, 1):
    data = (OUT/file).read_bytes()
    face_count = struct.unpack_from('<I', data, 80)[0]
    assert face_count > 0 and len(data) == 84 + face_count * 50
    obj = add(resources, 'object', id=str(number), type='model', name=name)
    mesh = add(obj, 'mesh')
    coords, faces = add(mesh, 'vertices'), add(mesh, 'triangles')
    vertex_ids = {}
    for triangle in struct.iter_unpack('<12fH', data[84:]):
        indices = []
        for index in (3,6,9):
            point = tuple(round(value, 5) for value in triangle[index:index+3])
            if point not in vertex_ids:
                vertex_ids[point] = str(len(vertex_ids))
                add(coords, 'vertex', **dict(zip('xyz', map(str, point))))
            indices.append(vertex_ids[point])
        assert len(set(indices)) == 3
        add(faces, 'triangle', **dict(zip(('v1','v2','v3'), indices)))
    for coordinate, expected in zip(zip(*vertex_ids), size):
        assert min(coordinate) == 0 and max(coordinate) == expected
    add(build, 'item', objectid=str(number), transform=f'1 0 0 0 1 0 0 0 1 {x} {y} 0')

types = b'''<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
 <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
 <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
</Types>'''
rels = b'''<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
 <Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
</Relationships>'''
path = OUT/'V6_square_mist_layout.3mf'
with ZipFile(path, 'w', ZIP_DEFLATED) as archive:
    archive.writestr('[Content_Types].xml', types)
    archive.writestr('_rels/.rels', rels)
    archive.writestr('3D/3dmodel.model', ET.tostring(root, encoding='utf-8', xml_declaration=True))
with ZipFile(path) as archive:
    assert archive.testzip() is None
    assert len(ET.fromstring(archive.read('3D/3dmodel.model')).findall(f'{{{CORE}}}build/{{{CORE}}}item')) == 2
print(path)
