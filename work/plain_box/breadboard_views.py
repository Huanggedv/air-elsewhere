from pathlib import Path
from xml.sax.saxutils import escape

OUT = Path("work/plain_box")
INK = "#172b3b"
MUTED = "#4b6374"
TEAL = "#126c60"
VIOLET = "#6654a2"
RED = "#ae442b"
GROUND = "#2c3f52"
GOLD = "#cb8b35"
BORDER = "#d5dfe5"


class Drawing:
    def __init__(self, width, height):
        self.items = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
            f'<rect width="{width}" height="{height}" fill="#f1f5f6"/>',
            '<g font-family="PingFang SC, Arial, sans-serif">',
        ]

    def rect(self, x, y, w, h, fill, stroke="none", radius=0):
        self.items.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{stroke}"/>')

    def line(self, path, color, width=2):
        self.items.append(f'<path d="{path}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round"/>')

    def shape(self, path, fill, stroke="none"):
        self.items.append(f'<path d="{path}" fill="{fill}" stroke="{stroke}" stroke-linejoin="round"/>')

    def dot(self, x, y, r, fill, stroke="none"):
        self.items.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}"/>')

    def text(self, x, y, value, size=16, fill=INK, weight=400, anchor="start"):
        self.items.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}">{escape(value)}</text>')

    def save(self, name):
        (OUT / name).write_text("\n".join(self.items + ["</g></svg>"]))


d = Drawing(1120, 570)
d.text(36, 55, "Feather 怎么插进面包板", 33, weight=700)
d.text(37, 87, "红袋里的 Adafruit ESP32 Feather V2 · 标准公排针", 18, MUTED)
d.rect(32, 109, 395, 402, "#fff", BORDER, 14)
d.rect(443, 109, 645, 402, "#fff", BORDER, 14)

d.text(56, 151, "只上传代码时", 24, weight=700)
d.text(56, 182, "电脑运行 Arduino IDE", 17, MUTED)
d.rect(85, 217, 230, 123, "#dbe7ef", "#849ead", 9)
d.rect(96, 228, 208, 101, "#fff", "#b4c5d1", 4)
d.rect(110, 239, 180, 18, "#d9eee8", radius=3)
d.text(118, 253, "AmbientBox.ino", 12, TEAL, 700)
d.line("M118 274 H207 M118 289 H254 M118 305 H195", "#adc1cf", 3)
d.shape("M68 342 H332 L349 355 Q350 361 340 362 H60 Q50 361 52 355 Z", "#bfced8", "#849ead")
d.line("M318 326 H358 Q374 326 374 343 V393 Q374 411 356 411 H262", TEAL, 4)
d.rect(254, 404, 20, 14, "#b9c9d5", "#658292", 3)
d.rect(107, 386, 147, 52, "#233647", "#172b3b", 7)
for x in range(119, 246, 10):
    d.dot(x, 394, 2.8, GOLD)
    d.dot(x, 430, 2.8, GOLD)
d.rect(171, 403, 47, 17, "#b6c4cd", radius=3)
d.text(103, 466, "USB-C 数据线直连 Feather", 16, TEAL, 700)
d.text(57, 492, "排针还没焊也能先上传。", 16, MUTED)

d.text(467, 151, "接外设时", 24, weight=700)
d.text(468, 182, "焊好两排公排针，再把整块 Feather 插进去。", 17, MUTED)
# Cross section, across both header rows.
d.rect(519, 244, 295, 21, "#273b4a", "#1a2c3b", 3)
d.rect(619, 220, 105, 24, "#b7c8d2", "#8199a9", 4)
d.text(659, 238, "ESP32", 13, INK, 700)
for x in (550, 783):
    d.line(f"M{x} 235 V351", GOLD, 6)
    d.shape(f"M{x-8} 244 L{x-3} 237 H{x+3} L{x+8} 244 Z", "#b9c7cf", "#6a8597")
    d.rect(x-14, 265, 28, 16, "#263846", radius=3)
d.rect(490, 328, 388, 49, "#f4f5f1", "#aab8c0", 8)
d.rect(659, 328, 43, 19, "#c2d0d8", radius=3)
d.line("M514 352 H642 M715 352 H851", "#899eaf", 3)
for x in (519, 550, 581, 612, 638, 722, 752, 783, 813, 843):
    d.dot(x, 351, 4, "#8096a7")
d.line("M843 348 V307 Q843 289 863 289 H907", TEAL, 4)
d.dot(843, 351, 5, TEAL)
d.dot(783, 351, 5, GOLD)
d.line("M557 235 L582 209 H596", "#728b9b")
d.text(600, 214, "短脚穿过板，焊在孔的金属圈上", 15, MUTED)
d.line("M552 302 H575 L596 311 H606", "#728b9b")
d.text(612, 316, "长脚向下插", 15, MUTED)
d.text(912, 294, "公对公杜邦线", 15, TEAL, 700)
d.text(659, 400, "中缝", 15, MUTED)
d.text(467, 435, "长脚过两边，杜邦线插在对应脚同一组的空孔。", 17, weight=700)
d.text(467, 465, "同一侧每组 5 个孔相通，中缝两边分开。", 16, MUTED)
d.text(467, 490, "排针已经焊牢、长脚朝下时，可以直接试插。", 16, MUTED)
d.text(37, 546, "侧剖面示意 · 焊接时拔掉 USB 和外部电源 · 可用面包板对齐两排针", 16, MUTED)
d.save("feather_headers.svg")

d = Drawing(1120, 829)
d.text(36, 54, "Feather 和转换芯片怎么用面包板接", 32, weight=700)
d.text(37, 85, "俯视示意 · 先接紫色舵机支路，等电容到货后再接绿色灯板支路", 17, MUTED)
d.rect(31, 108, 1058, 435, "#fff", BORDER, 14)
d.text(57, 139, "元件摆法和三个 Feather 接点", 21, weight=700)
# Hole grid: B to H distance is 8 pitches; E to F distance is 3 pitches.
col = lambda j: 108 + j * 22
rows = [218, 240, 262, 284, 306, 372, 394, 416, 438, 460]
d.rect(67, 196, 703, 285, "#f8f8f4", "#b8c7cd", 10)
d.rect(69, 326, 699, 25, "#dfe7ea", radius=6)
for i, y in enumerate(rows):
    d.text(84, y+4, "ABCDEFGHIJ"[i], 11, MUTED, 600, "middle")
    for j in range(30):
        d.dot(col(j), y, 2.6, "#aab8bf")
for j in (0,4,9,14,19,24,29):
    d.text(col(j), 476, str(j+1), 10, MUTED, anchor="middle")
# The on-board silk is authoritative. USB left, header banks B and H in this example.
d.rect(72, 230, 426, 196, "#273d4c", "#1d3240", 12)
d.rect(55, 305, 60, 44, "#bbc9d3", "#688596", 7)
d.line("M41 326 H54", TEAL, 5)
d.text(127, 320, "Adafruit ESP32 Feather V2", 19, "#f1f6fa", 700)
d.text(127, 346, "USB-C 接电脑", 15, "#d6e8ef")
d.rect(351, 277, 110, 99, "#aabcc8", "#6c899b", 6)
d.text(376, 332, "ESP32", 17, INK, 700)
for j in range(16):
    d.dot(col(j), 416, 4, GOLD)
for j in range(4,16):
    d.dot(col(j), 240, 4, GOLD)
for j, name, color in ((9,"27",TEAL),(10,"33",VIOLET)):
    d.line(f"M{col(j)} 218 V240", color, 3)
    d.dot(col(j), 240, 5, color, "#fff")
    d.text(col(j), 257, name, 12, "#fff", 700, "middle")
d.line(f"M{col(3)} 416 V438", GROUND, 3)
d.dot(col(3), 416, 5, GROUND, "#fff")
d.text(col(3), 403, "GND", 12, "#fff", 700, "middle")
# Chip is horizontal, notch to right. Top pins reverse 7 to 1, lower 8 to 14.
left, right = col(20), col(26)
d.shape(f"M{left-10} 313 H{right+10} V327 Q{right-3} 339 {right+10} 351 V366 H{left-10} Z", "#34495a", "#1b3142")
d.text((left+right)/2, 345, "74HCT125", 14, "#fff", 650, "middle")
for i in range(7):
    x = col(20+i)
    d.line(f"M{x} 306 V314 M{x} 366 V372", "#6e8797", 3)
    d.text(x, 301, str(7-i), 11, INK, 700, "middle")
    d.text(x, 392, str(8+i), 11, INK, 700, "middle")
d.text(708, 343, "缺口", 13, MUTED)
d.text(529, 416, "芯片跨在中缝上", 15, MUTED)
# Trace the signal jumpers into free holes on the same terminal group.
for src, dst, rail_y, color in ((9,25,155,TEAL),(10,22,180,VIOLET)):
    a,b=col(src),col(dst)
    route = f"M{a} 218 V{rail_y+10} Q{a} {rail_y} {a+10} {rail_y} H{b-10} Q{b} {rail_y} {b} {rail_y+10} V262"
    d.line(route, "#fff", 7)
    d.line(route, color, 3.5)
    d.line(f"M{b} 262 V288", color, 1.2)
    d.dot(a,218,5,color,"#fff")
    d.dot(b,262,5,color,"#fff")
x=col(3)
d.line(f"M{x} 438 V489 Q{x} 504 {x+15} 504 H267", GROUND, 3.5)
d.dot(x,438,5,GROUND,"#fff")
d.text(278,509,"这根黑线接外部电源负极（公共 GND）", 15, GROUND, 650)
d.text(795, 207, "公对公杜邦线", 18, weight=700)
d.text(795, 240, "绿色  Feather 27 → 芯片 2", 16, TEAL, 650)
d.text(795, 267, "紫色  Feather 33 → 芯片 5", 16, VIOLET, 650)
d.text(795, 308, "导线插在对应针脚同列、", 16, MUTED)
d.text(795, 332, "同一侧的空孔。", 16, MUTED)
d.text(795, 375, "图里芯片缺口朝右，", 16, MUTED)
d.text(795, 399, "顶边从左往右是 7 到 1，", 16, MUTED)
d.text(795, 423, "底边从左往右是 8 到 14。", 16, MUTED)
d.text(795, 476, "Feather 针脚看板上丝印。", 14, INK, 650)

d.rect(31, 563, 520, 238, "#fff", BORDER, 14)
d.rect(567, 563, 522, 238, "#fff", BORDER, 14)
d.text(55, 600, "从芯片所在排把信号接出去", 21, weight=700)
d.text(55, 638, "芯片 6 脚 → MG90S 信号线（通常橙／黄）", 16, VIOLET, 700)
d.text(55, 669, "芯片 3 脚 → 330 Ω → 8×8 灯板 DIN", 16, TEAL, 700)
d.text(55, 706, "0.1 µF 陶瓷电容跨接芯片 14 和 7 脚。", 16, MUTED)
d.text(55, 738, "灯板 1000 µF 电容并在 5V 和 GND 之间，", 16, MUTED)
d.text(55, 764, "带负号条纹的一脚接 GND。", 16, RED, 650)
d.text(591, 600, "外部 5 V 电源直接分支", 21, weight=700)
d.text(591, 636, "正极 → 灯板 5V、舵机红线、芯片 14／10／13", 16, RED, 650)
d.text(591, 672, "负极 → 灯板 GND、舵机棕／黑线、Feather GND", 16, GROUND)
d.text(591, 698, "       → 芯片 1／4／7／9／12", 16, GROUND)
d.text(591, 734, "芯片 8、11 脚留空。Feather 由 USB-C 供电。", 15, MUTED)
d.text(591, 764, "灯板与舵机电源线直接接电源端子。", 15, MUTED)
d.save("feather_breadboard.svg")
