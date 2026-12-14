"""Title the assembly animation and render the exhibit's four-day data insert."""
import json
from datetime import datetime
from pathlib import Path
import subprocess
import sys
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]
OUT = ROOT / 'outputs/Air_Elsewhere_Film'
W, H, FPS = 1280, 720, 24
FONTS = Path('/System/Library/Fonts/Supplemental')
INK, MUTED, ACCENT = '#edf2f5', '#aebbc6', '#a8e3db'
REG, BOLD = FONTS/'Arial.ttf', FONTS/'Arial Bold.ttf'


def font(size, bold=False):
    return ImageFont.truetype(BOLD if bold else REG, size)


def encoder(path):
    return subprocess.Popen([
        'ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pixel_format', 'rgb24',
        '-video_size', f'{W}x{H}', '-framerate', str(FPS), '-i', '-',
        '-an', '-c:v', 'libx264', '-preset', 'fast', '-crf', '16',
        '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(path)
    ], stdin=subprocess.PIPE)


STAGES = [
    (164, 'Split base', 'Two printed halves form the plinth.'),
    (215, 'Control and lighting', 'The Feather and 8 × 8 LED matrix\nsit inside the dry compartment.'),
    (257, 'Frosted floor', 'The acrylic panel spreads the light.'),
    (302, 'Mist reservoir', 'The transducer sits in the tank\nbelow its vented lid.'),
    (375, 'Mirror column', 'A bearing bridge supports the shaft.\nThe slotted fork links it to the servo.'),
    (431, 'Clear enclosure', 'Acrylic panels seat in the base.'),
    (482, 'Top assembly', 'The flat deck holds the servo\nand three light-module mounts.'),
]


def overlay(frame):
    pane = Image.new('RGBA', (W, H))
    draw = ImageDraw.Draw(pane)
    x = 62
    draw.text((x, 50), 'AIR, ELSEWHERE', font=font(19, True), fill=ACCENT)
    draw.line((x, 83, x+302, 83), fill='#465966', width=1)
    draw.text((x, 107), 'Assembly', font=font(52, True), fill=INK)
    if frame < 164:
        draw.multiline_text((x, 179), 'Flat-deck prototype\nExploded view', font=font(23), fill=MUTED, spacing=7)
    else:
        index = max(i for i, part in enumerate(STAGES) if part[0] <= frame)
        if frame >= 560:
            index = len(STAGES)
        for i, (_, label, _) in enumerate(STAGES):
            y = 191 + i * 39
            active = i == index
            color = ACCENT if active else (INK if i < index else MUTED)
            draw.text((x, y+3), f'{i+1:02}', font=font(16, active), fill=color)
            draw.text((x+35, y), label, font=font(23, active), fill=color)
        draw.line((x, 486, x+302, 486), fill='#465966', width=1)
        note = STAGES[index][2] if index < len(STAGES) else 'Assembled prototype'
        draw.multiline_text((x, 510), note, font=font(19), fill=INK, spacing=7)
    draw.text((x, 652), 'CAD reconstruction from the built prototype', font=font(15), fill=MUTED)
    return pane


def assembly():
    executable = str(BASE/'raster')
    geometry = str(BASE/'geometry.bin')
    video = encoder(OUT/'Air Elsewhere - Assembly.mp4')
    renderer = subprocess.Popen([executable,geometry],stdout=subprocess.PIPE)
    current_stage = None
    layer = None
    for frame in range(1, 601):
        raw = renderer.stdout.read(W*H*3)
        if len(raw) != W*H*3:
            raise RuntimeError(f'Renderer ended at frame {frame}')
        stage = sum(frame >= s[0] for s in STAGES) + (frame >= 560)
        if stage != current_stage:
            layer = overlay(frame)
            current_stage = stage
        result = Image.frombytes('RGB',(W,H),raw)
        result.paste(layer,mask=layer.getchannel('A'))
        if frame == 128:
            result.save(OUT/'Air Elsewhere - Exploded view.png')
        video.stdin.write(result.tobytes())
    renderer.stdout.close()
    video.stdin.close()
    assert renderer.wait() == 0
    assert video.wait() == 0


def data_insert():
    src = ROOT/'outputs'/'V6_展演控制台'/'dist'/'recording.json'
    data = json.loads(src.read_text())
    samples = data['samples']
    assert len(samples) == 96
    tk = ZoneInfo('America/Los_Angeles')
    video = encoder(OUT/'Air Elsewhere - Berkeley data.mp4')
    static = Image.new('RGB',(W,H),'#101923')
    draw = ImageDraw.Draw(static)
    draw.text((72,58),'AIR, ELSEWHERE   /   SOURCE DATA',font=font(16,True),fill=ACCENT)
    draw.text((72,95),'Berkeley’s air over four days',font=font(53,True),fill=INK)
    draw.text((72,166),'NOVEMBER 23–26, 2026  ·  HOURLY SAMPLES USED IN THE EXHIBIT',font=font(17),fill=MUTED)
    x0,x1 = 410,1180
    colors = ['#f5ae95','#a8e3db']
    lines = []
    for index,(title,unit,limit) in enumerate((('PM2.5','µg/m³',40),('Wind speed','km/h',16))):
        top = 253 + 184*index
        draw.text((72,top-15),title,font=font(29,True),fill=INK)
        draw.text((72,top+24),unit,font=font(18),fill=MUTED)
        for value in (0,limit//2,limit):
            y = top + 108 - 108 * value / limit
            draw.line((x0,y,x1,y),fill='#30414f')
            draw.text((x0-13,y),str(value),font=font(15),fill=MUTED,anchor='rm')
        for day in range(4):
            x = x0 + day * 24 / 95 * (x1-x0)
            draw.line((x,top,x,top+108),fill='#30414f')
            if index == 1:
                draw.text((x,top+121),f'Nov {23+day}',font=font(15),fill=MUTED)
        points = [(x0 + j / 95 * (x1-x0), top + 108 - 108 * pair[index] / limit)
                  for j, pair in enumerate(samples)]
        lines.append(points)
        draw.line(points,fill=['#674f4c','#466663'][index],width=3)
    draw.text((72,655),'Modeled hourly data via Open-Meteo  ·  Air quality data from Copernicus CAMS',
              font=font(15),fill=MUTED)
    for frame in range(216):
        img = static.copy()
        d = ImageDraw.Draw(img)
        j = round(min(1, max(0,(frame-7)/(216-33))) * 95)
        for i, points in enumerate(lines):
            x,y = points[j]
            d.line(points[:j+1],fill=colors[i],width=4)
            d.ellipse((x-5,y-5,x+5,y+5),fill=colors[i])
            d.text((72,307 + 184*i),f'{samples[j][i]:.1f}',font=font(38,True),fill=colors[i])
        date = datetime.fromtimestamp(data['start']+3600*j,tz=tk)
        d.text((1179,166),date.strftime('%b %d  %H:%M %Z').upper(),font=font(17,True),fill=ACCENT,anchor='ra')
        video.stdin.write(img.tobytes())
    video.stdin.close()
    assert video.wait() == 0


if __name__ == '__main__':
    {'assembly':assembly,'data':data_insert}[sys.argv[1]]()
