"""Orthographic CAD line drawing with depth-tested edges and two accent colors."""
from collections import defaultdict
import json
from pathlib import Path
import struct
import subprocess

import numpy as np

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[2] / 'outputs/Air_Elsewhere_Film'
W, H = 1920, 1080
INK, PAPER, BLUE, ORANGE = '#1a1b1d', '#f8f8f6', '#2454ed', '#f45d27'

OFFSETS = {
    'Split plinth / 1 group': (-24, 0, -40),
    'Split plinth / 2 group': (24, 0, -40),
    'LED matrix group': (-18, -9, 42),
    'Feather and breadboard group': (19, -16, 50),
    'Diffuser group': (-20, -9, 59),
    'Wet-bay platform group': (42, 14, 42),
    'Reservoir group': (42, 14, 55),
    'Transducer group': (126, -24, 141),
    'Splash lid group': (42, 14, 75),
    'Bridge and bearing group': (-20, 6, 78),
    'Shaft and drive fork group': (-11, 9, 77),
    'Mirror 1 group': (-34, -14, 57),
    'Mirror 2 group': (12, -20, 69),
    'Mirror 3 group': (-51, 20, 76),
    'Roof and corner clip group': (0, 0, 134),
    'Actuator group': (-56, -34, 199),
    'L1 module group': (-23, 17, 173),
    'L2 module group': (143, 13, 238),
    'L3 module group': (21, 17, 177),
}
PANES = [
    ('Front', (130, -66, 142), 183.6, (1, 0, 0), True),
    ('Rear', (75, 205, 169), 183.6, (1, 0, 0), False),
    ('Left', (-67, 90, 143), 139.4, (0, 1, 0), True),
    ('Right', (265, 92, 147), 139.4, (0, 1, 0), True),
]


def unit(a):
    return a / np.linalg.norm(a)


forward = unit(np.array([.64, -1.0, .63]))
right = unit(np.cross([0, 0, 1], forward))
up = np.cross(forward, right)
axis = np.array([right, -up, forward]).T

scene = []
for obj in json.loads((HERE/'scene.json').read_text()):
    group = obj['group']
    if group.endswith('acrylic'):
        continue
    delta = np.array(OFFSETS[group])
    if obj['name'] == 'Slotted drive fork':
        delta += (-3, -4, 7)
    if obj['name'] == 'Double-arm horn':
        delta += (0, 0, -12)
    verts = np.array(obj['verts'])
    _, ind, inv = np.unique(verts.round(4), axis=0, return_index=True, return_inverse=True)
    verts = verts[ind] + delta
    faces = inv[np.array(obj['faces'])]
    cross = np.cross(verts[faces[:,1]]-verts[faces[:,0]], verts[faces[:,2]]-verts[faces[:,0]])
    norm = np.linalg.norm(cross, axis=1)
    keep = norm > 1e-6
    scene.append((obj['name'], verts, faces[keep], cross[keep]/norm[keep,None]))


def quad(center, width, direction, offset):
    center = np.array(center) + offset
    lr = np.array(direction)*width/2
    ht = np.array([0, 0, 135.6/2])
    return np.array([center-lr-ht, center+lr-ht, center+lr+ht, center-lr+ht])


corners = [quad(c, w, d, 0) for _,c,w,d,_ in PANES]
p = np.vstack([v for _,v,_,_ in scene] + corners) @ axis
lo, hi = p.min(0), p.max(0)
scale = min((W-270)/(hi[0]-lo[0]), (H-116)/(hi[1]-lo[1]))
origin = np.array([W/2,H/2])-(hi[:2]+lo[:2])*scale/2


def project(points):
    coords = points @ axis
    coords[:,:2] = coords[:,:2] * scale + origin
    return coords


meshes = [(name, project(v), f, normals) for name,v,f,normals in scene]
triangles = np.vstack([v[f] for _,v,f,_ in meshes]).astype('<f4')
buffer = struct.pack('<III',W,H,len(triangles)) + triangles.tobytes()
visibility = subprocess.run([str(HERE/'depth')],input=buffer,capture_output=True,check=True)
depth = np.frombuffer(visibility.stdout,dtype='<f4').reshape(H,W)


def visible_parts(a, b, eps=1.58):
    count = max(2,int(np.ceil(np.linalg.norm(a[:2]-b[:2])/.65))+1)
    points = np.linspace(a,b,count)
    ix, iy = np.rint(points[:,:2]-.5).astype(int).T
    mask = (points[:,2] >= depth[iy.clip(0,H-1),ix.clip(0,W-1)] - eps)
    if np.all(mask):
        return [(a,b)]
    edges = np.flatnonzero(np.diff(np.r_[False,mask,False]))
    return [(points[start], points[end-1]) for start,end in edges.reshape(-1,2) if end-start>=5]


def segment(a,b):
    return f'M{a[0]:.2f},{a[1]:.2f}L{b[0]:.2f},{b[1]:.2f}'


strokes = defaultdict(list)
for name, v, faces, normals in meshes:
    edge_map = defaultdict(list)
    for i,(a,b,c) in enumerate(faces):
        for pair in ((a,b),(a,c),(b,c)):
            edge_map[tuple(sorted(pair))].append(i)
    facing = normals @ forward
    accent = BLUE if name.startswith(('LED package', '8 × 8')) else ORANGE if name in {
        'Slotted drive fork','Double-arm horn',
    } else INK
    for (a,b), adjacency in edge_map.items():
        adjacent = facing[adjacency]
        boundary = len(adjacency)==1
        silhouette = np.max(adjacent) > 1e-5 and np.min(adjacent) < -1e-5
        crease = len(adjacency)>1 and normals[adjacency[0]] @ normals[adjacency[1]] < .91
        if not (boundary or silhouette or crease):
            continue
        if np.linalg.norm(v[a,:2]-v[b,:2]) < .7:
            continue
        if name.startswith('LED package'):
            width = 1.0
        elif silhouette or boundary:
            width = 1.52
        else:
            width = 1.0
        for p0,p1 in visible_parts(v[a],v[b]):
            strokes[(accent,width)].append(segment(p0,p1))

# Sparse datum lines connect the lid to the base and the fork to its shaft.
guides = []
for a,b in (
    ((16,16,20),(16,16,319)),
    ((184,144,20),(184,144,319)),
    ((60-11,80+9,184),(60-11,80+9,332)),
):
    p0,p1 = project(np.array([a,b]))
    guides.extend(segment(a0,a1) for a0,a1 in visible_parts(p0,p1,-1.3)
                  if np.linalg.norm(a0[:2]-a1[:2]) > 15)

clear_primary = []
clear_secondary = []
for name,c,w,d,strong in PANES:
    normal = np.cross(np.array(d),[0,0,1])
    for off, target in ((0,clear_primary if strong else clear_secondary), (normal*2.4,clear_secondary)):
        p = project(quad(c,w,d,off))
        for a,b in zip(p,np.roll(p,-1,axis=0)):
            target.extend(segment(a0,b0) for a0,b0 in visible_parts(a,b,-.8))
    for u,v in zip(project(quad(c,w,d,0)),project(quad(c,w,d,normal*2.4))):
        clear_secondary.extend(segment(a,b) for a,b in visible_parts(u,v,-.8))

out = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img">',
    '<title>Air, Elsewhere — CAD exploded line drawing</title>',
    '<desc>Isometric line drawing of the split base, electronics, frosted diffuser, reservoir, mirror column, acrylic enclosure, and top assembly. LED matrix in blue and drive coupling in orange.</desc>',
    f'<rect width="{W}" height="{H}" fill="{PAPER}"/>',
    '<g fill="none" stroke-linecap="round" stroke-linejoin="round">',
    f'<path d="{" ".join(guides)}" stroke="#a9adb0" stroke-width="1.1" stroke-dasharray="3.2 6.6"/>',
    f'<path d="{" ".join(clear_secondary)}" stroke="#a7aaad" stroke-width="0.82"/>',
    f'<path d="{" ".join(clear_primary)}" stroke="#6d7175" stroke-width="1.05"/>',
]
for (stroke,width), paths in sorted(strokes.items(),key=lambda value: (value[0][0]!=INK,value[0][1])):
    out.append(f'<path d="{" ".join(paths)}" stroke="{stroke}" stroke-width="{width}"/>')
out.extend(['</g>','</svg>'])
(OUT/'Air Elsewhere - Linework study.svg').write_text('\n'.join(out))
