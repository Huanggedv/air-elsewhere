import json
from pathlib import Path


root = Path(__file__).resolve().parent
original = root / 'v2-1'
new_geometry = root / 'shaft-qa' / 'frames'
result = root / 'v2-2'
overlay = '<g stroke-linecap="round" stroke-linejoin="round">'
matte = '<rect width="1920" height="1080" fill="#fbfbfa"/>'

for is_alpha, source, destination in ((False, original, result), (True, original / 'alpha', result / 'alpha')):
    (destination / 'frames').mkdir(parents=True, exist_ok=True)
    manifest = (source / 'timeline.json').read_bytes()
    frames = json.loads(manifest)
    assert len(frames) == 564
    changed = 0
    for frame in frames:
        filename = frame['file']
        before = (source / 'frames' / filename).read_text()
        replacement = (new_geometry / filename).read_text()
        assert before.count(overlay) == replacement.count(overlay) == 1, filename
        geometry = replacement.split(overlay, 1)[0]
        if is_alpha:
            assert geometry.count(matte) == 1
            geometry = geometry.replace(matte, '', 1)
        _, callouts = before.split(overlay, 1)
        after = geometry + overlay + callouts
        changed += after != before
        (destination / 'frames' / filename).write_text(after)
    (destination / 'timeline.json').write_bytes(manifest)
    print(f'{destination.name}: {changed} frames with restored bearing contours, previous overlays and typography retained.')
