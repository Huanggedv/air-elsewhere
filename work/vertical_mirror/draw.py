import json
from pathlib import Path

root=Path(__file__).resolve().parents[2]
work=Path(__file__).resolve().parent
data=json.loads((root/'work/roof_v6/验证记录/装配路径与光路检查.json').read_text())['rays']
design=json.loads((root/'work/roof_v6/验证记录/尺寸与配合检查_V6.json').read_text())['laser_data']
for hit, source in zip(data,design):
    assert hit['laser']==source['id'] and hit['nominal']['hit']==source['target_mm']

def x(y):
    return 70+3.6*y

def y(z):
    return 546-2.75*(z-47.8)

pieces=['''<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="620" viewBox="0 0 1120 620">
<rect width="1120" height="620" fill="#f1f5f6"/>
<g font-family="PingFang SC, Arial, sans-serif" fill="#193245">
<text x="34" y="57" font-size="31" font-weight="700">竖直镜片，怎样接到顶上的光</text>
<text x="35" y="88" font-size="17" fill="#476376">从侧面看 · 灯光有横向分量，所以能碰到竖直镜面</text>
<rect x="31" y="112" width="677" height="481" rx="14" fill="white" stroke="#d0dde4"/>
<rect x="725" y="112" width="364" height="481" rx="14" fill="white" stroke="#d0dde4"/>
<text x="749" y="155" font-size="21" font-weight="700">现有平顶支架</text>
''']
def rect(px,py,w,h,fill):
    pieces.append(f'<rect x="{px}" y="{py}" width="{w}" height="{h}" fill="{fill}"/>')

def line(x0,y0,x1,y1,color,width=2,dash=None):
    style=f' stroke-dasharray="{dash}"' if dash else ''
    pieces.append(f'<path d="M{x0:.2f} {y0:.2f} L{x1:.2f} {y1:.2f}" stroke="{color}" stroke-width="{width}" fill="none" stroke-linecap="round"{style}/>')

def label(px,py,message,size=15,color="#193245",weight=400,anchor="start"):
    pieces.append(f'<text x="{px}" y="{py}" fill="{color}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{message}</text>')

rect(x(0),y(189.6),x(160)-x(0),10,"#93adbd")
rect(x(0),y(47.8),x(160)-x(0),5,"#c4d3dc")
line(x(80),y(184),x(80),y(53),"#80a0b4",4,"5 6")
label(x(80),y(53)-10,"方柱",13,"#547485",600,"middle")
colors=["#b8473b","#38699b","#14776b"]
layer=["上层","中层","下层"]
label_locations=[(453,134),(165,137),(532,138)]
for i,(ray,c,name) in enumerate(zip(data,colors,layer)):
    d=ray['nominal']
    origin=d['origin']
    hit=d['hit']
    px,py=(x(origin[1]),y(origin[2]))
    hx,hy=(x(hit[1]),y(hit[2]))
    # Project the existing Y/Z ray and reflection onto the side-view plane.
    line(hx, y(hit[2]+25.4), hx,y(hit[2]-25.4),"#385e70",6)
    line(px,py,hx,hy,c,3.8)
    line(hx,hy,hx+3.6*d['outgoing'][1]*27,hy-2.75*d['outgoing'][2]*27,c,2.3,"5 6")
    pieces.append(f'<circle cx="{hx:.2f}" cy="{hy:.2f}" r="5" fill="{c}" stroke="white" stroke-width="1.5"/>')
    pieces.append(f'<circle cx="{px:.2f}" cy="{py:.2f}" r="5" fill="{c}" stroke="white" stroke-width="1.5"/>')
    lx,ly=label_locations[i]
    label(lx,ly,ray['laser'],15,c,700)
    label(hx+(12 if i==1 else -12),hy+5,name,15,"#25465c",700,"start" if i==1 else "end")
    label(751,196+i*43,ray['laser'],19,c,700)
    label(800,196+i*43,f"斜向下，打到{name}镜片",16,"#2b4c60")
line(x(144),y(181),x(144),y(71),"#6c7d86",2,"3 8")
label(x(144)-4,y(68)+13,"直直下射的示意",13,"#586978",500,"end")
label(x(0)+2,575,"前",16,"#49687b",700)
label(x(160)-1,575,"后",16,"#49687b",700,"end")
pieces.append('<path d="M749 313 H1064" stroke="#d6e2e8"/>')
label(749,347,"图例",16,"#193245",700)
line(752,369,790,369,colors[0],4)
label(802,375,"入射光",15,"#3b596c")
line(752,396,790,396,colors[0],2,"5 6")
label(802,402,"反射方向",15,"#3b596c")
line(752,423,790,423,"#385e70",6)
label(802,429,"竖直镜片，侧面看是一条线",15,"#3b596c")
pieces.append('<path d="M749 450 H1064" stroke="#d6e2e8"/>')
label(749,482,"如果改成竖直向下照，",17,"#193245",700)
label(749,510,"光束就会沿着镜面旁边往下走。",17,"#193245",700)
label(749,557,"侧面投影 · 模型中位 · 实物需试配",14,"#526c7d")
pieces.append('</g></svg>')
(work/'side_view.svg').write_text('\n'.join(pieces))
