"""Compose the orthographic renders and Repo text on an exact 16:9 white frame."""
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw, ImageFont

work = Path(__file__).resolve().parent
root = work.parents[2]
out = root / 'outputs' / 'Air_Elsewhere_Film'
ns = '{http://www.w3.org/2000/svg}'
ET.register_namespace('', ns[1:-1])
resolution_scale = 2
font = ImageFont.truetype('/Users/chloe_huang/Downloads/repo/Repo.otf', 21 * resolution_scale)
assert font.getname() == ('Repo', 'Regular')
images = {
    'axonometric': '白底左前轴测预览',
    'front': '白底正视图',
    'side': '白底侧视图',
    'top': '白底俯视图',
}
scale = 1.12 * resolution_scale
geometry_size = (1680 * resolution_scale, 1008 * resolution_scale)
canvas_size = (1920 * resolution_scale, 1080 * resolution_scale)
offset = (120 * resolution_scale, 36 * resolution_scale)
result=[]

for shot, filename in images.items():
    original=ET.parse(work / f'film-{shot}.svg')
    labels=[]
    for node in original.iter(ns+'g'):
        if node.get('class') != 'callout':
            continue
        for child in list(node):
            if child.tag==ns+'text':
                labels.append((child.attrib,child.text))
            node.remove(child)
    assert len(labels)==31
    clean=work / f'film-{shot}-geometry.svg'
    vector = original.getroot()
    vector.set('width', str(geometry_size[0]))
    vector.set('height', str(geometry_size[1]))
    original.write(clean, encoding='unicode')
    rendered=work / f'film-{shot}-geometry.png'
    subprocess.run([str(root/'work/plain_box/render_diagram'), str(clean), str(rendered),
                    *map(str,geometry_size)],check=True)
    canvas=Image.new('RGB',canvas_size,'#ffffff')
    canvas.paste(Image.open(rendered).convert('RGB'),offset)
    draw=ImageDraw.Draw(canvas)
    for attrs,text in labels:
        x=offset[0]+float(attrs['x'])*scale
        y=offset[1]+float(attrs['y'])*scale
        align='rs' if attrs['text-anchor']=='end' else 'ls'
        box=draw.textbbox((x,y),text,font=font,anchor=align)
        x0, y0, x1, y1 = (value / resolution_scale for value in box)
        assert x0 >= 130 and x1 <= 1790 and y0 >= 46 and y1 <= 1034, (shot, text, box)
        pad = 3 * resolution_scale
        draw.rectangle((box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad),
                       fill='#ffffff')
        draw.text((x,y),text,font=font,fill=attrs['fill'],anchor=align)
    target=out/f'Air Elsewhere - {filename}.png'
    canvas.save(target,optimize=True)
    assert Image.open(target).size==canvas_size
    result.append(canvas)
    print(f'{shot}: {canvas_size[0]} × {canvas_size[1]}, {len(labels)} labels, {font.getname()}')

check=Image.new('RGB',(1440,810),'#ffffff')
for i,img in enumerate(result):
    check.paste(img.resize((720,405),Image.Resampling.LANCZOS),((i%2)*720,(i//2)*405))
check.save(work/'film-stills-qa.png')
