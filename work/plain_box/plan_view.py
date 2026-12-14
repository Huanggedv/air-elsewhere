from pathlib import Path
import os,json

root=Path(__file__).resolve().parents[2]
out=root/'outputs/V6_简装方盒'
work=root/'work/plain_box'
os.environ['MPLCONFIGDIR']=str(work/'mpl')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Rectangle,Circle,Polygon

font=FontProperties(fname='/System/Library/Fonts/STHeiti Medium.ttc')
fig,ax=plt.subplots(figsize=(10,8),dpi=150,facecolor='#f7f9f7')
fig.subplots_adjust(left=.08,right=.92,bottom=.12,top=.83)
ax.set(xlim=(-15,215),ylim=(-15,175)); ax.set_aspect('equal'); ax.axis('off')
ink='#263c45'; teal='#227975'; red='#a13543'; silver='#94a5aa'
fig.text(.08,.925,'简装方盒 · 平顶俯视安装图',fontproperties=font,fontsize=24,color=ink)
fig.text(.08,.88,'顶板 200 × 160 mm  ·  四个角扣、一个舵机框和三个激光支架',fontproperties=font,fontsize=12,color=ink)
ax.add_patch(Polygon([(0,0),(200,0),(200,160),(163,160),(163,136),(151,136),(151,160),(0,160)],facecolor='white',edgecolor=ink,lw=1.4,closed=True))
for i,(x,y) in enumerate([(16,16),(184,16),(16,144),(184,144)],1):
    ax.add_patch(Rectangle((x-11,y-10),22,20,color='#e2eaec'))
    ax.plot([x],[y],marker='o',ms=3,color=ink)
    ax.text(x,y-9 if i>=3 else y+9,f'Q0{i}',ha='center',va='center',fontsize=9,color=ink)
ax.add_patch(Rectangle((38,62),56,36,facecolor='#e2eeef',edgecolor=teal,lw=1.1))
ax.add_patch(Circle((60,80),18,fill=False,edgecolor=teal,linestyle='--',lw=1.1))
ax.text(66,79,'C17 舵机框',fontproperties=font,fontsize=11,color=teal,ha='center')
for x in [42,90]:
    for y in [66,94]: ax.plot([x-1,x+1],[y,y],lw=2.2,color=teal,solid_capstyle='round')
boxes={'L1':(26,105,38,42),'L2':(72,7,46,45),'L3':(70,106,42,42)}
for name,(cx,cy),screws in json.loads((work/'laser_layout.json').read_text()):
    x,y,w,d=boxes[name]
    ax.add_patch(Rectangle((x+1,y+1),w-2,d-2,edgecolor=red,facecolor='#f7e9e9',lw=1.0))
    ax.text(x+w/2, y+d*.53, name, ha='center',va='center',fontsize=13,fontweight='bold',color=red)
    ax.add_patch(Circle((cx,cy),3.2,facecolor='white',edgecolor=red,lw=1.2))
    for xx,yy in screws: ax.plot([xx],[yy],marker='o',ms=3,color=ink)
ax.annotate('雾化器线缺口',xy=(157,139),xytext=(143,117),ha='right',fontproperties=font,fontsize=11,color=teal,arrowprops={'arrowstyle':'->','color':teal})
ax.text(100,166,'背面',ha='center',va='center',fontproperties=font,fontsize=11,color=ink)
ax.text(100,-9,'正面',ha='center',va='center',fontproperties=font,fontsize=11,color=ink)
fig.text(.08,.066,'红圈为出光孔，黑点为 M3 固定孔。以 1:1 SVG 作为切割文件。',fontproperties=font,fontsize=11,color=ink)
fig.savefig(out/'V6_简装平顶安装位置.png');plt.close(fig)
