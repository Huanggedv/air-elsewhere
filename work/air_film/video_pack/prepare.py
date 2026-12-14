import json
import re
from pathlib import Path

base = Path(__file__).parent
animation = base.parent / "animation"
frames_dir = base / "frames"
frames_dir.mkdir(exist_ok=True)

parts = dict(zip(
    "laser1 laser2 laser3 servo servoFrame roof horn corners fork tankLid mirror1 mirror2 mirror3 glazingBack shaft tank glazingRight bearing mist platform bridge feather breadboard baseRight glazingLeft diffuser glazingFront led floorRight baseLeft floorLeft".split(),
    "激光模块 1|激光模块 2|激光模块 3|MG90S 舵机|舵机支架|顶板|双臂舵盘|亚克力角扣|开槽拨叉|通风防溅盖|镜片与支架 1|镜片与支架 2|镜片与支架 3|后侧亚克力板|方轴|储水盒|右侧亚克力板|下轴承|雾化片|湿区托板|轴承桥|Feather 控制板|面包板|右底座|左侧亚克力板|磨砂扩散板|前侧亚克力板|LED 灯板|右底板|左底座|左底板".split("|"),
))
titles = {
    "Axonometric View": "轴测图",
    "Front View": "正视图",
    "Left View": "左视图",
    "Top View": "俯视图",
}

def pair(zh, en, x, y, size=35, gap=45, align="left", opacity=1):
    return [
        dict(value=value, x=x, y=y+offset, size=size, alignment=align,
             opacity=opacity, fill="#ffffff", language=language)
        for value, offset, language in [(zh, 0, "zh-Hans"), (en, gap, "en")]
    ]

def write(name, frames):
    (base / f"{name}.json").write_text(json.dumps(frames, ensure_ascii=False))

manifest = json.loads((animation / "manifest.json").read_text())
assets = []
for asset in manifest["assets"]:
    filename = asset["file"]
    svg = (animation / "vectors" / filename).read_text()
    svg = re.sub(r'width="3360" height="2016" viewBox="0 0 1500 900"',
                 'width="3840" height="2160" viewBox="-107.142857 -32.142857 1714.285714 964.285714"', svg, count=1)
    svg = svg.replace('<rect width="1500" height="900" fill="#ffffff"/>', "", 1)
    svg = re.sub(r'(stroke|fill)="#[0-9a-fA-F]{6}"', r'\1="#ffffff"', svg)
    (frames_dir / filename).write_text(svg)
    labels = []
    for label in asset["labels"]:
        labels += pair(parts[label["id"]], label["text"], (240+label["x"]*2.24)/2,
                       (72+label["y"]*2.24)/2-12, size=18, gap=24,
                       align="right" if label["right"] else "left", opacity=label["opacity"])
    if asset["titleOpacity"]:
        labels += pair(titles[asset["title"]], asset["title"], 120, 945, opacity=asset["titleOpacity"])
    assets.append(dict(file=filename, text=labels))

exploded = [dict(index=i, **assets[j]) for i, j in enumerate(manifest["frames"], 1)]
write("exploded", exploded)
write("exploded-check", [exploded[168], exploded[686]])

(frames_dir / "blank.svg").write_text('<svg xmlns="http://www.w3.org/2000/svg" width="3840" height="2160"></svg>')
rows = [
    (("晴朗天空", "Clear skies"), ("山火烟霾", "Wildfire smoke")),
    (("较低风速", "Lower wind speed"), ("较高风速", "Higher wind speed"))
]
write("comparison", [
    dict(index=i, file="blank.svg", text=
         pair("加州伯克利", "Berkeley, California", 72, 72) +
         pair(*left, 72, 892) + pair(*right, 970, 892))
    for i, (left, right) in enumerate(rows, 1)
])
