"""Particle bounds, adaptive depth precision and viewport-state checks."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'FRELLED 6'))
import viewer
from viewer import work_paths, particles, particle_runtime, particle_clipping as clipping

OUT = work_paths.directory('Clipping checks')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root() / 'config'
bpy.context.preferences.use_preferences_save = False
checks = []


def check(label, condition):
    assert condition, label
    checks.append(label)


data = np.array([[1, 2, 3, .5, 0, 0, 0, 0], [4, 5, 6, 2, 0, 0, 0, 0]], dtype='f4')
low, high = clipping.bounds(data)
check('Bounds include particle support radii', np.array_equal(low, (-1, 0, 1)) and np.array_equal(high, (6, 7, 8)))
box = [(np.zeros(3), np.full(3, 64000.))]
near, far = clipping.depth_range((32000, -80000, 32000), 110000, box)
check('Far plane encloses a full simulation-scale volume', far > 4 * 100000)
check('Wide-view near plane avoids the fixed .001 precision loss', near >= 11 and near < 110000 * .01)
close, _ = clipping.depth_range((32000, 31990, 32000), 10, box)
check('Close-view precision floor stays within one percent of orbit distance', .001 <= close <= .1)
tiny, _ = clipping.depth_range((0, 0, 1), 1, [(np.zeros(3), np.ones(3))])
check('Small-scale view retains a small near limit', tiny <= .01)

viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
scene.frelled['spectral_stretch'] = 1.
space = next(area.spaces.active for window in bpy.context.window_manager.windows for area in window.screen.areas if area.type == 'VIEW_3D')
space.region_3d.view_perspective = 'PERSP'
space.region_3d.view_distance = 110000
space.clip_start, space.clip_end = .001, 10000
old = (space.clip_start, space.clip_end)
source = OUT / 'moving.txt'
np.savetxt(source, [[24000, 25000, 26000], [38000, 37000, 36000],
                   [124000, 125000, 126000], [138000, 137000, 136000]])
bpy.ops.frelled.particle_add()
c = particles.active(scene)
c['particles_per_frame'] = 2
c.filepath = str(source)
scene.frame_set(1)
c.size = 10
entry = particle_runtime.entries[particle_runtime.key(c)]
check('Runtime caches the displayed world-coordinate bounds', np.array_equal(entry['bounds'][0], (23990, 25990, 24990)))
cached = entry['position_bounds']
c.opacity = .01
check('Appearance edits reuse positional bounds', entry['position_bounds'] is cached)
c.size = 20
check('Size edits update radius padding', entry['bounds'][0][0] == 23980)
distance, rotation = space.region_3d.view_distance, space.region_3d.view_rotation.copy()
clipping.update_view(scene, space)
check('Active particles adapt the real viewport clipping range', space.clip_start >= 11 and space.clip_end > 10000)
check('Clipping does not alter orbit or zoom', space.region_3d.view_distance == distance and space.region_3d.view_rotation == rotation)
space.region_3d.view_distance = 10
clipping.update_view(scene, space)
check('Zooming in reduces the near distance', space.clip_start <= .100001)
c.visible = False
clipping.sync(scene)
check('Hiding the last component restores the previous clipping values', (space.clip_start, space.clip_end) == old)
c.visible = True
scene.frame_set(2)
check('Moving frames refresh cached bounds', entry['bounds'][0][0] == 123980)
clipping.sync(scene)
check('Moved data expands the far range', space.clip_end > 100000)

# Camera clipping is owned by the existing camera code, independent of this space.
camera_data = bpy.data.cameras.new('Clipping test camera')
camera = bpy.data.objects.new(camera_data.name, camera_data)
scene.collection.objects.link(camera)
scene.camera = camera
camera_data.clip_start, camera_data.clip_end = .3, 5678
space.region_3d.view_perspective = 'CAMERA'
before = (space.clip_start, space.clip_end)
check('Camera views retain their own clipping calculation', not clipping.update_view(scene, space) and (space.clip_start, space.clip_end) == before)
check('Camera clip distances remain untouched', abs(camera_data.clip_start - .3) < 1e-6 and camera_data.clip_end == 5678)
space.region_3d.view_perspective = 'PERSP'
c.display_method = 'NATIVE'
check('Native particles supply the same bounds', entry['bounds'][0][0] == 123980)
c.mode = 'SPH'
check('SPH particles supply the same bounds', entry['bounds'][0][0] == 123980)
c.filepath = str(OUT / 'missing.txt')
clipping.sync(scene)
check('Failed source loading restores previous viewport clipping', (space.clip_start, space.clip_end) == old)
viewer.unregister()
check('Unregister leaves no clipping state', not clipping._previous)
(OUT / 'checks.json').write_text(json.dumps({'passed': len(checks), 'checks': checks}, indent=2))
print(f'Particle clipping: {len(checks)} checks passed', flush=True)
