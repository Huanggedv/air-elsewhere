from pathlib import Path
import statistics
import subprocess


work = Path(__file__).resolve().parent / 'v2' / 'alpha'
out = Path('outputs/Air_Elsewhere_Film/Berkeley API - CAD')
movie = out / 'Air Elsewhere - Berkeley API CAD v2 - Transparent.mov'
width, height = 3840, 2160


def ffmpeg(*args, capture=False):
    return subprocess.run(['ffmpeg', '-v', 'error', '-y', *map(str, args)], check=True,
                          stdout=subprocess.PIPE if capture else None).stdout


def seek(frame):
    return f'{frame/24:.8f}'


def check_alpha(frame):
    decoded = ffmpeg('-ss', seek(frame), '-i', movie, '-frames:v', 1, '-pix_fmt', 'rgba',
                     '-f', 'rawvideo', 'pipe:1', capture=True)
    png = work / 'png-reference' / f'frame-{frame:04}.png'
    original = ffmpeg('-i', png, '-frames:v', 1, '-pix_fmt', 'rgba', '-f', 'rawvideo', 'pipe:1', capture=True)
    alpha, ref_alpha = decoded[3::4], original[3::4]
    assert len(alpha) == width * height, frame
    assert not any(alpha[i] for i in (0, width - 1, len(alpha) - width, len(alpha) - 1)), frame
    assert alpha.count(0) > len(alpha) * .75 and alpha.count(255) > 100, frame
    subtitle = alpha[1850*width:2110*width]
    assert len(subtitle) - subtitle.count(0) > 800, frame
    edges = [p for p in range(0, len(alpha), 53) if 12 < ref_alpha[p] < 243]
    delta = [abs(decoded[p*4+c]*alpha[p] - original[p*4+c]*ref_alpha[p])/255
             for p in edges for c in range(3)]
    average = statistics.mean(delta)
    assert average < 2, (frame, average)
    print(f'Frame {frame}: {alpha.count(0)/len(alpha):.1%} fully clear, subtitle pixels present, mean blended edge error {average:.2f}/255')


for frame in (29, 157, 267, 311, 541):
    check_alpha(frame)

inputs = []
for frame in (29, 311):
    for name, color in (('light', 'F7F6F1'), ('gray', '9299A0'), ('dark', '23282E')):
        filename = work / f'composite-{frame}-{name}.png'
        ffmpeg('-f', 'lavfi', '-i', f'color=c=0x{color}:s=3840x2160,format=rgb24',
               '-ss', seek(frame), '-i', movie, '-filter_complex',
               '[1:v]setpts=PTS-STARTPTS,format=rgba[fg];[0:v][fg]overlay=alpha=straight:format=rgb,'
               'scale=768:432:flags=lanczos[v]', '-map', '[v]', '-frames:v', 1, filename)
        inputs.extend(['-i', filename])

ffmpeg(*inputs, '-filter_complex', 'xstack=inputs=6:layout=0_0|776_0|1552_0|0_440|776_440|1552_440:fill=0xD0D2D3',
       '-frames:v', 1, out / 'Transparent v2 - Background Check.png')
