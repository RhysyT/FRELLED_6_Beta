"""Bounded slice-I/O regression and M33 frame-update comparison; no saves."""
from regression_paths import setup_project as check_setup_project
from regression_paths import work as check_work, input_fits as check_input, save_project as check_save
from pathlib import Path
import json
import sys
import time
import statistics
import numpy as np
import bpy
from astropy.io import fits

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = check_work('viewer-checks/heightfield-slice-reads')
OUT.mkdir(parents=True, exist_ok=True)
import viewer
from viewer import heightfields as hf, fits_metadata, modes, ui


def previous(manifest, projection, frame):
    index = manifest['indices'][projection][frame - 1]
    with fits.open(manifest['source'], memmap=False) as hdus:
        meta = fits_metadata._cube_metadata(hdus)
        axis = {'XY': 0, 'XZ': 1, 'ZY': 2}[projection]
        selection = []
        cube_axis = 0
        for length in meta['original_shape']:
            if len(meta['original_shape']) > 3 and length == 1:
                selection.append(0)
            else:
                selection.append(index if cube_axis == axis else slice(None))
                cube_axis += 1
        return np.array(hdus[meta['hdu']].section[tuple(selection)], dtype=np.float64)


def manifest(path):
    shape = fits_metadata.cube_metadata(str(path))['shape']
    return dict(source=str(path), indices={a: list(range(n)) for a, n in zip(('XY', 'XZ', 'ZY'), shape)})


results = {'slice_ms': {}, 'frame_ms': {}, 'fixtures': []}
source = check_input('M33.fits')
m = manifest(source)
for axis in m['indices']:
    timings = {'previous': [], 'mapped': []}
    for frame in (1, 2, 3, 4, 5):
        arrays = []
        for label, read in (('previous', previous), ('mapped', hf.read_slice)):
            t = time.perf_counter()
            arrays.append(read(m, axis, frame))
            timings[label].append(1000 * (time.perf_counter() - t))
        np.testing.assert_array_equal(*arrays)
    results['slice_ms'][axis] = {k: statistics.median(v) for k, v in timings.items()}

# Small fixtures exercise the preserved physical-value and singleton paths.
data = np.arange(120, dtype=np.int16).reshape(4, 5, 6) - 60
for kind in ('integer', 'scaled_blank', 'unsigned', 'singleton', 'compressed', 'gzip', 'extension'):
    path = OUT / (kind + ('.fits.gz' if kind == 'gzip' else '.fits'))
    hdu = fits.PrimaryHDU(data=data)
    if kind == 'scaled_blank':
        hdu.header['BSCALE'] = 0.25
        hdu.header['BZERO'] = 10.
        hdu.header['BLANK'] = -60
    elif kind == 'unsigned':
        hdu = fits.PrimaryHDU(data=(data + 60).astype(np.uint16))
    elif kind == 'singleton':
        hdu = fits.PrimaryHDU(data=data[None])
    elif kind == 'compressed':
        hdu = fits.HDUList([fits.PrimaryHDU(), fits.CompImageHDU(data=data)])
    elif kind == 'extension':
        hdu = fits.HDUList([fits.PrimaryHDU(), fits.ImageHDU(data=data)])
    hdu.writeto(path, overwrite=True)
    fixture = manifest(path)
    for axis, indices in fixture['indices'].items():
        for frame in (1, len(indices)):
            np.testing.assert_array_equal(hf.read_slice(fixture, axis, frame), previous(fixture, axis, frame))
    results['fixtures'].append(kind)

viewer.register();check_setup_project()
for target, expected in (('2D', 'Display individual data slices'), ('3D', 'Display data volumetrically')):
    props = bpy.ops.frelled.mode.get_rna_type().properties['target']
    assert target in props.enum_items
    from types import SimpleNamespace
    assert ui.FRELLED_OT_mode.description(None, SimpleNamespace(target=target)) == expected
results['tooltips'] = True
bpy.ops.wm.open_mainfile(filepath=str(check_work('viewer-checks/heightfields/M33-heightfield.blend')), use_scripts=False)
s = bpy.context.scene
modes.reopen(s)
s.frelled.height_lock = False
s.frelled.height_enabled = True
s.frelled.height_limit = False
mapped = hf.read_slice
for axis in ('XY', 'XZ', 'ZY'):
    modes.project(s, axis)
    timings = {}
    for label, read in (('previous', previous), ('mapped', mapped)):
        hf.read_slice = read
        times = []
        for frame in (2, 3, 4, 5, 6):
            t = time.perf_counter()
            s.frame_set(frame)
            bpy.context.view_layer.update()
            times.append(1000 * (time.perf_counter() - t))
            assert not s.get('frelled_slice_error'), s.frelled.status
        timings[label] = statistics.median(times)
    results['frame_ms'][axis] = timings
hf.read_slice = mapped
(OUT / 'checks.json').write_text(json.dumps(results, indent=2))
print(json.dumps(results, indent=2), flush=True)
