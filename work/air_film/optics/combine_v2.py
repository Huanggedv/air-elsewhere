import json
import os
from pathlib import Path


root = Path(__file__).resolve().parent
tail = root / 'v2-tail'
volume = root / 'v2-volume'
crop = json.loads((volume / 'crop.json').read_text())
ending = json.loads((tail / 'timeline.json').read_text())


def link(src, dst):
    if not dst.exists():
        os.link(src, dst)
    assert src.samefile(dst)


for version in ('white', 'alpha'):
    previous = root / version
    output = root / 'v2' / version
    vectors = output / 'frames'
    vectors.mkdir(parents=True, exist_ok=True)
    timeline = json.loads((previous / 'timeline.json').read_text())[:432]
    for frame in timeline:
        link(previous / 'frames' / frame['file'], vectors / frame['file'])
    for frame in ending:
        frame = dict(frame)
        link(tail / 'frames' / frame['file'], vectors / frame['file'])
        if frame['index'] >= 461:
            name = f"volume-{frame['index']}.rgba"
            link(volume / name, vectors / name)
            frame['atmosphere'] = {'file': name, **crop}
        timeline.append(frame)
    assert [frame['index'] for frame in timeline] == list(range(576))
    assert {label['size'] for frame in timeline for label in frame['text']} == {43,36}
    assert (vectors / timeline[451]['file']).read_bytes() == (vectors / timeline[546]['file']).read_bytes()
    (output / 'timeline.json').write_text(json.dumps(timeline))
    (output / 'checks.json').write_text(json.dumps([timeline[i] for i in (451, 480, 508, 546)]))
print('Copied the first 432 source frames verbatim. The dry and misted check frames share the identical CAD view.')
