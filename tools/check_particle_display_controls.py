"""Per-component display ranges, transfer numerics, M33 and save/reopen checks."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'FRELLED 6'))
from regression_paths import input_fits
import viewer
from viewer import work_paths, particles, particle_runtime as rt, palettes, saving

OUT = work_paths.directory('Particle display controls')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root() / 'config'
bpy.context.preferences.use_preferences_save = False
checks = []


def check(label, condition):
    assert condition, label
    checks.append(label)


def cuts(c, prefix, low, high):
    c[f'display_{prefix}_low'], c[f'display_{prefix}_high'] = float(low), float(high)
    rt.update(c)


def data(c):
    return rt.entries[rt.key(c)]['data']


viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
bpy.ops.frelled.particle_add()
c = particles.active(scene)
check('Display controls default off for existing and new components', not c.enable_display_controls and particles.display_target(scene) is None)
rows = np.array([[1, 2, 3, .2, 1, 10], [2, 3, 4, .3, 10, 20],
                 [3, 4, 5, .4, 100, 30], [4, 5, 6, .5, 1000000, 1000000]], dtype='f8')
table = OUT / 'columns.txt'
np.savetxt(table, rows, header='x y z SmoothingLength mass temperature')
c.filepath = str(table)
c.opacity_source, c.colour_source = 'COLUMN_5', 'COLUMN_6'
c.colour_scheme = 'GREY'
baseline = data(c).copy()
c.enable_display_controls = True
check('Enabling initialises each selected column without changing appearance', np.array_equal(data(c), baseline))
check('Display panel targets the enabled active component', particles.display_target(scene) == c)
check('Different columns start with independent full data ranges', c.display_independent_colours and rt.display_bounds(c, 'live') == (1, 1000000) and rt.display_bounds(c, 'colour') == (10, 1000000))
cuts(c, 'live', 1, 100)
check('Opacity cuts clip outliers and reveal the middle values', np.allclose(data(c)[:, 7], [0, 9/99, 1, 1]))
cuts(c, 'colour', 10, 30)
lut = palettes.table('GREY')
mid = (lut[127, :3] + lut[128, :3]) / 2
check('Independent colour cuts span the colour scheme and clip outliers', np.allclose(data(c)[0, 4:7], lut[0, :3]) and np.allclose(data(c)[1, 4:7], mid) and np.allclose(data(c)[2:, 4:7], lut[-1, :3]))
check('Transfer edits leave positions and size unchanged', np.array_equal(data(c)[:, :4], baseline[:, :4]))
c.opacity_log = True
check('Opacity log uses the manually selected bounds', np.allclose(data(c)[:, 7], [0, .5, 1, 1]))
check('Opacity log leaves independent colour unchanged', np.allclose(data(c)[1, 4:7], mid))
c.opacity_multiplier = .4
check('Column opacity multiplier still applies after transfer', np.allclose(data(c)[:, 7], [0, .2, .4, .4]))
c.display_independent_colours = False
expected = rt.normalised_column(rows[:, 5], True, bounds=(1, 100))
check('Linked colour uses opacity bounds and log, on its own selected column', np.allclose(data(c)[:, 4], np.interp(expected, np.linspace(0, 1, len(lut)), lut[:, 0])))
c.display_independent_colours = True
check('Relinking off restores the independent saved colour range', rt.display_bounds(c, 'colour') == (10, 30) and np.allclose(data(c)[1, 4:7], mid))
cuts(c, 'live', 100, 1)
check('Crossed opacity endpoints reverse the log mapping', np.allclose(data(c)[:, 7], [.4, .2, 0, 0]))
cuts(c, 'colour', 30, 10)
check('Crossed colour endpoints reverse the colour scheme', np.allclose(data(c)[0, 4:7], lut[-1, :3]) and np.allclose(data(c)[2:, 4:7], lut[0, :3]))
cuts(c, 'live', 10, 10)
check('Equal endpoints map to zero, matching FITS', np.all(data(c)[:, 7] == 0))
cuts(c, 'live', 1, 100)
c.opacity_source = c.colour_source = 'CUSTOM'
c.opacity, c.colour = .17, (.2, .4, .8)
check('Custom opacity and colour ignore display range cuts', np.allclose(data(c)[:, 4:], [.2, .4, .8, .17]))
c.colour_source = 'COLUMN_6'
c.display_independent_colours = False
check('Linked colour remains adjustable with Custom opacity', rt.display_bounds(c, 'live') == (10, 1000000))
c.display_independent_colours = True
c.opacity_source = 'COLUMN_5'
check('Changing the opacity column resets its range to that column', rt.display_bounds(c, 'live') == (1, 1000000))
cuts(c, 'live', 1, 100)
cuts(c, 'colour', 10, 30)
c.opacity_multiplier = 1
c.opacity_log = c.colour_log = False
before = data(c).copy()
p = scene.frelled
p.base_colour, p.opacity, p.clip_alpha = (.7, .3, .1), .31, .6
p.show_fits, p.region_clip = False, True
p['live_low'], p['live_high'], p['colour_low'], p['colour_high'] = -11., 12., -13., 14.
rt.update(c, force=True)
check('FITS-only base colour opacity clip alpha visibility and region clip do not alter particles', np.array_equal(before, data(c)))
check('Particle range edits do not replace FITS panel settings', (p['live_low'], p['live_high'], p['colour_low'], p['colour_high']) == (-11, 12, -13, 14))
c.enable_display_controls = False
check('Disabling restores frame-normalised column transfers', np.array_equal(data(c), baseline))
c.enable_display_controls = True
check('Re-enabling restores the saved manual cuts', np.array_equal(data(c), before))
check('Reload preserves manual cuts', rt.load(c) and rt.display_bounds(c, 'live') == (1, 100))

bpy.ops.frelled.particle_add()
other = particles.active(scene)
other.filepath = str(table)
other.opacity_source = 'COLUMN_5'
other.enable_display_controls = True
cuts(other, 'live', 10, 1000)
check('Each active component exposes its own display settings', particles.display_target(scene) == other and rt.display_bounds(c, 'live') == (1, 100) and rt.display_bounds(other, 'live') == (10, 1000))
saved_other = data(other).copy()
scene.frelled_particles.index = 0
cuts(c, 'live', 1, 50)
check('Editing the active component leaves other enabled components unchanged', particles.display_target(scene) == c and np.array_equal(data(other), saved_other))

# A changing table frame must keep the chosen numeric cuts, rather than renormalise.
frames = OUT / 'frames.txt'
next_rows = rows.copy()
next_rows[:, 4] = [20, 30, 40, 50]
np.savetxt(frames, np.vstack((rows, next_rows)), header='NPART = 4\nx y z SmoothingLength mass temperature')
rt.busy = True
try:
    c.start_frame = c.end_frame = 0
finally:
    rt.busy = False
c.filepath = str(frames)
c.opacity_source = 'COLUMN_5'
cuts(c, 'live', 10, 40)
scene.frame_set(2)
check('Animation uses fixed manual numeric cuts across frames', rt.display_bounds(c, 'live') == (10, 40) and np.allclose(data(c)[:, 7], [1/3, 2/3, 1, 1]))

# Only M33 is used as an astronomical FITS image.
check('M33 image loads through the existing particle picker', bpy.ops.frelled.particle_source(filepath=str(input_fits('M33.fits'))) == {'FINISHED'})
entry = rt.entries[rt.key(c)]
values = entry['source'].data[:, 3]
low, high = np.percentile(values, [50, 95])
cuts(c, 'live', low, high)
cuts(c, 'colour', low, high)
c.size = .2
sample = np.linspace(0, len(values)-1, 101, dtype=int)
expected = np.clip((values[sample]-low)/(high-low), 0, 1)
check('M33 keeps all 5633920 particles with manually narrowed opacity bounds', c.particle_count == 5633920 and np.allclose(data(c)[sample, 7], expected, atol=1e-7))
check('M33 median cut hides roughly half the finite voxels without removing points', .49 < np.count_nonzero(data(c)[:, 7] == 0) / len(values) < .51)
c.display_method = 'NATIVE'
alpha = np.empty(len(values)*4, dtype='f4')
entry['renderer'].ob.data.attributes['color'].data.foreach_get('color', alpha)
check('Native cloud receives manually transferred opacity', np.allclose(alpha.reshape(-1, 4)[sample, 3], expected, atol=1e-7))
c.mode = 'SPH'
check('SPH receives the same manual transfers', entry['renderer'].soft and np.allclose(entry['data'][sample, 7], expected, atol=1e-7))
c.colour_log = True
project = OUT / 'Project' / 'display controls.blend'
check('Save component display controls through the maintained helper', saving.save_project(str(project)) == {'FINISHED'})
bpy.ops.wm.open_mainfile(filepath=str(project), use_scripts=False)
scene = bpy.context.scene
c = particles.active(scene)
check('Reopen preserves enabled ranges and independent log settings', c.loaded and c.enable_display_controls and c.display_independent_colours and c.colour_log and not c.opacity_log and np.allclose(rt.display_bounds(c, 'live'), [low, high]))
check('Reopen retains per-component settings and M33 particle count', c.particle_count == 5633920 and np.allclose(rt.display_bounds(scene.frelled_particles.components[1], 'live'), [10, 1000]))
viewer.unregister()
(OUT / 'checks.json').write_text(json.dumps(dict(passed=len(checks), checks=checks,
    m33_cuts=[float(low), float(high)]), indent=2))
print(f'Particle display controls: {len(checks)} checks passed', flush=True)
