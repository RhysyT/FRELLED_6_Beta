"""Focused SPH data, controls and lifecycle checks, independent of GPU drawing."""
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
OUT = work_paths.directory('Stage21 SPH')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root()/'config'
bpy.context.preferences.use_preferences_save = False
import viewer
from viewer import particles, particle_runtime as rt, particle_render as render, saving

checks = []
def check(label, condition):
    assert condition, label
    checks.append(label)

viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
rows = np.array([[1, 2, 3, .5, 0], [4, 5, 6, 2, 1], [7, 8, 9, 3, .5]])
files = [OUT/f'gas_{i:03d}.txt' for i in range(1, 4)]
for path, count in zip(files, (1, 3, 2)):
    np.savetxt(path, rows[:count], header='x y z radius scalar')
bpy.ops.frelled.particle_add()
c = particles.active(scene)
c.mode = 'SPH'
c.display_method = 'NATIVE'
c.animation_source = 'SEQUENCE'
check('SPH browser loads a real source', bpy.ops.frelled.particle_source(filepath=str(files[0])) == {'FINISHED'} and c.loaded)
entry = rt.entries[rt.key(c)]
source = entry['source']
check('SPH always uses GPU despite the stored N-body native choice', isinstance(entry['renderer'], render.QuadRenderer) and
      entry['renderer'].soft and c.display_method == 'NATIVE' and c.sph_display_method == 'GPU')
check('SPH refresh is available', bpy.ops.frelled.particle_reload.poll())
check('SPH populates columns with Custom size and automatic frame bounds', c.size_source == 'CUSTOM' and
      [v.name for v in c.columns] == ['x', 'y', 'z', 'radius', 'scalar'] and
      (c.sequence_start, c.sequence_end, scene.frame_start, scene.frame_end) == (1, 3, 1, 3))
for frame, count in zip((1, 2, 3), (1, 3, 2)):
    scene.frame_set(frame)
    assert c.particle_count == count and np.allclose(entry['data'][:, :3], rows[:count, [0, 2, 1]])
check('SPH sequences update coordinates and allow different particle counts', True)
scene.frelled.spectral_stretch = 4
check('SPH shares spectral stretch and pixel permutation', np.allclose(entry['data'][:, :3], [[1, 12, 2], [4, 24, 5]]))
c.size_source = 'COLUMN_4'
c.size_multiplier = 2
check('SPH column values are support radii multiplied by Size', np.allclose(entry['data'][:, 3], [1, 4]))
c.opacity = .08
check('Base opacity reaches every halo', np.allclose(entry['data'][:, 7], .08))
c.colour_source = 'COLUMN_5'
c.colour_scheme = 'viridis'
check('SPH uses property colour schemes', not np.allclose(entry['data'][0, 4:7], entry['data'][1, 4:7]))
c.colour_source = 'CUSTOM'
c.colour = (.2, .4, .8)
c.size_source = 'CUSTOM'
c.size = 5
check('SPH custom colour and radius affect every particle', np.allclose(entry['data'][:, 4:7], [.2, .4, .8]) and
      np.all(entry['data'][:, 3] == 5))
c.display_method = 'GPU'
quad = entry['renderer']
c.mode = 'NBODY'
check('Fuzzy to sharp GPU switch retains renderer and source', rt.entries[rt.key(c)]['source'] is source and
      entry['renderer'] is quad and not quad.soft)
c.mode = 'SPH'
check('Sharp to fuzzy GPU switch retains renderer and source', entry['renderer'] is quad and quad.soft and entry['source'] is source)
c.mode = 'NBODY'
c.display_method = 'NATIVE'
check('N-body native alternative remains available', isinstance(entry['renderer'], render.NativeRenderer))
c.mode = 'SPH'
check('Native to SPH removes the native object', isinstance(entry['renderer'], render.QuadRenderer) and entry['renderer'].soft and
      not any(o.get('frelled_nbody_runtime') for o in bpy.data.objects))
c.mode = 'NBODY'
check('SPH preserves the N-body method for a return switch', c.display_method == 'NATIVE' and isinstance(entry['renderer'], render.NativeRenderer))
c.mode = 'SPH'
c.visible = False
scene.frame_set(2)
check('Hidden SPH releases its renderer and retains its source', entry['renderer'] is None and c.loaded)
c.visible = True
check('Showing SPH catches up to the current frame', c.particle_count == 3 and entry['renderer'].soft)
c.size_source = 'COLUMN_4'
c.size_multiplier = 1.5
check('Selecting an SPH size column resets its multiplier before adjustment', np.allclose(entry['data'][:, 3], rows[:, 3]*1.5))

single = OUT/'single_042.txt'
np.savetxt(single, rows[:2], header='NPARTICLES=2\nx y z radius scalar')
c.filepath = str(single)
c.particles_per_frame = 1
c.animation_source = 'SINGLE'
entry = rt.entries[rt.key(c)]
check('SPH Single mode resets metadata count and infers a static suffix frame', c.loaded and c.particles_per_frame == 0 and
      (c.start_frame, c.end_frame, scene.frame_current) == (42, 42, 42) and c.particle_count == 2)
c.particles_per_frame = 1
c.end_frame = 0
scene.frame_set(43)
check('SPH Single permits later manual count overrides and frame indexing', c.loaded and c.particles_per_frame == 1 and
      (c.start_frame, c.end_frame) == (42, 43) and rt.entries[rt.key(c)]['data'][0, 0] == 4)
c.animation_source = 'SEQUENCE'
c.filepath = str(files[0])
check('SPH path editing and Sequence rediscovery are wired', c.loaded and c.sequence_end == 3 and c.particle_count == 2)
table = OUT/'gas.fits'
fits.BinTableHDU.from_columns([fits.Column(name=n, format='D', array=rows[:, i])
    for i, n in enumerate(('x', 'y', 'z', 'radius', 'scalar'))]).writeto(table, overwrite=True)
c.animation_source = 'SINGLE'
c.start_frame = c.end_frame = 0
c.filepath = str(table)
check('SPH accepts FITS particle tables', c.loaded and c.particle_count == 3 and rt.entries[rt.key(c)]['renderer'].soft)
c.colour_source = 'COLUMN_5'
c.colour_scheme = 'plasma'
c.size_multiplier = 3
c.opacity = .04
bpy.ops.frelled.particle_add()
stars = particles.active(scene)
stars.filepath = str(table)
stars.display_method = 'NATIVE'
check('Independent native N-body and SPH components coexist', stars.loaded and c.loaded and
      isinstance(rt.entries[rt.key(stars)]['renderer'], render.NativeRenderer) and
      rt.entries[rt.key(c)]['renderer'].soft)
stars.opacity = .7
check('Mixed component settings remain independent', np.isclose(c.opacity, .04) and np.isclose(stars.opacity, .7))
project = OUT/'Project'/'sph.blend'
project.parent.mkdir(exist_ok=True)
check('SPH saves through the maintained helper', saving.save_project(str(project)) == {'FINISHED'})
bpy.ops.wm.open_mainfile(filepath=str(project), use_scripts=False)
scene = bpy.context.scene
c, stars = scene.frelled_particles.components
check('Reopen restores SPH source, mode and appearance', c.loaded and c.mode == 'SPH' and c.colour_scheme == 'plasma' and
      c.size_multiplier == 3 and np.isclose(c.opacity, .04) and rt.entries[rt.key(c)]['renderer'].soft)
check('Reopen restores the independent native alternative without duplicates',
      isinstance(rt.entries[rt.key(stars)]['renderer'], render.NativeRenderer) and
      sum(bool(o.get('frelled_nbody_runtime')) for o in bpy.data.objects) == 1)
scene.frelled_particles.index = 0
check('Removing SPH releases its source and renderer', bpy.ops.frelled.particle_remove() == {'FINISHED'} and len(rt.entries) == 1)
bpy.ops.frelled.particle_add()
c = particles.active(scene)
c.mode = 'SPH'
c.filepath = str(OUT/'missing.txt')
check('SPH source errors report rather than retaining stale particles', not c.loaded and c.status and rt.key(c) not in rt.entries)
c.filepath = str(table)
check('SPH recovers after correcting its source', c.loaded and not c.status)
(OUT/'negative.txt').write_text('# x y z radius\n1 2 3 -1\n')
c.filepath = str(OUT/'negative.txt')
invalid_entry = rt.entries[rt.key(c)]
invalid_source = invalid_entry['source']
check('Four-column negative radii retain the source but suppress the display',
      c.loaded and c.particle_count == 0 and c.size_source == 'COLUMN_4' and 'non-negative' in c.status
      and invalid_entry['renderer'] is None and 'bounds' not in invalid_entry)
c.size_source = 'CUSTOM'
check('Custom size recovers a negative non-size fourth column from retained data',
      c.loaded and c.particle_count == 1 and not c.status
      and rt.entries[rt.key(c)]['source'] is invalid_source
      and np.allclose(rt.entries[rt.key(c)]['data'][:, 3], c.size))
c.size_source = 'COLUMN_4'
check('Explicitly selected negative support radius is still rejected',
      not rt.load(c) and c.loaded and c.particle_count == 0 and 'non-negative' in c.status
      and rt.entries[rt.key(c)]['renderer'] is None and 'bounds' not in rt.entries[rt.key(c)])
c.filepath = str(table)
c.visible = False
check('Hidden SPH can reload without a renderer', rt.load(c) and c.loaded and rt.entries[rt.key(c)]['renderer'] is None)
viewer.unregister()
check('Unregister clears sources, native objects and particle handlers', not rt.entries and rt.frame_changed not in bpy.app.handlers.frame_change_post and
      not any(o.get('frelled_nbody_runtime') for o in bpy.data.objects))
viewer.register()
check('Reregister restores saved SPH intent', particles.active(scene).loaded and particles.active(scene).mode == 'SPH')
viewer.unregister()
(OUT/'checks.json').write_text(json.dumps(dict(passed=len(checks), checks=checks), indent=2))
print(f'Stage 21 SPH: {len(checks)} checks passed', flush=True)
