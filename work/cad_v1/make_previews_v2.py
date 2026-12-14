import os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
os.environ['MPLCONFIGDIR']=str(ROOT/'work/cad_v1/mpl-cache')
import json, math
import numpy as np
import trimesh
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from PIL import Image,ImageDraw,ImageFont
OUT=ROOT/'outputs'/'光雾装置_两盘合并_V2'
report=json.loads((OUT/'尺寸与网格检查.json').read_text())
geo=json.loads((ROOT/'work/cad_v1/render_geometry.json').read_text())
assembly=json.loads((ROOT/'work/cad_v1/assembly.json').read_text())
fontfile=next(p for p in ['/System/Library/Fonts/PingFang.ttc','/System/Library/Fonts/STHeiti Medium.ttc','/System/Library/Fonts/Supplemental/Arial Unicode.ttf'] if Path(p).exists())
def font(n):return ImageFont.truetype(fontfile,n)
def shaded(ax,mesh,color=(.18,.23,.27),alpha=1):
    e,a=np.radians([ax.elev,ax.azim]);view=np.array([math.cos(e)*math.cos(a),math.cos(e)*math.sin(a),math.sin(e)])
    visible=(mesh.face_normals@view)>1e-7
    light=np.array([-.4,-.5,1.0]);light/=np.linalg.norm(light)
    lum=.42+.58*np.clip(mesh.face_normals@light,0,1)
    base=np.array(color);base=base[None,:] if base.ndim==1 else base
    rgb=np.clip(base*(.65+lum[:,None]*1.1),0,1)
    fc=np.concatenate([rgb,np.full((len(rgb),1),alpha)],axis=1)
    p=Poly3DCollection(mesh.vertices[mesh.faces[visible]],facecolors=fc[visible],edgecolors='none',linewidths=0,antialiaseds=False,zsort='average')
    ax.add_collection3d(p)
def setup(ax,bounds,elev=28,azim=-55,zoom=1.1):
    lo,hi=np.array(bounds);mid=(lo+hi)/2;r=max(hi-lo)/2*zoom
    ax.set_xlim(mid[0]-r,mid[0]+r);ax.set_ylim(mid[1]-r,mid[1]+r);ax.set_zlim(mid[2]-r,mid[2]+r)
    ax.set_box_aspect((1,1,1));ax.set_proj_type('ortho');ax.view_init(elev,azim);ax.axis('off')

ordered=sorted(report['parts'])
W,H=2100,2000
sheet=Image.new('RGB',(W,H),'#eef1f3');draw=ImageDraw.Draw(sheet)
draw.text((55,36),'试打 V2 · 两盘合并 · 真实 STL 几何预览',font=font(48),fill='#263b48')
draw.text((58,105),'单位 mm｜11种零件、共两盘｜不同卡片比例不同，打印按3MF的100%尺寸',font=font(26),fill='#627887')
for i,code in enumerate(ordered):
    col=i%3;row=i//3;x=38+col*690;y=170+row*450
    card=Image.new('RGB',(660,426),'white');dc=ImageDraw.Draw(card)
    dc.text((20,15),code.split('_')[0]+'  '+report['parts'][code]['description'].split(' / ')[0],font=font(23),fill='#1e3544')
    tm=trimesh.load_mesh(OUT/'STL'/f'{code}.stl')
    fig=plt.figure(figsize=(6.4,2.7),dpi=100);ax=fig.add_subplot(111,projection='3d')
    setup(ax,tm.bounds,elev=32,zoom=1.00);shaded(ax,tm)
    fig.subplots_adjust(0,0,1,1);p=ROOT/'work/cad_v1'/f'part-{i}.png';fig.savefig(p,dpi=100,facecolor='white');plt.close(fig)
    card.paste(Image.open(p).convert('RGB'),(10,65))
    sizes=' × '.join(f'{v:g}' for v in report['parts'][code]['print_bbox_mm'])
    dc.text((22,348),sizes+' mm',font=font(25),fill='#174f68')
    n=report['parts'][code]['quantity_for_one_test_set']
    dc.text((22,386),f'试打一套：{n}件'+('｜与第二盘一起打' if code.startswith('09') else ''),font=font(20),fill='#7c6652' if code.startswith('09') else '#6a7b85')
    sheet.paste(card,(x,y))
draw=ImageDraw.Draw(sheet);x,y=1420,1520
draw.text((x,y),'先开 01_START 这盘',font=font(30),fill='#1b6675')
for j,line in enumerate(['量规 → 看实际配合','舵机座 → 看耳朵是否落稳','第二盘含一组镜面与激光槽','激光槽等尺寸试过再定型']):draw.text((x,y+65+j*47),line,font=font(25),fill='#526975')
sheet.save(OUT/'零件预览与尺寸.png')

# Real geometry in assembly space; the optional mirror is shown only as an outline.
def nat_mesh(code,translation,rotation):
    d=geo[code];m=trimesh.Trimesh(np.array(d['v']),np.array(d['f']),process=False)
    T=trimesh.transformations.euler_matrix(*np.radians(rotation),axes='sxyz');T[:3,3]=translation;m.apply_transform(T);return m
def assembly_view(exploded=False):
    fig=plt.figure(figsize=(11,10),dpi=130);ax=fig.add_subplot(111,projection='3d')
    extra={'04_square_shaft_clamp_back':(-40,0,30),'03_square_shaft_clamp_front':(40,0,30),'05_mirror_tray_50p8':(100,0,30),
           '07_journal_square_socket':(0,0,11),'06_square_shaft_TEST_90mm':(0,0,25)} if exploded else {}
    allv=[];meshes=[];facecolors=[];labels=[]
    for spec in assembly:
        code=spec['code'];off=np.array(spec['offset_mm'])+extra.get(code,(0,0,0))
        tm=nat_mesh(code,off,spec['rotation_deg']);allv.append(tm.vertices)
        colors={'08_plain_thrust_seat':(.22,.27,.31),'07_journal_square_socket':(.22,.40,.43),'06_square_shaft_TEST_90mm':(.12,.19,.23),
                '04_square_shaft_clamp_back':(.21,.28,.32),'03_square_shaft_clamp_front':(.19,.37,.42),'05_mirror_tray_50p8':(.28,.33,.36)}
        meshes.append(tm);facecolors.append(np.tile(colors[code],(len(tm.faces),1)))
        if exploded:
            cen=tm.bounds.mean(axis=0);txt=code[:2]
            if code.startswith(('07','08')):cen[0]-=25;posZ=cen[2]
            else:posZ=tm.bounds[1,2]+8
            labels.append((cen[0],cen[1]-12,posZ,txt))
    allv=np.concatenate(allv);setup(ax,[allv.min(0),allv.max(0)],elev=22 if exploded else 18,azim=-68 if exploded else 65,zoom=1.04)
    combined=trimesh.util.concatenate(meshes);shaded(ax,combined,np.vstack(facecolors))
    for x,y,z,txt in labels:ax.text(x,y,z,txt,color='#0c6170',fontsize=20,weight='bold',ha='center',zorder=100)
    fig.subplots_adjust(0,0,1,1)
    path=ROOT/'work/cad_v1'/('exploded.png' if exploded else 'assembled.png');fig.savefig(path,dpi=130,facecolor='white');plt.close(fig);return Image.open(path).convert('RGB')

left=assembly_view(False);right=assembly_view(True)
canvas=Image.new('RGB',(2400,1600),'white');d=ImageDraw.Draw(canvas)
d.text((55,35),'一片镜面的试装关系 · 先手动试转，不接舵盘',font=font(48),fill='#243b49')
d.text((58,105),'图中颜色用于区分零件；实际可以全部用黑色打印。编号对应STL文件。',font=font(27),fill='#637b88')
canvas.paste(left.resize((1050,955)),(0,165));canvas.paste(right.resize((1300,1182)),(1080,100))
d=ImageDraw.Draw(canvas);d.text((75,170),'试装后（尚未贴镜片）',font=font(33),fill='#253e4b');d.text((1190,170),'拆解关系',font=font(33),fill='#253e4b')
lines=[
'08 底座固定到板/夹具；07 圆轴颈向下插入，宽肩落在凸台承重。',
'06 方轴插入07的方孔到底；03/04两半夹环夹在方轴上，可调高度。',
'05 托盘先用 M3×12 螺丝接到03，螺丝头进入沉台，之后再贴镜片。',
'03里的两颗连接螺母须先装入；03/04用另外两颗 M3×20＋螺母夹紧。',
'夹环闭合后保留约0.4mm分缝，不要硬拧到两半完全贴合。90mm轴是短样。']
for j,line in enumerate(lines):d.text((70,1280+j*55),line,font=font(28),fill='#37515e')
canvas.save(OUT/'镜片短轴试装示意.png')
print('Wrote previews')
