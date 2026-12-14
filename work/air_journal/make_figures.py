import json
import math
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageOps
import pypdfium2

ROOT = Path.cwd()
WORK = ROOT / 'work/air_journal'
ASSETS = WORK / 'import/Air, Elsewhere - Process Journal/assets'
PHOTOS = Path('/Users/chloe_huang/Pictures/Photos Library.photoslibrary/resources/derivatives')
SOURCES = dict(line.split('\t') for line in (WORK / 'photo_manifest.tsv').read_text().splitlines())
REGULAR = '/System/Library/Fonts/Supplemental/Arial.ttf'
BOLD = '/System/Library/Fonts/Supplemental/Arial Bold.ttf'
INK = '#171b23'
MUTED = '#475263'
PAPER = '#f7f8f8'
LINE = '#a7b2c1'
BLUE = '#24569d'
RUST = '#a2432b'

def font(size, bold=False):
    return ImageFont.truetype(BOLD if bold else REGULAR, size)

def write(d, xy, words, size=28, color=INK, bold=False, **kw):
    d.multiline_text(xy, words, font=font(size,bold), fill=color, spacing=6, **kw)

def frame(title, subtitle, height):
    im = Image.new('RGB',(1440,height),PAPER)
    d = ImageDraw.Draw(im)
    write(d,(48,35),title,49,bold=True)
    write(d,(50,98),subtitle,27,MUTED)
    d.line((50,149,1390,149),fill=LINE,width=2)
    return im,d

def box(d,x,y,w,h,title,detail='',tone=INK):
    d.rounded_rectangle((x,y,x+w,y+h),radius=15,fill='#ffffff',outline=LINE,width=2)
    write(d,(x+21,y+17),title,28,tone,True)
    if detail:
        write(d,(x+21,y+59),detail,24,MUTED)

def arrow(d,*points,color=MUTED):
    d.line(points,fill=color,width=4,joint='curve')
    (xa,ya),(x,y) = points[-2:]
    a = math.atan2(y-ya,x-xa)
    d.polygon([(x,y),(x-15*math.cos(a-.53),y-15*math.sin(a-.53)),(x-15*math.cos(a+.53),y-15*math.sin(a+.53))],fill=color)

def strip(name, items):
    w,h=1440,590
    im=Image.new('RGB',(w,h),PAPER)
    d=ImageDraw.Draw(im)
    col=(w-30-14*(len(items)-1))//len(items)
    for i,(key,label) in enumerate(items):
        x=15+i*(col+14)
        with Image.open(PHOTOS / SOURCES[key]) as raw:
            photo=ImageOps.contain(ImageOps.exif_transpose(raw).convert('RGB'),(col,525))
        im.paste(photo,(x+(col-photo.width)//2,10+(525-photo.height)//2))
        write(d,(x+col//2,549),label,26,MUTED,True,anchor='mt',align='center')
    im.save(ASSETS / (name+'.jpg'),quality=88,optimize=True)

def existing(src,name):
    with Image.open(ROOT / 'outputs' / src) as raw:
        photo=ImageOps.contain(raw.convert('RGB'),(1440,1100))
    photo.save(ASSETS/(name+'.jpg'),quality=88,optimize=True)

strip('fit-tests', [('01-fit-check','Fit and clearance coupon'),('02-shaft-test','Square shaft and lower support')])
strip('lid-drive', [('03-servo-bracket','Printed servo clamp'),('05-drive-horn','Horn in the lid cutout'),('06-shaft-dry-fit','Shaft dry fit')])
strip('mirror-hardware', [('07-mirror-tray','Mirror tray and screw access'),('08-mirror-hardware','Fasteners behind the tray'),('09-mirror-column','Three-mirror column')])
strip('bench-wiring', [('11-breadboard','Feather and AHCT125'),('12-led-input-output','Matrix input and output labels'),('13-power-terminal','5 V terminal polarity')])
strip('wet-dry-tests', [('17-mist-test','Nov 27 · Open-cup mist test'),('10-support-bridge','Nov 28 · Support bridge'),('18-open-base','Nov 28 · Open-base layout')])
strip('matrix-test', [('16-capacitor','Polarized bulk capacitor'),('15-led-matrix','8 × 8 LED matrix and power lead')])
existing('光雾镜面装置-实际材料效果图-v1.png','early-concept')
existing('V6_方形湿区水盒/V6_square_tank_lid_top_view.png','waterbox-lid')
existing('V6_分体底座/V6_分体底座装配.png','split-base')

im,d=frame('How the ambient display works','Two inputs drive two different physical changes.',765)
box(d,56,190,275,132,'Open-Meteo','Hourly PM2.5\nand wind speed')
box(d,395,190,340,132,'Time-aligned samples','96 paired hours stored\nfor the showcase loop')
box(d,793,190,589,132,'Feather ESP32 V2','Read adjacent hourly samples and interpolate.\nAdvance four Berkeley days in four minutes.')
arrow(d,(331,256),(395,256))
arrow(d,(735,256),(793,256))
box(d,56,420,625,136,'PM2.5 → color','Lower values appear cold blue. Higher values\nshift to red-orange. Columns carry a luminance wave.',BLUE)
box(d,757,420,625,136,'Wind speed → motion','Wind changes the period of a bounded servo sweep.\nThe horn turns the square mirror shaft back and forth.',RUST)
arrow(d,(1050,322),(1050,373),(365,373),(365,420),color=BLUE)
arrow(d,(1080,322),(1080,420),color=RUST)
box(d,56,619,625,101,'64 LEDs → frosted acrylic','Diffusion blends individual pixels into a field of light.',BLUE)
box(d,757,619,625,101,'MG90S → mirror planes','Changing mirror angles alter the reflections.',RUST)
arrow(d,(365,556),(365,619),color=BLUE)
arrow(d,(1080,556),(1080,619),color=RUST)
im.save(ASSETS/'system-overview.png')

im,d=frame('Signal and power paths','The breadboard bench setup used USB for Feather and regulated 5 V for the loads.',735)
box(d,56,203,311,222,'Feather ESP32 V2','USB-C power + serial\n\nGPIO 27  ·  LED data\nGPIO 33  ·  Servo PWM')
box(d,465,203,407,222,'SN74AHCT125 at 5 V','Pin 2 in → pin 3 out\nPin 5 in → pin 6 out\n\n0.1 µF across supply pins')
box(d,1039,193,344,113,'WS2812B matrix','330 Ω series → DIN',BLUE)
box(d,1039,334,344,113,'MG90S servo','PWM → signal lead',RUST)
arrow(d,(367,285),(465,285),color=BLUE)
arrow(d,(367,358),(465,358),color=RUST)
arrow(d,(872,285),(954,285),(954,251),(1039,251),color=BLUE)
arrow(d,(872,358),(954,358),(954,391),(1039,391),color=RUST)
box(d,56,500,536,112,'External regulated +5 V','Supplies AHCT125, matrix and servo.')
box(d,661,500,721,112,'Matrix supply and common ground','1000 µF across matrix 5 V and GND near its input.')
arrow(d,(592,557),(661,557))
write(d,(60,655),'All four devices share GND. The mist module is powered separately.',28,MUTED)
im.save(ASSETS/'signal-and-power.png')

im,d=frame('From power-on to continuous playback','Showcase firmware uses a verified recording stored on the controller.',668)
box(d,55,205,263,128,'Power on','Wait about\n3 seconds.')
box(d,394,205,274,128,'Load 96 hours','Read the built-in\nBerkeley recording.')
box(d,744,205,292,128,'Interpolate','Blend adjacent\nhourly values.')
box(d,1112,205,271,128,'Render','Update LED wave\nand servo PWM.')
for a,b in [(318,394),(668,744),(1036,1112)]: arrow(d,(a,266),(b,266))
box(d,744,425,291,123,'Advance time','Wrap from hour 96\nto hour 1.')
arrow(d,(1250,333),(1250,488),(1035,488))
arrow(d,(755,425),(702,425),(702,375),(880,375),(880,333))
write(d,(60,427),'USB service path',30,bold=True)
write(d,(60,474),'Connect → change settings → start or stop.\nBench adjustments can override the running loop.',26,MUTED)
write(d,(60,591),'Continuous playback has no live network dependency.',27,MUTED)
im.save(ASSETS/'firmware-flow.png')

im,d=frame('Four days of Berkeley data','Open-Meteo hourly series · November 23–26, 2026 · Berkeley local time',726)
data=json.loads((ROOT/'outputs/V6_展演控制台/dist/recording.json').read_text())['samples']
for k,top,bot,max_y,step,label,color in [(0,201,382,40,10,'PM2.5 (µg/m³)',RUST),(1,464,645,15,5,'Wind speed (km/h)',BLUE)]:
    x0,x1=109,1381
    write(d,(x0,top-37),label,26,color,True)
    pos=lambda n:x0+(x1-x0)*n/96
    for v in range(0,max_y+1,step):
        y=bot-v/max_y*(bot-top)
        d.line((x0,y,x1,y),fill='#dce1e7',width=2)
        d.text((x0-14,y),str(v),font=font(22),fill=MUTED,anchor='rm')
    for j in range(0,97,24):
        d.line((pos(j),top,pos(j),bot),fill=LINE,width=2)
    d.line([(pos(i),bot-row[k]/max_y*(bot-top)) for i,row in enumerate(data)],fill=color,width=4,joint='curve')
    if k==1:
        for j,day in enumerate([23,24,25,26]):
            d.text((pos(j*24+12),bot+18),f'Nov {day}',font=font(24,True),fill=MUTED,anchor='mt')
im.save(ASSETS/'berkeley-data.png')

doc=pypdfium2.PdfDocument('/Users/chloe_huang/Downloads/TDF PhysComp Project 2 Brief - Ambient Display-2.pdf')
doc[1].render(scale=1.15).to_pil().save(WORK/'brief-page-2.png')
