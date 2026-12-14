import json
from pathlib import Path


here = Path(__file__).resolve().parent
original = here / 'v2'
revision = here / 'v2-1'
checks = {29, 105, 157, 541}
matching_subtitle = {'Open-Meteo', 'Berkeley, California'}

for is_alpha, source, output in ((False, original, revision), (True, original / 'alpha', revision / 'alpha')):
    (output / 'frames').mkdir(parents=True, exist_ok=True)
    manifest = json.loads((source / 'timeline.json').read_text())
    changed_labels = 0
    changed_maps = 0
    for frame in manifest:
        subtitle_size = next((label['size'] for label in frame['text'] if label['y'] == 984), 43)
        for label in frame['text']:
            if label['value'] in matching_subtitle:
                label['size'] = subtitle_size
                changed_labels += 1
            if label['value'] == 'San Francisco Bay':
                label['fill'] = '#505050'
        asset = Path('frames') / frame['file']
        svg = (source / asset).read_text()
        if '#8095a2' in svg:
            changed_maps += 1
            svg = svg.replace('stroke="#8095a2"', 'stroke="#858585"')
            if is_alpha:
                svg = svg.replace('fill="#87adc5"', 'fill="#a2a2a2"')
            else:
                svg = svg.replace('fill="#d6e2e9"', 'fill="#dedede"')
                svg = svg.replace('fill="#fbfbfa" fill-rule="evenodd"', 'fill="#fbfbfb" fill-rule="evenodd"')
            assert '#87adc5' not in svg and '#d6e2e9' not in svg
            assert 'fill="#284fb4"' in svg
        (output / asset).write_text(svg)
    assert changed_labels > 0 and changed_maps > 0
    (output / 'timeline.json').write_text(json.dumps(manifest))
    (output / 'checks.json').write_text(json.dumps([frame for frame in manifest if frame['index'] in checks]))
    print(f'{output.name}: {changed_maps} grayscale map frames, {changed_labels} matched labels, {len(manifest)} total')
