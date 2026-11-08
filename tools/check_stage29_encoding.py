"""Real worker loading, mode associations, precision warnings and saved packing."""
import copy
import json
import os
from pathlib import Path
import sys
import time
from unittest.mock import patch

sys.dont_write_bytecode = True
import bpy
import numpy as np
from astropy.io import fits
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'FRELLED 6'))
import viewer
from viewer import (jobs, volumes, modes, geometry, scalar_encoding, fits_data,
                    shared_images, saving, work_paths, cache, image_repository, image_recovery)

OUT = work_paths.directory('Stage29 Encoding')
checks = []
def check(label, condition):
    assert condition, label
    checks.append(label)

def finish(warning='proceed'):
    deadline = time.monotonic()+90
    while jobs.active or modes.active_build:
        assert time.monotonic() < deadline, 'Timed out'
        jobs.poll_job(); modes.poll()
        if jobs.active and jobs.active.get('waiting_precision'):
            if warning == 'cancel': jobs.cancel_job()
            elif warning == 'pause': return
            else: jobs.confirm_precision(jobs.active['token'])
        time.sleep(.005)

def load(operation='export', warning='proceed'):
    jobs.start_job(scene, operation)
    finish(warning)
    assert not scene.frelled.status.startswith('Operation failed'), scene.frelled.status

viewer.register()
jobs.default_workers = lambda: 2
scene = bpy.context.scene
scene['frelled_viewer'] = True
bpy.context.preferences.use_preferences_save = False
p = scene.frelled
e = scene.frelled_encoding
check('Defaults', (e.storage, e.encoding, e.half, e.separate) == ('PNG16', 'LOG', False, False))
empty = scene.copy()
empty.frelled_encoding.half = True
check('Half precision in an empty linked scene does not invent a dataset', not empty.get('frelled_dataset'))
bpy.data.scenes.remove(empty)

data = np.linspace(-2, 8, 120, dtype='f4').reshape(4, 5, 6)
source = OUT/'cube.fits'
header = fits.Header(dict(CTYPE1='RA---TAN', CTYPE2='DEC--TAN', CTYPE3='VRAD',
    CRVAL1=10., CRVAL2=20., CRVAL3=0., CRPIX1=3., CRPIX2=3., CRPIX3=1.,
    CDELT1=-.01, CDELT2=.01, CDELT3=1000.))
fits.writeto(source, data, header, overwrite=True)
p.filepath = str(source)
p.data_min, p.data_max = 0., 8.
p['live_low'], p['live_high'] = 1., 5.
e.encoding = 'LINEAR'; p.log_scale = True

for storage in scalar_encoding.FORMATS:
    e.storage = storage
    load()
    manifest = volumes.active(scene)['manifest']
    check(storage+' explicit file precision', scalar_encoding.format_for(manifest) == storage)
    check(storage+' encoding independent of live Log', manifest['settings']['log'] is False)
    check(storage+' manual live limits retained', p['live_low'] == 1. and p['live_high'] == 5.)
    cache.validate_projection(Path(manifest['projections']['XY'][0]).parent, manifest, 'XY')
    check(storage+' independent pixels', np.allclose(np.asarray(__import__('OpenImageIO').ImageBuf(
        manifest['projections']['XY'][1]).get_pixels())[..., 0],
        np.flipud(fits_data.scale_cube(data, 0, 8, False, storage)[1]).astype(float) /
        (np.iinfo(scalar_encoding.FORMATS[storage][2]).max if storage.startswith('PNG') else 1),
        atol=2e-7))
    e.half = True
    scalar_images = [im for im in bpy.data.images if im.get('frelled_owner') == volumes.active(scene)['source_token']]
    check(storage+' live half precision', scalar_images and all(im.use_half_precision for im in scalar_images))
    e.half = False
    check(storage+' full precision restored', all(not im.use_half_precision for im in scalar_images))

# Identical physical bounds must still honour an explicit change of encoding.
e.storage = 'PNG16'; e.encoding = 'LOG'
load()
check('Manual log cannot reuse a linear encoding', volumes.active(scene)['manifest']['settings']['log'] is True)
e.encoding = 'LINEAR'; load()
check('Manual linear cannot reuse a logarithmic encoding', volumes.active(scene)['manifest']['settings']['log'] is False)

# Regeneration keeps the declared precision for every admitted file format.
image_recovery.default_workers = lambda: 2
for storage in scalar_encoding.FORMATS:
    e.storage = storage; load()
    identifier = next(iter(shared_images.references(scene)))
    image_recovery.start(scene, identifier, str(source))
    deadline = time.monotonic()+60
    while image_recovery.active:
        assert time.monotonic() < deadline, 'Recovery timed out'
        image_recovery.poll(); time.sleep(.01)
    ref = shared_images.references(scene)[identifier]
    check(storage+' regeneration retains declared format', scalar_encoding.format_for(ref['record']['result']) == storage
          and not scene.frelled_management.status.startswith('Image recovery failed'))
    request, result = __import__('viewer.asset_store', fromlist=['read_bundle']).read_bundle(ref['directory'])
    cache.validate(Path(ref['directory']), result, request)
    check(storage+' regenerated images validate', True)

# Manual separate loads retain the previous mode association and live settings.
e.storage = 'PNG16'; e.separate = True
old3 = copy.deepcopy(volumes.active(scene)['manifest'])
modes.request_mode(scene, '2D'); finish()
p.data_min, p.data_max = -1., 4.
p['live_low'], p['live_high'] = .5, 3.
e.encoding = 'LINEAR'
load()
item = volumes.active(scene)
check('Separate manual retains other mode', item['variants']['3D'] == old3)
check('Separate manual changes current mode only', item['variants']['2D']['settings'] == dict(low=-1., high=4., log=False))
modes.request_mode(scene, '3D'); finish()
check('Mode switch selects assigned range', modes.manifest(scene)['settings'] == old3['settings'])
modes.request_mode(scene, '2D'); finish()
check('Mode switch restores appearance bank', p['live_low'] == .5 and p['live_high'] == 3.)

# Automatic policies use current mode, reset appearance and preserve manual encoding.
e.encoding = 'LOG'; p.opacity = .9; p.scheme = 'jet'
load('auto')
item = volumes.active(scene)
check('Automatic retains 2D mode', modes.current(scene) == '2D')
check('Automatic resets appearance', p.opacity == p.bl_rna.properties['opacity'].default and p.scheme == 'GREY')
check('Automatic retains manual preference', e.encoding == 'LOG')
check('2D true signed range', item['variants']['2D']['settings'] == dict(low=-2., high=8., log=False))
check('3D median within MAD sigma selects zero and log', item['variants']['3D']['settings'] == dict(low=0., high=8., log=True))

data = np.linspace(-1, 1, 120, dtype='f4').reshape(4, 5, 6)
fits.writeto(source, data, header, overwrite=True)
load('auto')
item = volumes.active(scene)
check('Celestial near-zero median chooses exact zero and log', item['variants']['3D']['settings'] == dict(low=0., high=1., log=True))
check('2D pair remains signed and linear', item['variants']['2D']['settings'] == dict(low=-1., high=1., log=False))
check('Inactive variant captured as dependency', len(shared_images.capture(scene)) == 2)

# Both sets are prepared before activation. Inject a second export failure.
before = scene['frelled_volumes']; before_settings = (p.data_min, p.data_max, p.opacity)
e.storage = 'EXR32'
original = jobs.launch
def fail_second(job, request, phase):
    if phase == 'export' and job.get('candidate_index') == 1:
        raise RuntimeError('Injected second export failure')
    return original(job, request, phase)
with patch.object(jobs, 'launch', side_effect=fail_second):
    jobs.start_job(scene, 'auto'); finish()
check('Second export failure preserves displayed associations', scene['frelled_volumes'] == before)
check('Second export failure preserves GUI', (p.data_min, p.data_max, p.opacity) == before_settings)

# Catastrophic warning before exports and before cache lookup, with explicit cancel.
extreme = np.linspace(1, 120, 120, dtype='f8').reshape(4, 5, 6); extreme.flat[0] = -2.50174e14
bad = OUT/'extreme.fits'; fits.writeto(bad, extreme, overwrite=True)
p.filepath = str(bad); e.storage = 'PNG16'
jobs.start_job(scene, 'auto'); finish('pause')
check('Extreme range pauses for precision choice', jobs.active is not None and jobs.active.get('waiting_precision'))
check('Warning identifies candidate mode', any(v.startswith('2D:') for v in jobs.active['precision_warnings']))
jobs.cancel_job()
check('Warning cancel retains data and GUI', scene['frelled_volumes'] == before and p.filepath == str(bad))
jobs.start_job(scene, 'auto'); finish()
check('Proceed uses proposed bounds', volumes.active(scene)['variants']['2D']['settings']['low'] == float(extreme.min()))
jobs.start_job(scene, 'auto'); finish('pause')
check('Cache reuse still warns', jobs.active is not None and jobs.active.get('waiting_precision'))
jobs.cancel_job()

# Numerical policy edge cases and precision guard.
for values, expected in [([1,2,3], True), ([-3,-2,-1], False), ([-1,0,1], False), ([0,1,2], False)]:
    auto = fits_data.automatic_policy(np.array(values), False)
    check('2D sign '+str(values), auto['policies']['2D']['log'] == expected)
negative = fits_data.automatic_policy(np.array([-2., -1.]), True)
check('Negative-only WCS keeps a valid fallback', negative['policies']['3D']['high'] < 0)
for values in ([1.,1.], [np.nan,np.inf]):
    try: fits_data.automatic_policy(np.array(values))
    except ValueError: check('Explicit constant/nonfinite failure '+str(values), True)
    else: check('Must fail', False)
check('Normal unity maximum is benign', not scalar_encoding.precision_warnings([('normal',0.,1.)],dict(low=0.,high=1.,log=False)))
check('Constant interval is benign', not scalar_encoding.precision_warnings([('constant',.2,.2)],dict(low=0.,high=1.,log=False)))
check('Interior collapse detected', bool(scalar_encoding.precision_warnings([('interior',1.,2.)],dict(low=-1e14,high=1e14,log=False))))

# Pending separation and explicit shared loads do not retain stale mode priorities.
p.filepath = str(source); e.storage = 'PNG16'; e.separate = True
load('auto')
state = scene['frelled_volumes']
e.separate = False
check('Toggling separation does not rebind', scene['frelled_volumes'] == state)
e.encoding = 'LINEAR'; p.data_min, p.data_max = -.5, .5
load()
item = volumes.active(scene)
check('Shared manual replaces both associations', item['variants']['2D'] == item['variants']['3D'] == item['manifest'])
e.separate = True
fits.writeto(source, data*.9, header, overwrite=True)
load()
check('Changed source discards old opposite association', set(volumes.active(scene)['variants']) == {'2D'})
with patch.object(jobs, 'launch', side_effect=AssertionError('Mode switch must not export')):
    modes.request_mode(scene, '3D'); finish()
check('Missing target falls back to same-source shared images', modes.current(scene) == '3D' and not p.status.startswith('Operation failed'))

# Reload selected retains the other source, modes and display settings.
second = OUT/'second.fits'; fits.writeto(second, data*.7, header, overwrite=True)
jobs.start_job(scene, 'export', volume_action='add', source=str(second)); finish()
other_item = copy.deepcopy(volumes.entries(scene)[0])
p['live_low'], p['live_high'] = -.2, .3
p.data_min, p.data_max = -.4, .4
load()
check('Selected reload retains other volume', volumes.entries(scene)[0] == other_item and len(volumes.entries(scene)) == 2)
check('Selected reload retains mode and live limits', modes.current(scene) == '3D' and p['live_low'] == -.2 and p['live_high'] == .3)
volumes.structural(scene, 'component', component=True); finish()
check('Component assembly remains available', scene.get('frelled_components') and not p.status.startswith('Operation failed'))
load('auto')
check('Automatic reset replaces composition', len(volumes.entries(scene)) == 1 and not scene.get('frelled_components'))
modes.request_mode(scene, '2D'); finish()

# Activation failure rolls back both prepared associations and current GUI state.
before = scene['frelled_volumes']; before_token = scene['frelled_dataset']
original_activate = volumes.activate
def fail_activation(target):
    original_activate(target)
    raise RuntimeError('Injected activation failure')
with patch.object(volumes, 'activate', side_effect=fail_activation):
    jobs.start_job(scene, 'auto'); finish()
check('Paired activation failure retains associations and geometry', scene['frelled_volumes'] == before and scene['frelled_dataset'] == before_token
      and any(c.get('frelled_owner') == before_token for c in scene.collection.children))

# Pack inactive variants, save through supported project path, reopen without files.
p.filepath = str(source); e.storage = 'TIFF32'; e.separate = True
load('auto')
shared_images.pack(scene)
check('Both variants fully packed', shared_images.packing_state(scene)[0] == shared_images.packing_state(scene)[1])
project = OUT/'Project'; project.mkdir(exist_ok=True)
saved = saving.save_project(str(project/'encoding.blend'))
path = Path(bpy.data.filepath)
check('Supported project save', path.is_file())
refs = shared_images.references(scene)
copy_dir = OUT/'Copy'; copy_dir.mkdir(exist_ok=True)
saving.save_project(str(copy_dir/'encoding-copy.blend'), copy=True)
check('Save Copy keeps both variant locations', shared_images.references(scene) == refs and Path(bpy.data.filepath) == path)
as_dir = OUT/'Save As'; as_dir.mkdir(exist_ok=True)
saving.save_project(str(as_dir/'encoding-save-as.blend'))
check('Save As keeps both variant locations', shared_images.references(scene) == refs)
path = Path(bpy.data.filepath)
moved = []
for ref in refs.values():
    directory = Path(ref['directory']); away = directory.with_name(directory.name+'-unavailable')
    directory.rename(away); moved.append((directory, away))
source.rename(source.with_suffix('.unavailable'))
try:
    bpy.ops.wm.open_mainfile(filepath=str(path), use_scripts=False)
    scene = bpy.context.scene; p = scene.frelled; e = scene.frelled_encoding
    shared_images.resolve(scene); modes.reopen(scene)
    check('Encoding preferences survive reopen', e.storage == 'TIFF32' and e.separate)
    for mode in ('3D', '2D', '3D'):
        modes.request_mode(scene, mode); finish()
        check('Packed switch without FITS/external images '+mode, modes.current(scene) == mode and not scene.get('frelled_slice_error'))
    check('Inactive references survive switching', len(shared_images.capture(scene)) == 2)
finally:
    for directory, away in moved: away.rename(directory)
    source.with_suffix('.unavailable').rename(source)

# A linked scene gets independent scalar image bindings when its precision differs.
def bound_images(target):
    return [n.image for ob in target.objects if hasattr(ob.data, 'materials')
            for mat in ob.data.materials if mat and mat.node_tree
            for n in mat.node_tree.nodes if getattr(n, 'image', None) and n.image.filepath]
other = scene.copy()
other.name = 'Independent half precision'
other.frelled_encoding.half = True
check('Copied scene uses half precision', bound_images(other) and all(im.use_half_precision for im in bound_images(other)))
check('Original scene retains full precision', bound_images(scene) and all(not im.use_half_precision for im in bound_images(scene)))
check('Copied scene isolates generated geometry ownership', other['frelled_dataset'] != scene['frelled_dataset'])
original_token = scene['frelled_dataset']
modes.request_mode(other, '2D'); finish()
check('Copied scene mode switch retains original geometry', any(c.get('frelled_owner') == original_token for c in scene.collection.children))
check('Later mode images inherit half precision', bound_images(other) and all(im.use_half_precision for im in bound_images(other)))
bpy.data.scenes.remove(other)

bpy.ops.scene.new(type='FULL_COPY')
full_copy = bpy.context.scene
full_copy.frelled_encoding.half = True
check('Full scene copy gets independent geometry ownership', full_copy['frelled_dataset'] != scene['frelled_dataset'])
check('Full scene copy uses half precision', bound_images(full_copy) and all(im.use_half_precision for im in bound_images(full_copy)))
check('Full scene copy retains original precision', all(not im.use_half_precision for im in bound_images(scene)))
bpy.context.window.scene = scene
bpy.data.scenes.remove(full_copy)

viewer.unregister(); viewer.register()
check('Encoding controls unregister and register', hasattr(scene, 'frelled_encoding'))

(OUT/'checks.json').write_text(json.dumps(dict(passed=True, count=len(checks), checks=checks), indent=2)+'\n')
print('STAGE29_ENCODING_CHECKS', len(checks), flush=True)
