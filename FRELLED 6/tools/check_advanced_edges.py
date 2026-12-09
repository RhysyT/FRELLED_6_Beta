"""Single retained slices, save cleanup and final activation rollback."""
from pathlib import Path
import copy
import hashlib
import json
import sys
import time
from unittest.mock import patch
import bpy
import numpy as np
from astropy.io import fits
from regression_paths import work, save_project

ROOT = Path(__file__).resolve().parents[1]
OUT = work('viewer-checks/advanced-edges')
OUT.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, str(ROOT))
import viewer
from viewer import jobs, modes, sampling, volumes, project_folder, shared_images
initial_panels = {getattr(bpy.types, name) for name in dir(bpy.types)
                  if isinstance(getattr(bpy.types, name), type)
                  and issubclass(getattr(bpy.types, name), bpy.types.Panel)
                  and getattr(getattr(bpy.types, name), 'is_registered', False)}
viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
project_folder.set_directory(scene, str(OUT/'Project'), adopt=False)
jobs.default_workers = lambda: 2
p = scene.frelled
p.filepath = str(OUT/'tiny.fits')
fits.writeto(p.filepath, np.linspace(-.1, 1., 6*8*10, dtype='f4').reshape(6, 8, 10), overwrite=True)
p.data_min, p.data_max, p.sparse_factor = -.1, 1., 100
scene.frelled_encoding.encoding = 'LINEAR'
checks = []


def check(name, condition):
    assert condition, name
    checks.append(name)


def choices(export, imports):
    for kind, axes in (('export', export), ('import', imports)):
        for axis in sampling.AXIS:
            setattr(p, kind+'_'+axis.lower(), axis in axes)


def finish(allow_error=False):
    deadline = time.monotonic()+90
    while jobs.active or modes.active_build:
        assert time.monotonic() < deadline, 'Operation timed out'
        assert not jobs.active or not any(jobs.active.get(k) for k in ('waiting_location', 'waiting_precision'))
        jobs.poll_job()
        modes.poll()
        time.sleep(.005)
    if not allow_error:
        assert p.status != 'Operation failed', p.status


def resources():
    return {k: len(getattr(bpy.data, k)) for k in
            ('objects', 'meshes', 'materials', 'images', 'collections', 'node_groups')}


def fingerprints():
    return {path: hashlib.sha256(Path(path).read_bytes()).hexdigest()
            for item in volumes.entries(scene) for paths in item['manifest']['projections'].values()
            for path in paths}


for projection, world_axis in (('XY', 1), ('XZ', 2), ('ZY', 0)):
    choices([projection], [projection])
    jobs.start_job(scene, 'export')
    finish()
    check(projection+' has one 3D plane', modes.ready(scene, '3D') and
          modes.manifest(scene)['indices'] == {projection: [0]})
    modes.request_mode(scene, '2D')
    finish()
    check(projection+' has a one-frame 2D Timeline', modes.ready(scene, '2D') and
          scene.frame_start == scene.frame_end == scene.frame_current == 1)
    for negative in (False, True):
        modes.project(scene, projection, negative=negative)
        for stretch in (0., 1., 2.5):
            p.spectral_stretch = stretch
            modes.sync_slice(scene)
            planes = [ob for ob in scene.objects if ob.get('frelled_owner') == scene['frelled_dataset']
                      and ob.get('frelled_mode') == '2D' and ob.type == 'MESH']
            check(f'{projection} direction={negative} stretch={stretch} uses original plane zero',
                  bool(planes) and all(abs(ob.location[world_axis]) < 1e-6 for ob in planes)
                  and scene.frame_current == 1 and not scene.get('frelled_slice_error'))
    modes.request_mode(scene, '3D')
    finish()

choices([], ['ZY'])
token = scene['frelled_dataset']
before = resources()
jobs.start_job(scene, 'export')
deadline = time.monotonic()+30
while jobs.active and jobs.active['builder'] is None:
    assert time.monotonic() < deadline
    jobs.poll_job()
jobs.poll_job()
check('Cached import is genuinely staged', jobs.active is not None and resources() != before)
try:
    save_project(filepath=str(OUT/'Project/Boundary.blend'))
except ValueError as exc:
    check('Scripted save refuses an active import', 'finish or cancel active jobs' in str(exc))
else:
    raise AssertionError('Scripted save accepted an active import')
modes.before_save(None)
check('Native save-pre removes staging and retains the old dataset', jobs.active is None and
      resources() == before and scene['frelled_dataset'] == token and p.show_fits)
save_project(filepath=str(OUT/'Project/Boundary.blend'))
check('Quiescent scripted save succeeds', Path(bpy.data.filepath).is_file())

before = resources()
state = copy.deepcopy(volumes.entries(scene))
manifest = scene['frelled_manifest']
appearance = modes.snapshot(scene)
timeline = {k: getattr(scene, k) for k in modes.TIMELINE_FIELDS}
stretch = p.spectral_stretch
hashes = fingerprints()
original_capture = shared_images.capture
reached = []


def broken_capture(target):
    original_capture(target)
    reached.append(target['frelled_dataset'] != token)
    raise RuntimeError('Injected final activation failure')


with patch.object(shared_images, 'capture', side_effect=broken_capture):
    jobs.start_job(scene, 'export')
    finish(allow_error=True)
check('Failure reached final activation after metadata changed', reached == [True] and p.status == 'Operation failed')
check('Activation rollback restores dataset and volume metadata', scene['frelled_dataset'] == token and
      scene['frelled_manifest'] == manifest and volumes.entries(scene) == state)
check('Activation rollback restores appearance, stretch and Timeline', modes.snapshot(scene) == appearance and
      p.spectral_stretch == stretch and all(getattr(scene, k) == v for k, v in timeline.items()))
check('Activation rollback removes staging and preserves PNG contents', resources() == before and
      fingerprints() == hashes and p.show_fits)
jobs.start_job(scene, 'export')
finish()
check('A valid import recovers after activation failure', p.status != 'Operation failed' and
      scene['frelled_dataset'] != token and modes.ready(scene, '3D'))

# Corrupt only an unpublished worker result, never a durable asset manifest.
token = scene['frelled_dataset']
hashes = fingerprints()
p.data_max = 1.4
choices(['XY'], ['XY'])
jobs.start_job(scene, 'export')
job = jobs.active
assert job['process'] is not None
job['process'].wait(timeout=60)
result = json.loads(job['result'].read_text())
result['indices']['XY'][0] = 99999
job['result'].write_text(json.dumps(result))
jobs.poll_job()
check('Malformed export cannot replace the current dataset', jobs.active is None and
      p.status == 'Operation failed' and scene['frelled_dataset'] == token and p.show_fits)
check('Malformed export preserves existing PNG contents', fingerprints() == hashes)
# Blender can remove its native panels before disabling extensions on exit.
native_panels = tuple(viewer._panel_polls)
parents = {getattr(cls, 'bl_parent_id', '') for cls, _ in native_panels}
departed = next(cls for cls, _ in native_panels
                if cls in initial_panels and (getattr(cls, 'bl_idname', '') or cls.__name__) not in parents)
bpy.utils.unregister_class(departed)
check('Native panel can depart before viewer shutdown', not departed.is_registered)
viewer.unregister()
check('Shutdown completes with a departed native panel', not viewer._registered and
      not viewer._panel_polls and not viewer._keymaps and not hasattr(bpy.types.Scene, 'frelled'))
check('Shutdown does not recreate a departed native panel', not departed.is_registered)
check('Shutdown retains pre-existing native panels', all(cls.is_registered for cls, _ in native_panels
      if cls in initial_panels and cls is not departed))
check('Shutdown restores original native panel callbacks', all(cls.__dict__.get('poll') is original for cls, original in native_panels))
bpy.utils.register_class(departed)
viewer.register()
check('Viewer can activate again after partial native teardown', viewer._registered)
viewer.unregister()
check('Ordinary disable still restores native panels', not viewer._registered and
      all(cls.is_registered and cls.__dict__.get('poll') is original for cls, original in native_panels
          if cls in initial_panels))
(OUT/'edges.json').write_text(json.dumps(dict(success=True, checks=checks), indent=2)+'\n')
print('ADVANCED_EDGES_PASSED', len(checks), flush=True)
