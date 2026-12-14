import ast
import json
import uuid
import xml.etree.ElementTree as E
import zipfile
from pathlib import Path
from types import SimpleNamespace

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / 'outputs/V6_快打城市顶盖'
meshes = {}
for part in json.loads((HERE/'print_meshes.json').read_text()):
    vertices = np.array(part['vertices'])
    bounds = np.array([vertices.min(0),vertices.max(0)])
    meshes[part['name']] = SimpleNamespace(vertices=vertices,faces=np.array(part['faces']),
                                           bounds=bounds,extents=bounds[1]-bounds[0])

writer = ROOT/'work/compact_v4/build_arranged.py'
source = writer.read_text()
ns = dict(ROOT=ROOT, meshes=meshes, E=E, np=np, json=json, zipfile=zipfile, uuid=uuid,
          NS='http://schemas.microsoft.com/3dmanufacturing/core/2015/02',
          PN='http://schemas.microsoft.com/3dmanufacturing/production/2015/06',
          RN='http://schemas.openxmlformats.org/package/2006/relationships')
E.register_namespace('',ns['NS'])
E.register_namespace('p',ns['PN'])
for node in ast.parse(source).body:
    if not isinstance(node,ast.FunctionDef):
        continue
    block = ast.get_source_segment(source,node)
    if node.name == 'make':
        block = block.replace("if code not in ['C01_base_open_floor','C02_city_roof']:",
                              "if code != '01_Skyline_Hood':")
        block = block.replace("meta(oc,'wall_loops','3')","meta(oc,'wall_loops','2')")
        block = block.replace('Ambient Compact V4 X2D 0.4 - 0.28 Shell','Air Elsewhere - Skyline X2D 0.4')
        marker = "    settings['different_settings_to_system']"
        block = block.replace(marker, """    settings.update(layer_height='0.28', initial_layer_print_height='0.28',
                    wall_loops='2', top_shell_layers='4', bottom_shell_layers='4',
                    outer_wall_line_width='0.48', inner_wall_line_width='0.51',
                    sparse_infill_density='0%', enable_support='0', brim_width='4',
                    wall_generator='arachne', ironing_type='no ironing',
                    seam_position='back')
"""+marker)
    exec(compile(block,str(writer),'exec'),ns)

path = OUT/'Skyline_One_Plate_X2D.3mf'
positions = [(name,0,x,y) for name,(x,y) in zip(meshes,[(49,48),(162,92),(162,135),(162,178)])]
manifest = ns['make'](path,positions,['Skyline · hood and three crowns'])
ns['make'](HERE/'Hood_only_estimate.3mf',positions[:1],['Skyline · hood only'])
(HERE/'plate.json').write_text(json.dumps(manifest,indent=2))
with zipfile.ZipFile(path) as archive:
    assert archive.testzip() is None
    settings = json.loads(archive.read('Metadata/project_settings.config'))
    assert settings['printer_settings_id']=='Bambu Lab X2D 0.4 nozzle' and settings['enable_support']=='0'
print(manifest)
