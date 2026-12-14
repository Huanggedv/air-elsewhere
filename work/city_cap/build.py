import json
import math
import struct
from itertools import product
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / 'outputs/V6_快打城市顶盖'
OUT.mkdir(exist_ok=True)
DECK_HEIGHT = 189.6
WALL = 1.02
CEILING = 58.0
PANEL = 1.12

def chamfer(points, distance):
    poly = []
    for i, p in enumerate(points):
        previous, current, after = [Vector(v) for v in (points[i-1], p, points[(i+1) % len(points)])]
        poly += [tuple(current.lerp(previous, distance / (previous-current).length)),
                 tuple(current.lerp(after, distance / (after-current).length))]
    return poly

def inset(points, distance):
    inner = []
    for i, p in enumerate(points):
        previous, current, after = [Vector(v) for v in (points[i-1], p, points[(i+1) % len(points)])]
        a, b = (current-previous).normalized(), (after-current).normalized()
        na, nb = Vector((-a.y,a.x)), Vector((-b.y,b.x))
        inner.append(tuple(current + distance * (na+nb) / (1+na.dot(nb))))
    return inner

def mesh_object(name, vertices, faces):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj

def hollow_cap(name, outline, ceiling, thickness, wall):
    inner = inset(outline, wall)
    n = len(outline)
    vertices = [(x,y,z) for ring,z in ((outline,0),(outline,ceiling+thickness),
                                      (inner,ceiling),(inner,0)) for x,y in ring]
    faces = [tuple(range(n,2*n)), tuple(reversed(range(2*n,3*n)))]
    for i in range(n):
        j = (i+1)%n
        faces += [(i,j,n+j,n+i),
                  (2*n+i,2*n+j,3*n+j,3*n+i),
                  (i,3*n+i,3*n+j,j)]
    return mesh_object(name, vertices, faces)

def boolean(target, cutters, operation):
    bpy.ops.object.select_all(action='DESELECT')
    for cutter in cutters:
        cutter.select_set(True)
    bpy.context.view_layer.objects.active = cutters[0]
    if len(cutters) > 1:
        bpy.ops.object.join()
    joined = bpy.context.object
    bpy.context.view_layer.objects.active = target
    modifier = target.modifiers.new(operation, 'BOOLEAN')
    modifier.operation = operation
    modifier.solver = 'EXACT'
    modifier.object = joined
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(joined, do_unlink=True)

def solid_box(name, minimum, maximum):
    x,y,z = minimum
    X,Y,Z = maximum
    return mesh_object(name, [(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)],
                       [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)])

def raised_fins(target, runs):
    ribs = []
    for wall_y,xs,z0,z1 in runs:
        for x in xs:
            y0,y1 = wall_y-.53,wall_y+.20
            left = [(x-.66,y1,z0),(x-.66,y0,z0+.82),
                    (x-.66,y0,z1-.82),(x-.66,y1,z1)]
            right = [(x+.66,y,z) for _,y,z in left]
            ribs.append(mesh_object('Flute',left+right,
                     [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]))
    boolean(target,ribs,'UNION')

def tape_pad(x, y, step):
    left = [(x,y,0),(x+step*5.4,y,0),(x,y,5.4)]
    right = [(xx,y+8,z) for xx,_,z in left]
    faces = [(0,1,2),(5,4,3),(1,0,3,4),(2,1,4,5),(0,2,5,3)]
    if step < 0:
        faces = [tuple(reversed(face)) for face in faces]
    return mesh_object('Tapered tape pad',left+right,faces)

def validate(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges), obj.name
    seen = {next(iter(bm.verts))}
    stack = list(seen)
    while stack:
        v = stack.pop()
        for edge in v.link_edges:
            other = edge.other_vert(v)
            if other not in seen:
                seen.add(other)
                stack.append(other)
    assert len(seen) == len(bm.verts), obj.name
    volume = bm.calc_volume(signed=True)
    assert volume > 0, obj.name
    bm.free()
    return volume

def check_footprint(label, lo, hi, boundary):
    for x,y in product((lo[0],hi[0]), (lo[1],hi[1])):
        inside = False
        min_distance = 1e9
        point = Vector((x,y))
        for i, a in enumerate(boundary):
            b = boundary[(i+1)%len(boundary)]
            if (a[1] > y) != (b[1] > y) and x < a[0]+(y-a[1])*(b[0]-a[0])/(b[1]-a[1]):
                inside = not inside
            segment = Vector(b)-Vector(a)
            t = min(1,max(0,(point-Vector(a)).dot(segment)/segment.length_squared))
            min_distance = min(min_distance,(point-Vector(a)-t*segment).length)
        assert inside and min_distance >= .35, (label,x,y,min_distance)
    assert hi[2] < CEILING-1, (label,hi)

def export_print_meshes(parts):
    layout = []
    for obj in parts:
        obj.data.calc_loop_triangles()
        world = [tuple(v.co) for v in obj.data.vertices]
        transformed = [(x,-y,max(q[2] for q in world)-z) for x,y,z in world]
        lo = [min(p[i] for p in transformed) for i in range(3)]
        points = [tuple(v-a for v,a in zip(point,lo)) for point in transformed]
        triangles = [list(t.vertices) for t in obj.data.loop_triangles]
        name = obj.name
        with (OUT / (name + '.stl')).open('wb') as file:
            file.write(name.encode().ljust(80,b' '))
            file.write(struct.pack('<I',len(triangles)))
            for a,b,c in triangles:
                file.write(struct.pack('<12fH',0,0,0,*points[a],*points[b],*points[c],0))
        layout.append({'name':name,'vertices':points,'faces':triangles,
                       'volume_cm3':validate(obj)/1000})
    (HERE/'print_meshes.json').write_text(json.dumps(layout))

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# V6 plan coordinates, looking down with the front at y=0.
outline = chamfer([(33,52),(66,52),(66,3),(123,3),(123,55),(103,55),
                   (103,99),(122,99),(122,155),(21,155),(21,101),(33,101)],2.3)
cover = hollow_cap('01_Skyline_Hood', outline, CEILING, PANEL, WALL)
# Open from the underside in service, so the slit needs no bridge in print orientation.
boolean(cover,[solid_box('Cable relief',(119,119,-1),(124,143,9.0))],'DIFFERENCE')
raised_fins(cover,[(3,range(75,116,4),12,50),(52,range(39,63,4),12,50)])

tower_specs = [
    ('02_Tower', (34,111,65,145), 27, [40,45,50,55,60]),
    ('03_Slab', (75,106,109,139), 17, [81,86,91,96,101]),
    ('04_Pavilion', (82,10,113,42), 9, [89,94,99,104]),
]
towers = []
roof_pads = []
for name, (x,y,X,Y), height, flutes in tower_specs:
    shape = chamfer([(x,y),(X,y),(X,Y),(x,Y)],1.7)
    tower = hollow_cap(name,shape,height-1.12,1.12,1.02)
    # The underside stays open. Removable tape catches two horizontal corner pads.
    pads = [tape_pad(x+.75,y+5,1),tape_pad(X-.75,y+5,-1)]
    boolean(tower,pads,'UNION')
    raised_fins(tower,[(y,flutes,2,height-1.65)])
    roof_pads.append(shape)
    towers.append(tower)

check_footprint('Servo body and frame', (37,61,0),(95,99,33),inset(outline,WALL))
checks = []
specs = json.loads((ROOT/'work/roof_v6/验证记录/尺寸与配合检查_V6.json').read_text())['laser_data']
for spec in specs:
    name = spec['id']
    x,y,w,d,_ = spec['host_mm']
    vertices = [tuple(sum(a*b for a,b in zip(row,(*q,1))) for row in spec['matrix'])
                for q in product((-.5,44),(-8.5,8.5),(-5.5,5.5))]
    highest = max(q[2] for q in vertices)-DECK_HEIGHT
    check_footprint(name+' hardware',
                    [min(p[i] for p in vertices) for i in range(2)],
                    [max(p[i] for p in vertices) for i in range(2)]+[highest],
                    inset(outline,WALL))
    check_footprint(name+' mount foot',(x+1,y+1,0),(x+w-1,y+d-1,highest),inset(outline,WALL))
    checks.append({'mount':name,'nominal_hardware_height_mm':round(highest,2),
                   'overhead_mm':round(CEILING-highest,2)})
for shape in roof_pads:
    check_footprint('Tower seats inside flat roof',
                    (min(x for x,y in shape),min(y for x,y in shape),0),
                    (max(x for x,y in shape),max(y for x,y in shape),0),inset(outline,.6))

export_print_meshes([cover,*towers])
(HERE/'clearance.json').write_text(json.dumps(checks,indent=2))
(HERE/'plan.json').write_text(json.dumps({'outline':outline,'towers':tower_specs}))
for tower in towers:
    tower.location.z = CEILING+PANEL
bpy.ops.wm.save_as_mainfile(filepath=str(HERE/'city.blend'))
print(checks)
