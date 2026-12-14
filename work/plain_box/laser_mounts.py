from itertools import combinations, product
import json
import math

import manifold3d as mf
import numpy as np


def create_laser_mounts(root, roof_height, servo_frame, corners, rotor):
    """Port the tested sloped cradles to short standalone brackets."""
    data_path = root/'work/roof_v6/验证记录/尺寸与配合检查_V6.json'
    data = json.loads(data_path.read_text())['laser_data']

    def box(lo, hi):
        return mf.Manifold.cube(np.subtract(hi,lo)).translate(lo)

    def cyl(diameter, length, loc=(0,0,0), axis='z', sides=64):
        shape = mf.Manifold.cylinder(length, diameter/2, circular_segments=sides)
        if axis == 'x':
            shape = shape.rotate((0,90,0))
        if axis == 'y':
            shape = shape.rotate((-90,0,0))
        return shape.translate(loc)

    def union(parts):
        return mf.Manifold.batch_boolean(parts,mf.OpType.Add)

    def cut(part,holes):
        return mf.Manifold.batch_boolean([part,*holes],mf.OpType.Subtract)

    def overlap(a,b):
        return abs((a^b).volume())

    roof_mounts = []
    lid_holes = []
    drawing = []
    gauges = []
    moving_rotor = [rotor.translate((-60,-80,0)).rotate((0,0,float(a))).translate((60,80,0))
                    for a in np.linspace(-20,20,41)]
    for spec in data:
        name = spec['id']
        x,y,w,d,_ = spec['host_mm']
        matrix = np.array(spec['matrix'])
        trans = lambda m: m.transform(matrix)
        side = spec['clamp_m3']['side_sign']
        low = union([box((-2,-11,-7.5),(12,11,6)),box((10,-10.5,-7.5),(37,10.5,0))])
        positive = np.asarray(trans(low).to_mesh64().vert_properties)[:,:3]
        down = positive.copy()
        down[:,2] = roof_height-.02
        cradle = mf.Manifold.hull_points(np.concatenate([positive,down]))
        cradle = cradle ^ box((0,0,roof_height-.02),(200,160,290))
        opening = [box((10.8,-8.7,-5.8),(44.8,8.7,9.2)),
                   box((-2.1,-8.7,-5.8),(37.1,8.7,-3.1)),cyl(6.4,11.05,(-.05,0,0),'x')]
        opening += [cyl(3.4,11.2,(8,0 if side==1 else -11.2,0),'y'),
                    cyl(5.8*2/math.sqrt(3),2.9,(8,8.2 if side==1 else -11.1,0),'y',6)]
        opening = [trans(hole) for hole in opening]
        tool = trans(cyl(7,73,(8,11.05 if side==1 else -84.05,0),'y'))
        bore = trans(cyl(3.6,38,(-30,0,0),'x')).translate(.1*matrix[:,2])
        board = union([box((6,-8.5,-5.5),(35,8.5,-3.1)),box((10.9,-8.5,-3.1),(35,8.5,5.5))])
        hardware = trans(union([board,cyl(6,10,axis='x'),box((33,-4.2,-4.5),(44,4.2,3.5))]))
        body = cradle
        cradle = cut(body,[*opening,tool,bore])

        # Find two accessible flanges inside the former housing footprint. The mount
        # rests on the acrylic deck, with both fasteners clear of the moving mirror stack.
        options = []
        for u,v in product(np.arange(x+5,x+w-4,2.0),np.arange(y+5,y+d-4,2.0)):
            approach = cyl(7,60,(float(u),float(v),roof_height+2.4))
            screw = cyl(3,10,(float(u),float(v),roof_height-7.6))
            if max(overlap(approach, part) for part in [cradle,servo_frame,hardware]) > .01:
                continue
            if overlap(screw,tool)>.01 or overlap(approach,tool)>.01:
                continue
            if any(overlap(screw,moving)>.005 for moving in moving_rotor[::5]):
                continue
            if any(overlap(screw,corner)>.005 for corner in corners):
                continue
            options.append((float(u),float(v)))
        assert options,name
        screws = max(combinations(options,2),key=lambda pair: math.dist(*pair))
        assert math.dist(*screws)>=14

        # Keep only a flat 2.4 mm foot. The old tall enclosure and cap can be omitted.
        # Two finger-sized cutouts give access to the module and side clamp.
        base = box((x+1,y+1,roof_height),(x+w-1,y+d-1,roof_height+2.4))
        origin = np.array(spec['lens_mm']); direction = np.array(spec['forward'])
        center = origin + direction * ((roof_height-1.5-origin[2])/direction[2])
        beam_aperture = cyl(6.4,7,(float(center[0]),float(center[1]),roof_height-3.3))
        screw_holes = [cyl(3.4,7,(u,v,roof_height-3.3)) for u,v in screws]
        bracket = cut(union([base,body]),[*opening,tool,bore,beam_aperture,*screw_holes])
        bracket = bracket ^ box((0,0,roof_height),(200,160,290))
        assert bracket.status() == mf.Error.NoError, name
        assert overlap(bracket,servo_frame)<.02
        assert all(overlap(bracket,solid)<.02 for _,solid in roof_mounts)
        assert overlap(bracket,hardware)<.02,(name,'PCB fit',overlap(bracket,hardware))
        # Test the real slip-in direction with the installed foot in place.
        rear=np.array(spec['rear_axis'])
        for offset in np.linspace(0,45,46):
            moved=hardware.translate(tuple(rear*float(offset)))
            assert overlap(bracket,moved)<.05,(name,'insertion',offset,overlap(bracket,moved))
        gauge=trans(cyl(3,15,(-15,0,0),'x'))
        assert overlap(gauge,bracket)<.02,(name,'light passage')
        gauges.append((name,gauge))
        roof_mounts.append((f'{name}_flat_roof_module_holder',bracket))
        lid_holes.extend([beam_aperture,*screw_holes])
        drawing.append((name,(float(center[0]),float(center[1])),screws))
    return roof_mounts,lid_holes,drawing,gauges
