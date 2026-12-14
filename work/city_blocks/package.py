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
OUT = ROOT/'outputs/V6_抽象层叠城市顶盖'
meshes = {}
for data in json.loads((HERE/'print_meshes.json').read_text()):
    vertices = np.array(data['vertices'])
    bounds = np.array([vertices.min(0),vertices.max(0)])
    meshes[data['name']] = SimpleNamespace(vertices=vertices,faces=np.array(data['faces']),
                                           bounds=bounds,extents=bounds[1]-bounds[0])

writer = ROOT/'work/compact_v4/build_arranged.py'
source = writer.read_text()
ns = dict(ROOT=ROOT,meshes=meshes,E=E,np=np,json=json,zipfile=zipfile,uuid=uuid,
          NS='http://schemas.microsoft.com/3dmanufacturing/core/2015/02',
          PN='http://schemas.microsoft.com/3dmanufacturing/production/2015/06',
          RN='http://schemas.openxmlformats.org/package/2006/relationships')
E.register_namespace('',ns['NS'])
E.register_namespace('p',ns['PN'])
for item in ast.parse(source).body:
    if not isinstance(item,ast.FunctionDef):
        continue
    block = ast.get_source_segment(source,item)
    if item.name == 'make':
        block = block.replace("if code not in ['C01_base_open_floor','C02_city_roof']:",
                              "if not code.startswith(('01_','02_','03_','04_')):")
        block = block.replace("meta(oc,'wall_loops','3')","meta(oc,'wall_loops','2')")
        block = block.replace('Ambient Compact V4 X2D 0.4 - 0.28 Shell','Air Elsewhere - City Blocks X2D 0.4')
        marker = "    settings['different_settings_to_system']"
        block = block.replace(marker, """    settings.update(layer_height='0.32',initial_layer_print_height='0.28',
                    wall_loops='2',top_shell_layers='4',bottom_shell_layers='4',
                    outer_wall_line_width='0.46',inner_wall_line_width='0.48',
                    sparse_infill_density='0%',enable_support='0',brim_width='2.5',
                    brim_object_gap='0.12',wall_generator='arachne',
                    ironing_type='no ironing',seam_position='back')
"""+marker)
    exec(compile(block,str(writer),'exec'),ns)
positions = [(10,50),(61,50),(115,50),(190,50),
             (16,124),(47,124),(84,124),(135,124),(173,124),(211,124)]
items = [(name,0,x,y) for (x,y),name in zip(positions,meshes,strict=True)]
files = [('City_Blocks_Complete_X2D.3mf',items),
         ('City_Blocks_Four_Covers_X2D.3mf',items[:4])]
manifest = {name: ns['make'](OUT/name,parts,['Abstract City Blocks']) for name,parts in files}
(HERE/'plate.json').write_text(json.dumps(manifest,indent=2))
for path,parts in files:
    with zipfile.ZipFile(OUT/path) as archive:
        assert archive.testzip() is None
        cfg = json.loads(archive.read('Metadata/project_settings.config'))
        assert cfg['printer_settings_id']=='Bambu Lab X2D 0.4 nozzle'
        assert cfg['enable_support']=='0'
        assert sum(name.startswith('3D/Objects/') for name in archive.namelist()) == len(parts)
