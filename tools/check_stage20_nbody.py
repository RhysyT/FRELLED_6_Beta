"""Focused parser, coordinate, animation and Blender lifecycle acceptance checks."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from astropy.io import fits

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO/'FRELLED 6'))
from viewer import work_paths
OUT = work_paths.directory('Stage20 N-body')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import particles, particle_io as io, particle_runtime as rt, particle_render, saving

checks = []
def check(label, condition):
    assert condition, label
    checks.append(label)

def bad(label, function):
    try:
        function()
    except (ValueError, OSError):
        check(label, True)
    else:
        raise AssertionError(label)

def table(name, text):
    path = OUT/name
    path.write_text(text)
    return path

viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
check('Particle-only stretch defaults to unity', scene.frelled.spectral_stretch == 1)
seq = OUT/'M33 halo sequence'
paths = sorted(seq.glob('halo_*.txt'))
check('Delivered sequence has 100 frames', len(paths) == 100)
dims = np.array(json.loads((seq/'sequence.json').read_text())['fits_dimensions_xyz'])
for path in paths:
    data, names, count = io.read_table(path)
    assert data.shape == (10000, 5) and count == 10000
    assert np.all(data[:, :3] >= 0) and np.all(data[:, :3] <= dims-1)
check('Every delivered frame has 10,000 finite particles within M33 pixel bounds', True)
a, _, _ = io.read_table(paths[0])
b, _, _ = io.read_table(paths[-1])
check('Particle motion with stable radius/property identity', not np.allclose(a[:, :3], b[:, :3]) and np.array_equal(a[:, 3:], b[:, 3:]))
for metadata in ('NPARTICLES', 'N_PARTICLES', 'NPART', 'NUM_PARTICLES'):
    path = table('single.txt', f'# {metadata}: 2\n# x y z radius scalar\n1 2 3 .5 0\n4 5 6 1 10\n7 8 9 2 20\n10 11 12 3 30\n')
    source = io.Source(path, start=8)
    assert (source.start, source.end) == (8, 9)
    assert source.frame(8)[0, 0] == 1 and source.frame(9)[0, 0] == 7
check('Metadata aliases and start frame index the first stored rows without skipping', True)
check('Outside single-file range holds endpoints', source.frame(-1)[0, 0] == 1 and source.frame(999)[0, 0] == 7)
check('Explicit count overrides metadata', io.Source(path, count=4).end == 1)
check('No metadata gives one static frame', io.Source(table('static.dat', '1 2 3\n4 5 6\n')).end == 1)
for name, text in [('comma.csv', 'x,y,z\n1,2,3\n'), ('tab.tsv', '# x\ty\tz\n1\t2\t3\n')]:
    d, n, _ = io.read_table(table(name, text))
    assert n == ['x', 'y', 'z'] and d[0].tolist() == [1, 2, 3]
check('CSV and tab headers', True)
for name, text in [('nan.txt', '1 2 nan\n'), ('ragged.txt', '1 2 3\n1 2\n'),
                   ('bad.txt', '1 2 3\nhello 2 3\n'), ('short.txt', '1 2\n'), ('empty.txt', '# empty\n')]:
    bad('Reject '+name, lambda: io.read_table(table(name, text)))
bad('Reject incomplete single-file frame', lambda: io.Source(path, count=3))
bad('Reject frame range beyond rows', lambda: io.Source(path, count=2, start=8, end=10))
for value in ('0', '-1', '2.5'):
    bad('Reject invalid metadata '+value, lambda: io.read_table(table('invalid-meta.txt', f'# NPARTICLES={value}\n1 2 3\n')))
fits_path = OUT/'table.fits'
fits.BinTableHDU.from_columns([fits.Column(name=n, format='D', array=[v]) for n, v in zip(('x', 'y', 'z'), (1, 2, 3))]).writeto(fits_path, overwrite=True)
check('FITS tables use named numeric columns', io.read_table(fits_path)[1] == ['x', 'y', 'z'])
image = OUT/'image.fits'
fits.PrimaryHDU(np.ones((2, 2, 2))).writeto(image, overwrite=True)
check('FITS image cubes supply voxel coordinates and data values',
      io.read_table(image)[0].shape == (8, 4) and io.read_table(image)[1][-1] == 'Data value')
first = table('gap_001.txt', '# x y z\n1 2 3\n')
table('gap_003.txt', '# x y z\n9 8 7\n')
gap = io.Source(first, sequence=True)
check('Sequence gaps hold preceding frame, with warning', gap.warning and gap.frame(2)[0, 0] == 1 and gap.frame(3)[0, 0] == 9)
table('gap_003.txt', '# a b c\n9 8 7\n')
gap = io.Source(first, sequence=True)
bad('Reject changed sequence schema at affected frame', lambda: gap.frame(3))

bpy.ops.frelled.particle_add()
c = particles.active(scene)
c.animation_source = 'SEQUENCE'
check('Browser loads N-body sequence', bpy.ops.frelled.particle_source(filepath=str(paths[24])) == {'FINISHED'})
check('Automatic sequence range and timeline', (c.sequence_start, c.sequence_end, scene.frame_start, scene.frame_end) == (1, 100, 1, 100))
check('Custom size default and real headers', c.size_source == 'CUSTOM' and [n.name for n in c.columns] == names)
entry = rt.entries[rt.key(c)]
scene.frame_set(43)
expected = io.read_table(paths[42])[0]
check('Frame change reads matching sequence data', np.allclose(entry['data'][:, :3], expected[:, [0, 2, 1]]))
scene.frelled.spectral_stretch = 3
check('Spectral stretch affects Blender Y only', np.allclose(entry['data'][:, 1], expected[:, 2]*3) and np.allclose(entry['data'][:, 2], expected[:, 1]))
c.colour_source = 'COLUMN_5'
c.opacity = .25
check('Column colour and opacity reach GPU snapshot', np.ptp(entry['data'][:, 4]) > .9 and np.all(entry['data'][:, 7] == .25))
c.size_source = 'CUSTOM'
c.size = 2
check('Custom radius reaches every particle', np.all(entry['data'][:, 3] == 2))
c.display_method = 'NATIVE'
native = entry['renderer']
check('Native builds one point cloud for current frame', isinstance(native, particle_render.NativeRenderer) and len(native.ob.data.points) == 10000)
xyz = np.empty(30000, 'f4')
native.ob.data.attributes['position'].data.foreach_get('vector', xyz)
check('Native shares mapped coordinates', np.allclose(xyz.reshape(-1, 3), entry['data'][:, :3]))
scene.frame_set(77)
check('Native updates one existing frame buffer', native is entry['renderer'] and rt.entries[rt.key(c)]['source'].cached_frame == 77)
c.visible = False
check('Hide frees active renderer without losing source', entry['renderer'] is None and c.loaded)
c.visible = True
check('Show recreates selected renderer', isinstance(entry['renderer'], particle_render.NativeRenderer))
c.display_method = 'GPU'
check('Switch removes inactive native resources', not any(o.get('frelled_nbody_runtime') for o in bpy.data.objects))

# Independent component, single-file animation, persistence and safe source errors.
bpy.ops.frelled.particle_add()
d = particles.active(scene)
d.start_frame = 8
check('Single file loads from metadata', bpy.ops.frelled.particle_source(filepath=str(path)) == {'FINISHED'})
check('Single-file bounds inferred from metadata', (d.start_frame, d.end_frame, d.particle_count) == (8, 9, 2))
scene.frame_set(9)
check('Single-file frame handler uses metadata stride', rt.entries[rt.key(d)]['data'][0, 0] == 7)
d.end_frame = 99
check('Invalid edited bounds report error', not d.loaded and d.status)
d.end_frame = 9
check('Correcting edited bounds reloads data', d.loaded)
d.particles_per_frame = 3
check('Invalid explicit stride reports error', not d.loaded)
d.particles_per_frame = 2
check('Correcting explicit stride reloads data', d.loaded)
# The component that opened the browser keeps the source if list selection changes.
target = c.uid
scene.frelled_particles.index = 1
check('Browser retains the component that opened it', bpy.ops.frelled.particle_source(
      filepath=str(paths[0]), target_uid=target) == {'FINISHED'} and d.filepath == str(path.resolve()))
scene.frame_set(9)
d.colour = (.8, .1, .2)
check('Component appearance independent', tuple(c.colour) != tuple(d.colour))
d.display_method = 'NATIVE'
scene.frame_start, scene.frame_end = 1, 100
scene.frame_set(50)
project = OUT/'Project'/'nbody.blend'
project.parent.mkdir(exist_ok=True)
check('Maintained save helper', saving.save_project(str(project)) == {'FINISHED'})
bpy.ops.wm.open_mainfile(filepath=str(project), use_scripts=False)
scene = bpy.context.scene
c, d = scene.frelled_particles.components
check('Save/reopen restores sources, settings and current snapshots', c.loaded and d.loaded and len(rt.entries) == 2 and
      d.display_method == 'NATIVE' and rt.entries[rt.key(d)]['data'][0, 0] == 7)
check('Save/reopen has one native buffer with no duplicates', sum(bool(o.get('frelled_nbody_runtime')) for o in bpy.data.objects) == 1)
check('Restoration preserves the saved timeline and current frame', (scene.frame_start, scene.frame_end, scene.frame_current) == (1, 100, 50))
scene.frelled_particles.index = 1
d.mode = 'SPH'
check('SPH switches the loaded source to fuzzy GPU particles', d.loaded and not d.status and
      isinstance(rt.entries[rt.key(d)]['renderer'], particle_render.QuadRenderer) and rt.entries[rt.key(d)]['renderer'].soft)
d.mode = 'NBODY'
check('Returning to N-body restores the saved native method', d.loaded and
      isinstance(rt.entries[rt.key(d)]['renderer'], particle_render.NativeRenderer))
scene.frelled_particles.index = 0
check('Component removal releases its renderer/source', bpy.ops.frelled.particle_remove() == {'FINISHED'} and len(rt.entries) == 1)
d = particles.active(scene)
d.filepath = str(OUT/'missing.txt')
check('Missing source clears stale particles and reports error', not d.loaded and d.status and len(rt.entries) == 0)
d.start_frame = d.end_frame = 0
d.filepath = str(path)
check('Source recovers after correction', d.loaded)
d.visible = False
check('Reload hidden component retains data without a renderer', rt.load(d) and d.loaded and rt.entries[rt.key(d)]['renderer'] is None)
viewer.unregister()
check('Unregister cleans resources and handlers', not rt.entries and rt.frame_changed not in bpy.app.handlers.frame_change_post and
      not any(o.get('frelled_nbody_runtime') for o in bpy.data.objects))
viewer.register()
check('Reregister restores loaded components', particles.active(bpy.context.scene).loaded and len(rt.entries) == 1)
viewer.unregister()
(OUT/'checks.json').write_text(json.dumps(dict(passed=len(checks), checks=checks), indent=2))
print(f'Stage 20: {len(checks)} checks passed', flush=True)
