import json
from pathlib import Path
import subprocess


work = Path(__file__).resolve().parent
out = Path('outputs/Air_Elsewhere_Film/Light and Mist')
white = out / 'Air Elsewhere - Light and Mist.mp4'
alpha = out / 'Air Elsewhere - Light and Mist - Transparent.mov'


def ffmpeg(*args, capture=False):
    return subprocess.run(['ffmpeg', '-v', 'error', '-y', *map(str, args)], check=True,
                          stdout=subprocess.PIPE if capture else None).stdout


def seek(frame):
    return f'{frame/24:.8f}'


for path in (white, alpha):
    probe = subprocess.check_output([
        'ffprobe', '-v', 'error', '-show_entries',
        'stream=codec_type,codec_name,profile,pix_fmt,width,height,r_frame_rate,duration,nb_frames',
        '-of', 'json', str(path),
    ])
    streams = json.loads(probe)['streams']
    assert len(streams) == 1
    stream = streams[0]
    assert (stream['width'], stream['height'], stream['r_frame_rate'], int(stream['nb_frames'])) == (3840, 2160, '24/1', 576)
    assert float(stream['duration']) == 24
    if path == alpha:
        assert stream['profile'] == '4444' and stream['pix_fmt'].startswith('yuva')
    print(path.name, stream)


def grid(video, frames, w, h, destination):
    args = []
    for number in frames:
        path = work / f'check-{w}-{number}.png'
        ffmpeg('-ss', seek(number), '-i', video, '-vf', f'scale={w}:{h}:flags=lanczos', '-frames:v', 1, path)
        args.extend(['-i', path])
    layout = f'0_0|{w+8}_0|0_{h+8}|{w+8}_{h+8}'
    ffmpeg(*args, '-filter_complex', f'xstack=inputs=4:layout={layout}:fill=0xD8D8D8',
           '-frames:v', 1, destination)


keys = (136, 231, 375, 546)
grid(white, keys, 1008, 567, out / 'Keyframes.png')
grid(white, keys, 360, 203, out / 'Mobile Check - 360px.png')

for frame in (136, 375, 546):
    pixels = ffmpeg('-ss', seek(frame), '-i', alpha, '-frames:v', 1, '-pix_fmt', 'rgba',
                    '-f', 'rawvideo', 'pipe:1', capture=True)
    values = pixels[3::4]
    assert len(values) == 3840*2160
    clear = values.count(0) / len(values)
    soft = sum(count for value in range(10, 100) for count in (values.count(value),))
    caption = values[1900*3840:2090*3840]
    assert values[0] == values[-1] == 0 and .65 < clear < .99 and caption.count(255) > 2500
    if frame in (375, 546):
        assert soft > 20000
    print(f'Frame {frame}: {clear:.1%} clear, {soft} soft alpha pixels, subtitle present')

for frame in (375, 546):
    ffmpeg('-f', 'lavfi', '-i', 'color=c=0xe8e4db:s=3840x2160,format=rgb24',
           '-ss', seek(frame), '-i', alpha, '-filter_complex',
           '[1:v]setpts=PTS-STARTPTS,format=rgba[fg];[0:v][fg]overlay=alpha=straight:format=rgb,scale=900:-2[v]',
           '-map', '[v]', '-frames:v', 1, work / f'alpha-mist-{frame}.png')
