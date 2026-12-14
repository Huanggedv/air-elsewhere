import argparse
import json
import os
from pathlib import Path
import re
import xml.etree.ElementTree as xml


svg_ns = 'http://www.w3.org/2000/svg'
xml.register_namespace('', svg_ns)
here = Path(__file__).resolve().parent
parser = argparse.ArgumentParser()
parser.add_argument('film', nargs='?', choices=['api', 'optics', 'api-bilingual', 'optics-bilingual'], default='api')
parser.add_argument('--checks-only', action='store_true')
args = parser.parse_args()
optics = args.film.startswith('optics')
bilingual = args.film.endswith('-bilingual')
optics_v2 = here.parent / 'optics' / 'v2'
source = (optics_v2 if optics else here / 'v2-2') / 'alpha'
output = optics_v2 / 'fine-white-ink' if optics else here / 'v2-2-fine-white-ink'
if bilingual:
    output = optics_v2 / 'bilingual-white-ink' if optics else here / 'v2-2-bilingual-white-ink'
geometry = source / 'frames'
if bilingual:
    geometry = (optics_v2.parent / 'v2-stable' if optics else here / 'v2-2-stable') / 'frames'
vectors = output / 'frames'
vectors.mkdir(parents=True, exist_ok=True)
frames = json.loads((source / 'timeline.json').read_bytes())
if optics:
    selected = {55, 155, 275, 310, 451, 546} if bilingual else {231, 375, 451, 546}
else:
    selected = {29, 110, 157, 270, 310, 360, 541} if bilingual else {214, 270, 360}

translations = {
    'Illustrative light paths': '光路示意',
    'Mist transducer': '雾化片',
    'Three laser modules aim down at three mirrors.': '三个激光模块分别向下照射三面镜子。',
    'Each mirror redirects its own beam.': '每面镜子各自反射一束光。',
    'Mist rises through the lid of the wet compartment.': '雾气从湿区盖板的开口升起。',
    'The mist makes the red reflections visible.': '雾气让红色反射光显现出来。',
    'San Francisco Bay': '旧金山湾',
    'Berkeley, California': '加州伯克利',
    'Open-Meteo': '数据来源',
    'PM2.5': '细颗粒物',
    '10 m wind': '10 米高度风速',
    'Mac browser': 'Mac 浏览器',
    'USB serial': 'USB 串口',
    'Feather ESP32': 'Feather 控制板',
    'LED matrix': 'LED 点阵',
    'Mirror tray & clamps': '镜片托架与夹具',
    'This display responds to Berkeley’s air quality and wind speed.': '这件装置会随伯克利的空气质量和风速变化。',
    'The Mac console sends both readings to the Feather over USB.': 'Mac 控制台通过 USB 将两项数据发送到 Feather。',
    'Higher PM2.5 shifts the light from blue to orange.': 'PM2.5 升高时，灯光由蓝色转为橙色。',
    'Stronger winds make the mirrors swing faster.': '风速越高，镜子的摆动越快。',
    'Recorded Berkeley readings · Open-Meteo / CAMS · Map: U.S. Census Bureau': '伯克利历史数据 · Open-Meteo / CAMS · 地图：美国人口普查局',
}


def bilingual_labels(labels):
    lines = []
    for label in labels:
        value = label['value']
        y = label['y']
        if not optics and (value in ('µg/m³', 'km/h') or re.fullmatch(r'\d+(?:\.\d+)?', value)):
            size = 29 if value in ('µg/m³', 'km/h') else 59
            x = {'µg/m³': 290, 'km/h': 280}.get(value, label['x'])
            lines.append(dict(label, x=x, size=size, fill='#ffffff'))
            continue
        caption = y in (984, 994)
        heading = value in ('Open-Meteo', 'Berkeley, California')
        size = 35 if heading or (caption and label['size'] == 43) else 29
        zh_y, en_y = (973, 1018) if caption else (y-17, y+20)
        x = label['x']
        if value == 'Open-Meteo':
            zh_y, en_y = 255, 299
        elif value == 'PM2.5' and y == 382:
            zh_y, en_y = 346, 383
        elif value == '10 m wind' and y == 569:
            zh_y, en_y = 564, 601
        elif value == 'USB serial':
            x, zh_y, en_y = 819, 462, 499
        chinese = dict(label, value=translations[value], x=x, y=zh_y,
                       size=size, fill='#ffffff', language='zh-Hans')
        english = dict(label, x=x, y=en_y, size=size, fill='#ffffff')
        lines.extend((chinese, english))
    return lines


def is_led_package(node):
    return float(node.get('opacity', '1')) == .48


def white_lines(parent, led_color):
    for child in list(parent):
        white_lines(child, led_color)
        name = child.tag.split('}')[-1]
        stroke = child.get('stroke')
        if optics and name == 'polyline' and stroke == '#b62343':
            continue
        if name in ('path', 'polyline', 'circle') and stroke and stroke.startswith('#'):
            white = float(child.get('opacity', '1'))
            channels = [int(stroke[p:p+2], 16) for p in (1,3,5)]
            if min(channels) > 106 and max(channels) - min(channels) < 25:
                white *= .77
            width = float(child.get('stroke-width', '1'))
            led_detail = stroke == led_color and child.get('data-drawing') == 'line'
            child.set('stroke-width', str(round(width * (.41 if led_detail else .70), 3)))
            child.set('stroke', '#ffffff')
            child.set('opacity', str(round(white, 4)))
        elif name == 'polygon':
            if is_led_package(child):
                child.set('opacity', '.73')
            else:
                child.set('fill', '#ffffff')
                child.set('opacity', str(round(float(child.get('opacity','1')) * .63, 4)))


for frame in frames:
    if args.checks_only and frame['index'] not in selected:
        continue
    file = frame['file']
    svg = (geometry / file).read_bytes()
    if bilingual and not optics:
        overlay = b'<g stroke-linecap="round" stroke-linejoin="round">'
        matte = b'<rect width="1920" height="1080" fill="#fbfbfa"/>'
        cad, _ = svg.split(overlay, 1)
        _, callouts = (source / 'frames' / file).read_bytes().split(overlay, 1)
        assert cad.count(matte) == 1
        svg = cad.replace(matte, b'', 1) + overlay + callouts
    tree = xml.fromstring(svg)
    led_color = next((shape.get('fill') for shape in tree.iter(f'{{{svg_ns}}}polygon')
                      if is_led_package(shape)), None)
    white_lines(tree, led_color)
    xml.ElementTree(tree).write(vectors / file, encoding='utf-8')
    if 'atmosphere' in frame:
        asset = frame['atmosphere']['file']
        if not (vectors / asset).exists():
            os.link(source / 'frames' / asset, vectors / asset)
    if bilingual:
        frame['text'] = bilingual_labels(frame['text'])
    else:
        for label in frame['text']:
            label['fill'] = '#ffffff'

assert len(frames) == (576 if optics else 564)
if not args.checks_only:
    (output / 'timeline.json').write_text(json.dumps(frames))
(output / 'checks.json').write_text(json.dumps([f for f in frames if f['index'] in selected]))
print(f'Prepared {len(frames)} white-ink frames from the repaired transparent master.')
