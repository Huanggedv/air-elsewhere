import json
from pathlib import Path
import re


source = Path(__file__).resolve().parent / 'v2'
output = source / 'alpha'
vectors = output / 'frames'
vectors.mkdir(parents=True, exist_ok=True)
frames = json.loads((source / 'timeline.json').read_text())

old_canvas = '<rect width="1920" height="1080" fill="#fbfbfa"/>'
bay_tile = '<rect x="158" y="221" width="555" height="487" fill="#d6e2e9"/>'
shore = re.compile(r'<path d="([^"]+)" fill="#fbfbfa" fill-rule="evenodd" stroke="#8095a2" stroke-width="1\.9"/>')
credit = 'Open-Meteo / Copernicus CAMS · Shoreline by the U.S. Census Bureau'
annotated_credit = 'Recorded Berkeley readings · Open-Meteo / CAMS · Map: U.S. Census Bureau'

for frame in frames:
    filename = frame['file']
    svg = (source / 'frames' / filename).read_text()
    assert svg.count(old_canvas) == 1, filename
    svg = svg.replace(old_canvas, '', 1)
    if bay_tile in svg:
        coastline = shore.findall(svg)
        assert coastline, filename
        # Keep the mapped water and coastline. The land is the underlying footage.
        water = 'M158,221H713V708H158Z' + ''.join(coastline)
        svg = svg.replace(bay_tile, f'<path d="{water}" fill="#87adc5" fill-rule="evenodd" opacity=".32"/>')
        svg = shore.sub(r'<path d="\1" fill="none" stroke="#8095a2" stroke-width="1.9"/>', svg)
    assert '#fbfbfa' not in svg, filename
    (vectors / filename).write_text(svg)
    for label in frame['text']:
        if label['value'] == credit:
            label['value'] = annotated_credit

(output / 'timeline.json').write_text(json.dumps(frames))
selected = {29, 157, 267, 311, 541}
(output / 'checks.json').write_text(json.dumps([frame for frame in frames if frame['index'] in selected]))
print(f'Prepared {len(frames)} v2 frames with no canvas matte.')
