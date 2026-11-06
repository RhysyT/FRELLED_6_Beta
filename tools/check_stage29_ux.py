"""Particle picker memory, single-slice preview and paired-volume reorder checks."""
import copy
import json
import os
from pathlib import Path
import sys
import time
from types import SimpleNamespace
from unittest.mock import patch

import bpy
import numpy as np
from astropy.io import fits
from mathutils import Vector
from PIL import Image

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
import viewer
from viewer import (cache, geometry, jobs, loading_shortcuts, modes, particles,
                    particle_runtime, project_folder, sampling, saving, volumes, work_paths)
from viewer.fits_data import scale_cube

OUT = work_paths.directory('Stage29 UX')
checks = []


def check(label, condition):
    assert condition, label
    checks.append(label)


def finish():
    deadline = time.monotonic()+90
    while jobs.active or modes.active_build:
        assert time.monotonic() < deadline, 'Operation timed out'
        jobs.poll_job()
        modes.poll()
        time.sleep(.005)


viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
project_folder.set_directory(scene, str(OUT/'Project'), adopt=False)
p = scene.frelled
area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
data = np.arange(5*6*7, dtype='f4').reshape((5, 6, 7))
source = OUT/'cube.fits'
fits.writeto(source, data, overwrite=True)
p.filepath = str(source)
p.data_min, p.data_max = 0, float(data.max())

# The actual source operator records a directory shared by this scene's components.
for name in ('A', 'B'):
    directory = OUT/name
    directory.mkdir(exist_ok=True)
    (directory/'particles.txt').write_text('0 0 0\n1 1 1\n2 2 2\n')
bpy.ops.frelled.particle_add()
with patch.object(particle_runtime, 'load', return_value=True):
    bpy.ops.frelled.particle_source(filepath=str(OUT/'A/particles.txt'))
directory_a = str(OUT/'A')+os.sep
check('Particle source records the selected directory', scene.frelled_particles.source_directory == directory_a)
bpy.ops.frelled.particle_add()


def picker_path(target):
    operator = SimpleNamespace(filepath='stale', target_uid='stale')
    context = SimpleNamespace(scene=target, window_manager=SimpleNamespace(fileselect_add=lambda op: None))
    particles.FRELLED_OT_particle_source.invoke(operator, context, None)
    return operator


check('New particle components start in the last directory', picker_path(scene).filepath == directory_a)
with patch.object(particle_runtime, 'load', return_value=True):
    bpy.ops.frelled.particle_source(filepath=str(OUT/'B/particles.txt'))
scene.frelled_particles.index = 0
directory_b = str(OUT/'B')+os.sep
check('Existing components also start in the last directory', picker_path(scene).filepath == directory_b)
other = bpy.data.scenes.new('Independent file state')
check('Another scene has independent picker memory', picker_path(other).filepath == '' and picker_path(other).target_uid == '')
other.frelled_particles.source_directory = directory_a
check('Separate scene choices do not alter this scene', picker_path(scene).filepath == directory_b)
bpy.data.scenes.remove(other)

# Exercise all three orientations, with a sparse setting that omits some centres.
scene['frelled_mode'] = '2D'
p.sparse_factor = 3
p.scheme = 'GREY'
p['live_low'], p['live_high'] = 0., float(data.max())
p['colour_low'], p['colour_high'] = 0., float(data.max())
for axis, direction in [('XY', (0, 1, 0)), ('XZ', (0, 0, -1)), ('ZY', (-1, 0, 0))]:
    area.spaces.active.region_3d.view_rotation = Vector(direction).to_track_quat('Z', 'Y')
    scene.frame_current = 99
    appearance = copy.deepcopy(modes.snapshot(scene))
    jobs.start_job(scene, 'preview')
    job = jobs.active
    finish()
    index = (data.shape[sampling.AXIS[axis]]-1)//2
    manifest = modes.manifest(scene)
    check(axis+' preview selects the viewed original central slice', manifest['indices'] == {axis: [index]})
    check(axis+' preview exports exactly one PNG', len(list(job['directory'].glob('*.png'))) == 1)
    encoded = scale_cube(data, 0, float(data.max()), False)
    expected = {'XY': encoded[index], 'XZ': encoded[:, index, :], 'ZY': encoded[:, :, index]}[axis]
    actual = np.array(Image.open(manifest['projections'][axis][0]))
    check(axis+' preview PNG matches the central scientific plane', np.array_equal(actual, np.flipud(expected)))
    check(axis+' preview sets a visible timeline frame', scene.frame_current == scene.frame_start == scene.frame_end == 1 and not scene.get('frelled_slice_error'))
    ob = next(ob for ob in scene.objects if ob.get('frelled_owner') == scene['frelled_dataset'])
    check(axis+' preview retains original slice coordinates', abs(ob.location[geometry.AXES[axis]]-index*(p.spectral_stretch if axis == 'XY' else 1)) < 1e-5)
    check(axis+' preview preserves appearance', modes.snapshot(scene) == appearance)

# Cached full projections may supply one slice, but a preview cannot satisfy a full load.
modes.request_mode(scene, '3D')
finish()
p.sparse_factor = 0
for axis in sampling.AXIS:
    setattr(p, 'export_'+axis.lower(), True)
    setattr(p, 'import_'+axis.lower(), True)
jobs.start_job(scene, 'export')
job = jobs.active
check('Single-slice cache does not satisfy a full projection', job.get('process') is not None)
finish()
check('Full export retains all slices', all(len(modes.manifest(scene)['indices'][a]) == data.shape[i] for a, i in sampling.AXIS.items()))
old_exporter = '5ea68ea8b23825aaa8a80a003e7043a6a00f8a3fdddff46f209664b7519f576e'
request = dict(job['request'], exporter=old_exporter, projections=['XY'])
# Re-label a disposable complete bundle to model an export from before this change.
bundle_path = next((OUT/'Project/Assets/Cubes').glob('*/bundle.json'))
for candidate in (OUT/'Project/Assets/Cubes').glob('*/bundle.json'):
    bundle = json.loads(candidate.read_text())
    if len(bundle['result']['projections'].get('XY', [])) == data.shape[0]:
        bundle['request']['exporter'] = old_exporter
        candidate.write_text(json.dumps(bundle))
        bundle_path = candidate
        break
check('Pre-change scalar exports remain reusable', cache.resolve(bundle_path.parent.parent, dict(request, exporter=cache.exporter_id()), ['XY']) is not None)
modes.request_mode(scene, '2D')
finish()
area.spaces.active.region_3d.view_rotation = Vector((0, 1, 0)).to_track_quat('Z', 'Y')
jobs.start_job(scene, 'preview')
job = jobs.active
check('A full cached projection supplies just the central slice without export', job.get('process') is None)
finish()
check('Reused preview has one image and one timeline frame', len(modes.manifest(scene)['projections']['XY']) == scene.frame_end == 1)

# Reordering paired components must neither validate source files nor construct resources.
modes.request_mode(scene, '3D')
finish()
jobs.start_job(scene, 'export')
finish()
jobs.start_job(scene, 'export', volume_action='add', source=str(source))
finish()
volumes.structural(scene, 'component', component=True)
finish()
modes.request_mode(scene, '2D')
finish()
modes.request_mode(scene, '3D')
finish()
volumes.select(scene, 1)
main_id = scene['frelled_main_volume']
active_id = scene['frelled_active_volume']
token = scene['frelled_dataset']
resources = {kind: {block.as_pointer() for block in getattr(bpy.data, kind)} for kind in
             ('objects', 'meshes', 'materials', 'node_groups', 'images', 'collections')}
ids = [v['id'] for v in volumes.entries(scene)]
def cached_overlay_order():
    return [[mat['frelled_volume_id'] for mat in ob.data.materials]
            for coll in scene.collection.children
            if coll.get('frelled_owner') == token and coll.get('frelled_mode') == '2D'
            for ob in coll.objects]

with patch.object(volumes, 'build', side_effect=AssertionError('Unexpected rebuild')), patch.object(volumes, 'validate', side_effect=AssertionError('Unexpected source validation')):
    volumes.structural(scene, 'up')
    check('Paired reorder changes list and active row immediately', [v['id'] for v in volumes.entries(scene)] == ids[::-1] and p.volume_index == 0)
    check('Paired reorder also updates existing cached 2D overlays', bool(cached_overlay_order()) and all(order == ids for order in cached_overlay_order()))
    volumes.structural(scene, 'down')
    check('Paired reorder works in both directions', [v['id'] for v in volumes.entries(scene)] == ids and p.volume_index == 1)
    check('Cached 2D overlay order follows both directions', all(order == ids[::-1] for order in cached_overlay_order()))
    volumes.structural(scene, 'down')
check('Paired reorder preserves active file and opacity role', scene['frelled_active_volume'] == active_id and scene['frelled_main_volume'] == main_id)
check('Paired reorder keeps the dataset and all display resources', scene['frelled_dataset'] == token and all({b.as_pointer() for b in getattr(bpy.data, k)} == pointers for k, pointers in resources.items()) and jobs.active is None)
# The cached 2D mesh still requires reordering for transparent overlays.
modes.request_mode(scene, '2D')
finish()
volumes.structural(scene, 'up')
check('Independent 2D overlays retain their staged reorder', jobs.active is not None)
finish()

# Failed preview activation still restores the prior timeline, dataset and settings.
before = (scene['frelled_dataset'], scene.frame_current, scene.frame_end, modes.snapshot(scene), loading_shortcuts.settings(p))
original = volumes.activate
def fail_activation(target):
    original(target)
    raise RuntimeError('Injected preview activation failure')
with patch.object(volumes, 'activate', fail_activation):
    jobs.start_job(scene, 'preview')
    finish()
check('Failed preview retains the preceding view and timeline', before == (scene['frelled_dataset'], scene.frame_current, scene.frame_end, modes.snapshot(scene), loading_shortcuts.settings(p)))

for values in ([-1], [999], [1, 1], [True], []):
    try:
        sampling.requested_indices(data.shape, dict(projections=['XY'], indices={'XY': values}))
    except ValueError:
        pass
    else:
        raise AssertionError('Invalid explicit slice request accepted')
check('Explicit slice requests reject invalid indices', True)

saving.save_project(filepath=str(OUT/'Project/preview.blend'))
bpy.ops.wm.open_mainfile(filepath=str(OUT/'Project/preview.blend'), use_scripts=False)
scene = bpy.context.scene
check('Particle directory persists with its own saved viewer', scene.frelled_particles.source_directory == directory_b)
viewer.unregister()
viewer.register()
check('Viewer registration remains repeatable', hasattr(scene, 'frelled_particles'))
(OUT/'checks.json').write_text(json.dumps(checks, indent=2))
print('STAGE29_PASSED', len(checks), flush=True)
