from pathlib import Path
import os,json,math
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'outputs/小型版_200x160_V4';WORK=ROOT/'work/compact_v4'
os.environ['MPLCONFIGDIR']=str(WORK/'mpl')
import numpy as np,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle,Circle,Polygon,FancyArrowPatch
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
fp=FontProperties(fname='/System/Library/Fonts/STHeiti Medium.ttc')
ink='#23333d';muted='#667982';teal='#087e83';gold='#b87821';red='#be4652'
def txt(ax,x,y,s,size=10,c=ink,**kw):return ax.text(x,y,s,fontproperties=fp,fontsize=size,color=c,**kw)
def rect(ax,x,y,w,h,c,ec=None,**kw):
 a=Rectangle((x,y),w,h,facecolor=c,edgecolor=ec or c,linewidth=1.3,**kw);ax.add_patch(a);return a
def dim(ax,p,q,label,off=(0,0),size=10):
 p=np.array(p)+off;q=np.array(q)+off
 ax.annotate('',xy=p,xytext=q,arrowprops={'arrowstyle':'<->','color':muted,'lw':.9});txt(ax,*(.5*(p+q)),label,size,muted,ha='center',va='bottom',backgroundcolor='white')
def setup(ax,xlim,ylim):
 ax.set_aspect('equal');ax.set_xlim(*xlim);ax.set_ylim(*ylim);ax.axis('off')
fig=plt.figure(figsize=(16,13),dpi=150,facecolor='white')
fig.text(.045,.956,'缩小版结构校核  /  200 × 160 × 235 mm',fontproperties=fp,fontsize=24,color=ink)
fig.text(.045,.925,'外壳缩小，现成零件和已试装接口保持原尺寸。图中尺寸为毫米；虚线框代表预留空间。',fontproperties=fp,fontsize=12,color=muted)
ax=fig.add_axes([.04,.50,.46,.39]);setup(ax,(-14,218),(-24,182));txt(ax,0,177,'01 / 俯视：上下两层分开占位',14)
rect(ax,0,0,200,160,'#eef1f2',ink);rect(ax,1.6,1.6,196.8,156.8,'white',ink)
rect(ax,20,40,80,80,'#f9d5d0',red);txt(ax,60,82,'80 × 80 LED',12,red,ha='center');txt(ax,60,69,'底座下层 · 干区',10,red,ha='center')
rect(ax,108,1.6,2,156.8,'#778b91')
rect(ax,111,6,86,60,'#d9eeeb',teal,linestyle='--');txt(ax,154,39,'电路预留 86 × 60',10,teal,ha='center');txt(ax,154,25,'面包板 / ESP32',10,teal,ha='center')
rect(ax,110,69,80,80,'#e2edf5','#5683a5',alpha=.85,linestyle='--');rect(ax,110.5,70.5,74,74,'none','#5683a5',linestyle=':');txt(ax,147.5,139,'独立水盒在上层',10,'#416d8c',ha='center');txt(ax,147.5,126,'容器目标 ≤74 × 74',10,'#416d8c',ha='center');ax.add_patch(Circle((147.5,95),23,facecolor='#f4f8fb',edgecolor='#5683a5'));txt(ax,147.5,95,'雾化头 Ø46',9,'#416d8c',ha='center',va='center')
rect(ax,10,65,100,30,'none',ink,alpha=.8);ax.add_patch(Circle((60,80),4,facecolor=ink));txt(ax,4,135,'轴心 (60,80)',10);ax.annotate('',xy=(60,80),xytext=(25,130),arrowprops={'arrowstyle':'->','color':ink})
# Mirror rotation envelope in plan, not a falsely solid rotating disc.
ax.add_patch(Circle((60,80),42,fill=False,edgecolor='#839298',linestyle='--',linewidth=.8))
for x,y in [(8,8),(192,8),(8,152),(192,152)]:ax.add_patch(Circle((x,y),1.7,facecolor='white',edgecolor=ink))
ax.annotate('',xy=(162,167),xytext=(162,155),arrowprops={'arrowstyle':'->','color':teal});txt(ax,159,170,'背面出线 → 外置电源',9,teal,ha='right')
dim(ax,(0,-12),(200,-12),'200');dim(ax,(209,0),(209,160),'160')
txt(ax,0,-23,'LED 与电路在扩散板下；水盒在扩散板上，不占同一层。',10,muted)
ax=fig.add_axes([.53,.48,.43,.42]);setup(ax,(-12,228),(-27,250));txt(ax,0,244,'02 / 正面剖面：高度为何不能直接减半',14)
rect(ax,0,0,200,56,'#e5e9ec',ink);rect(ax,1.6,0,106.4,44.8,'white');rect(ax,110,0,88.4,44.8,'#e9f4f1');rect(ax,108,0,2,44.8,'#718087')
rect(ax,0,-3,200,3,'#cad6da',ink)
for x in [8,192]:rect(ax,x-8,-9,16,6,ink)
rect(ax,20,44.8,164,3,'#f9b5ad',red);rect(ax,20,3,80,7,red);txt(ax,60,20,'灯板 → 扩散板',9,red,ha='center');dim(ax,(95,15),(95,44.8),'约30',size=8)
rect(ax,110,47.8,80,120,'#e2edf5','#5683a5',alpha=.8,linestyle='--');txt(ax,150,138,'水盒 + 防溅空间',10,'#416d8c',ha='center');txt(ax,150,124,'80 × 80 × 120',10,'#416d8c',ha='center');txt(ax,150,109,'工作水深待实物确认',9,'#416d8c',ha='center')
rect(ax,1.6,56,196.8,124,'#eef8fa',alpha=.45);rect(ax,0,180,200,9.6,ink)
# Simple repeated-city section depicts max height, not exact occluded towers.
for x,w,h in [(14,10,18),(47,9,23),(113,10,25),(141,10,34),(173,9,22)]:rect(ax,x,189.6,w,h,ink)
rect(ax,28,189.6,76,36.4,'none',ink);rect(ax,28,224.4,76,1.6,ink);rect(ax,54.6,192,22.8,28.5,'#cbe1df',teal);txt(ax,66,202,'MG90S',9,teal,ha='center')
rect(ax,56,73,8,104,ink);rect(ax,44,60,32,4,ink);rect(ax,50,64,20,7,ink);rect(ax,10,56,100,4,ink);rect(ax,102,48.2,8,7.8,ink)
# Alternating 0/180 deg planes, all 50.8 mirrors.
for z,sign in [(91,1),(120,-1),(149,1)]:
 rect(ax,32.8,z-27.2,54.4,54.4,'#d7e4eb','#6f8a99',alpha=.65);rect(ax,45,z-12,30,24,'#526570',alpha=.7)
txt(ax,118,69,'承重桥',9,ink);ax.annotate('',xy=(104,58),xytext=(118,69),arrowprops={'arrowstyle':'->','color':ink})
txt(ax,148,27,'ESP32 / 面包板',9,teal,ha='center');txt(ax,148,14,'干区可从底部检修',9,teal,ha='center')
dim(ax,(213,-9),(213,226),'235');dim(ax,(-6,56),(-6,180),'可视高124',size=9)
txt(ax,0,-23,'上部接线与激光夹具仍需定稿；此图为结构占位校核。',10,muted)
# Bottom strip notes.
fig.text(.05,.445,'03 / 亚克力切割清单',fontproperties=fp,fontsize=15,color=ink)
rows=[('前、后透明板','184 × 136 × 3','2 片','从原 6×12 英寸板各切 1 片'),('左、右透明板','140 × 136 × 3','2 片','从原 6×8 英寸板各切 1 片'),('底部承托板（乳白）','200 × 160 × 3','1 片','4 个 Ø3.4 孔，孔心距相邻两边 8'),('LED 扩散板（乳白）','164 × 130 × 3','1 片','不打孔；上方另做连续防水接水层')]
ys=[.40,.355,.31,.265]
for y,row in zip(ys,rows):
 for x,s in zip([.05,.265,.455,.54],row):fig.text(x,y,s,fontproperties=fp,fontsize=12,color=ink)
fig.text(.05,.205,'04 / 不变的配合尺寸',fontproperties=fp,fontsize=15,color=ink)
fig.text(.05,.162,'M3 通孔 Ø3.4  ·  螺母槽对边 5.8  ·  玻璃槽宽 3.4  ·  方轴 8 × 8  ·  夹环设计缝 0.4',fontproperties=fp,fontsize=13,color=teal)
fig.text(.05,.116,'镜片中心高度 91 / 120 / 149；方轴装夹方向 0° / 180° / 0°。已检查 ±20° 转动的几何避让。',fontproperties=fp,fontsize=11,color=muted)
fig.text(.05,.075,'重要：包络检查不是实物验证。雾化头高度和工作水深未获商品页确认；3D 打印件不作为防水容器。',fontproperties=fp,fontsize=11,color=muted)
fig.savefig(OUT/'02_尺寸与内部布局.png');plt.close(fig)

# True-mesh roof perspective and two-plate packing preview.
g=json.loads((WORK/'render.json').read_text());manifest=json.loads((OUT/'排盘与数量.json').read_text())['main']
fig=plt.figure(figsize=(15,8),dpi=150,facecolor='white');fig.text(.045,.94,'两盘排好 / X2D 0.4 mm / 全部 1:1 毫米',fontproperties=fp,fontsize=23,color=ink)
for pl in [1,2]:
 ax=fig.add_axes([.04+(pl-1)*.49,.20,.44,.65]);setup(ax,(-5,261),(-5,261));rect(ax,0,0,256,256,'#f2f4f5','#adb8be')
 for n in manifest:
  if n['plate']!=pl:continue
  import trimesh
  m=trimesh.load_mesh(OUT/'STL'/(n['name']+'.stl'));v=m.vertices[:,:2]+n['xy_mm'];poly=v[m.faces]
  from matplotlib.collections import PolyCollection
  ax.add_collection(PolyCollection(poly,facecolors='#2d424e',edgecolors='none',alpha=.6))
  x,y=n['xy_mm'];w,h=n['size_mm'][:2];txt(ax,x+w/2,y+h/2,n['name'].split('_')[0],11,'#23333d',ha='center',va='center')
 txt(ax,5,247,f'第 {pl} 盘',15)
fig.text(.055,.14,'第1盘：底座 ×1、维修顶帽 ×1、底脚 ×4',fontproperties=fp,fontsize=13,color=ink)
fig.text(.545,.14,'第2盘：城市顶盖 ×1、轴座承重桥 ×1',fontproperties=fp,fontsize=13,color=ink)
fig.text(.055,.08,'5种零件，共8件。主要外壳外侧有8mm brim；已试打的轴、夹环、镜托不在这两盘重复打印。',fontproperties=fp,fontsize=12,color=muted)
fig.savefig(OUT/'03_两盘内容预览.png');plt.close(fig)
# Genuine CAD model perspective.
fig=plt.figure(figsize=(13,9),dpi=150,facecolor='white');fig.text(.05,.94,'紧凑外壳 / 实际网格模型',fontproperties=fp,fontsize=23,color=ink)
ax=fig.add_axes([.03,.1,.72,.8],projection='3d');ax.set_proj_type('ortho');ax.view_init(22,-60)
for key,color in [('body',[.18,.23,.26]),('roof',[.18,.23,.26]),('bridge',[.25,.35,.38]),('rotor',[.64,.76,.81])]:
 a=g[key];v=np.array(a['v']);f=np.array(a['f']);tr=v[f]
 normal=np.cross(tr[:,1]-tr[:,0],tr[:,2]-tr[:,0]);normal/=np.maximum(1e-9,np.linalg.norm(normal,axis=1))[:,None]
 co=np.array(color)[None,:]*(.68+.32*np.maximum(0,normal@np.array([.3,-.3,.9]))[:,None])
 ax.add_collection3d(Poly3DCollection(tr,facecolors=co,edgecolors='none',antialiaseds=False))
ax.set(xlim=(-5,205),ylim=(-5,165),zlim=(-9,228));ax.set_box_aspect((210,170,237));ax.axis('off')
for y,s in [(.76,'200 × 160 × 235 mm'),(.67,'一体开底小底座'),(.60,'一体空心城市顶盖'),(.53,'维修楼顶帽可取下'),(.43,'黑色件为真实 STL 网格'),(.36,'透明板未显示，便于看内部'),(.26,'激光座、舵盘连接头未定稿')]:fig.text(.72,y,s,fontproperties=fp,fontsize=13,color=ink)
fig.savefig(OUT/'04_实际模型预览.png');plt.close(fig)
print('Rendered three layout/mesh previews.')
