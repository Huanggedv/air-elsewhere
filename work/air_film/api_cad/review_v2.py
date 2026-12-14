from pathlib import Path
import subprocess


work = Path(__file__).resolve().parent / 'v2'
output = Path('outputs/Air_Elsewhere_Film/Berkeley API - CAD')
original = output / 'Air Elsewhere - Berkeley API CAD.mp4'
revised = output / 'Air Elsewhere - Berkeley API CAD v2.mp4'


def frame_grid(entries, width, height, columns, destination):
    inputs = []
    offsets = []
    for index, (video, time) in enumerate(entries):
        frame = work / f'{destination.stem}-{index:02d}.png'
        subprocess.run([
            'ffmpeg', '-hide_banner', '-v', 'error', '-y', '-ss', str(time), '-i', str(video),
            '-vf', f'scale={width}:{height}:flags=lanczos', '-frames:v', '1', str(frame),
        ], check=True)
        inputs.extend(['-i', str(frame)])
        offsets.append(f'{(width + 6) * (index % columns)}_{(height + 6) * (index // columns)}')
    subprocess.run([
        'ffmpeg', '-hide_banner', '-v', 'error', '-y', *inputs, '-filter_complex',
        f'xstack=inputs={len(entries)}:layout={"|".join(offsets)}:fill=0xDEE1E3',
        '-frames:v', '1', str(destination),
    ], check=True)


comparison = zip((1.2083, 7.25, 12.3333, 13.875), (1.2083, 6.5417, 11.1667, 12.9583))
paired = [(video, time) for before, after in comparison for video, time in ((original, before), (revised, after))]
frame_grid(paired, 960, 540, 2, output / 'Keyframes - v1 left, v2 right.png')

flow = (.83, 2.36, 3.25, 3.98, 4.48, 5.29, 5.88, 6.54)
frame_grid([(revised, t) for t in flow], 360, 203, 4, work / 'Mobile Location and Data.png')

wind = (14.37, 14.78, 15.19, 15.60, 16.01, 16.42, 16.83, 17.24,
        17.96, 18.37, 18.78, 19.19, 19.60, 20.01, 20.42, 20.83)
frame_grid([(revised, t) for t in wind], 360, 203, 4, work / 'Mobile Mirror Motion.png')
