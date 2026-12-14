from pathlib import Path
import numpy as np,json,math,trimesh,manifold3d as mf
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'outputs/V6_抽象方块顶盖';WORK=ROOT/'work/roof_v6'
p=json.loads((OUT/'尺寸与配合检查_V6.json').read_text());g=json.loads((WORK/'render.json').read_text())
def shape(code):
 a=g[code];return mf.Manifold(mf.Mesh(np.array(a['v'],np.float32),np.array(a['f'],np.uint32)))
roof=shape('C02_city_roof_V5')
checks=[]
# Removable lids can leave vertically; after removal the loader sweep has been checked in source.
for code in ['C06_L1_service_cap','C06_L2_service_cap','C06_L3_service_cap','C03_service_hat_V5','C10_top_wire_cover']:
 m=shape(code)
 for dz in np.linspace(0,60,31):
  assert abs((m.translate((0,0,float(dz)))^roof).volume())<.03,(code,'lid removal collision',dz)
 checks.append(code+' vertical removal: passed')
# A 4mm cable-bundle gauge follows every branch and both ends of the rear channel.
def segment(a,b,r=2):
 a=np.array(a,float);b=np.array(b,float);d=b-a;L=np.linalg.norm(d);w=d/L;u=np.cross(w,[0,0,1])
 if np.linalg.norm(u)<1e-8:u=np.cross(w,[0,1,0])
 u/=np.linalg.norm(u);v=np.cross(w,u);T=np.column_stack([u,v,w,a]);return mf.Manifold.cylinder(L,r,circular_segments=32).transform(T)
routes=[]
for d in p['laser_data']:
 x,y,w,h,_=d['host_mm'];name=d['id']
 if name=='L2':yy=y+h*.48;route=[(x+w-.2,yy,193.3),(129,yy,193.3),(129,153,193.3),(129,161,193.3)]
 else:
  xx=min(x+w-7,max(x+7,d['lens_mm'][0]));route=[(xx,y+h-.3,193.3),(xx,153,193.3),(129,153,193.3),(129,161,193.3)]
 routes.append((name,route))
routes.append(('servo',[(103.8,91,193.3),(129,91,193.3),(129,161,193.3)]))
for name,route in routes:
 for a,b in zip(route,route[1:]):assert abs((segment(a,b)^roof).volume())<.03,(name,'wire route blocked',a,b,abs((segment(a,b)^roof).volume()))
 checks.append(name+' 4mm top cable route: passed')
rear=shape('C11_rear_wire_channel');lid=shape('C12_rear_wire_cover');anchor=shape('C13_rear_port_anchor')
for a,b in zip([(129,161,193.3),(129,165.5,193.3),(129,165.5,35),(129,150,35)],[(129,165.5,193.3),(129,165.5,35),(129,150,35)]):
 for code,m in [('rear channel',rear),('rear lid',lid),('port anchor',anchor)]:assert abs((segment(a,b)^m).volume())<.03,(code,'rear cable route blocked',a,b)
checks.append('4mm exterior cable route and unchanged base port: passed')
# Ideal planar mirror optics with correct coating position, not a decorative zigzag.
axis=np.array([60.,80.]);zs=[100.,128.,156.];phase=[1.,-1.,1.];rays=[]
for d in p['laser_data']:
 origin=np.array(d['lens_mm']);forward=np.array(d['forward']);which={'L1':2,'L2':1,'L3':0}[d['id']];allhits=[];endpoints=[];nominal=None
 for angle in np.linspace(-20,20,81):
  c,s=np.cos(np.deg2rad(angle)),np.sin(np.deg2rad(angle));R=np.array([[c,-s],[s,c]]);hits=[]
  for i,z in enumerate(zs):
   n=np.r_[R@np.array([0,phase[i]]),0.];u=np.r_[R@np.array([1,0]),0.];cen=np.r_[axis,z]+21.25*n;den=forward@n
   if abs(den)<1e-9:continue
   t=((cen-origin)@n)/den;q=origin+t*forward
   if t>0 and abs((q-cen)@u)<=25.4 and abs(q[2]-z)<=25.4:hits.append((t,i,q,n,den))
  assert hits,(d['id'],'ray misses mirrors',angle)
  t,i,q,n,den=min(hits,key=lambda a:a[0]);assert i==which and den<0,(d['id'],'wrong coating face',angle,i)
  out=forward-2*den*n;end=q+out*((47.8-q[2])/out[2]);allhits.append(q);endpoints.append(end)
  # Any first wall crossing above the opaque base must stay away from clear pane areas.
  for ax,lo,hi in [(0,8,192),(1,10,150)]:
   for wall in [lo,hi]:
    tt=(wall-q[ax])/out[ax] if abs(out[ax])>1e-9 else -1
    if tt>0:
     zcross=q[2]+tt*out[2];assert zcross<56 or zcross>180,(d['id'],'nominal reflection reaches transparent wall',angle,zcross)
  if abs(angle)<.01:nominal={'origin':origin.tolist(),'hit':q.tolist(),'outgoing':out.tolist(),'bottom_endpoint':end.tolist()}
 rays.append({'laser':d['id'],'tested_servo_deg':[-20,20],'samples':81,'nominal':nominal,'hit_min':np.min(allhits,0).tolist(),'hit_max':np.max(allhits,0).tolist(),'end_min':np.min(endpoints,0).tolist(),'end_max':np.max(endpoints,0).tolist()})
 checks.append(d['id']+' nominal coated-mirror ray study: passed')
# STL round-trip integrity. Negative shells are enclosed voids, not extra loose parts.
for code in p['parts']:
 t=trimesh.load_mesh(OUT/'STL'/(code+'.stl'));assert t.is_watertight and t.is_winding_consistent and t.volume>0,(code,'STL roundtrip')
report={'checks':checks,'rays':rays,'precision_scope':'nominal CAD and reference module envelope only; no physical assembly or public laser-safety certification','warning':'Do not assume clear acrylic blocks visible laser radiation. Check actual reflection stops in a controlled setup before viewing.'}
(OUT/'装配路径与光路检查.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps({'checks_passed':len(checks),'rays':rays},ensure_ascii=False))
