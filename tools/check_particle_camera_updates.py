"""Check stationary camera polling and particle updates during camera animation."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import work_paths, particles, particle_runtime as rt, figure_export, regions

OUT = work_paths.directory('Particle camera updates')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
checks = []


def check(name, condition):
    assert condition, name
    checks.append(name)


bpy.ops.frelled.particle_add()
c = particles.active(scene)
path = OUT/'static_200.txt'
np.savetxt(path, [[1, 2, 3, 4, 5, 6], [7, 8, 9, 10, 11, 12]], header='x y z dx dy dz')
c.filepath = str(path)
assert rt.load(c, reset_columns=True)
c.vector_enabled = True
entry = rt.entries[rt.key(c)]
data, vectors = entry['data'], entry['vector_data']
for frame in (1, 12, 199, 200, 201, 250):
    scene.frame_set(frame)
    rt.update_scene(scene)
    assert entry['data'] is data and entry['vector_data'] is vectors
check('Camera timeline frames reuse unchanged static particle and vector buffers', True)
for frame in (1, 2, 3):
    scene.frame_set(frame)
    c.opacity, c.size, c.colour = frame*.2, frame*.5, (frame*.1, 0, 0)
    assert np.allclose(entry['data'][:, 7], frame*.2)
    assert np.allclose(entry['data'][:, 3], frame*.5)
    assert np.allclose(entry['data'][:, 4], frame*.1)
check('Appearance changes still update static particles on every animation frame', True)
c.display_method = 'NATIVE'
data = entry['data']
native = entry['renderer']
scene.frame_set(42)
check('Native static particles also retain their unchanged buffer', entry['data'] is data and entry['renderer'] is native)
c.display_method = 'GPU'

path = OUT/'moving.txt'
np.savetxt(path, [[1, 2, 3], [9, 8, 7]], header='x y z')
rt.busy = True
c.filepath, c.particles_per_frame = str(path), 1
c.start_frame, c.end_frame = 1, 2
rt.busy = False
assert rt.load(c, reset_columns=True)
scene.frame_set(1)
entry = rt.entries[rt.key(c)]
first_data = entry['data']
scene.frame_set(2)
check('A moving frame in a multi-frame single file still updates', entry['data'] is not first_data and entry['data'][0, 0] == 9)
last_data = entry['data']
scene.frame_set(50)
check('Single-file endpoint holds reuse the last buffer', entry['data'] is last_data)

for frame, x in ((1, 1), (3, 9)):
    np.savetxt(OUT/f'gap_{frame:03d}.txt', [[x, 2, 3]], header='x y z')
rt.busy = True
c.filepath, c.animation_source = str(OUT/'gap_001.txt'), 'SEQUENCE'
rt.busy = False
assert rt.load(c, reset_columns=True)
entry = rt.entries[rt.key(c)]
scene.frame_set(1)
first_data = entry['data']
scene.frame_set(2)
check('Sequence gaps reuse the preceding frame buffer and retain the warning', entry['data'] is first_data and bool(c.status))
scene.frame_set(3)
check('The next available sequence frame still updates', entry['data'] is not first_data and entry['data'][0, 0] == 9)
entry['animation_frame'] = 1
rt.update(c)
check('Explicit particle animation time remains independent of scene time', entry['data'][0, 0] == 1 and scene.frame_current == 3)
del entry['animation_frame']

window = bpy.context.window_manager.windows[0]
area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
region = next(r for r in area.regions if r.type == 'WINDOW')
with bpy.context.temp_override(window=window, area=area, region=region):
    target = regions.create(bpy.context, 'CameraUpdate_001', 'CUBOID', (10000, 20000, 30000), np.diag((10000., 20000., 30000.)))
    cam = figure_export.create(bpy.context, target)
    p = cam.data.frelled_animation
    p.distance, p.altitude, p.azimuth, p.turn_frames = 100000, 13, 21, 250
    updates = []

    def collect(scene, graph):
        updates.extend(u.id.name for u in graph.updates if u.id.original == cam)

    bpy.app.handlers.depsgraph_update_post.append(collect)
    try:
        for frame in range(1, 251, 7):
            scene.frame_set(frame)
            bpy.context.view_layer.update()
            before = cam.matrix_world.copy()
            updates.clear()
            for _ in range(5):
                figure_export.sync(scene)
                bpy.context.view_layer.update()
            assert not updates, (frame, updates)
            assert cam.matrix_world == before
        check('Stationary camera polling does not tag transforms across a complete turn', True)
        scene.frame_set(1)
        before = cam.matrix_world.copy()
        scene.frame_set(63)
        check('Advancing the frame still rotates the camera', (cam.location-before.translation).length > 10000)
        p.altitude = 35
        check('Editing camera controls still changes the transform', abs(cam.matrix_world[2][2]-before[2][2]) > .1)
    finally:
        bpy.app.handlers.depsgraph_update_post.remove(collect)

viewer.unregister()
(OUT/'checks.json').write_text(json.dumps(dict(passed=len(checks), checks=checks), indent=2))
print(f'Particle camera updates: {len(checks)} checks passed', flush=True)
