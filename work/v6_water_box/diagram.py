from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'outputs/V6_湿区高水盒'
img=Image.new('RGB',(1330,925),'#eef3f4')
d=ImageDraw.Draw(img)
regular='/System/Library/Fonts/Supplemental/Arial Unicode.ttf'
bold='/System/Library/Fonts/STHeiti Medium.ttc'
ink='#1d3743'
muted='#476572'
teal='#12666b'
water='#a2cfdd'
stroke='#528797'
wet_dark='#357d91'
rust='#a0522e'

def text(x,y,s,n=22,c=ink,b=False,a=None):
    d.text((x,y),s,font=ImageFont.truetype(bold if b else regular,n),fill=c,anchor=a)
def box(x,y,w,h,c,outline=None,r=10):
    if r:
        d.rounded_rectangle((x,y,x+w,y+h),r,fill=c,outline=outline,width=2)
    else:
        d.rectangle((x,y,x+w,y+h),fill=c,outline=outline,width=2)
def line(pts,c,w=3):
    d.line(pts,fill=c,width=w,joint='curve')
def disk(cx,cy,r,c,stroke=None):
    d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=c,outline=stroke,width=2)
def arrow(x,y,c,mode='up'):
    pts = [(x,y),(x-5,y+10),(x+5,y+10)] if mode=='up' else [(x,y),(x-10,y-5),(x-10,y+5)]
    d.polygon(pts,fill=c)

text(33,22,'湿区高水盒怎么放',42,ink,True)
text(34,79,'V6 200 × 160 mm 方盒  ·  水盒直接落在右后方的最底板上。',22,muted)

box(34,129,602,646,'#ffffff','#d3e0e4')
box(654,129,642,646,'#ffffff','#d3e0e4')
text(55,151,'①  俯视摆放',27,ink,True)
text(676,151,'②  水盒侧面剖视',27,ink,True)

# Plan, nominal shell coordinates in millimetres.
scale=2.34
ox,oy=97,668
def xy(x,y):return ox+scale*x,oy-scale*y
def plan_rect(x0,y0,x1,y1,color,edge=None):
    x,y=xy(x0,y1)
    box(x,y,scale*(x1-x0),scale*(y1-y0),color,edge,0)
plan_rect(0,0,200,160,'#dbe5e8','#8ea9b3')
plan_rect(14,14,186,146,'#f4f8f9','#a3babe')
plan_rect(110,14,186,146,'#e7f2f6','#a3babe')
plan_rect(20,15,110,145,'#e2f1f0','#97c2c2')
plan_rect(20,64,100,144,'#d5e8ed','#b6d0d8')
plan_rect(108,14,110,146,'#789c9c')
plan_rect(10,65,110,95,'#b4c3ca','#8ba3ae')
xc,yc=xy(60,80)
d.ellipse((xc-42*scale,yc-42*scale,xc+42*scale,yc+42*scale),outline='#718d9c',width=2)
disk(xc,yc,7,'#365363')
text(128,482,'镜柱',18,ink,True)
text(128,510,'周围要留转动空间',17,muted)
ax,ay=xy(146.5,106)
disk(ax,ay,35*scale,'#acd4df','#4d8a9d')
disk(ax,ay,34*scale,'#e4f2f5','#548f9f')
disk(ax,ay,23*scale,'#f7fbfc','#82adbb')
text(ax,ay-12,'雾化头',19,teal,True,'mm')
text(ax,ay+16,'装在高水盒内',17,teal,False,'mm')
text(153,587,'左侧磨砂板',20,teal,True)
text(153,613,'90 × 130 mm',17,muted)
text(393,526,'右侧直接向雾腔敞开',18,wet_dark,True)
text(331,690,'前面',19,muted,False,'mm')
# Suggested cable exit at the rear edge of the removable dry bottom plate.
xx,yy=xy(55,160)
line([(xx-9,yy),(xx+9,yy)],teal,7)
line([(xx,yy),(xx,yy-28),(260,yy-28)],teal,2)
text(269,245,'USB 可从左后底板出线',18,teal,True)
text(269,269,'这里需另开线缺口',16,muted)
text(521,272,'背面',18,muted)
text(58,725,'磨砂板在 LED 上方。右边水盒与雾化头一起取出。',19,muted)

# Section through vessel. The drawn water surface is schematic.
base_y=631
upper_y=249
xL,xR=841,1065
floor_y=base_y-11
box(xL,upper_y,xR-xL,base_y-upper_y,'#c0d7dd','#5b8793',4)
box(xL+11,upper_y-4,xR-xL-22,floor_y-upper_y+4,'#fbfdfe',None,1)
box(xL+11,411,xR-xL-22,floor_y-411,'#a5d2df',None,1)
# The existing bottom plate carries the cup; the raised diffuser ends at the divider.
box(681,631,585,10,'#46636e',None,0)
diffuser_y=465
box(681,diffuser_y,136,9,'#a9ccd1','#699ea3',0)
box(813,diffuser_y+9,6,157,'#789c9c',None,0)
line([(720,diffuser_y),(720,426),(744,410)],teal,2)
text(680,381,'磨砂板',19,teal,True)
line([(707,512),(798,512)],'#c98f49',6)
text(705,529,'LED 灯板',17,muted)
# Unit and cable along the inside sidewall, exiting over the cup rim.
box(895,553,117,63,'#517988','#345563',8)
text(953,583,'雾化头',17,'#ffffff',True,'mm')
line([(1002,575),(1028,552),(1028,353),(1036,263),(1075,209),(1104,207)],'#314e5b',4)
arrow(1107,207,'#314e5b','right')
# Removable central baffle shown across a section where two vent channels appear.
line([(833,242),(866,242)],teal,6)
line([(884,242),(1025,242)],teal,8)
line([(1042,242),(1073,242)],teal,6)
for vent in [875,1033]:
    line([(vent,235),(vent,211)],wet_dark,3)
    arrow(vent,202,wet_dark,'up')
text(786,201,'雾 ↑',18,teal,True)
line([(1090,249),(1090,631)],muted,2)
line([(1082,249),(1098,249)],muted,2)
line([(1082,631),(1098,631)],muted,2)
text(1107,411,'110 mm 高',22,ink,True)
text(1107,445,'外径 68 mm',19,muted)
text(1107,472,'内径 62 mm',19,muted)
text(1107,228,'电线从盖边出',19,teal,True)
text(1107,267,'盖中央挡水花',19,teal,True)
text(1107,293,'雾由四周出来',17,muted)
text(864,420,'水位示意',17,'#315d71',True)
text(698,654,'现有最底板',20,teal,True)
text(688,698,'相同的水盒改坐在最底板上，杯口降低约 48 mm。',19,muted)
text(688,727,'先在盒外试漏、试喷雾，再放回右后方。',19,muted)

box(34,807,1262,77,'#284e5a',None,10)
text(55,821,'左边用磨砂板扩光，右边的水盒由现有最底板承重。',22,'#ffffff',True)
text(55,851,'水位按雾化头说明设定。雾化器插头和电源放在盒外，Feather 和面包板走左侧。',18,'#e1eff2')
img.save(OUT/'V6_高水盒与USB走线.png')
