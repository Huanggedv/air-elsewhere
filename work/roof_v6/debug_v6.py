from pathlib import Path
import json,math,shutil,itertools
import numpy as np,trimesh,manifold3d as mf
THIS=Path(__file__).resolve();ROOT=THIS.parents[2] if THIS.parent.name=='roof_v6' else None
OUT=ROOT/'outputs/V6_抽象方块顶盖' if ROOT else THIS.parent.parent
WORK=ROOT/'work/roof_v6' if ROOT else THIS.parent/'generated_checks'
REF=ROOT/'outputs/小型版_200x160_V4/STL' if ROOT else THIS.parent/'reference_parts'
OLD=ROOT/'outputs/光雾装置_两盘合并_V2/STL' if ROOT else THIS.parent/'reference_parts'
for p in [WORK,OUT/'STL',OUT/'源文件']:p.mkdir(parents=True,exist_ok=True)
def box(w,d,h,x=0,y=0,z=0):return mf.Manifold.cube((w,d,h)).translate((x,y,z))
def cyl(d,h,x=0,y=0,z=0,n=64):return mf.Manifold.cylinder(h,d/2,circular_segments=n).translate((x,y,z))
def U(a):return mf.Manifold.batch_boolean(list(a),mf.OpType.Add)
def sub(a,b):return mf.Manifold.batch_boolean([a,*b],mf.OpType.Subtract)
def hexz(af,h,x=0,y=0,z=0):return cyl(af*2/math.sqrt(3),h,x,y,z,n=6)
def cy(d,h,x=0,y=0,z=0):return cyl(d,h).rotate((-90,0,0)).translate((x,y,z))
def hexy(af,h,x=0,y=0,z=0):return hexz(af,h).rotate((-90,0,0)).translate((x,y,z))
def cx(d,h,x=0):return cyl(d,h).rotate((0,90,0)).translate((x,0,0))
def roundplate(w,d,h,r=4,x=0,y=0,z=0):return U([box(w-2*r,d,h,x+r,y,z),box(w,d-2*r,h,x,y+r,z),*[cyl(2*r,h,x+xx,y+yy,z) for xx in [r,w-r] for yy in [r,d-r]]])
def slot(d,length,h,x,y,z):return U([cyl(d,h,x-length/2,y,z),cyl(d,h,x+length/2,y,z),box(length,d,h,x-length/2,y-d/2,z)])
def slots(z,h):return [box(184.4,3.4,h,7.8,6.8,z),box(184.4,3.4,h,7.8,149.8,z),box(3.4,140.4,h,4.8,9.8,z),box(3.4,140.4,h,191.8,9.8,z)]
def matmesh(m):
 a=m.simplify(.00002).to_mesh64();return trimesh.Trimesh(np.round(np.array(a.vert_properties)[:,:3],5),np.array(a.tri_verts),process=True)
def fromstl(path):
 t=trimesh.load_mesh(path);return mf.Manifold(mf.Mesh(np.array(t.vertices,dtype=np.float32),np.array(t.faces,dtype=np.uint32)))
parts={};nat={};meshes={};assembly=[]
def add(code,m,desc,qty=1,rot=(0,0,0),assembly_m=None):
 assert m.status()==mf.Error.NoError,(code,m.status());nat[code]=m
 
 if sum(a.volume()>1e-4 for a in m.decompose())>1:print('disconnected',code,[(a.volume(),matmesh(a).bounds.tolist()) for a in m.decompose()],flush=True)
 t=matmesh(m.rotate(rot));t.vertices-=t.bounds[0];t.update_faces(t.nondegenerate_faces(height=1e-9));t.update_faces(t.unique_faces());t.remove_unreferenced_vertices()
 if not t.is_watertight:
    counts = np.bincount(t.edges_unique_inverse)
    print(code, t.vertices[t.edges_unique[counts!=2]], counts[counts!=2])
 assert t.is_watertight and t.is_winding_consistent and sum(a.volume>1e-4 for a in t.split(only_watertight=False))==1 and t.volume>0,(code,'mesh',t.is_watertight,t.is_winding_consistent,len(t.split(only_watertight=False)),len(m.decompose()))
 t.export(OUT/'STL'/(code+'.stl'));meshes[code]=t;parts[code]={'name':desc,'qty':qty,'print_bbox_mm':t.extents.round(5).tolist(),'rotation_deg':rot,'watertight':True}
 if assembly_m is not None:assembly.append((code,assembly_m))
# Reuse the base and tested bridge exactly; do not force users to reprint the base.
for c,desc,qty in [('C01_base_open_floor','沿用V4底座',1),('C04_floor_retaining_foot','沿用V4底脚',4),('C05_mirror_support_bridge','沿用V4承重桥',1)]:
 shutil.copy2(REF/(c+'.stl'),OUT/'STL'/(c+'.stl'));meshes[c]=trimesh.load_mesh(REF/(c+'.stl'));parts[c]={'name':desc,'qty':qty,'print_bbox_mm':meshes[c].extents.tolist(),'unchanged_from_v4':True}
# Roof interfaces stay unchanged. Larger internal output opening clears the horn/yoke.
upper=sub(roundplate(200,160,8,z=180),[box(172,132,8.2,14,14,179.9),*slots(179.9,6.3)])
roof=U([upper,roundplate(200,160,1.6,z=188)])
servo_mount=[(x,y) for x in [42,90] for y in [66,94]]
roof=U([roof,*[cyl(10,5.6,x,y,184) for x,y in servo_mount]])
roof=sub(roof,[U([cyl(36,10,60,80,179.8),box(24,14,10,54,73,179.8)]),*[slot(3.4,4,7,x,y,183.9) for x,y in servo_mount]])
for x,y in servo_mount:
 roof=sub(roof,[U([hexz(5.8,2.8,x-2,y,183.9),hexz(5.8,2.8,x+2,y,183.9),box(4,5.8,2.8,x-2,y-2.9,183.9)])])
# The ear-clamp nuts sit below the old frame; all four need real ceiling relief.
ear_clamp_xy=[(x,y) for x in [50.5,81.5] for y in [69,91]]
# The new frame captures these four nuts above the roof, not underneath it.
service=box(76,44,36.4,28,58,189.6)-box(71.2,39.2,36.6,30.4,60.4,189.5)
# M3 service-cap hold-down at the NE corner, clear of the servo frame.
service=U([service,box(8,8,8,94,92,218)])
service=sub(service,[cyl(3.4,9,98,96,217.9),hexz(5.8,2.9,98,96,223.2),box(4,10,6,101,86,191)])
roof=U([roof,service])
# Rectangular volumes only, grouped into uneven compositions with open gaps.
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
 (24,107,4,15,31), (20,120,8,16,22),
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
# Three integral inclined PCB cradles. Local x points toward the rear connector.
laser_specs=[('L1',[48.,118.,199.],2,46.),('L2',[87.,36.,193.],1,42.),('L3',[85.,122.,193.],0,52.)]
laser_data=[];laser_capcodes=[];lens_bores=[];laser_envelopes=[];local_clamps=[];wire_branches=[];case_boxes=[]
# One side M3 clamp per brass barrel; its coaxial side tool port stays accessible.
for name,p,mi,hosth in laser_specs:
 p=np.array(p);sgn=[1,-1,1][mi];target=np.array([54. if name=='L1' else 60.,80.+sgn*21.25,[100.,128.,156.][mi]])
 f=(target-p)/np.linalg.norm(target-p);a=-f;b=np.cross([0.,0.,1.],a);b/=np.linalg.norm(b);c=np.cross(a,b);T=np.column_stack([a,b,c,p])
 tr=lambda m:m.transform(T)
 # An open PCB slot and a split nose seat: no hidden closed tunnel for support residue.
 lower=U([box(14,22,13.5,-2,-11,-7.5),box(27,21,7.5,10,-10.5,-7.5)])
 sign=-1 if name=='L2' else 1
 cuts=[box(34,17.4,15,10.8,-8.7,-5.8),box(39.2,17.4,2.7,-2.1,-8.7,-5.8),cx(6.4,11.05,-.05)]
 # Align a horizontal M3 set screw with the metal barrel, not the lens.
 screw_hole=cy(3.4,11.2,8,0,0) if sign==1 else cy(3.4,11.2,8,-11.2,0)
 nut_pocket=hexy(5.8,2.9,8,8.2,0) if sign==1 else hexy(5.8,2.9,8,-11.1,0)
 cuts.extend([screw_hole,nut_pocket])
 v=matmesh(tr(lower)).vertices;down=v.copy();down[:,2]=189.45
 fixture=sub(mf.Manifold.hull_points(np.vstack([v,down])),[tr(q) for q in cuts])
 fixture=fixture ^ box(200,160,100,0,0,189.45)
 # Conservative connected module envelope, including pins and fitted Dupont plug.
 board=tr(U([box(29,17.0,2.4,6,-8.5,-5.5),box(24.1,17,8.6,10.9,-8.5,-3.1)]));barrel=tr(cx(6,10));plug=tr(box(11,8.4,8,33,-4.2,-4.5))
 envelope=U([board,barrel,plug]);laser_envelopes.append((name,envelope))
 # Include the connector and entire integrated support in the well envelope.
 vv=np.vstack([matmesh(envelope).vertices,matmesh(fixture).vertices]);mn=vv.min(0);mx=vv.max(0)
 lo=np.floor(mn[:2]-3.0);hi=np.ceil(mx[:2]+3.0)
 for j in [0,1]:
  if a[j]>0:hi[j]+=2
  else:lo[j]-=2
 w,d=hi-lo;x,y=lo
 assert x>=1 and y>=1 and hi[0]<=199 and hi[1]<=149,(name,lo,hi)
 # Hollow full-height housing, open at top, with a black front shoulder and beam hole.
 height=max(hosth,float(mx[2]-189.6+4));ztop=189.6+height
 host=box(w,d,height+.02,x,y,189.58)-box(w-2.4,d-2.4,height+.2,x+1.2,y+1.2,189.5)
 # One nut post retains the maintenance cap. Locate farthest unobstructed corner.
 cand=[]
 for xx,yy in [(x+5,y+5),(x+w-5,y+5),(x+5,y+d-5),(x+w-5,y+d-5)]:
  post=box(8,8,7,xx-4,yy-4,ztop-7)
  if abs((post^envelope).volume())<.001 and abs((post^fixture).volume())<.001:cand.append((xx,yy,post))
 assert cand,(name,'no cap screw space');xx,yy,post=cand[-1]
 host=U([host,post]);host=sub(host,[cyl(3.4,7.2,xx,yy,ztop-7.1),hexz(5.8,2.9,xx,yy,ztop-2.8)])
 # Beam hole follows the same optical axis all the way through the opaque plate.
 bore=tr(cx(3.6,38,-30)).translate(tuple(.1*c));lens_bores.append(bore)
 tool=tr(cy(7,70,8,11.05,0)) if sign==1 else tr(cy(7,70,8,-81.05,0))
 host=sub(U([host,fixture]),[bore,tool])
 local_clamps.append((name,tool))
 # Keep the whole installation well empty even where a facade touches its outer wall.
 protected = box(w-1.3, d-1.3, height+.4, x+.65, y+.65, 189.6)
 roof = sub(roof, [protected])
 roof=U([roof,host]);case_boxes.append((name,x,y,w,d,height))
 # Removable black lid: one M3, locating rim, and an asymmetrical hollow setback.
 cap=U([box(w,d,1.6),box(w-3.6,d-3.6,2.0,1.8,1.8,-2)-box(w-6.0,d-6.0,2.2,3,3,-2.1)])
 cap=sub(cap,[box(8.6,8.6,2.1,xx-x-4.3,yy-y-4.3,-2.01),cyl(3.4,2,xx-x,yy-y,-.1)])
 # The removable element reads as part of the same cubic composition.
 cap = U([cap, block_shells(cap_blocks[name], 1.6)])
 code='C06_'+name+'_service_cap';laser_capcodes.append(code)
 add(code,cap,name+' 激光仓方块检修盖；一颗M3×10',assembly_m=cap.translate((x,y,ztop)))
 # From each well a 10x6 opening leads directly into an open wiring trough.
 if name=='L2':
  by=y+d*.48;start=(x+w-1,by);end=(122,by)
  port=box(5,10,6,x+w-2,by-5,189.6);branch=box(max(.1,122-(x+w)+1),10,6,x+w-1,by-5,189.6)
 else:
  bx=min(x+w-7,max(x+7,p[0]));start=(bx,y+d-1);end=(bx,148)
  port=box(10,5,6,bx-5,y+d-2,189.6);branch=box(10,max(.1,148-(y+d)+1),6,bx-5,y+d-1,189.6)
 wire_branches.append((name,start,end,port,branch))
 laser_data.append({'id':name,'lens_mm':p.tolist(),'target_mm':target.tolist(),'forward':f.tolist(),'rear_axis':a.tolist(),'matrix':T.tolist(),'host_mm':[x,y,w,d,height],'host_top_z':ztop,'cap_screw_xy':[xx,yy],'barrel_nominal_d_mm':6,'barrel_seat_d_mm':6.4,'pcb_groove_mm':[29,17.4,11],'plug_envelope_mm':[11,8.4,8],'beam_hole_mm':3.6,'clamp_m3':{'axial_x':8,'side_sign':sign,'length_mm':10,'tool_port_d_mm':7},'cap_code':code})
# Integral L-shaped top wiring trunk and branches. Inner passage is >=10x6mm.
trunk_outer=U([box(14,148,6,120,12,189.6),box(120,14,6,14,146,189.6)])
trunk_inner=U([box(10,148.1,6.2,122,13.9,189.6),box(119,10,6.2,13.9,148,189.6)])
branch_outer=[];branch_inner=[]
for name,start,end,port,inner in wire_branches:
 t=matmesh(inner);mn=t.bounds[0];size=t.extents
 if size[0]>=size[1]:o=box(size[0]+2,14,6,mn[0]-1,mn[1]-2,189.6)
 else:o=box(14,size[1]+2,6,mn[0]-2,mn[1]-1,189.6)
 branch_outer.append(o);branch_inner.extend([inner,port])
# Servo branch enters through its right wall. No wire is fed through the rotating shaft.
branch_outer.append(box(19,14,6,103,84,189.6));branch_inner.append(box(22,10,6.2,101,86,189.6))
# Rear exit 10x6 from trunk to the vertical exterior channel.
rear_exit=box(10,5,6.2,122,157,189.6)
roof=U([roof,trunk_outer,*branch_outer]);roof=sub(roof,[trunk_inner,*branch_inner,rear_exit,*lens_bores])
# Top cable-channel fastener and cover fastener bosses. M3 pockets load from above/front.
roof=U([roof,box(10,7,12,135,153,188)])
roof=sub(roof,[cy(3.4,7.2,140,152.9,194),hexy(5.8,2.9,140,152.9,194)])
# Cable cover is one removable L with branch fingers. It retains trunk wires, not modules.
cover_outline=U([box(14,148,1.6,120,12,195.6),box(120,14,1.6,14,146,195.6),*[box(*(matmesh(o).extents[:2]),1.6,*matmesh(o).bounds[0][:2],195.6) for o in branch_outer]])
cover_outline=sub(cover_outline,[box(w+.4,d+.4,4,x-.2,y-.2,195.4) for _,x,y,w,d,_ in case_boxes]+[box(76.4,44.4,4,27.8,57.8,195.4)])
# The full-height street around the removable lid prevents trapped undercuts.
roof=sub(roof,[cover_outline.slice(196).offset(.16).extrude(100).translate((0,0,195.4))])
# Screw tabs clear host walls. Two M3s hold the cable lid, plus a locating edge.
for xx,yy in [(127,17),(20,153)]:
 roof=U([roof,box(7,7,6,xx-3.5,yy-3.5,189.6)])
 roof=sub(roof,[cyl(3.4,6.2,xx,yy,189.5),hexz(5.8,2.9,xx,yy,192.8)])
 cover_outline=sub(cover_outline,[cyl(3.4,2,xx,yy,195.5)])
# No cap hides a module installation opening: cable lid stays below the tall well tops.
add('C10_top_wire_cover',cover_outline,'顶部一体L形线槽盖；两颗M3×6',assembly_m=cover_outline)
# New service cap keeps the original outer fit and adds a linked, hollow stepped crown.
hat=U([box(76,44,1.6),box(70.8,38.8,1.82,2.6,2.6,-1.8)-box(67.6,35.6,1.9,4.2,4.2,-1.81)])
hat=sub(hat,[box(8.6,8.6,2,65.7,33.7,-1.9),cyl(3.4,2,70,38,-.1)])
servo_cap_blocks = [(2,3,50,11,5), (5,4,14,23,12), (8,6,9,13,21),
                   (17,10,22,13,9), (26,15,11,12,15), (36,5,34,13,7),
                   (42,7,12,8,13), (31,23,29,12,7), (48,25,9,9,16)]
hat = U([hat, block_shells(servo_cap_blocks, 1.6)])
add('C03_service_hat_V5',hat,'舵机方块检修盖；一颗M3×10',assembly_m=hat.translate((28,58,226)))
# Rear U channel, 170mm tall. Existing V4 rear opening supplies the lower clamp location.
channel=U([box(14,1.6,170),box(1.6,10,170),box(1.6,10,170,12.4),box(10,10,14,14,0,0),box(10,10,14,14,0,158)])
channel=sub(channel,[box(6,2,12,6,-.1,0),box(10,2,7,2,-.1,159.6),cy(3.4,10.2,20,-.1,6),cy(3.4,10.2,20,-.1,165)])
add('C11_rear_wire_channel',channel,'背侧线槽，穿现有孔夹紧；不钻透明板',rot=(90,0,0),assembly_m=channel.translate((120,160,29)))
backcover=U([box(14,1.6,170,0,10,0),box(10,1.6,14,14,10,0),box(10,1.6,14,14,10,158)])
backcover=sub(backcover,[cy(3.4,2,20,9.9,6),cy(3.4,2,20,9.9,165)])
add('C12_rear_wire_cover',backcover,'背侧线槽盖；上下安装螺丝同时固定盖子',rot=(90,0,0),assembly_m=backcover.translate((120,160,29)))
anchor=sub(box(26,4,18),[cy(3.4,4.2,18,-.1,9),hexy(5.8,2.9,18,-.1,9),box(6,4.2,10,4,-.1,4)])
add('C13_rear_port_anchor',anchor,'底座背面孔内夹板；V4底座不用重打',rot=(90,0,0),assembly_m=anchor.translate((122,154.4,26)))
# Optional small coupon uses the exact last laser cradle and beam bore, not a decorative proxy.
fb=matmesh(fixture).bounds
trial=sub(U([fixture,box(float(fb[1,0]-fb[0,0]+4),float(fb[1,1]-fb[0,1]+4),1.6,float(fb[0,0]-2),float(fb[0,1]-2),188)]),[bore])
add('K16_laser_fit_coupon',trial,'可选：与顶盖同形激光斜槽试配小样')
# Final low-load drive uses the supplied double-arm horn; no guessed printable spline.
# Its open fork transfers torque while the lower journal supports mirror weight.
yoke=U([box(16,16,13,-8,-8,169),roundplate(34,12,9,r=3,x=-17,y=-6,z=180),roundplate(16,16,7,r=2,x=-8,y=-8,z=182)])
yoke=sub(yoke,[box(8.4,8.4,11.1,-4.2,-4.2,168.9),cyl(12,7.2,0,0,181.9),box(34.2,7.4,7.2,-17.1,-3.7,181.9),cy(3.4,4,0,4.1,174.5),hexy(5.8,2.9,0,5.2,174.5)])
add('C14_horn_drive_yoke',yoke,'原配双臂舵盘驱动叉；M3锁方轴；原配舵盘侧隙可用薄垫调节',rot=(180,0,0),assembly_m=yoke.translate((60,80,0)))
shaft=box(8,8,105,-4,-4,75)
add('C15_square_shaft_105',shaft,'105mm最终名义方轴；保留8×8；横打',rot=(0,90,0),assembly_m=shaft.translate((60,80,0)))
# Add exact unchanged tested MG90S mounting accessories to an explicitly optional set.
for code,qty,desc in [('01_MG90S_ear_support_frame',1,'原测试安装框，已有则不重打'),('02_MG90S_ear_clamp_bar',2,'原测试耳压条，已有则不重打')]:
 shutil.copy2(OLD/(code+'.stl'),OUT/'STL'/(code+'.stl'));meshes[code]=trimesh.load_mesh(OLD/(code+'.stl'));parts[code]={'name':desc,'qty':qty,'reused_test_part':True,'print_bbox_mm':meshes[code].extents.tolist()}
roof=sub(roof,[tool^citymass for _,tool in local_clamps])
add('C02_city_roof_V5',roof,'抽象方块顶盖，含三斜槽、M3限位、线槽和舵机固定',assembly_m=roof)
# Same outline and mounting pitch as the tested frame; four nuts now load from above.
newframe=fromstl(OLD/'01_MG90S_ear_support_frame.stl').translate((-28,-18,0))
newframe=U([newframe,newframe.translate((0,0,2))])
fcuts=[]
for x in [-15.5,15.5]:
 for y in [-11,11]:
  fcuts.append(hexz(5.8,2.8,x,y,1.4))
  fcuts.append(box(6.8,7.1,2.8,x-3.4,11 if y>0 else -18.1,1.4))
newframe=sub(newframe,fcuts)
add('C17_MG90S_captive_nut_frame',newframe,'舵机侧装隐藏螺母框，6mm厚；耳压条沿用',assembly_m=newframe.translate((66,80,189.6)))
parts.pop('01_MG90S_ear_support_frame',None);meshes.pop('01_MG90S_ear_support_frame',None)
# All previously required mirror/journal pieces remain available as an optional refill set.
for code,qty in [('03_square_shaft_clamp_front',3),('04_square_shaft_clamp_back',3),('05_mirror_tray_50p8',3),('07_journal_square_socket',1),('08_plain_thrust_seat',1)]:
 shutil.copy2(OLD/(code+'.stl'),OUT/'STL'/(code+'.stl'));meshes[code]=trimesh.load_mesh(OLD/(code+'.stl'));parts[code]={'name':'沿用原测试件，按缺少数量补打','qty':qty,'reused_test_part':True,'print_bbox_mm':meshes[code].extents.tolist()}
# Nominal fitting checks on all removable parts and the unchanged clear-pane slots.
panels=[box(184,3,136,8,7,50),box(184,3,136,8,150,50),box(3,140,136,5,10,50),box(3,140,136,192,10,50)]
checks={}
for c,m in assembly:
 if c=='C02_city_roof_V5':continue
 if c in ['C14_horn_drive_yoke','C15_square_shaft_99']:continue
 vol=abs((m^roof).volume());checks[c+'_roof_intersection_mm3']=vol
 assert vol<.015,(c,'roof collision',vol,matmesh(m^roof).bounds.tolist(),case_boxes)
for p in panels:assert abs((p^roof).volume())<.01,'pane collision'
for name,en in laser_envelopes:
 # Envelope deliberately includes space below the barrel; exclude its mounting contact.
 laser=next(d for d in laser_data if d['id']==name)
 # The conservative 11mm box may contact cradle floor by design; verify access/host cap above.
 cap=next(a for c,a in assembly if c==laser['cap_code'])
 assert abs((cap^en).volume())<.01,(name,'laser cap collision')
# Confirm module placement, straight insertion along each laser axis and tool access.
for data,(name,en) in zip(laser_data,laser_envelopes):
 a=np.array(data['rear_axis']);mm=np.array(data['matrix']);sign=data['clamp_m3']['side_sign']
 assert abs((en^roof).volume())<.02,(name,'module envelope intersects roof',abs((en^roof).volume()))
 for offset in np.linspace(0,80,41):
  moved=en.translate(tuple(a*float(offset)))
  assert abs((moved^roof).volume())<.02,(name,'module insertion blocked',offset,abs((moved^roof).volume()),matmesh(moved^roof).bounds.tolist())
 # 3mm-diameter key clearance from the side port to the socket-head screw.
 tool=(cy(3,70,8,11.1,0) if sign==1 else cy(3,70,8,-81.1,0)).transform(mm)
 assert abs((tool^roof).volume())<.02,(name,'Allen-key approach blocked',abs((tool^roof).volume()),matmesh(tool^roof).bounds.tolist())
 beam=cx(3,30,-30).transform(mm)
 assert abs((beam^roof).volume())<.02,(name,'3mm optical gauge blocked')
# Recover printed mirror assemblies to check shaft travel and drive fork clearances.
def original(code,shift,rotx):
 t=trimesh.load_mesh(OLD/(code+'.stl'));t.vertices-=shift
 if rotx:t.apply_transform(trimesh.transformations.rotation_matrix(math.radians(rotx),[1,0,0]))
 return mf.Manifold(mf.Mesh(np.array(t.vertices,dtype=np.float32),np.array(t.faces,dtype=np.uint32)))
f=original('03_square_shaft_clamp_front',[15,24,0],-90);b=original('04_square_shaft_clamp_back',[15,0,0],90);t=original('05_mirror_tray_50p8',[27.2,27.2,0],0)
rotors=[]
for z,az in [(100,0),(128,180),(156,0)]:
 r=U([f.translate((0,.2,z-12)),b.translate((0,-.2,z-12)),t.rotate((90,0,180)).translate((0,15.2,z))]).rotate((0,0,az)).translate((60,80,0));rotors.append(r)
frame_actual=newframe.translate((66,80,189.6))
assert abs((frame_actual^roof).volume())<.01,'servo frame interferes with roof'
ear_nuts=U([hexz(5.8,2.4,x,y,191.0) for x,y in ear_clamp_xy])
assert abs((ear_nuts^roof).volume())<.01,'ear clamp nuts have no clearance below frame'
ear_screws=U([cyl(3.4,10,x,y,190.8) for x,y in ear_clamp_xy])
assembly.append(('original_MG90S_frame',frame_actual))
journal=original('07_journal_square_socket',[8,8,24],180).translate((60,80,63))
seat=original('08_plain_thrust_seat',[16,16,0],0).translate((60,80,60))
assembly.extend([('original_journal',journal),('original_seat',seat)])
assert all(abs((r^journal).volume())<.01 for r in rotors),'mirror clamp touches reused lower journal'
assert abs((shaft.translate((60,80,0))^journal).volume())<.01,'shaft bottom socket collision'
rotor=U(rotors+[yoke.translate((60,80,0)),shaft.translate((60,80,0))])
frame_screws=U([cyl(3.4,12,x,y,184.1) for x,y in servo_mount])
for ang in np.linspace(-20,20,41):
 rr=rotor.translate((-60,-80,0)).rotate((0,0,float(ang))).translate((60,80,0))
 assert abs((rr^roof).volume())<.01,(ang,'rotation roof collision')
 assert abs((rr^frame_screws).volume())<.01,(ang,'motor-frame screw reaches rotor')
 assert abs((rr^ear_screws).volume())<.01,(ang,'ear clamp screw reaches rotor')
 assert abs((rr^box(80,80,120,110,69,47.8)).volume())<.01,(ang,'rotor touches wet reservation')
 for p in panels:assert abs((rr^p).volume())<.01,(ang,'rotation pane collision')
for a,b in itertools.combinations(rotors,2):assert abs((a^b).volume())<.01
assert all(abs((r^yoke.translate((60,80,0))).volume())<.01 for r in rotors)
# Write optical studies separately; a nominal ray study is not a public laser-safety certification.
proof={'version':'V6','units':'mm','base_unchanged':True,'glass_and_diffuser_unchanged':True,'body_xy_mm':[200,160],'rear_channel_adds_depth_mm':11.6,'m3_clearance_mm':3.4,'m3_nut_af_mm':5.8,'laser_data':laser_data,'city_blocks':city,'parts':parts,'checks':checks,'motion_checked_deg':[-20,20],'module_insertion_sweep_checked_mm':[0,80],'side_tool_gauge_d_mm':3,'optical_gauge_d_mm':3,'physical_fit_verified':False,'bought_KY008_dimensions_not_verified':True,'servo_frame_screws':'M3x12 + 0.5mm washer, four; do not reuse M3x16 here','servo_ear_bar_screws':'M3x10 nominal with side-loaded captured nuts, four; check actual ear thickness','shaft_length_nominal_mm':105,'mirror_centres_z_mm':[100,128,156],'horn_uses_original_double_arm':True,'horn_fit_envelope_mm':[34,7.4,4],'waterhead_working_depth_unverified':True}
(OUT/'尺寸与配合检查_V6.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2))
geo={}
for code,m in assembly+[('rotor',rotor)]+[(n+'_module',m) for n,m in laser_envelopes]+[(n+'_clamp',m) for n,m in local_clamps]:
 tm=matmesh(m);geo[code]={'v':tm.vertices.tolist(),'f':tm.faces.tolist()}
(WORK/'render.json').write_text(json.dumps(geo))
if THIS!=OUT/'源文件/debug_v6.py':shutil.copy2(THIS,OUT/'源文件/debug_v6.py')
(OUT/'源文件/requirements.txt').write_text('numpy\ntrimesh\nmanifold3d\n')
print(json.dumps({'parts':parts,'hosts':case_boxes,'checks':'passed'},ensure_ascii=False))
