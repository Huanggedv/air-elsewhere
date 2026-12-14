from pathlib import Path
from xml.sax.saxutils import escape


width, height = 1120, 770
ink, muted, red, teal = "#1c3041", "#455e71", "#a4442e", "#176960"
parts = [
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">',
    '<rect width="1120" height="770" fill="#f2f5f7"/>',
    '<g font-family="PingFang SC, Arial, sans-serif">',
]


def rect(x, y, w, h, fill, line="#d4dfe6", radius=12):
    parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{radius}" fill="{fill}" stroke="{line}"/>')


def text(x, y, label, size=16, color=ink, weight=400, anchor="start"):
    parts.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" font-weight="{weight}" text-anchor="{anchor}">{escape(label)}</text>')


def path(data, color, thickness=2):
    parts.append(f'<path d="{data}" fill="none" stroke="{color}" stroke-width="{thickness}" stroke-linecap="round" stroke-linejoin="round"/>')


text(38, 58, "V6 简装方盒｜桌面接线", 33, weight=700)
text(40, 91, "Feather ESP32 V2 · 5 V WS2812B 灯板 · MG90S", 18, color=muted)
rect(32, 114, 1056, 189, "#fff")
text(56, 147, "供电", 22, weight=700)
text(57, 184, "Feather", 17, weight=700)
text(252, 184, "外部稳压 +5 V", 17, red, 700)
text(669, 184, "公共 GND", 17, teal, 700)
text(57, 210, "电脑 USB-C", 16, muted)
text(57, 236, "单独给本板供电", 15, muted)
text(252, 210, "→ 灯板 5V、舵机红线、U1 脚 14 / 13 / 10", 16)
text(669, 210, "→ Feather GND、灯板 GND、舵机棕或黑线", 16)
text(669, 235, "→ U1 脚 1 / 4 / 7 / 9 / 12", 16)
path("M229 170 V240 M645 170 V240 M56 256 H1063", "#d4dfe6", 1.3)
text(56, 280, "负极共地。灯和舵机的供电线直接从外部电源分支，外部 +5 V 不接 Feather。", 16, muted)

rect(32, 322, 514, 341, "#fff")
text(56, 357, "信号与电容", 22, weight=700)
text(56, 393, "Feather 27", 17, weight=700)
text(166, 393, "→ U1 脚 2", 17, teal, 600)
text(56, 426, "U1 脚 3", 17, weight=700)
text(166, 426, "→ 330 Ω → 灯板 DIN", 17, teal, 600)
text(56, 459, "Feather 33", 17, weight=700)
text(166, 459, "→ U1 脚 5", 17, teal, 600)
text(56, 492, "U1 脚 6", 17, weight=700)
text(166, 492, "→ 舵机信号线（常见橙或黄）", 17, teal, 600)
path("M56 512 H520", "#d4dfe6", 1.3)
text(56, 543, "0.1 µF（104）", 17, weight=700)
text(220, 543, "跨接 U1 脚 14 和 7", 16)
text(56, 574, "1000 µF / 16 V", 17, weight=700)
text(220, 574, "跨接在灯板电源入口", 16)
text(220, 600, "＋接 5V，带 − 条纹的一脚接 GND", 15, red, 600)
text(56, 634, "灯板 DOUT 留空。330 Ω 电阻靠近 DIN。", 15, muted)

rect(563, 322, 525, 341, "#fff")
text(586, 357, "U1 芯片顶视图", 22, weight=700)
text(586, 382, "SN74HCT125N 或 SN74AHCT125N，缺口朝上", 15, muted)
parts.append('<path d="M788 406 H808 A16 16 0 0 0 840 406 H860 V622 H788 Z" fill="#e6edf3" stroke="#527088" stroke-width="1.5"/>')
left = ["GND", "来自 Feather 27", "去 330 Ω 和 DIN", "GND", "来自 Feather 33", "去舵机信号", "GND"]
right = ["+5 V", "+5 V", "GND", "留空", "+5 V", "GND", "留空"]
for i, (left_label, right_label) in enumerate(zip(left, right)):
    y = 438 + 28 * i
    path(f"M774 {y-5} H788 M860 {y-5} H874", "#527088", 2)
    text(736, y, left_label, 15, muted, anchor="end")
    text(768, y, str(i + 1), 16, weight=700, anchor="end")
    text(880, y, str(14 - i), 16, weight=700)
    text(910, y, right_label, 15, red if right_label.startswith("+") else muted)
text(586, 645, "芯片跨在面包板中缝上，两排脚分开。", 15, muted)

rect(32, 683, 1056, 60, "#e7f2ef", "#d0e4df")
text(53, 719, "雾化器使用铭牌匹配的原装电源，单独接。所有接头和电源远离水和冷凝。", 17, teal, 600)
parts.append("</g></svg>")
Path("work/plain_box/wiring_diagram.svg").write_text("\n".join(parts))
