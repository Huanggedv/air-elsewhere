"""Parametric first-fit parts. Dimensions in millimetres. No printer G-code."""
from pathlib import Path
import math, json, zipfile, shutil, os, xml.etree.ElementTree as ET
import numpy as np
import manifold3d as mf
import trimesh

THIS=Path(__file__).resolve()
DEVELOPMENT=THIS.parent.name=='cad_v1'
ROOT=THIS.parents[2] if DEVELOPMENT else THIS.parent.parent
OUT=ROOT/'outputs'/'光雾装置_首批试打_V1' if DEVELOPMENT else ROOT
WORK=ROOT/'work'/'cad_v1' if DEVELOPMENT else OUT/'源文件'/'generated_checks'
WORK.mkdir(parents=True,exist_ok=True)
for s in ['STL','3MF','源文件']: (OUT/s).mkdir(parents=True,exist_ok=True)
EPS=.02
P={'shaft_square':8.0,'clamp_x_clearance':8.4,'clamp_half_depth':3.8,
   'clamp_assembled_gap':.4,'m3_clearance':3.4,'m3_nut_af':5.8,
   'mirror_nominal':50.8,'mirror_clear_width':51.6,
   'servo_body_reference':[22.8,12.4,28.5],'servo_window':[24.0,13.2],
   'servo_ear_span_reference':32.5,'journal_od':8.0,'journal_seat_id':8.5,
   'journal_socket_square':8.4,'laser_trial_seat_d':6.4,
   'laser_trial_port_d':3.6,'laser_trial_angle_down_deg':45.0,
   'laser_trial_pcb_envelope':[28.0,17.0,11.0]}

def box(dx,dy,dz,x=0,y=0,z=0):
    return mf.Manifold.cube((dx,dy,dz)).translate((x,y,z))
def cyl(d,h,x=0,y=0,z=0,n=96):
    return mf.Manifold.cylinder(h,d/2,circular_segments=n).translate((x,y,z))
def rounded_plate(w,h,t,c=1):
    pts=[(c,0),(w-c,0),(w,c),(w,h-c),(w-c,h),(c,h),(0,h-c),(0,c)]
    return mf.CrossSection([pts]).extrude(t)
def union(items): return mf.Manifold.batch_boolean(list(items),mf.OpType.Add)
def subtract(a,items): return mf.Manifold.batch_boolean([a,*list(items)],mf.OpType.Subtract)
def hole_y(d,length,x,y,z,n=96):
    return cyl(d,length,n=n).rotate((-90,0,0)).translate((x,y,z))
def hex_y(af,length,x,y,z):
    return cyl(af*2/math.sqrt(3),length,n=6).rotate((0,0,30)).rotate((-90,0,0)).translate((x,y,z))
def normalise(m):
    v=np.asarray(m.to_mesh().vert_properties)[:,:3]
    return m.translate(tuple(-v.min(axis=0)))
# Smooth outline engraving avoids microscopic pixel unions in slicer skin fill.
os.environ.setdefault('MPLCONFIGDIR',str(WORK/'mpl-cache'))
from matplotlib.textpath import TextPath
from matplotlib.font_manager import FontProperties
LABEL_FONT=FontProperties(family='DejaVu Sans',weight='bold')
def engraving(s,cx,y,z,px=.5,depth=.42):
    tp=TextPath((0,0),s,size=8*px,prop=LABEL_FONT)
    bb=tp.get_extents()
    section=mf.CrossSection(tp.to_polygons(),mf.FillRule.EvenOdd).simplify(.002)
    return [section.extrude(depth).translate((cx-(bb.x0+bb.x1)/2,y-bb.y0,z-depth+.02))]

NAT={};PRINT={};MESHES={};META={}
def add(code,m,desc,qty=1,rotation=(0,0,0),notes='',dimensions=None):
    assert str(m.status()).endswith('NoError'),(code,m.status())
    NAT[code]=m
    p=normalise(m.rotate(rotation)).simplify(.0001); PRINT[code]=p
    mesh=p.to_mesh64(); tm=trimesh.Trimesh(vertices=np.round(np.asarray(mesh.vert_properties)[:,:3],5),faces=np.asarray(mesh.tri_verts),process=True)
    tm.update_faces(tm.nondegenerate_faces(height=1e-9));tm.update_faces(tm.unique_faces());tm.remove_unreferenced_vertices()
    assert tm.is_watertight and tm.is_winding_consistent and tm.volume>0,code
    assert len(tm.split(only_watertight=False))==1,(code,'not one connected solid')
    assert np.min(tm.area_faces)>1e-10,(code,'degenerate triangle')
    tm.export(OUT/'STL'/f'{code}.stl');MESHES[code]=tm
    reload=trimesh.load_mesh(OUT/'STL'/f'{code}.stl',process=True)
    assert reload.is_watertight and reload.is_winding_consistent,(code,'export reload failed')
    assert np.allclose(reload.extents,tm.extents,atol=2e-5),(code,'export changed dimensions')
    META[code]={'description':desc,'quantity_for_one_test_set':qty,'print_bbox_mm':np.round(tm.extents,4).tolist(),
                'volume_mm3':round(tm.volume,3),'triangles':len(tm.faces),'watertight':bool(tm.is_watertight),
                'winding_consistent':bool(tm.is_winding_consistent),'connected_solids':1,
                'rotation_from_assembly_degrees':rotation,'notes':notes,'critical_dimensions':dimensions or {}}

# A. A panel comb with floor: sliding-fit openings, not force-fit clamps.
m=rounded_plate(64,24,10)
cuts=[]
for x,g in zip([8,20,32,44,56],[2.8,3.0,3.2,3.4,3.6]):
    cuts.append(box(g,12.05,8.0,x-g/2,-.05,2.4))
    cuts.extend(engraving(f'{g:.1f}',x,16,10))
m=subtract(m,cuts)
add('00A_panel_slot_gauge',m,'亚克力板厚配合量规',notes='只选能轻松插入且不晃动的槽。数值是模型净槽宽，不是板厚承诺。',dimensions={'slots_mm':[2.8,3.0,3.2,3.4,3.6],'slot_depth':12,'floor':2.4})

# B. Separate coupon for holes in the exact print orientation used by the seats.
m=rounded_plate(112,56,3.2);cuts=[]
xs=[12,30,48,68,86,104]
labels=['3.2','3.4','3.6','S8.2','S8.4','S8.6']
for i,(x,s) in enumerate(zip(xs,labels)):
    if i<3:cuts.append(cyl(float(s),3.5,x,12,-.1))
    else:
        d=float(s[1:]);cuts.append(box(d,d,3.5,x-d/2,12-d/2,-.1))
    cuts+=engraving(s,x,20,3.2,px=.48)
labels2=['R8.3','R8.5','R8.7','L6.2','L6.4','L6.6']
for x,s in zip(xs,labels2):
    cuts.append(cyl(float(s[1:]),3.5,x,39,-.1));cuts+=engraving(s,x,47,3.2,px=.48)
add('00B_hole_square_gauge',subtract(m,cuts),'M3、方轴、圆轴颈、激光圆柱配合量规',notes='S=方孔；R=圆轴颈孔；L=激光圆柱试孔。刻字处不作为精密测量面。',dimensions={'M3':[3.2,3.4,3.6],'S_square':[8.2,8.4,8.6],'R_round':[8.3,8.5,8.7],'L_round':[6.2,6.4,6.6]})

# C. Servo frame: the ears carry on a broad shelf; no guessed ear hole pitch.
m=rounded_plate(56,36,4).translate((-28,-18,0))
cuts=[box(24,13.2,4.2,-12,-6.6,-.1)]
# Side lead path is on +Y, not through the ear lands along X.
cuts.append(box(8,11.5,4.2,-4,6.5,-.1))
for x in [-15.5,15.5]:
    for y in [-11,11]:cuts.append(cyl(3.4,4.2,x,y,-.1))
for x in [-24,24]:
    for y in [-14,14]:cuts.append(cyl(3.4,4.2,x,y,-.1))
add('01_MG90S_ear_support_frame',subtract(m,cuts),'MG90S 安装耳承托座',dimensions={'body_window_mm':[24.0,13.2],'clamp_hole_pitch_mm':[31.0,22.0],'frame_mount_hole_pitch_mm':[48.0,28.0],'M3_through_d':3.4},notes='输出轴朝下，安装耳落在框顶；侧边+Y开口给线。实际输出轴位置待量，不把舵机外壳中心当转轴中心。')
m=rounded_plate(7.5,30,3.2).translate((-3.75,-15,0))
m=subtract(m,[cyl(3.4,3.4,0,y,-.1) for y in [-11,11]])
add('02_MG90S_ear_clamp_bar',m,'舵机耳朵压条',qty=2,dimensions={'hole_pitch_mm':22.0,'M3_through_d':3.4},notes='只压安装耳，不压壳体。每根用两颗M3×16贯穿配螺母，轻拧到不晃；耳厚以实物为准。')

# D. Square shaft clamp, 0.4 mm nominal split. Closing the gap grips the 8 mm shaft.
zH=24
back=box(30,8,zH,-15,-8,0)
backcuts=[box(8.4,3.9,zH+.2,-4.2,-3.8,-.1)]
for x in [-10,10]:
    backcuts.append(hole_y(3.4,8.2,x,-8.1,12))
    backcuts.append(hex_y(5.8,2.72,x,-8.02,12))
back=subtract(back,backcuts)
add('04_square_shaft_clamp_back',back,'方轴夹环后半件 / 两个夹紧螺母槽',rotation=(-90,0,0),dimensions={'shaft_opening_x':8.4,'half_pocket_y':3.8,'bolt_pitch_x':20,'M3_nut_across_flats':5.8},notes='开口分合面朝打印板，已摆好。螺母从顶面六角窝装入；夹紧螺丝为M3×20两颗。')
front=union([box(30,9,zH,-15,0,0),box(14,6.2,zH,-7,8.8,0)])
fcuts=[box(8.4,3.9,zH+.2,-4.2,-.1,-.1)]
for x in [-10,10]:fcuts.append(hole_y(3.4,9.2,x,-.1,12))
for z in [5,19]:
    # Load nuts via the open square channel BEFORE fitting this half around shaft.
    fcuts.append(hex_y(5.8,8.5,0,-.1,z))
    fcuts.append(hole_y(3.4,6.8,0,8.3,z))
front=subtract(front,fcuts)
add('03_square_shaft_clamp_front',front,'方轴夹环前半件 / 镜片托盘连接座',rotation=(90,0,0),dimensions={'shaft_opening_x':8.4,'half_pocket_y':3.8,'tray_hole_pitch_z':14,'tray_nut_stop_y':8.4},notes='先从分合面开口放入两颗M3螺母，装好镜片托盘，再与后半环夹住方轴。不可把两半硬拧到完全贴合。')

# E. Mirror tray. Mount screws are recessed BEFORE the mirror is attached.
tray=rounded_plate(54.4,54.4,5).translate((-27.2,-27.2,0))
tray=union([tray,box(1.4,54.4,2.52,-27.2,-27.2,4.98),box(1.4,54.4,2.52,25.8,-27.2,4.98),box(54.4,1.4,2.52,-27.2,-27.2,4.98)])
tcuts=[]
for y in [-7,7]:
    tcuts += [cyl(3.4,5.3,0,y,-.1),cyl(6.4,3.6,0,y,1.6)]
tray=subtract(tray,tcuts)
add('05_mirror_tray_50p8',tray,'50.8mm 方镜托盘 / 两侧导边和底托',dimensions={'mirror_nominal_mm':50.8,'clear_width':51.6,'backplate_thickness':5,'counterbore_d':6.4,'counterbore_depth':3.4,'mirror_adhesive_seating_z':5},notes='用两颗M3×12把托盘装到前半环，螺丝头藏进沉台，再贴镜片。三侧凸边面朝上打印；镜片不钻孔。只供竖直镜面试装，最终倾角另定。')

# F. Short trial shaft. Its future full length depends on servo/horn stack.
shaft=rounded_plate(8,8,90,c=.3).translate((-4,-4,0))
add('06_square_shaft_TEST_90mm',shaft,'8×8×90 方轴短样 / 手转试验',rotation=(0,90,0),dimensions={'square':8.0,'length':90.0},notes='已横放打印，避免细长竖打的层间弱点。这不是最终整仓转轴长度，也不接舵机花键。')
j=union([cyl(8,8),cyl(16,16,z=8)])
j=subtract(j,[box(8.4,8.4,12.1,-4.2,-4.2,12)])
add('07_journal_square_socket',j,'方轴底部插座＋圆轴颈',rotation=(180,0,0),dimensions={'journal_od':8.0,'journal_length':8,'body_d':16,'socket_square':8.4,'socket_depth':12},notes='打印时方孔大端朝下、细圆轴颈朝上，已摆好；避免4mm台肩悬空。方孔顶部有8.4mm短桥，打印后检查并清掉毛丝。装配时翻过来，方轴插入12mm到底，圆柱端朝下入座。')
seat=union([rounded_plate(32,32,4).translate((-16,-16,0)),cyl(20,7,z=4)])
scuts=[cyl(8.5,9.1,z=2)]
for x in [-11,11]:
    for y in [-11,11]:scuts.append(cyl(3.4,4.2,x,y,-.1))
seat=subtract(seat,scuts)
add('08_plain_thrust_seat',seat,'低速塑料试转座 / 免买滚珠轴承',dimensions={'guide_id':8.5,'guide_depth':9.0,'boss_d':20,'boss_top_z':11,'floor_thickness':2.0,'M3_hole_pitch':[22,22]},notes='插座的16mm底肩落在20mm凸台上承重。轴颈底端有1mm余隙，不靠盲孔底摩擦。仅低速、轻负载试转，先检查是否发涩。')

# G. OPTIONAL provisional laser holder. Do not declare it an Amazon exact-fit part.
angle=45.0;c=math.cos(math.radians(angle));s=math.sin(math.radians(angle))
T=np.array([[c,0,s,12],[0,1,0,16],[-s,0,c,32]],dtype=float)
def laser_transform(m):return m.transform(T)
def cyl_x(d,l,x):return cyl(d,l).rotate((0,90,0)).translate((x,0,0))
outer=laser_transform(box(41,23,16,-1,-11.5,-8))
laser=union([box(60,32,4),outer])
# Crop to bed plane, then cut all optical bores through the plate in one operation.
laser=laser ^ box(100,100,100,-10,-20,0)
lcuts=[laser_transform(box(30.1,17,11,-2,-8.5,-5.5)),
       laser_transform(cyl_x(6.4,9.1,27.95)),laser_transform(cyl_x(3.6,40,36.95))]
for x in [5,55]:
    for y in [5,27]:lcuts.append(cyl(3.4,4.2,x,y,-.1))
laser=subtract(laser,lcuts)
add('09_LASER_45deg_PROVISIONAL',laser,'45° 激光缩口槽 / 可选试配样件',notes='仅参考KY-008常见15×24板外形，非所购实物确认尺寸。PCB空腔17×约28×11；圆柱座Ø6.4，出光孔Ø3.6。封闭斜腔需支撑试切片，不放第一盘。小孔不防水、不防激光。',dimensions={'angle_below_horizontal':45,'pcb_cavity_y':17,'pcb_cavity_z':11,'barrel_seat_d':6.4,'beam_hole_d':3.6,'retaining_ring_radial_land':1.4})

# Numerical assembly: one mirror, short shaft, no guessed horn/spline interface.
ASSEMBLY=[]
def inst(code,offset=(0,0,0),rotation=(0,0,0),group='rotor',label=None):
    m=NAT[code].rotate(rotation).translate(offset)
    ASSEMBLY.append({'code':code,'offset_mm':offset,'rotation_deg':rotation,'group':group,'label':label or code})
    return m
seatA=inst('08_plain_thrust_seat')
jA=inst('07_journal_square_socket',(0,0,3))
shaftA=inst('06_square_shaft_TEST_90mm',(0,0,15))
backA=inst('04_square_shaft_clamp_back',(0,-.2,45))
frontA=inst('03_square_shaft_clamp_front',(0,.2,45))
trayA=inst('05_mirror_tray_50p8',(0,15.2,57),(90,0,180))
checks={}
for name,u,v in [('seat_journal',seatA,jA),('journal_shaft',jA,shaftA),('shaft_front_clamp',shaftA,frontA),('shaft_back_clamp',shaftA,backA),('clamp_halves',frontA,backA),('tray_clamp',trayA,frontA),('tray_shaft',trayA,shaftA)]:
    vol=(u^v).volume();checks[name]=round(vol,8);assert vol<1e-4,(name,vol)
# Fastener tip for M3x12 under recessed head: Y=15.2+1.6-12=4.8, shaft ends at Y=4.
checks['tray_screw_tip_to_shaft_clearance_mm']=.8
checks['journal_tip_to_seat_floor_clearance_mm']=1.0
checks['socket_square_total_clearance_mm']=.4
checks['mirror_to_guide_total_lateral_clearance_mm']=.8
checks['clamp_assembled_square_y_mm']=3.8*2+.4

# Verify continuous empty optical path through the holder; avoid depending on rendering.
beam_gauge=laser_transform(cyl_x(3.0,39,37.0))
checks['laser_3mm_beam_gauge_interference_mm3']=round((laser^beam_gauge).volume(),9)
assert checks['laser_3mm_beam_gauge_interference_mm3']<1e-4

NS='http://schemas.microsoft.com/3dmanufacturing/core/2015/02'
ET.register_namespace('',NS)
def save_3mf(filename,layout):
    root=ET.Element(f'{{{NS}}}model',{'unit':'millimeter','xml:lang':'en-US'})
    ET.SubElement(root,f'{{{NS}}}metadata',{'name':'Title'}).text=filename.stem+' - geometry only, no printer profile'
    resources=ET.SubElement(root,f'{{{NS}}}resources'); build=ET.SubElement(root,f'{{{NS}}}build')
    meshes=[]
    for idx,(code,px,py) in enumerate(layout,1):
        mm=MESHES[code];vertices=mm.vertices;faces=mm.faces
        ob=ET.SubElement(resources,f'{{{NS}}}object',{'id':str(idx),'type':'model','name':code})
        me=ET.SubElement(ob,f'{{{NS}}}mesh');vs=ET.SubElement(me,f'{{{NS}}}vertices');ts=ET.SubElement(me,f'{{{NS}}}triangles')
        for v in vertices:ET.SubElement(vs,f'{{{NS}}}vertex',{a:f'{float(v[i]):.7f}' for i,a in enumerate('xyz')})
        for t in faces:ET.SubElement(ts,f'{{{NS}}}triangle',{f'v{i+1}':str(int(t[i])) for i in range(3)})
        ET.SubElement(build,f'{{{NS}}}item',{'objectid':str(idx),'transform':f'1 0 0 0 1 0 0 0 1 {px} {py} 0'})
        meshes.append({'code':code,'xy_mm':[px,py],'extent_mm':META[code]['print_bbox_mm']})
    # Do not silently overlap parts on a geometry-only plate.
    for i,a in enumerate(meshes):
        for b in meshes[i+1:]:
            overlapX=min(a['xy_mm'][0]+a['extent_mm'][0],b['xy_mm'][0]+b['extent_mm'][0])-max(a['xy_mm'][0],b['xy_mm'][0])
            overlapY=min(a['xy_mm'][1]+a['extent_mm'][1],b['xy_mm'][1]+b['extent_mm'][1])-max(a['xy_mm'][1],b['xy_mm'][1])
            assert overlapX<=-2 or overlapY<=-2,(filename,a,b,'layout spacing')
    content='''<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>'''
    rels='''<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>'''
    with zipfile.ZipFile(filename,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml',content);z.writestr('_rels/.rels',rels);z.writestr('3D/3dmodel.model',ET.tostring(root,encoding='utf-8',xml_declaration=True))
    return meshes

plates={
 '01_START_fit_and_servo.3mf':save_3mf(OUT/'3MF'/'01_START_fit_and_servo.3mf',[
     ('00B_hole_square_gauge',8,8),('00A_panel_slot_gauge',8,70),('01_MG90S_ear_support_frame',78,70),('02_MG90S_ear_clamp_bar',8,103),('02_MG90S_ear_clamp_bar',24,103)]),
 '02_SINGLE_MIRROR_manual_rotor.3mf':save_3mf(OUT/'3MF'/'02_SINGLE_MIRROR_manual_rotor.3mf',[
     ('05_mirror_tray_50p8',8,8),('03_square_shaft_clamp_front',70,8),('04_square_shaft_clamp_back',108,8),('08_plain_thrust_seat',70,42),('07_journal_square_socket',114,46),('06_square_shaft_TEST_90mm',8,80)]),
 '03_OPTIONAL_laser_trial.3mf':save_3mf(OUT/'3MF'/'03_OPTIONAL_laser_trial.3mf',[('09_LASER_45deg_PROVISIONAL',12,12)])}

report={'units':'mm','version':'first-fit V1, 2026-11-23','not_final_enclosure':True,'parts':META,'parameters':P,'assembly_checks':checks,'plates':plates,
 'verification_scope':'Closed single-solid triangle meshes, nominal dimensions, collision checks on specified components, open laser beam gauge. Does not replace physical fit, load, motion-range or optical testing.',
 'sources':[{'title':'TowerPro MG90S manufacturer','url':'https://towerpro.com.tw/product/mg90s-3/','used':'22.8 body length, 12.2/12.4 width discrepancy accommodated, 32.5 ear span. Ear holes and output-axis offset NOT assumed.'},
 {'title':'Rui Chi KY-008 datasheet','url':'https://ruelectronics.com/files/Laser%20head%20sensormodule%20KY0008-f6c0ab73e039bc05ab4120cee5808a41.pdf','used':'15x24 mm as a family reference only, not proof of purchased module dimensions.'}]}
(OUT/'尺寸与网格检查.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
(WORK/'assembly.json').write_text(json.dumps(ASSEMBLY,indent=2))
render_data={}
for k,m in NAT.items():
    mm=m.to_mesh64();render_data[k]={'v':np.asarray(mm.vert_properties)[:,:3].tolist(),'f':np.asarray(mm.tri_verts).tolist()}
(WORK/'render_geometry.json').write_text(json.dumps(render_data))
if THIS != OUT/'源文件'/'build_print_parts.py':shutil.copy2(THIS,OUT/'源文件'/'build_print_parts.py')
(OUT/'源文件'/'requirements.txt').write_text('manifold3d\ntrimesh\nnumpy\nmatplotlib\n')
print(json.dumps({'parts':len(META),'all_watertight':True,'all_single_solid':True,'assembly_checks':checks,'output':str(OUT)},ensure_ascii=False,indent=2))
