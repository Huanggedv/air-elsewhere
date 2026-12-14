"""Read the finished CAD assembly at its closed pose, without editing the project."""
import bpy
import json
from pathlib import Path

bpy.context.scene.frame_set(1)
parts = []
for obj in bpy.context.scene.objects:
    if obj.type != 'MESH':
        continue
    obj.data.calc_loop_triangles()
    parts.append({
        'name': obj.name,
        'group': obj.parent.name if obj.parent else obj.name,
        'verts': [list((obj.matrix_world @ v.co) * 100) for v in obj.data.vertices],
        'faces': [list(t.vertices) for t in obj.data.loop_triangles],
    })
Path(__file__).with_name('scene.json').write_text(json.dumps(parts))
