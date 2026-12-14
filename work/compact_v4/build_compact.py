from pathlib import Path
import json,math,shutil
import numpy as np,trimesh,manifold3d as mf
THIS=Path(__file__).resolve()
if THIS.parent.name=='源文件':
 OUT=THIS.parent.parent;ROOT=None;WORK=THIS.parent/'generated_checks';OLD=THIS.parent/'reference_parts'
else:
 ROOT=THIS.parents[2];OUT=ROOT/'outputs/小型版_200x160_V4';WORK=ROOT/'work/compact_v4';OLD=ROOT/'outputs/光雾装置_两盘合并_V2/STL'
WORK.mkdir(exist_ok=True);(OUT/'STL').mkdir(exist_ok=True)
W,D=200.,160.
def box(w,d,h,x=0,y=0,z=0):return mf.Manifold.cube((w,d,h)).translate((x,y,z))
def cyl(d,h,x=0,y=0,z=0,n=64):return mf.Manifold.cylinder(h,d/2,circular_segments=n).translate((x,y,z))
def union(a):return mf.Manifold.batch_boolean(a,mf.OpType.Add)
def sub(a,b):return mf.Manifold.batch_boolean([a,*b],mf.OpType.Subtract)
def roundplate(w,d,h,r=4,x=0,y=0,z=0):
 return union([box(w-2*r,d,h,x+r,y,z),box(w,d-2*r,h,x,y+r,z),*[cyl(2*r,h,x+xx,y+yy,z) for xx in [r,w-r] for yy in [r,d-r]]])
def nut(af,h,x,y,z):return cyl(af*2/math.sqrt(3),h,x,y,z,n=6)
def slot(d,length,h,x,y,z):return union([cyl(d,h,x-length/2,y,z),cyl(d,h,x+length/2,y,z),box(length,d,h,x-length/2,y-d/2,z)])
def slots(z,h):return [box(184.4,3.4,h,7.8,6.8,z),box(184.4,3.4,h,7.8,149.8,z),box(3.4,140.4,h,4.8,9.8,z),box(3.4,140.4,h,191.8,9.8,z)]
panels=[box(184,3,136,8,7,50),box(184,3,136,8,150,50),box(3,140,136,5,10,50),box(3,140,136,192,10,50)]
meshes={};natural={};parts={}
def add(code,m,desc,qty=1,rot=(0,0,0)):
 assert str(m.status()).endswith('NoError'),(code,m.status())
 natural[code]=m;p=m.rotate(rot);a=p.to_mesh64();v=np.array(a.vert_properties)[:,:3];v=v-v.min(0)
 tm=trimesh.Trimesh(np.round(v,5),np.array(a.tri_verts),process=True)
 tm.update_faces(tm.nondegenerate_faces(height=1e-9));tm.update_faces(tm.unique_faces());tm.remove_unreferenced_vertices()
 assert tm.is_watertight and tm.is_winding_consistent and tm.volume>0 and len(tm.split())==1,code
 tm.export(OUT/'STL'/f'{code}.stl');rt=trimesh.load_mesh(OUT/'STL'/f'{code}.stl');assert rt.is_watertight and np.allclose(rt.extents,tm.extents,atol=.0001)
 meshes[code]=tm;parts[code]={'description':desc,'quantity':qty,'bbox_mm':tm.extents.round(4).tolist(),'volume_cm3':round(tm.volume/1000,3),'watertight_single_solid':True,'print_rotation_deg':rot}

# Open-bottom body: the large flat floor becomes a 3mm cut acrylic panel.
body=roundplate(W,D,48)-roundplate(W-3.2,D-3.2,48.2,r=2.4,x=1.6,y=1.6,z=-.1)
# Full-height vertical divider joins both front/rear walls and supports the diffuser.
body=union([body,box(2,D,44.8,108,0,0)])
feetxy=[(8,8),(192,8),(8,152),(192,152)]
body=union([body,*[box(12,12,8,x-6,y-6) for x,y in feetxy]])
body=sub(body,[*[cyl(3.4,8.2,x,y,-.1) for x,y in feetxy],*[nut(5.8,2.8,x,y,5.3) for x,y in feetxy]])
# Glazing ring: 6mm pane insertion, unchanged 3.4mm slot width, 3mm stock.
lower=sub(roundplate(W,D,8,z=48),[box(W-28,D-28,8.2,14,14,47.9),*slots(50,6.2)])
body=union([body,lower])
# 45-degree continuous gussets under the inward glazing ledge.
def yz_wedge(pts):return mf.CrossSection([pts],mf.FillRule.EvenOdd).extrude(W).transform([[0,0,1,0],[1,0,0,0],[0,1,0,0]])
def xz_wedge(pts):return mf.CrossSection([pts],mf.FillRule.EvenOdd).extrude(D).transform([[1,0,0,0],[0,0,1,0],[0,1,0,0]])
body=union([body,yz_wedge([(1.5,35.5),(1.5,48),(14,48)]),yz_wedge([(158.5,35.5),(158.5,48),(146,48)]),xz_wedge([(1.5,35.5),(1.5,48),(14,48)]),xz_wedge([(198.5,35.5),(198.5,48),(186,48)])])
# Four diffuser corner pads. Right pads attach to the divider; left pads to side rim.
for x in [14,180]:
 for y in [14,140]:
  # Right pads grow from the right side wall, preserving drop-in access above.
  if x==180:body=union([body,box(18.5,6,44.8,x,y)])
  else:body=union([body,box(21.5,6,44.8,1.5,y)])
# Mirror support bridge mounts, clear of both the acrylic and folded catch liner.
for y in [70,90]:
 pad=box(10,10,8,9,y-5,48)
 body=union([body,pad]);body=sub(body,[cyl(3.4,8.2,14,y,47.9),nut(5.8,2.9,14,y,53.2)])
# Rear cable openings at the dry electronics bay. No holes through wet floor.
body=sub(body,[box(30,4,14,150,157,12),box(20,4,12,126,157,29)])
body=sub(body,slots(50,6.2))
add('C01_base_open_floor',body,'200×160开底底座；底板改3mm亚克力，四个M3×16固定')

# Roof ring has only 8mm of underside cavity, rather than the former 14mm.
upper=sub(roundplate(W,D,8,z=180),[box(W-28,D-28,8.2,14,14,179.9),*slots(179.9,6.3)])
roof=union([upper,roundplate(W,D,1.6,z=188)])
# The existing 56×36 servo frame mounts on four M3 oblong holes, 48×28 pitch.
servo_mount=[(x,y) for x in [42,90] for y in [66,94]]
roof=union([roof,*[cyl(10,6.6,x,y,183) for x,y in servo_mount]])
roof=sub(roof,[box(34,20,10,45,70,179.8),*[slot(3.4,4,8,x,y,182.9) for x,y in servo_mount]])
# Nut slots are accessible from the open underside before the cover is installed.
for x,y in servo_mount:
 pocket=union([nut(5.8,2.8,x-2,y,182.9),nut(5.8,2.8,x+2,y,182.9),box(4,5.8,2.8,x-2,y-2.9,182.9)])
 roof=sub(roof,[pocket])
service_outer=box(76,44,36.4,28,58,189.6)
service_inner=box(71.2,39.2,36.6,30.4,60.4,189.5)
roof=union([roof,service_outer-service_inner])
roof=sub(roof,[box(8,4,6,90,99,193)])  # Service wiring outlet to rooftop; 8x6mm
# Repeated small city blocks retain 1.2mm walls and self-supporting internal roofs.
tower_specs=[]
for x in [14,47,80,113,146,179]:
 for y in [20,126]:
  tower_specs.append((x,y,8 if x%2 else 10,14,18+(x*7+y)%17))
for x,y,w,d,h in [(12,62,9,18,30),(12,91,10,15,22),(113,57,12,18,25),(141,57,10,14,34),(173,57,9,18,22),(114,88,10,15,30),(145,89,13,17,21),(177,90,8,18,32),(46,112,12,8,15),(82,112,8,8,25)]:tower_specs.append((x,y,w,d,h))
def hollowtower(x,y,w,d,h):
 wi,di=w-2.4,d-2.4;rise=(min(wi,di)-1.6)/2;ztop=189.6+h-1.2;zbase=ztop-rise
 void=box(wi,di,zbase-179.8,x+1.2,y+1.2,179.8)
 scale=(1.6/wi,1) if wi<=di else (1,1.6/di)
 cap=mf.CrossSection([[(-wi/2,-di/2),(wi/2,-di/2),(wi/2,di/2),(-wi/2,di/2)]]).extrude(rise,scale_top=scale).translate((x+w/2,y+d/2,zbase))
 return box(w,d,h,x,y,189.6),union([void,cap])
outs=[];voids=[]
for a in tower_specs:
 o,v=hollowtower(*a);outs.append(o);voids.append(v)
roof=sub(union([roof,*outs]),voids)
# Three laser assembly envelopes are reserved, not asserted to be exact-fit holders.
add('C02_city_roof',roof,'一体空心城市顶盖；MG90S框架M3安装长孔；激光夹具未在本件锁死')
hat=union([box(76,44,1.6),box(70.8,38.8,1.82,2.6,2.6,-1.8)-box(67.6,35.6,1.9,4.2,4.2,-1.81)])
add('C03_service_hat',hat,'可拆维修楼顶帽',rot=(180,0,0))
foot=sub(cyl(16,6),[cyl(3.4,6.2,z=-.1),cyl(6.5,3.4,z=-.1)])
add('C04_floor_retaining_foot',foot,'底脚兼底板固定，4个；M3×16穿脚、3mm亚克力及底座角垫',qty=4)
bridge=sub(box(100,30,4),[box(84,14,4.2,8,8,-.1),*[cyl(3.4,4.2,x,y,-.1) for x in [39,61] for y in [4,26]],*[cyl(3.4,4.2,4,y,-.1) for y in [5,25]]])
bridge=union([bridge,box(8,30,7.82,92,0,-7.8)])
add('C05_mirror_support_bridge',bridge,'轴座承重桥；轴座22×22孔距；左端两颗M3×12；右脚支撑于扩散板上方，不穿衬片',rot=(180,0,0))

# Main enclosure and exact-stock plate collision checks.
for q in panels:
 assert abs((q^body).volume())<1e-4,'base intersects a nominal clear panel'
 assert abs((q^roof).volume())<1e-4,'roof intersects a nominal clear panel'
assert abs((body^roof).volume())<1e-4
diffuser=box(164,130,3,20,15,44.8)
assert abs((diffuser^body).volume())<1e-4,'diffuser installation intersects base'
# Verify vertical installation before the bridge and glass are installed.
for z in np.linspace(90,44.8,31):
 q=box(164,130,3,20,15,float(z))
 assert abs((q^body).volume())<1e-4,'diffuser vertical insertion collision'
bridgeA=bridge.translate((10,65,56))
assert abs((bridgeA^body).volume())<1e-4
assert abs((bridgeA^diffuser).volume())<1e-4
assert all(max(m.extents[:2])<240 and m.extents[2]<240 for m in meshes.values())

# Recover the already-tested mechanical pieces from their STL print rotations.
def oldpart(code,shift,rot):
 tm=trimesh.load_mesh(OLD/(code+'.stl'));tm.vertices-=shift
 if rot:tm.apply_transform(trimesh.transformations.rotation_matrix(math.radians(rot),[1,0,0]))
 return mf.Manifold(mf.Mesh(np.array(tm.vertices,dtype=np.float32),np.array(tm.faces,dtype=np.uint32)))
front=oldpart('03_square_shaft_clamp_front',[15,24,0],-90)
back=oldpart('04_square_shaft_clamp_back',[15,0,0],90)
tray=oldpart('05_mirror_tray_50p8',[27.2,27.2,0],0)
rotors=[];rotor_items=[]
for z,az in [(91,0),(120,180),(149,0)]:
 f=front.translate((0,.2,z-12)).rotate((0,0,az)).translate((60,80,0))
 b=back.translate((0,-.2,z-12)).rotate((0,0,az)).translate((60,80,0))
 t=tray.rotate((90,0,180)).translate((0,15.2,z)).rotate((0,0,az)).translate((60,80,0))
 rotor_items.extend([f,b,t]);rotors.append(union([f,b,t]))
for i,a in enumerate(rotors):
 for b in rotors[i+1:]:assert abs((a^b).volume())<.01,'mirror assemblies overlap'
for a in rotors:
 for p in [*panels,body,roof,bridgeA]:assert abs((a^p).volume())<.01,'mechanism touches enclosure'
rotor=union(rotors)
# 20 degree servo travel check against walls and an 80x80x120mm wet-bay reservation.
wet_envelope=box(80,80,120,110,69,47.8)
for angle in np.linspace(-20,20,41):
 a=rotor.translate((-60,-80,0)).rotate((0,0,float(angle))).translate((60,80,0))
 assert abs((a^wet_envelope).volume())<.01
 for p in [*panels,body,roof,bridgeA]:assert abs((a^p).volume())<.01,(angle,'sweep collision')
proof={'units':'mm','outer_nominal_mm':[200,160,235],'actual_core_height_mm':226,'floor_acrylic_thickness_mm':3,'feet_height_mm':6,'m3_holes_mm':3.4,'m3_nut_af_mm':5.8,'panel_slot_mm':3.4,'shaft_square_mm':8,'clamp_gap_mm':.4,'mirror_centres_z_mm':[91,120,149],'mirror_azimuths_deg':[0,180,0],'checked_motion_deg':[-20,20],'parts':parts,'clear_panels_mm':[[184,136,3,2],[140,136,3,2]],'white_acrylic_mm':[[200,160,3,1],[164,130,3,1]],'wet_bay_reserved_mm':[80,80,120],'tank_reference_max_external_mm':[74,74,110],'tank_reference_position_mm':[110.5,70.5,47.8],'water_depth_not_verified':True,'final_laser_seats_not_included':True,'final_horn_coupler_not_included':True,'diffuser_rigid_insertion_path_checked':True,'physical_assembly_not_tested':True}
(OUT/'尺寸与配合检查.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2))
geo={}
for name,m in [('body',body),('roof',roof),('bridge',bridgeA),('rotor',rotor)]:
 a=m.to_mesh64();geo[name]={'v':np.array(a.vert_properties)[:,:3].tolist(),'f':np.array(a.tri_verts).tolist()}
(WORK/'render.json').write_text(json.dumps(geo))
if THIS != OUT/'源文件/build_compact.py':shutil.copy2(THIS,OUT/'源文件/build_compact.py')
(OUT/'源文件/requirements.txt').write_text('numpy\ntrimesh\nmanifold3d\n')
print(json.dumps({'parts':parts,'checks':'nominal clear panes, drop-in diffuser, original clamp/tray assembly and +/-20-degree sweep passed'},ensure_ascii=False))
