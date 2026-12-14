from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


OUT = Path(__file__).resolve().parents[2] / 'outputs/V6_方形湿区水盒'
FONT = '/System/Library/Fonts/Supplemental/Arial Unicode.ttf'
BOLD = '/System/Library/Fonts/STHeiti Medium.ttc'
INK = '#182d38'
MUTED = '#45616d'
LINE = '#bdcdd2'
TEAL = '#14686a'
BLUE = '#336ea2'
AMBER = '#ab662b'
PAPER = '#eef3f4'


class Diagram:
    def __init__(self, height):
        self.image = Image.new('RGB', (1240, height), PAPER)
        self.draw = ImageDraw.Draw(self.image)

    def text(self, x, y, value, size=22, color=INK, bold=False, anchor=None):
        font = ImageFont.truetype(BOLD if bold else FONT, size)
        self.draw.text((x,y), value, font=font, fill=color, anchor=anchor)

    def box(self, x0, y0, x1, y1, fill, edge=None, radius=0):
        bounds = (x0,y0,x1,y1)
        if radius:
            self.draw.rounded_rectangle(bounds, radius, fill=fill, outline=edge, width=2)
        else:
            self.draw.rectangle(bounds, fill=fill, outline=edge, width=2)

    def line(self, points, color, width=2):
        self.draw.line(points, fill=color, width=width, joint='curve')

    def down(self, x, y0, y1, color):
        self.line([(x,y0),(x,y1)], color, 3)
        self.draw.polygon([(x,y1),(x-6,y1-11),(x+6,y1-11)], fill=color)

    def hole(self, x, y, radius, color):
        self.draw.ellipse((x-radius,y-radius,x+radius,y+radius), fill='white', outline=color, width=4)

    def save(self, name):
        self.image.save(OUT / name)


def bridge_view():
    g = Diagram(892)
    g.text(37,23,'镜柱下面的六孔承重桥怎么装',40,bold=True)
    g.text(38,83,'从盒子正面看。轴座先锁到桥上，桥再放进盒子。',23,MUTED)
    g.box(36,126,1204,456,'white',LINE,12)
    g.text(58,145,'俯视 · 找到手上的六个孔',26,bold=True)

    # Actual bridge outline, holes and window from the V6 CAD, with y inverted.
    x0, y0, scale = 335, 377, 5.65
    def xy(x,y):
        return x0+x*scale, y0-y*scale
    def bridge_box(x1,y1,x2,y2,color,edge):
        a,b = xy(x1,y2)
        c,d = xy(x2,y1)
        g.box(a,b,c,d,color,edge)
    bridge_box(0,0,100,30,'#bfcfd4','#879fa7')
    bridge_box(8,8,92,22,'#f9fcfc','#91a7ad')
    bridge_box(92,0,100,30,'#e8c099','#ba8653')
    # Base plate outline, indicated only so all four bridge holes stay visible.
    ax,ay=xy(35,30)
    bx,by=xy(65,0)
    for corners in [[(ax,ay),(bx,ay)],[(ax,by),(bx,by)],[(ax,ay),(ax,by)],[(bx,ay),(bx,by)]]:
        g.line(corners,TEAL,2)
    for x,y in [(4,5),(4,25)]:
        g.hole(*xy(x,y),10,BLUE)
    for x in [39,61]:
        for y in [4,26]:
            g.hole(*xy(x,y),10,TEAL)

    g.text(58,223,'左端两个孔',23,BLUE,True)
    g.text(58,257,'向下锁到底座',20,MUTED)
    g.line([(197,254),(275,254),(325,236),(344,236)],BLUE)
    g.text(537,406,'中间四个孔固定方形轴座',20,TEAL,True,'mm')
    g.line([(627,393),(627,369),(663,354)],TEAL)
    g.text(941,223,'右端有凸出小脚',23,AMBER,True)
    g.text(941,257,'脚朝下，落在磨砂板上',20,MUTED)
    g.line([(934,254),(876,254)],AMBER)

    g.box(36,478,1204,856,'white',LINE,12)
    g.text(58,497,'从正面看 · 螺丝拧在哪里',26,bold=True)
    # Stylized section, with height enlarged to show the hardware and contact.
    g.box(110,760,1010,772,'#4b6570')
    g.box(117,666,222,760,'#bdcfd5','#76919b')
    g.box(222,724,845,737,'#9fc7cb','#61979b')
    g.box(815,737,838,760,'#b9ced4','#79939c')
    g.box(145,646,840,666,'#a8bdc4','#607e89')
    g.box(782,666,839,724,'#e8c099','#b98757')
    g.box(408,628,552,646,'#61a49c','#2c776f')
    g.box(448,592,511,628,'#96c5bd','#2c776f',6)
    g.box(474,548,485,608,'#385561')

    g.down(177,616,702,BLUE)
    g.box(168,673,186,682,'#7693b0')
    for x in [426,535]:
        g.down(x,608,679,TEAL)
        g.box(x-7,668,x+7,677,'#71a79f')
    g.text(212,580,'左端锁在两个底座凸台',20,BLUE,True)
    g.line([(232,611),(191,626)],BLUE)
    g.text(568,549,'方柱插进轴座，方柱可以转',21,TEAL,True)
    g.line([(552,574),(496,576)],TEAL)
    g.text(572,607,'四孔方轴座固定在桥上',21,TEAL,True)
    g.line([(561,622),(551,635)],TEAL)
    g.text(862,677,'脚从上面压住磨砂板',20,AMBER,True)
    g.line([(852,708),(827,717)],AMBER)
    g.text(540,703,'磨砂亚克力',19,TEAL,True)
    g.text(60,802,'先在桌上把轴座和桥锁好，螺母从桥下托住。再把左端放到底座凸台，右脚落板。',23,MUTED)
    g.save('V6_mirror_bridge_install.png')


def water_view():
    g = Diagram(650)
    g.text(37,23,'方形水盒和宽口防溅盖',40,bold=True)
    g.text(38,83,'外形 70 × 76 × 110 mm · 直接放在右后方的最底板上',23,MUTED)
    g.box(36,126,622,598,'white',LINE,12)
    g.box(642,126,1204,598,'white',LINE,12)
    g.text(57,145,'盖子俯视',27,bold=True)
    g.text(664,145,'盒内俯视',27,bold=True)

    scale = 4.35
    x0, y0 = 98, 546
    def local(x,y):
        return x0+x*scale,y0-y*scale
    def rect(x1,y1,x2,y2,color,edge=None):
        a,b = local(x1,y2)
        c,d = local(x2,y1)
        g.box(a,b,c,d,color,edge)
    rect(0,0,70,76,'#5a7f86','#416972')
    for a,b in [(6,26),(50,70)]:
        rect(8,a,62,b,'#d1edf1')
        g.text(*local(35,(a+b)/2),'54 × 20 mm',22,TEAL,True,'mm')
    rect(30,68,40,76,'#d1edf1')
    g.text(*local(35,38),'中间挡水花',22,'white',True,'mm')
    x,y=local(35,76)
    g.line([(x,y),(x,198),(425,198)],AMBER,2)
    g.text(432,187,'电线缺口',20,AMBER,True)
    g.text(423,259,'宽出雾口',20,TEAL,True)
    g.text(423,293,'前后各一个',18,MUTED)
    g.text(423,443,'四个定位脚',20,TEAL,True)
    g.text(423,471,'在盖子背面',18,MUTED)

    scale=2.42
    x0,y0=680,574
    rect(0,0,200,160,'#dee8ea','#8ea8b0')
    rect(14,14,186,146,'#eaf1f3','#a1b5bd')
    rect(20,15,110,145,'#deeeed','#8db8b7')
    rect(108,14,110,146,'#8fadad')
    rect(10,65,110,95,'#aebfc4','#7896a2')
    rect(113,65,183,141,'#b6dce3','#5b9da5')
    g.text(*local(148,113),'方形水盒',20,TEAL,True,'mm')
    g.text(*local(148,96),'放在下层底板',16,MUTED,False,'mm')
    g.text(*local(58,80),'承重桥',19,INK,True,'mm')
    g.text(*local(59,45),'左侧磨砂板',18,TEAL,True,'mm')
    g.text(*local(150,33),'右边留空',18,TEAL,True,'mm')
    g.text(1004,183,'背面',17,MUTED)
    g.save('V6_square_tank_lid_top_view.png')


bridge_view()
water_view()
