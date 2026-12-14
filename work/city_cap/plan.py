import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
OUT = HERE.parents[1]/'outputs/V6_快打城市顶盖'
plan = json.loads((HERE/'plan.json').read_text())
image = Image.new('RGB',(1430,970),'#f7f6f2')
draw = ImageDraw.Draw(image)
font_path = '/System/Library/Fonts/STHeiti Medium.ttc'
hero, heading, body, label = [ImageFont.truetype(font_path,n) for n in (63,33,26,21)]
ink, muted, accent = '#191e22','#495559','#934d38'
draw.text((81,57),'Air, Elsewhere',font=hero,fill=ink)
draw.text((85,158),'城市顶盖 · 安装俯视',font=heading,fill=ink)
draw.line((82,231,1347,231),fill='#a6acab',width=2)

def point(p):
    return (92+p[0]*3.57,853-p[1]*3.57)

deck = [(0,0),(200,0),(200,160),(163,160),(163,136),
        (151,136),(151,160),(0,160)]
draw.polygon([point(p) for p in deck],fill='#deded8',outline=muted,width=2)
draw.polygon([point(p) for p in plan['outline']],fill='#323d43',outline=ink,width=2)
for number, item in enumerate(plan['towers'],2):
    _, (x,y,X,Y),_,_ = item
    draw.rectangle([point((x,Y)),point((X,y))],fill='#abb3b3')
    draw.text(point(((x+X)/2,(y+Y)/2)),f'{number:02d}',font=body,fill=ink,anchor='mm')
for x,y in [(16,16),(184,16),(16,144),(184,144)]:
    u,v = point((x,y))
    draw.ellipse((u-6,v-6,u+6,v+6),outline=muted,width=2)
x1,y1 = point((122,119))
x2,y2 = point((122,143))
draw.line((x1,y1,x2,y2),fill=accent,width=6)
draw.line((x2,y2,623,y2,623,406),fill=accent,width=2)
draw.text((634,385),'出线口',font=label,fill=accent)
draw.text(point((172,88)),'平顶',font=body,fill=muted,anchor='mm')
draw.text((98,883),'前侧 · 200 mm',font=label,fill=muted)
draw.text((90,250),'后侧',font=label,fill=muted)

notes = [
    ('01  主罩', '盖在现有平顶上，可整件抬起。', '断电先试放，线束从右后侧退出。'),
    ('02–04  楼顶', '按编号放在罩顶，用薄双面胶固定。', '每座楼有竖纹的一面朝前。'),
    ('58 mm  罩内净高', '从平顶量到最高的接头或弯线。', '盖好后应能落平，线束不受压。')
]
for i,(title,line1,line2) in enumerate(notes):
    y = 304+191*i
    draw.text((874,y),title,font=heading,fill=ink)
    draw.text((876,y+60),line1,font=body,fill=muted)
    draw.text((876,y+100),line2,font=body,fill=muted)
    if i<2:
        draw.line((876,y+156,1346,y+156),fill='#cfd1ca',width=1)

image.save(OUT/'Skyline_Placement.png')
