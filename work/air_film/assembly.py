"""Animate the photographed flat-deck prototype using its V6 CAD assets."""
import json
from math import radians
from pathlib import Path
import sys
import struct

import bpy
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
WORK = ROOT / 'work'
OUT = ROOT / 'outputs' / 'Air_Elsewhere_Film'
OUT.mkdir(exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'BLENDER_WORKBENCH'
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.render.resolution_percentage = 67
scene.render.fps = 24
scene.frame_start, scene.frame_end = 1, 600
scene.display.render_aa = '5'
shade = scene.display.shading
shade.light = 'STUDIO'
shade.studiolight_rotate_z = 0.25
shade.color_type = 'OBJECT'
shade.show_shadows = True
shade.show_cavity = True
shade.cavity_type = 'BOTH'
shade.curvature_ridge_factor = 1.25
shade.curvature_valley_factor = .8
shade.show_specular_highlight = True
shade.show_object_outline = False
shade.background_type = 'WORLD'
scene.world = bpy.data.worlds.new('Studio')
scene.world.color = (.64, .69, .72)
scene.view_settings.view_transform = 'Standard'

black = (.095, .11, .13, 1)
dark = (.045, .055, .071, 1)
ash = (.16, .19, .22, 1)
acrylic = (.38, .72, .73, 1)
diffuse = (.82, .86, .87, 1)
silver = (.55, .68, .76, 1)
board = (.06, .25, .22, 1)
gold = (.71, .46, .18, 1)
base_dir = WORK / 'split_base'
parts_dir = WORK / 'roof_v6' / '验证记录' / '沿用零件'
rotor_data = json.loads((WORK / 'roof_v6' / 'render.json').read_text())
stage_collections = {}
for name in ('01 · Base', '02 · Electronics', '03 · Lighting floor', '04 · Mist reservoir',
             '05 · Mirror mechanism', '06 · Acrylic enclosure', '07 · Deck and actuator'):
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    stage_collections[len(stage_collections) + 1] = col


def units(coord):
    return Vector(coord) / 100


def place(obj, name, stage, color, offset):
    for collection in tuple(obj.users_collection):
        collection.objects.unlink(obj)
    stage_collections[stage].objects.link(obj)
    obj.name = name
    obj.color = color
    obj.location = units(offset)
    return obj


def mesh(name, data, stage, color, offset=(0, 0, 0)):
    vertices = data.get('vertices', data.get('v'))
    faces = data.get('faces', data.get('f'))
    geo = bpy.data.meshes.new(name)
    geo.from_pydata([units(v) for v in vertices], [], faces)
    geo.update()
    obj = bpy.data.objects.new(name, geo)
    return place(obj, name, stage, color, offset)


def stl(name, path, stage, color, offset=(0, 0, 0), raw_transform=None):
    bpy.ops.wm.stl_import(filepath=str(path), use_scene_unit=False)
    obj = bpy.context.object
    if raw_transform:
        obj.data.transform(raw_transform)
    obj.data.transform(Matrix.Scale(.01, 4))
    return place(obj, name, stage, color, offset)


def cube(name, size, center, stage, color):
    bpy.ops.mesh.primitive_cube_add(size=1)
    obj = bpy.context.object
    obj.data.transform(Matrix.Diagonal((*units(size), 1)))
    return place(obj, name, stage, color, center)


def pin(name, radius, depth, center, stage, color):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=radius / 100, depth=depth / 100)
    return place(bpy.context.object, name, stage, color, center)


def parent(parts, name, stage, displacement, end):
    pivot = bpy.data.objects.new(name, None)
    stage_collections[stage].objects.link(pivot)
    for part in parts:
        part.parent = pivot
    for frame, factor in ((1, 0), (28, 0), (109, 1), (163, 1), (end - 52, 1), (end, 0)):
        pivot.location = units(displacement) * factor
        pivot.keyframe_insert(data_path='location', frame=frame)
    return pivot


floors = json.loads((WORK / 'printable_floor' / 'meshes.json').read_text())
for index, delta in ((0, -51), (1, 51)):
    floor_data = floors[index]
    # The right half is printed upside down and its lap faces the left half.
    transform = ([200 - x0, y, 3 - z] for x0, y, z in floor_data['vertices']) if index else None
    if transform:
        floor_data = dict(floor_data, vertices=list(transform))
    floor = mesh('Bottom plate / ' + str(index + 1), floor_data, 1, ash, (0, 0, -3))
    base_file = base_dir / ('V6_base_left_96mm.stl' if index == 0 else 'V6_base_right_104mm.stl')
    case = stl('Split plinth / ' + str(index + 1), base_file, 1, black, (0 if index == 0 else 96, 0, 0))
    parent([floor, case], case.name + ' group', 1, (delta, 0, -33), 215)

led = [cube('8 × 8 LED matrix PCB', (68, 68, 2), (57, 49, 8), 2, dark)]
for i in range(8):
    for j in range(8):
        led.append(cube('LED package', (5.3, 5.3, 1.3), (27.25 + i * 8.5, 19.25 + j * 8.5, 9.65), 2, diffuse))
parent(led, 'LED matrix group', 2, (-62, -26, 27), 256)
ctrl = [cube('Dry bay breadboard', (58, 39, 6), (52, 111, 14), 2, diffuse),
        cube('Feather controller', (53, 23, 1.8), (57, 112, 18), 2, board),
        cube('USB connector', (7, 8, 3), (34, 112, 20), 2, silver),
        cube('Microcontroller package', (13, 13, 1.5), (58, 112, 19.7), 2, dark)]
for y in (102, 122):
    for x in range(41, 78, 4):
        ctrl.append(cube('Header', (2, 1.8, 3), (x, y, 20), 2, gold))
parent(ctrl, 'Feather and breadboard group', 2, (-49, 41, 44), 256)

# Published 95 × 131 vector revision, including its two edge reliefs.
import xml.etree.ElementTree as ET
import re
svg = ROOT / 'outputs' / 'V6_湿区高水盒' / 'V6_左侧磨砂板_95x131_双缺口_先试纸样.svg'
path = next(e.get('d') for e in ET.parse(svg).iter() if e.tag.endswith('path'))
xy = [float(n) for n in re.findall(r'-?\d+(?:\.\d+)?', path)]
pairs = list(zip(xy[::2], xy[1::2]))
if len(pairs) >= 8 and max(x for x, y in pairs) - min(x for x, y in pairs) == 95:
    min_x = min(x for x, y in pairs)
    min_y = min(y for x, y in pairs)
    pairs = [(x - min_x + 14, y - min_y + 14) for x, y in pairs]
else:
    pairs = [(14, 14), (109, 14), (109, 145), (14, 145)]
if sum(x*y2-x2*y for (x,y),(x2,y2) in zip(pairs,pairs[1:]+pairs[:1])) < 0:
    pairs.reverse()
count = len(pairs)
frost = mesh('Frosted acrylic diffuser', {
    'v': [(x, y, z) for z in (44.8, 47.8) for x, y in pairs],
    'f': [tuple(reversed(range(count))), tuple(range(count, count * 2))] +
         [(i, (i + 1) % count, (i + 1) % count + count, i + count) for i in range(count)]
}, 3, diffuse)
parent([frost], 'Diffuser group', 3, (-45, -3, 74), 300)
parent([cube('Right wet-bay platform', (75, 130, 3), (149, 80, 46.3), 3, dark)],
       'Wet-bay platform group', 3, (37, 7, 42), 300)

tank_files = ROOT / 'outputs' / 'V6_方形湿区水盒'
tank = stl('Rectangular mist reservoir', tank_files / 'V6_square_tank_70x76x110.stl',
           4, black, (113, 65, 47.8))
head = pin('Mist transducer (simplified)', 12, 5, (148, 91, 54), 4, silver)
lid = stl('Vented splash lid', tank_files / 'V6_wide_vent_lid.stl',
          4, ash, (113, 141, 160.2), Matrix.Rotation(radians(180), 4, 'X'))
parent([tank], 'Reservoir group', 4, (67, 15, 41), 340)
parent([head], 'Transducer group', 4, (67, 15, 96), 349)
parent([lid], 'Splash lid group', 4, (67, 15, 42), 372)

bridge = stl('Mirror bearing bridge', parts_dir / 'C05_mirror_support_bridge.stl', 5, ash,
             (10, 65, 56), Matrix.Rotation(radians(180), 4, 'X') @ Matrix.Translation((0, -30, -11.8)))
# Use an explicit rotation and translation matching the STL export bounds.
vs = [v.co.copy() * 100 for v in bridge.data.vertices]
if max(v.z for v in vs) > 5:
    bridge.data.transform(Matrix.Translation(units((0, 0, 4 - max(v.z for v in vs)))))
seat = mesh('Thrust bearing', rotor_data['original_seat'], 5, ash)
journal = mesh('Lower shaft socket', rotor_data['original_journal'], 5, ash)
parent([bridge, seat, journal], 'Bridge and bearing group', 5, (-66, -14, 37), 350)
shaft = mesh('Square shaft', rotor_data['C15_square_shaft_105'], 5, ash)
yoke = mesh('Slotted drive fork', rotor_data['C14_horn_drive_yoke'], 5, ash)
parent([shaft, yoke], 'Shaft and drive fork group', 5, (-36, 21, 64), 402)
for n, (z, angle) in enumerate(((100, 0), (128, 180), (156, 0)), 1):
    turn = Matrix.Translation((60, 80, 0)) @ Matrix.Rotation(radians(angle), 4, 'Z')
    rx = lambda value: Matrix.Rotation(radians(value), 4, 'X')
    front = stl(f'Mirror {n} front clamp', parts_dir / '03_square_shaft_clamp_front.stl', 5, black,
                raw_transform=turn @ Matrix.Translation((0, .2, z - 12)) @ rx(-90) @ Matrix.Translation((-15,-24,0)))
    back = stl(f'Mirror {n} rear clamp', parts_dir / '04_square_shaft_clamp_back.stl', 5, black,
               raw_transform=turn @ Matrix.Translation((0, -.2, z - 12)) @ rx(90) @ Matrix.Translation((-15,0,0)))
    tray = stl(f'Mirror {n} tray', parts_dir / '05_mirror_tray_50p8.stl', 5, dark,
               raw_transform=turn @ Matrix.Translation((0,15.2,z)) @ Matrix.Rotation(radians(180),4,'Z') @ rx(90) @ Matrix.Translation((-27.2,-27.2,0)))
    mirror = cube(f'Mirror {n} glass', (50.8, 2, 50.8), (60, 101.0 if angle == 0 else 59.0, z), 5, silver)
    # CAD fronts alternate. The clamps and tray stay on their CAD attachment planes.
    parent([front, back, tray, mirror], f'Mirror {n} group', 5,
           (-67 + 12*n, (37 if angle == 0 else -43), 36 + n * 10), 405 + n * 8)

# Clear panel outline edges keep the interior readable in the Workbench pass.
def pane(name, center, width, height, vertical_x, offset):
    x, y, z = center
    edges = []
    for side in (-1, 1):
        edges.append(cube(name + ' vertical edge', (1.35, 2.4, height) if vertical_x else (2.4, 1.35, height),
                          (x + side * width / 2, y, z) if vertical_x else (x, y + side * width / 2, z), 6, acrylic))
        edges.append(cube(name + ' horizontal edge', (width, 2.4, 1.35) if vertical_x else (2.4, width, 1.35),
                          (x, y, z + side * height / 2), 6, acrylic))
    return parent(edges, name, 6, offset, 481)

pane('Front acrylic', (100, 8.5, 117.8), 183.6, 135.6, True, (0, -58, 0))
pane('Back acrylic', (100, 151.5, 117.8), 183.6, 135.6, True, (0, 60, 7))
pane('Left acrylic', (6.5, 80, 117.8), 139.4, 135.6, False, (-74, 0, 8))
pane('Right acrylic', (193.5, 80, 117.8), 139.4, 135.6, False, (75, 0, 1))

roof = mesh('Flat roof deck', json.loads((WORK/'printable_roof'/'mesh.json').read_text()), 7, black, (0, 0, 186.6))
plain = WORK / 'plain_box'
deck = [roof]
for i, (x, y) in enumerate(((0, 0), (174, 0), (0, 134), (174, 134)), 1):
    deck.append(stl(f'Top acrylic clip {i}', plain / f'Q{i:02d}_lid_corner.stl', 7, ash, (x, y + 26, 186.6), Matrix.Rotation(radians(180), 4, 'X')))
parent(deck, 'Roof and corner clip group', 7, (0, 12, 75), 526)

servo = [mesh('MG90S clamp frame', rotor_data['C17_MG90S_captive_nut_frame'], 7, ash),
         cube('Servo casing (simplified)', (23, 12.2, 27), (67, 80, 209.1), 7, dark),
         cube('Servo mounting ears', (32, 12, 2), (67, 80, 201), 7, ash),
         cube('Servo label', (19, .7, 11), (67, 73.5, 212), 7, gold),
         cube('Double-arm horn', (29.5, 5.5, 2.1), (60, 80, 190), 7, diffuse)]
parent(servo, 'Actuator group', 7, (-65, -24, 121), 559)

for spec in json.loads((WORK/'roof_v6'/'验证记录'/'尺寸与配合检查_V6.json').read_text())['laser_data']:
    name = spec['id']
    x, y, *_ = spec['host_mm']
    bracket = stl(name + ' roof bracket', plain / f'{name}_flat_roof_module_holder.stl', 7, black, (x+1,y+1,189.6))
    module = mesh(name + ' light module', rotor_data[name + '_module'], 7, board)
    spread = {'L1':(-10, 38, 111), 'L2':(32, -18, 111), 'L3':(42, 31, 111)}
    parent([bracket, module], name + ' module group', 7, spread[name], 559)

cam_data = bpy.data.cameras.new('Orthographic assembly camera')
cam_data.type = 'ORTHO'
cam = bpy.data.objects.new('Orthographic assembly camera', cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
for frame, target, scale, offset in (
    (1, (1., .78, 1.12), 5.9, (4.6, -7.8, 3.8)),
    (28, (1., .78, 1.12), 5.9, (4.6, -7.8, 3.8)),
    (109, (1.01, .86, 1.62), 8.9, (4.1, -8.3, 3.8)),
    (414, (1.01, .86, 1.62), 8.9, (4.1, -8.3, 3.8)),
    (559, (1., .78, 1.12), 5.9, (4.6, -7.8, 3.8)),
    (600, (1., .78, 1.12), 5.9, (4.6, -7.8, 3.8)),
):
    cam.location = Vector(target) + Vector(offset)
    cam.rotation_euler = (-Vector(offset)).to_track_quat('-Z', 'Y').to_euler()
    cam_data.ortho_scale = scale
    cam_data.shift_x = -.15
    cam.keyframe_insert(data_path='location', frame=frame)
    cam.keyframe_insert(data_path='rotation_euler', frame=frame)
    cam_data.keyframe_insert(data_path='ortho_scale', frame=frame)

scene.render.image_settings.file_format = 'PNG'
scene.render.filepath = str(WORK / 'air_film' / 'frames' / 'frame_')
scene.frame_set(1)
scene['Model notes'] = 'Flat deck as photographed; acrylic edges and small electronic hardware are schematic.'
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'Air Elsewhere - Assembly.blend'))
if '--' in sys.argv and 'preview' in sys.argv[sys.argv.index('--') + 1:]:
    for frame in (124, 598):
        scene.frame_set(frame)
        scene.render.filepath = str(WORK / 'air_film' / f'check_{frame}.png')
        bpy.ops.render.render(write_still=True)

if '--' in sys.argv and 'export' in sys.argv[sys.argv.index('--') + 1:]:
    models = [obj for obj in scene.objects if obj.type == 'MESH']
    with (WORK/'air_film'/'geometry.bin').open('wb') as output:
        output.write(struct.pack('<II', len(models), scene.frame_end))
        for obj in models:
            obj.data.calc_loop_triangles()
            verts = obj.data.vertices
            faces = obj.data.loop_triangles
            group = next(i for i, coll in stage_collections.items() if obj in list(coll.objects))
            output.write(struct.pack('<IIIfff', len(verts),len(faces),group,*obj.color[:3]))
            for vertex in verts:
                output.write(struct.pack('<fff', *vertex.co))
            for tri in faces:
                output.write(struct.pack('<III', *tri.vertices))
        for frame in range(1, scene.frame_end + 1):
            scene.frame_set(frame)
            inverse = cam.matrix_world.inverted()
            output.write(struct.pack('<14f', *(value for row in list(inverse)[:3] for value in row),
                                     cam_data.ortho_scale, cam_data.shift_x))
            for obj in models:
                output.write(struct.pack('<3f', *obj.matrix_world.translation))
