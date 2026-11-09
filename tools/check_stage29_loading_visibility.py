"""Real loads and staged mode switches retain data while FITS is hidden."""
import json
from pathlib import Path
import sys
import time
from unittest.mock import patch

sys.dont_write_bytecode = True
import bpy
import numpy as np
from astropy.io import fits
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'FRELLED 6'))
import viewer
from viewer import jobs, modes, volumes, encoding_controls, work_paths, shared_images, scalar_encoding

OUT = work_paths.directory('Stage29 Loading Visibility')
checks = []


def check(label, condition):
    assert condition, label
    checks.append(label)


def hidden():
    assert not scene.frelled.show_fits
    for coll in scene.collection.children:
        if scene.get('frelled_dataset') and coll.get('frelled_owner') == scene['frelled_dataset']:
            assert coll.hide_render and all(ob.hide_get() for ob in coll.objects), coll.name


def finish():
    deadline = time.monotonic() + 90
    while jobs.active or modes.active_build:
        assert time.monotonic() < deadline, 'Timed out'
        if jobs.active and 'show_fits_restore' in jobs.active:
            hidden()
        jobs.poll_job()
        modes.poll()
        if jobs.active and jobs.active.get('waiting_precision'):
            jobs.confirm_precision(jobs.active['token'])
        time.sleep(.005)


def load(operation='export'):
    jobs.start_job(scene, operation)
    hidden()
    finish()
    assert not p.status.startswith('Operation failed'), p.status


viewer.register()
bpy.context.preferences.use_preferences_save = False
jobs.default_workers = lambda: 2
scene = bpy.context.scene
scene['frelled_viewer'] = True
p, e = scene.frelled, scene.frelled_encoding
data = np.linspace(0, 8, 120, dtype='f4').reshape(4, 5, 6)
source = OUT / 'first.fits'
second = OUT / 'second.fits'
fits.writeto(source, data, overwrite=True)
fits.writeto(second, data[::-1].copy(), overwrite=True)
p.filepath = str(source)
p.data_min, p.data_max = 0., 8.
e.encoding = 'LINEAR'
load()
check('First load restores Show FITS', p.show_fits)
previous = scene['frelled_dataset']
p.filepath = str(second)
jobs.start_job(scene, 'export')
hidden()
check('Replacement retains previous dataset while hidden', scene['frelled_dataset'] == previous)
finish()
check('Second file replaces first and restores visibility', scene['frelled_dataset'] != previous and p.show_fits
      and volumes.active(scene)['manifest']['source'] == str(second))

previous = scene['frelled_dataset']
jobs.start_job(scene, 'export')
deadline = time.monotonic() + 60
while jobs.active['builder'] is None:
    assert time.monotonic() < deadline
    jobs.poll_job()
    time.sleep(.005)
jobs.poll_job()  # Cancel after staged geometry actually exists.
hidden()
jobs.cancel_job()
check('Cancel removes staging and restores previous visible dataset', p.show_fits
      and scene['frelled_dataset'] == previous
      and all(c.get('frelled_owner') == previous for c in scene.collection.children if c.get('frelled_owner')))

with patch.object(shared_images, 'capture', side_effect=ValueError('Intentional activation failure')):
    jobs.start_job(scene, 'export')
    finish()
check('Commit failure rolls back and restores visibility', p.show_fits and scene['frelled_dataset'] == previous
      and p.status == 'Operation failed')

invalid = OUT / 'invalid.fits'
invalid.write_text('Invalid FITS test fixture')
p.filepath = str(invalid)
jobs.start_job(scene, 'auto')
hidden()
finish()
check('Worker failure restores previous visible dataset', p.show_fits and scene['frelled_dataset'] == previous
      and p.status == 'Operation failed')
p.filepath = str(second)
p.show_fits = False
load('auto')
check('Automatic load preserves a previously unchecked Show FITS', not p.show_fits)
p.show_fits = True

jobs.start_job(scene, 'levels')
check('Get data levels keeps FITS visible', p.show_fits and 'show_fits_restore' not in jobs.active)
finish()
for axis in ('xy', 'xz', 'zy'):
    setattr(p, 'import_' + axis, False)
jobs.start_job(scene, 'export')
check('Export without importing keeps FITS visible', p.show_fits and (not jobs.active or 'show_fits_restore' not in jobs.active))
finish()
for axis in ('xy', 'xz', 'zy'):
    setattr(p, 'import_' + axis, True)

modes.request_mode(scene, '2D')
check('Shared-image mode switch keeps FITS checked', p.show_fits and not jobs.active)
finish()
modes.request_mode(scene, '3D')
finish()
e.separate = True
e.encoding = 'LOG'
load()
modes.request_mode(scene, '2D')
hidden()
check('Different-image switch is staged with previous data retained', bool(jobs.active)
      and jobs.active['volume_action'] == 'mode_switch' and modes.current(scene) == '3D')
jobs.poll_job()
jobs.cancel_job()
check('Mode switch cancellation restores old view', p.show_fits and modes.current(scene) == '3D')
modes.request_mode(scene, '2D')
finish()
check('Different-image switch restores visibility after commit', p.show_fits and modes.current(scene) == '2D')
p.show_fits = False
modes.request_mode(scene, '3D')
finish()
check('Different-image switch preserves hidden preference', not p.show_fits and modes.current(scene) == '3D')
p.show_fits = True

e.storage = 'TIFF32'
p.scheme = 'jet'
p.brightness = 1.3
p.spectral_stretch = 2.5
appearance, stretch = modes.snapshot(scene), p.spectral_stretch
check('Rebuild operator available for a single volume', bpy.ops.frelled.rebuild_textures.poll())
bpy.ops.frelled.rebuild_textures()
hidden()
check('Texture tools disabled during rebuild', not bpy.ops.frelled.rebuild_textures.poll()
      and not bpy.ops.frelled.inspect_textures.poll())
finish()
check('Rebuild uses chosen format', scalar_encoding.format_for(volumes.active(scene)['manifest']) == 'TIFF32')
check('Rebuild retains display appearance and stretch', modes.snapshot(scene) == appearance and p.spectral_stretch == stretch)
check('Rebuild restores FITS visibility', p.show_fits)

images = encoding_controls.scalar_images(scene)
check('Inspect finds bound scalar images', bool(images))
other = scene.copy()
other.frelled_encoding.half = True
check('Inspect excludes another scene precision copies', all(not im.use_half_precision for im in encoding_controls.scalar_images(scene))
      and all(im.use_half_precision for im in encoding_controls.scalar_images(other))
      and not ({im.as_pointer() for im in images} & {im.as_pointer() for im in encoding_controls.scalar_images(other)}))
bpy.data.scenes.remove(other)
viewer.unregister()
viewer.register()
check('Texture tools survive unregister/register', hasattr(bpy.types, 'FRELLED_OT_rebuild_textures')
      and hasattr(bpy.types, 'FRELLED_OT_inspect_textures'))
(OUT / 'checks.json').write_text(json.dumps(dict(passed=True, count=len(checks), checks=checks), indent=2) + '\n')
print('STAGE29_LOADING_VISIBILITY_CHECKS', len(checks), flush=True)
