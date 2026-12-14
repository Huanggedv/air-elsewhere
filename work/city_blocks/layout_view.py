import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1]/'outputs/V6_抽象层叠城市顶盖'
blocks = json.loads((HERE/'layout.json').read_text())['blocks']
paper, ink, muted, accent = '#f8f6ef','#1d2528','#4c595c','#97664c'
image = Image.new('RGB',(1510,1080),paper)
draw = ImageDraw.Draw(image)
font = '/System/Library/Fonts/STHeiti Medium.ttc'
title, sub, body, small = [ImageFont.truetype(font,n) for n in (61,32,25,20)]
draw.text((74,56),'Air, Elsewhere',font=title,fill=ink)
draw.text((79,142),'抽象层叠城市 · 安装图',font=sub,fill=ink)
draw.line((76,209,1430,209),fill='#a8aeaa',width=2)

def plan_point(p):
    return (83+p[0]*3.55,858-p[1]*3.55)

deck = [(0,0),(200,0),(200,160),(163,160),(163,136),
        (151,136),(151,160),(0,160)]
draw.polygon([plan_point(p) for p in deck],fill='#e8e6de',outline=muted,width=2)
for x,y in [(16,16),(184,16),(16,144),(184,144)]:
    u,v = plan_point((x,y))
    draw.ellipse((u-5,v-5,u+5,v+5),outline=muted,width=2)
for i,(_, (x,y,X,Y), h, slits) in enumerate(blocks,1):
    functional = i <= 4
    fill, fg = ('#354348','#fffdf6') if functional else ('#b8c0be',ink)
    draw.rectangle((plan_point((x,Y)),plan_point((X,y))),fill=fill)
    cx,cy = plan_point(((x+X)/2,(y+Y)/2))
    draw.text((cx,cy-12),f'{i:02d}',font=body,fill=fg,anchor='mm')
    draw.text((cx,cy+15),f'{h:g} mm',font=small,fill=fg,anchor='mm')
    for side,(lo,hi) in slits.items():
        if side == 'left':
            a,b = (x,lo),(x,hi)
        elif side == 'right':
            a,b = (X,lo),(X,hi)
        elif side == 'front':
            a,b = (lo,y),(hi,y)
        else:
            a,b = (lo,Y),(hi,Y)
        draw.line([plan_point(a),plan_point(b)],fill=accent,width=6)

draw.text((86,248),'后侧',font=small,fill=muted)
draw.text((87,879),'前侧 · 顶板宽 200 mm',font=small,fill=muted)
draw.line((87,944,124,944),fill=accent,width=6)
draw.text((138,931),'罩子底缘出线口，套罩前先把线放进去。',font=small,fill=muted)

right = 872
draw.text((right,268),'前视轮廓',font=sub,fill=ink)
scale = 2.65
baseline = 543
def elev(x,z):
    return (right+x*scale,baseline-z*scale)
for i in sorted(range(len(blocks)),key=lambda j: blocks[j][1][1],reverse=True):
    _,(x,y,X,Y),height,_ = blocks[i]
    shade = '#354348' if i<4 else '#aeb9b9'
    draw.rectangle([elev(x,height),elev(X,0)],fill=shade,outline=paper,width=2)
draw.line((right,baseline,right+200*scale,baseline),fill=ink,width=2)
draw.text((right,570),'高度从 7 到 68 mm，几组方块前后错开。',font=small,fill=muted)

draw.line((right,638,1429,638),fill='#bbc0b9',width=1)
draw.text((right,672),'01–04   直接罩住元件',font=sub,fill=ink)
draw.text((right,729),'01、02、04 盖模块，03 盖舵机。',font=body,fill=muted)
draw.text((right,777),'按编号放下，每块都可单独拿起。',font=body,fill=muted)
draw.line((right,835,1429,835),fill='#bbc0b9',width=1)
draw.text((right,870),'05–10   低矮体块',font=sub,fill=ink)
draw.text((right,927),'按图留缝，底部可用薄双面胶固定。',font=body,fill=muted)

image.save(OUT/'City_Blocks_Layout.png')
