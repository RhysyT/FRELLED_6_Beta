"""Column opacity, independent logarithmic transfers and persistence checks."""
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'FRELLED 6'))
import viewer
from viewer import work_paths, particles, particle_runtime as rt, palettes, saving

OUT = work_paths.directory('Particle appearance checks')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root() / 'config'
bpy.context.preferences.use_preferences_save = False
checks = []


def check(label, result):
    assert result, label
    checks.append(label)


viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
bpy.ops.frelled.particle_add()
c = particles.active(scene)
check('Custom sources and linear transfers are defaults',
      c.opacity_source == c.colour_source == c.size_source == 'CUSTOM' and not c.opacity_log and not c.colour_log)
rows = np.array([[-12, 0, 0, 2, 1], [0, 0, 0, 2, 10], [12, 0, 0, 2, 100]], dtype='f8')
particles.set_columns(c, ['x', 'y', 'z', 'radius', 'property'])
c.opacity = .23
check('Custom opacity remains uniform', np.allclose(rt.packed(c, rows)[:, 7], .23))
c.opacity_source = 'COLUMN_5'
check('Selecting an opacity column resets its multiplier to one', c.opacity_multiplier == 1)
linear = np.array([0, 9 / 99, 1.])
check('Column opacity maps the current range to zero through one', np.allclose(rt.packed(c, rows)[:, 7], linear))
c.opacity_multiplier = .4
check('Opacity slider multiplies column values', np.allclose(rt.packed(c, rows)[:, 7], linear * .4))
c.opacity_log = True
check('Positive log opacity maps decades evenly', np.allclose(rt.packed(c, rows)[:, 7], [0, .2, .4]))
c.colour_source = 'COLUMN_5'
c.colour_scheme = 'GREY'
lut = palettes.table('GREY')
midpoint = (lut[127, :3] + lut[128, :3]) / 2
check('Colour stays linear independently of opacity', not np.allclose(rt.packed(c, rows)[1, 4:7], midpoint))
c.colour_log = True
check('Log colour maps decades to the colour scheme midpoint', np.allclose(rt.packed(c, rows)[1, 4:7], midpoint))
c.opacity_log = False
check('Changing opacity log leaves colour log independent', np.allclose(rt.packed(c, rows)[:, 7], linear * .4) and np.allclose(rt.packed(c, rows)[1, 4:7], midpoint))
c.opacity_multiplier = 3
check('Opacity multiplier can exceed one with output clipped to one', np.allclose(rt.packed(c, rows)[:, 7], np.clip(linear * 3, 0, 1)))
c.opacity_log = True
for values in ([0, 1, 100], [-10, -1, 100], [-100, -10, -1]):
    test = rows.copy()
    test[:, 4] = values
    low, high = min(values), max(values)
    start = low if low > 0 else 1e-10
    expected = np.log1p((np.asarray(values) - low) / start) / math.log1p((high - low) / start)
    np.testing.assert_allclose(rt.normalised_column(test[:, 4], True), expected, atol=1e-12)
check('Zero and negative ranges use the FITS shifted log convention', True)
test = rows.copy()
test[:, 4] = [1e-20, 1e-19, 1e-18]
check('Small positive units retain logarithmic decades', np.allclose(rt.normalised_column(test[:, 4], True), [0, .5, 1]))
c.opacity_multiplier = .4
test[:, 4] = 0
check('A constant opacity column supplies uniform multiplied opacity', np.allclose(rt.packed(c, test)[:, 7], .4))
check('A constant colour column retains its existing midpoint', np.allclose(rt.packed(c, test)[:, 4:7], midpoint))
check('A single particle remains visible with a selected opacity column', np.allclose(rt.packed(c, rows[:1])[:, 7], .4))
c.opacity_source = 'CUSTOM'
c.colour_source = 'CUSTOM'
c.colour = (.2, .4, .8)
check('Custom values ignore remembered log flags', np.allclose(rt.packed(c, rows)[:, 7], .23) and np.allclose(rt.packed(c, rows)[:, 4:7], [.2, .4, .8]))
c.opacity_source = 'COLUMN_5'
check('Returning to a column resets its multiplier', c.opacity_multiplier == 1)
c.opacity_multiplier = .2
c.opacity_source = 'COLUMN_4'
check('Choosing a different opacity column also resets the multiplier', c.opacity_multiplier == 1)

source = OUT / 'frames.txt'
second = rows.copy()
second[:, 4] = [1, 100, 10000]
np.savetxt(source, np.vstack((rows, second)), header='NPART = 3\nx y z radius property')
c.filepath = str(source)
check('A new source defaults opacity to Custom', c.opacity_source == 'CUSTOM')
c.opacity_source = c.colour_source = 'COLUMN_5'
c.opacity_log = c.colour_log = True
c.opacity_multiplier = .6
c.colour_scheme = 'GREY'
entry = rt.entries[rt.key(c)]
scene.frame_set(1)
check('GPU data receives opacity and log colour changes immediately', np.allclose(entry['data'][:, 7], [0, .3, .6]) and np.allclose(entry['data'][1, 4:7], midpoint))
scene.frame_set(2)
check('Each animation frame uses its own current range', np.allclose(entry['data'][:, 7], [0, .3, .6]))
c.colour_log = False
check('Colour log edits invalidate the appearance stamp', not np.allclose(entry['data'][1, 4:7], midpoint))
c.opacity_log = False
check('Opacity log edits invalidate the appearance stamp', np.allclose(entry['data'][:, 7], [0, 99 / 9999 * .6, .6]))
c.opacity_log = c.colour_log = True
c.display_method = 'NATIVE'
native = entry['renderer']
rgba = np.empty(len(rows) * 4, dtype='f4')
native.ob.data.attributes['color'].data.foreach_get('color', rgba)
check('Native attributes receive per-particle alpha and log colour', np.allclose(rgba.reshape(-1, 4)[:, 3], [0, .3, .6]) and np.allclose(rgba.reshape(-1, 4)[1, :3], midpoint))
c.mode = 'SPH'
check('SPH shares the same column opacity data', np.allclose(entry['data'][:, 7], [0, .3, .6]))

project = OUT / 'Project' / 'appearance.blend'
check('Save with maintained project helper', saving.save_project(str(project)) == {'FINISHED'})
bpy.ops.wm.open_mainfile(filepath=str(project), use_scripts=False)
scene = bpy.context.scene
c = particles.active(scene)
entry = rt.entries[rt.key(c)]
check('Selected columns and independent log flags survive reopening', c.opacity_source == c.colour_source == 'COLUMN_5' and c.opacity_log and c.colour_log)
check('Custom opacity and column multiplier are retained separately', abs(c.opacity - .23) < 1e-6 and abs(c.opacity_multiplier - .6) < 1e-6)
check('Reopened SPH data retains the opacity transfer', c.mode == 'SPH' and np.allclose(entry['data'][:, 7], [0, .3, .6]))
original_uid = c.uid
bpy.ops.frelled.particle_add()
other = particles.active(scene)
check('New components retain independent defaults', other.opacity_source == 'CUSTOM' and not other.opacity_log and not other.colour_log)
# Growing Blender's CollectionProperty can relocate its items. Reacquire the
# first component instead of retaining an RNA reference across particle_add.
c = next(component for component in scene.frelled_particles.components if component.uid == original_uid)
check('Existing component retains its columns after adding another', c.opacity_source == c.colour_source == 'COLUMN_5')
particles.set_columns(c, ['x', 'y', 'z'])
check('Column schema reset clears opacity selection', c.opacity_source == 'CUSTOM')
viewer.unregister()
(OUT / 'checks.json').write_text(json.dumps({'passed': len(checks), 'checks': checks}, indent=2))
print(f'Particle appearance: {len(checks)} checks passed', flush=True)
