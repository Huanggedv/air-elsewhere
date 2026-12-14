from pathlib import Path
import os

root = Path(__file__).resolve().parents[2]
work = root/'work/split_base'
out = root/'outputs/V6_分体底座'
os.environ['MPLCONFIGDIR'] = str(work/'mpl')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.patches import FancyArrowPatch, PathPatch
from matplotlib.path import Path as PlotPath
import trimesh
import numpy as np

font = FontProperties(fname='/System/Library/Fonts/STHeiti Medium.ttc')
fig, ax = plt.subplots(figsize=(10,6.3),dpi=135,facecolor='#f8faf9')
fig.subplots_adjust(left=.07,right=.93,top=.81,bottom=.16)
ax.set_aspect('equal'); ax.set(xlim=(-10,226),ylim=(-16,177)); ax.axis('off')
fig.text(.08,.91,'V6 分体底座 · 俯视装配',fontproperties=font,fontsize=23,color='#172d35')
fig.text(.08,.852,'在 200 × 160 mm 底板上将左右两半对齐，前、后接缝各用两颗 M3 固定。',fontproperties=font,fontsize=12,color='#456169')
for name,offset,color in [('V6_base_left_96mm',0,'#88b6b4'),('V6_base_right_104mm',110,'#91a7bd')]:
    mesh = trimesh.load_mesh(work/(name+'.stl'))
    section = mesh.section(plane_origin=[0,0,20],plane_normal=[0,0,1])
    loops = [a[:,:2]+[offset,0] for a in section.discrete]
    compound = PlotPath.make_compound_path(*(PlotPath(a,closed=True) for a in loops))
    ax.add_patch(PathPatch(compound,facecolor=color,edgecolor='#415960',lw=1.0))
for y in [7,153]:
    ax.add_patch(FancyArrowPatch((75,y),(130,y),arrowstyle='-|>',mutation_scale=19,lw=2.1,color='#a55027'))
ax.annotate('后接缝 · 2 颗',xy=(104,153),xytext=(150,167),ha='left',va='center',fontproperties=font,fontsize=11.5,color='#924623',arrowprops={'arrowstyle':'-','color':'#a55027','lw':.9})
ax.annotate('前接缝 · 2 颗',xy=(104,7),xytext=(145,-9),ha='left',va='center',fontproperties=font,fontsize=11.5,color='#924623',arrowprops={'arrowstyle':'-','color':'#a55027','lw':.9})
for x,label in [(48,'左半 96 × 160'),(161,'右半 104 × 160')]:
    ax.text(x,91,label,ha='center',va='center',fontproperties=font,fontsize=16,color='#243a44')
ax.text(105,54,'接缝',ha='center',va='center',fontproperties=font,fontsize=11,color='#607a81',rotation=90)
fig.text(.08,.075,'箭头为穿螺丝方向。每处的两颗螺丝上下排列，螺母从右半内侧送入。',fontproperties=font,fontsize=11,color='#456169')
fig.savefig(out/'V6_分体底座装配.png',facecolor=fig.get_facecolor());plt.close(fig)
