"""Size defaults and full M33 FITS image particle import, mapping and persistence."""
import json
from pathlib import Path
import subprocess
import sys
import time

import bpy
import h5py
import numpy as np
from astropy.io import fits

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'FRELLED 6'))
from regression_paths import input_fits, python_executable
from convert_gadget_particle_snapshot import convert
import viewer
from viewer import work_paths, particles, particle_io, particle_runtime as rt, saving

OUT = work_paths.directory('Particle image checks')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root() / 'config'
bpy.context.preferences.use_preferences_save = False
checks = []


def check(label, condition):
    assert condition, label
    checks.append(label)


viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
bpy.ops.frelled.particle_add()
c = particles.active(scene)
for names, expected in [
        (['x', 'y', 'z'], 'CUSTOM'),
        (['x', 'y', 'z', 'fourth'], 'COLUMN_4'),
        (['x', 'y', 'z', 'radius', 'value'], 'CUSTOM'),
        (['x', 'y', 'z', 'value', 'sMoOtHiNgKeRnEl'], 'COLUMN_5'),
        (['x', 'y', 'z', 'SMOOTHINGLENGTH', 'KernelSize'], 'COLUMN_4'),
        (['x', 'y', 'z', 'value', 'kernelsize', 'SmoothingLength'], 'COLUMN_5')]:
    particles.set_columns(c, names)
    check('Size default: ' + ', '.join(names), c.size_source == expected and c.size_multiplier == 1)

table = OUT / 'radii.fits'
fits.BinTableHDU.from_columns([
    fits.Column(name=n, format='D', array=a) for n, a in zip(
        ['x', 'y', 'z', 'value', 'SmoothingLength'],
        [[1, 2], [3, 4], [5, 6], [10, 100], [.2, .7]])]).writeto(table, overwrite=True)
c.filepath = str(table)
check('FITS table loading applies header size default and unit multiplier',
      c.loaded and c.size_source == 'COLUMN_5' and c.size_multiplier == 1 and
      np.allclose(rt.entries[rt.key(c)]['data'][:, 3], [.2, .7]))
c.size_source = 'CUSTOM'
c.size = .35
check('Reload retains edited table size choice', rt.load(c) and c.size_source == 'CUSTOM' and abs(c.size - .35) < 1e-6)
text = OUT / 'four.txt'
np.savetxt(text, [[1, 2, 3, .3]], header='x y z radius')
c.filepath = str(text)
check('Text table with exactly four columns uses fourth column', c.loaded and c.size_source == 'COLUMN_4')

# Tiny conversion fixture, without loading another astronomical dataset.
snapshot = OUT / 'tiny.hdf5'
with h5py.File(snapshot, 'w') as handle:
    header = handle.create_group('Header')
    for name, value in dict(NumFilesPerSnapshot=1, Time=1., Redshift=0., HubbleParam=.7, BoxSize=10.).items():
        header.attrs[name] = value
    group = handle.create_group('PartType1')
    group['Coordinates'] = np.arange(21).reshape(7, 3)
    group['Velocities'] = np.ones((7, 3))
    group['Masses'] = np.ones(7)
all_rows = convert(snapshot, OUT / 'All rows')
sampled = convert(snapshot, OUT / 'Sampled rows', limit=3)
check('Converter defaults to retaining all component rows',
      all_rows['limit_per_component'] is None and all_rows['components'][0]['output_count'] == 7)
check('Converter still permits explicit reproducible sampling', sampled['components'][0]['output_count'] == 3)
check('Converter preserves the active Blender viewer package', sys.modules['viewer'] is viewer)
standalone = OUT / 'Standalone rows'
result = subprocess.run([str(python_executable()), '-B',
    str(REPO / 'tools/convert_gadget_particle_snapshot.py'), str(snapshot), str(standalone),
    '--limit', '3'], capture_output=True, text=True, timeout=60)
assert result.returncode == 0, result.stdout + result.stderr
standalone_report = json.loads((standalone / 'conversion_report.json').read_text())
check('Command-line converter works without Blender and retains the requested sample count',
      standalone_report['components'][0]['output_count'] == 3)

# M33 is the only astronomical image input. No thinning, clipping or thresholding.
path = input_fits('M33.fits')
cube = fits.getdata(path)
finite = np.isfinite(cube)
indices = np.flatnonzero(finite.ravel())
rt.busy = True
try:
    c.particles_per_frame = 42  # A previous table's time layout must not split an image.
    c.start_frame, c.end_frame = 10, 20
finally:
    rt.busy = False
start = time.monotonic()
check('Browser accepts full M33 image', bpy.ops.frelled.particle_source(filepath=str(path)) == {'FINISHED'})
seconds = time.monotonic() - start
entry = rt.entries[rt.key(c)]
rows = entry['source'].data
check('Every finite M33 voxel is loaded beyond one million without sampling',
      c.particle_count == len(indices) == 5633920 and c.particle_count > 1_000_000)
check('Image is a single static frame regardless of previous table count/range',
      entry['source'].image and (c.start_frame, c.end_frame) == (1, 1))
check('Image defaults are unit Custom size and independent Data value sources',
      c.size_source == 'CUSTOM' and c.size == 1 and
      c.opacity_source == c.colour_source == 'COLUMN_4' and c.opacity_multiplier == 1)
check('Image column labels expose Data value', [col.name for col in c.columns] == ['X', 'Y', 'Z', 'Data value'])
check('Blank voxels are reported', '846,080' in c.status)
check('All finite data values including zero and negatives are preserved',
      np.array_equal(rows[:, 3], cube.ravel()[indices]) and np.any(rows[:, 3] < 0) and np.any(rows[:, 3] == 0))
_, ny, nx = cube.shape
check('All voxel positions use zero-based x y z centres',
      np.array_equal(rows[:, 0], indices % nx) and
      np.array_equal(rows[:, 1], indices // nx % ny) and
      np.array_equal(rows[:, 2], indices // (nx * ny)))
sample = np.linspace(0, len(rows)-1, 101, dtype=int)
expected = (rows[sample, 3] - rows[:, 3].min()) / np.ptp(rows[:, 3])
check('Image opacity uses the finite full range and size stays one',
      np.allclose(entry['data'][sample, 7], expected) and np.all(entry['data'][:, 3] == 1))
scene.frelled.spectral_stretch = 3
check('Image positions share FITS axis permutation and spectral stretch',
      np.allclose(entry['data'][sample, :3], rows[sample][:, [0, 2, 1]] * [1, 3, 1]))
rt.busy = True
try:
    c.opacity_source = c.colour_source = 'CUSTOM'
    c.opacity = .17
    c.colour = (.2, .4, .8)
    c.size = .2
finally:
    rt.busy = False
rt.update(c)
check('Image allows Custom opacity colour and adjustable size',
      np.allclose(entry['data'][sample, 3:], [.2, .2, .4, .8, .17]))
check('Image reload retains Custom appearance', rt.load(c) and c.size_source == c.colour_source == c.opacity_source == 'CUSTOM' and abs(c.size - .2) < 1e-6)

rt.busy = True
try:
    c.colour_source = c.opacity_source = 'COLUMN_4'
    c.opacity_log, c.colour_log = True, False
    c.opacity_multiplier = .3
finally:
    rt.busy = False
rt.update(c)
project = OUT / 'Project' / 'M33 particles.blend'
check('Image project saves using maintained helper', saving.save_project(str(project)) == {'FINISHED'})
bpy.ops.wm.open_mainfile(filepath=str(project), use_scripts=False)
scene = bpy.context.scene
c = particles.active(scene)
entry = rt.entries[rt.key(c)]
check('Reopen loads all image particles and retains adjusted size',
      c.loaded and c.particle_count == len(indices) and abs(c.size - .2) < 1e-6)
check('Reopen retains independent image mappings and log flags',
      c.colour_source == c.opacity_source == 'COLUMN_4' and c.opacity_log and not c.colour_log and abs(c.opacity_multiplier - .3) < 1e-6)
c.display_method = 'NATIVE'
check('Native point cloud receives every M33 particle', len(entry['renderer'].ob.data.points) == len(indices))
c.mode = 'SPH'
check('SPH shares complete M33 image data and adjustable size', entry['renderer'].soft and len(entry['renderer'].data) == len(indices))
viewer.unregister()
(OUT / 'checks.json').write_text(json.dumps(dict(passed=len(checks), checks=checks,
    voxels=int(cube.size), particles=len(indices), omitted=int(cube.size-len(indices)), load_seconds=seconds), indent=2))
print(f'Particle images: {len(checks)} checks passed; M33 {len(indices):,} particles ({seconds:.2f}s import)', flush=True)
