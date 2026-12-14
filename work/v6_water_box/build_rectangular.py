"""Make the rectangular V6 reservoir and its vented, removable splash lid."""
import ast
from pathlib import Path
import zipfile

import numpy as np


ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'outputs/V6_方形湿区水盒'
OUT.mkdir(exist_ok=True)

# Reuse the original reservoir's checked mesh/STL writer and X2D project preset.
previous = Path(__file__).with_name('build.py').read_text()
module = ast.parse(previous)
helpers = {}
for statement in module.body:
    if isinstance(statement, (ast.Import, ast.ImportFrom)) or (
        isinstance(statement, ast.FunctionDef) and statement.name in ('stl', 'use_petg')
    ):
        exec(compile(ast.Module([statement], type_ignores=[]), 'build.py', 'exec'), helpers)


def mesh(x, y, z, filled):
    """Emit faces of the solid cells with integer grid coordinates shared at seams."""
    solid = {(i, j, k) for i in range(len(x)-1) for j in range(len(y)-1)
             for k in range(len(z)-1)
             if filled((x[i]+x[i+1])/2, (y[j]+y[j+1])/2, (z[k]+z[k+1])/2)}
    vertices, indices, triangles = [], {}, []
    for i, j, k in sorted(solid):
        a, b, c, d = (i,j,k), (i+1,j,k), (i+1,j+1,k), (i,j+1,k)
        A, B, C, D = (i,j,k+1), (i+1,j,k+1), (i+1,j+1,k+1), (i,j+1,k+1)
        sides = [((i,j,k-1),(d,c,b,a)), ((i,j,k+1),(A,B,C,D)),
                 ((i-1,j,k),(a,A,D,d)), ((i+1,j,k),(b,c,C,B)),
                 ((i,j-1,k),(a,b,B,A)), ((i,j+1,k),(c,d,D,C))]
        for neighbor, quad in sides:
            if neighbor not in solid:
                for corner in quad:
                    if corner not in indices:
                        indices[corner] = len(vertices)
                        u, v, w = corner
                        vertices.append((x[u], y[v], z[w]))
                p, q, r, s = (indices[corner] for corner in quad)
                triangles.extend(((p,q,r), (p,r,s)))

    edges = helpers['Counter']((a,b) for face in triangles for a,b in zip(face, (*face[1:],face[0])))
    assert all(count == 1 and edges[b,a] == 1 for (a,b), count in edges.items())
    adjacency = {}
    for a,b in edges:
        adjacency.setdefault(a, set()).add(b)
    seen, pending = {0}, [0]
    while pending:
        following = adjacency[pending.pop()] - seen
        pending.extend(following)
        seen.update(following)
    assert len(seen) == len(vertices)
    vertices = np.array(vertices)
    faces = np.array(triangles)
    a,b,c = vertices[faces].transpose(1,0,2)
    assert np.all(np.linalg.norm(np.cross(b-a,c-a), axis=1) > 0)
    assert np.einsum('ij,ij->i',a,np.cross(b,c)).sum() > 0
    bounds = np.stack((vertices.min(axis=0), vertices.max(axis=0)))
    return helpers['SimpleNamespace'](vertices=vertices, faces=faces, bounds=bounds,
                                      extents=bounds[1]-bounds[0])


def lid_solid(x, y, z):
    if z > 2.4:
        # Four 4.6 × 5 mm locators project down into the cup when flipped.
        return (3.4 < x < 8 or 62 < x < 66.6) and (4 < y < 9 or 67 < y < 72)
    vent = 8 < x < 62 and (6 < y < 26 or 50 < y < 70)
    cable_notch = 30 < x < 40 and 68 < y < 76
    return not (vent or cable_notch)


cup = mesh([0,2.8,67.2,70], [0,2.8,73.2,76], [0,3.2,110],
           lambda x,y,z: z < 3.2 or not (2.8 < x < 67.2 and 2.8 < y < 73.2))
lid = mesh([0,3.4,8,30,40,62,66.6,70], [0,4,6,9,26,50,67,68,70,72,76],
           [0,2.4,6.4], lid_solid)
assert np.allclose(cup.extents, [70,76,110]) and np.allclose(lid.extents, [70,76,6.4])
assert min(70-2*2.8, 76-2*2.8) > 46
assert 3.4-2.8 > 0.5 and 4-2.8 > 0.5 and 73.2-72 > 0.5

# Nominal assembled footprint. The cup bears on the uninterrupted right floor panel.
left, right, front, back = 113, 183, 65, 141
assert left > 110 and right < 186 and front > 14 and back < 146
assert left - 110 >= 3  # Bridge and short diffuser both end at x=110.
assert left - (60 + 42) >= 11  # Conservative swept envelope around the mirror shaft.
assert 110 + 2.4 < 180

parts = {'V6_square_tank_70x76x110':cup, 'V6_wide_vent_lid':lid}
for name, part in parts.items():
    helpers['stl'](part, OUT / (name + '.stl'))

writer = ROOT/'work/compact_v4/build_arranged.py'
source = writer.read_text()
ns = dict(helpers, ROOT=ROOT, meshes=parts,
          NS='http://schemas.microsoft.com/3dmanufacturing/core/2015/02',
          PN='http://schemas.microsoft.com/3dmanufacturing/production/2015/06',
          RN='http://schemas.openxmlformats.org/package/2006/relationships')
ns['E'].register_namespace('', ns['NS'])
ns['E'].register_namespace('p', ns['PN'])
for function in [node for node in ast.parse(source).body if isinstance(node, ast.FunctionDef)]:
    code = ast.get_source_segment(source, function)
    if function.name == 'make':
        code = code.replace("if code not in ['C01_base_open_floor','C02_city_roof']:",
                            "if code == 'V6_wide_vent_lid':")
        code = code.replace('Ambient Compact V4 X2D 0.4 - 0.28 Shell', 'V6 Square Mist Tank X2D 0.20')
        marker = "    settings['different_settings_to_system']"
        preset = ("    use_petg(settings)\n"
                  "    settings.update(layer_height='0.2', initial_layer_print_height='0.2', "
                  "wall_loops='5', bottom_shell_layers='16', top_shell_layers='5', "
                  "sparse_infill_density='15%', enable_support='0', brim_width='5')\n")
        assert marker in code
        code = code.replace(marker, preset+marker)
    exec(compile(code, str(writer), 'exec'), ns)

path = OUT/'V6_square_mist_X2D.3mf'
items = [(name,0,x,82) for name,x in zip(parts,(44,132))]
print(ns['make'](path, items, ['Rectangular mist tank and wide-vent lid']))
with zipfile.ZipFile(path) as project:
    assert project.testzip() is None
