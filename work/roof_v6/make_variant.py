from pathlib import Path

workspace = Path(__file__).resolve().parents[2]
source = (workspace / 'work/roof_v5/build_v5.py').read_text()
source = source.replace("THIS.parent.name=='roof_v5'", "THIS.parent.name=='roof_v6'")
source = source.replace('outputs/城市顶盖_V5_含三激光槽', 'outputs/V6_抽象方块顶盖')
source = source.replace("ROOT/'work/roof_v5'", "ROOT/'work/roof_v6'")
source = source.replace("OUT/'源文件/build_v5.py'", "OUT/'源文件/build_v6.py'")
source = source.replace("'version':'V5'", "'version':'V6'").replace('尺寸与配合检查_V5','尺寸与配合检查_V6')

# Keep the mounting geometry and every V5 tool/cable keep-out. Replace the visible masses.
start = source.index('# Hollow urban volumes')
end = source.index('# Three integral', start)
source = source[:start] + '''# Rectangular volumes only, grouped into uneven compositions with open gaps.
# x, y, width, depth, height. Heights are measured from the top deck.
city = [
 (8,11,61,22,7), (13,13,34,14,15), (17,19,11,12,29),
 (33,15,30,15,10), (46,21,17,18,24), (50,25,8,9,39),
 (6,33,28,28,6), (8,39,13,21,16), (12,42,8,11,38),
 (21,42,11,13,25), (8,52,17,12,9), (4,69,18,27,11),
 (7,73,9,17,27), (12,84,13,10,17), (11,91,19,26,8),
 (8,99,14,22,22), (4,117,24,14,12), (11,118,9,10,28),
 (13,131,26,13,9),
 (58,8,16,28,9), (62,13,13,19,24), (65,19,8,16,36),
 (73,2,15,6,33), (85,2,12,6,20), (95,3,19,5,12), (105,4,9,4,26),
 (137,9,52,19,8), (145,10,29,12,13), (159,14,27,21,26),
 (174,12,10,10,39), (180,29,10,12,14), (139,29,17,28,7),
 (145,34,13,22,15), (140,47,29,15,18), (152,51,11,10,59),
 (164,44,19,27,28), (177,51,14,19,9),
 (143,67,46,13,7), (163,71,19,20,34), (174,77,13,13,19),
 (140,83,19,36,11), (144,88,13,18,35), (150,103,20,11,19),
 (167,94,25,14,9), (177,97,10,11,26), (166,110,13,22,44),
 (140,119,50,28,8), (142,124,20,16,23), (170,125,15,15,13),
 (173,130,9,14,31), (151,140,32,9,12),
 (106,108,11,34,7), (109,111,10,15,24), (111,130,7,12,38),
 (68,102,29,5,11), (72,103,13,4,30), (96,103,11,4,22),
 (20,121,8,15,22),
 (61,106,11,12,9), (62,116,10,13,18), (63,131,8,11,12),
]

def vault_void(x, y, wi, di, bottom, shoulder, top):
    rings = []
    for w, d, z in [(wi, di, bottom), (wi, di, shoulder),
                    (1.4 if wi < di else wi, di if wi < di else 1.4, top)]:
        rings.extend((x + sx*w/2, y + sy*d/2, z)
                     for sx in [-1, 1] for sy in [-1, 1])
    return mf.Manifold.hull_points(np.array(rings))

def block_shells(specs, deck):
    outlines, voids = [], []
    for i, (x, y, w, d, h) in enumerate(specs):
        x += ((i * 7) % 13 - 6) * 0.017
        y += ((i * 5) % 17 - 8) * 0.012
        h += i * 0.0013
        wall = 1.35 + i * 0.0021
        interior_w, interior_d = w - 2*wall, d - 2*wall
        rise = min((min(interior_w, interior_d)-1.4)/2, h-wall-1)
        outlines.append(box(w, d, h+.03, x, y, deck-.03))
        voids.append(vault_void(x+w/2, y+d/2, interior_w, interior_d,
                                deck-.09, deck+h-wall-rise, deck+h-wall))
    return sub(U(outlines), voids)

citymass = block_shells(city, 189.6)
# Dense blocks can terminate close to the wire cover, but leave its full service lane clear.
citymass = sub(citymass, [box(17, 150, 100, 118.5, 11, 195.4),
                         box(124, 15, 100, 12.5, 144.5, 195.4),
                         box(74.8,42.8,80,28.6,58.6,189.58)])
roof = U([roof, citymass])

# Each removable lid is a different arrangement of blocks. The rear screw corridor is clear.
cap_blocks = {
    'L1': [(2,3,14,23,5), (4,7,13,16,10), (13,4,19,10,7), (19,6,10,13,14), (6,26,21,7,5)],
    'L2': [(2,3,35,10,5), (4,10,10,23,8), (6,13,8,14,16), (13,16,24,12,9), (23,19,9,13,15), (33,9,8,9,5)],
    'L3': [(3,3,34,10,5), (6,12,13,20,6), (7,14,10,14,10), (15,10,20,14,12), (25,12,9,8,16), (19,23,11,10,6)],
}
''' + source[end:]
source = source.replace("roof=U([roof,host]);case_boxes.append((name,x,y,w,d,height))", """# Keep the whole installation well empty even where a facade touches its outer wall.
 protected = box(w-1.3, d-1.3, height+.4, x+.65, y+.65, 189.6)
 roof = sub(roof, [protected])
 roof=U([roof,host]);case_boxes.append((name,x,y,w,d,height))""")
start = source.index(' # A shallow roof sculpture')
end = source.index(" add(code,cap", start)
source = source[:start] + ''' # The removable element reads as part of the same cubic composition.
 cap = U([cap, block_shells(cap_blocks[name], 1.6)])
 code='C06_'+name+'_service_cap';laser_capcodes.append(code)
''' + source[end:]
start = source.index('for sp in [(4,4,39')
end = source.index("add('C03_service_hat", start)
source = source[:start] + '''servo_cap_blocks = [(2,3,50,11,5), (5,4,14,23,12), (8,6,9,13,21),
                   (17,10,22,13,9), (26,15,11,12,15), (36,5,34,13,7),
                   (42,7,12,8,13), (31,23,29,12,7), (48,25,9,9,16)]
hat = U([hat, block_shells(servo_cap_blocks, 1.6)])
''' + source[end:]
source = source.replace('一体错落城市：三斜槽、M3限位、连通线槽、舵机固定','抽象方块顶盖，含三斜槽、M3限位、线槽和舵机固定')
source = source.replace('舵机维修楼连体退台顶帽','舵机方块检修盖').replace('激光楼可拆黑顶帽','激光仓方块检修盖')
# Treat the generated file as the source of record after writing it.
(workspace / 'work/roof_v6/build_v6.py').write_text(source)
