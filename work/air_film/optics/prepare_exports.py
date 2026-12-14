import json
from pathlib import Path


here = Path(__file__).resolve().parent
white = here / 'white'
alpha = here / 'alpha'
(alpha / 'frames').mkdir(parents=True, exist_ok=True)
frames = json.loads((white / 'timeline.json').read_text())
matte = '<rect width="1920" height="1080" fill="#fbfbfa"/>'
selected = {136, 231, 375, 546}
sizes = set()

for frame in frames:
    second = frame['index'] / 24
    for label in frame['text']:
        if label['value'] == 'Three laser modules aim down at three mirrors.' and second > 6.08:
            progress = min(1, (second - 6.08) / (6.51 - 6.08))
            label['opacity'] = 1 - progress * progress * (3 - 2 * progress)
    frame['text'] = [label for label in frame['text'] if label['opacity'] > .003]
    assert sum(text['y'] == 994 for text in frame['text']) <= 1, frame['index']
    for text in frame['text']:
        sizes.add(text['size'])
    relative = Path('frames') / frame['file']
    source = (white / relative).read_text()
    assert source.count(matte) == 1
    (alpha / relative).write_text(source.replace(matte, '', 1))

assert sizes == {36, 43} and len(frames) == 576
for folder in (white, alpha):
    (folder / 'timeline.json').write_text(json.dumps(frames))
    (folder / 'keys.json').write_text(json.dumps([frame for frame in frames if frame['index'] in selected]))
print('24 seconds, 576 frames, two typography sizes, one subtitle at a time.')
