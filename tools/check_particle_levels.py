"""Particle percentiles, export-field isolation and the real FITS fallback."""
import json
from pathlib import Path
import sys
import time
import traceback

import bpy
import numpy as np
from astropy.io import fits

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'FRELLED 6'))
import viewer
from viewer import work_paths, particles, particle_runtime as rt, jobs

OUT = work_paths.directory('particle-levels')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root() / 'config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
checks = []


def check(label, condition):
    assert condition, label
    checks.append(label)


def wait_job():
    deadline = time.monotonic() + 60
    while jobs.active:
        assert time.monotonic() < deadline, 'FITS worker timed out'
        jobs.poll_job()
        time.sleep(.01)


def fields():
    return np.array([scene.frelled.data_min, scene.frelled.data_max])


def load_source(component, filepath):
    # Test setup is synchronous in both runtimes. The normal GUI file-property
    # callback starts an asynchronous reader and cannot be queried immediately.
    rt.busy = True
    try:
        component.filepath = str(filepath)
    finally:
        rt.busy = False
    assert rt.load(component, reset_columns=True), component.status


def levels(label, values):
    check(label + ': command finishes', bpy.ops.frelled.job(operation='levels') == {'FINISHED'})
    wait_job()
    check(label + ': exact percentiles reach Export data range', np.allclose(fields(), np.percentile(
        values, [scene.frelled.lower_cut, scene.frelled.upper_cut])))


viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
rows = np.array([[0, 0, 0, -24, 1, 100], [1, 0, 0, -22, 3, 200],
                 [0, 0, 1, -20, 7, 300], [1, 0, 1, -18, 13, 500]], dtype=float)
later = rows.copy()
later[:, 3:] += 50
path = OUT / 'frames.txt'
np.savetxt(path, np.vstack((rows, later)), header='NPART = 4\nx y z MagB mass temperature')
bpy.ops.frelled.particle_add()
c = particles.active(scene)
load_source(c, path)
scene.frelled.lower_cut, scene.frelled.upper_cut = 25, 75
source = rt.entries[rt.key(c)]['source']
check('Particles work without a FITS source or enabled display controls', not scene.frelled.filepath and
      not c.enable_display_controls and particles.levels_target(scene) == c)
levels('Both Custom use fourth column', rows[:, 3])
c.colour_source = 'COLUMN_6'
levels('Custom opacity falls back to colour', rows[:, 5])
c.opacity_source = 'COLUMN_5'
levels('Opacity takes precedence over different colour column', rows[:, 4])
c.opacity_log = c.colour_log = True
c.enable_display_controls = True
c['display_live_low'], c['display_live_high'] = 2., 8.
c['display_colour_low'], c['display_colour_high'] = 120., 450.
rt.update(c)
packed = rt.entries[rt.key(c)]['data'].copy()
ranges = (rt.display_bounds(c, 'live'), rt.display_bounds(c, 'colour'))
levels('Raw column percentiles ignore log and manual display cuts', rows[:, 4])
check('Export estimates leave display cuts and appearance unchanged', ranges ==
      (rt.display_bounds(c, 'live'), rt.display_bounds(c, 'colour')) and
      np.array_equal(packed, rt.entries[rt.key(c)]['data']))
check('Percentile query reuses the loaded source', rt.entries[rt.key(c)]['source'] is source)
scene.frame_set(2)
levels('Animation uses the current particle frame', later[:, 4])
entry = rt.entries[rt.key(c)]
entry['animation_frame'] = 1
levels('Prepared particle time takes precedence over scene time', rows[:, 4])
entry.pop('animation_frame')
scene.frelled.lower_cut, scene.frelled.upper_cut = 0, 100
levels('Zero and hundred percent give full column bounds', later[:, 4])
saved = fields().copy()
scene.frelled.lower_cut = 100
try:
    jobs.start_job(scene, 'levels')
except ValueError:
    check('Invalid percentile order leaves export fields unchanged', np.array_equal(fields(), saved))
else:
    raise AssertionError('Invalid cuts accepted')
scene.frelled.lower_cut, scene.frelled.upper_cut = 25, 75

# A second component distinguishes active selection from the first visible source.
bpy.ops.frelled.particle_add()
other = particles.active(scene)
other_path = OUT / 'other.txt'
np.savetxt(other_path, rows * 2, header='x y z MagB mass temperature')
load_source(other, other_path)
levels('Active component determines values', rows[:, 3] * 2)
cube = np.arange(60, dtype=float).reshape(3, 4, 5) + 1000
cube_path = OUT / 'cube.fits'
fits.PrimaryHDU(cube).writeto(cube_path, overwrite=True)
scene.frelled.filepath = str(cube_path)
check('Tiny FITS volume import starts', bpy.ops.frelled.job(operation='auto') == {'FINISHED'})
wait_job()
check('Tiny FITS volume is actually loaded', bool(scene.get('frelled_dataset')))
scene.frelled.lower_cut, scene.frelled.upper_cut = 25, 75
levels('Visible particles take precedence over loaded FITS', rows[:, 3] * 2)
other.visible = False
levels('Active hidden component remains target while another is visible', rows[:, 3] * 2)
c.visible = False
check('All hidden components select the FITS fallback', particles.levels_target(scene) is None)
levels('All hidden components use the real FITS worker', cube.ravel())
c.visible = True
scene.frelled_particles.index = 0
scene.frame_set(2)
levels('Visible component switches percentiles back to particles', later[:, 4])

# A missing fourth column must produce a useful error, not an arbitrary axis cut.
thin = OUT / 'positions.txt'
np.savetxt(thin, rows[:, :3], header='x y z')
bpy.ops.frelled.particle_add()
empty = particles.active(scene)
load_source(empty, thin)
saved = fields().copy()
try:
    jobs.start_job(scene, 'levels')
except ValueError as exc:
    check('No scalar fallback reports how to select a column', 'no fourth column' in str(exc)
          and np.array_equal(fields(), saved))
else:
    raise AssertionError('Missing fourth column accepted')
bpy.ops.frelled.particle_remove()
scene.frelled_particles.index = 0
scene.frame_set(1)
scene.frelled.lower_cut, scene.frelled.upper_cut = 25, 75


def report(error=None):
    (OUT / ('checks.json' if bpy.app.background else 'viewport.json')).write_text(
        json.dumps(dict(checks=checks, error=error), indent=2), encoding='utf-8')
    print(f'{len(checks)} particle levels checks; error={error}', flush=True)


if bpy.app.background:
    viewer.unregister()
    report()
else:
    area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
    area.spaces.active.show_region_ui = True
    state = dict(step=0)

    def tick():
        try:
            if state['step'] == 0:
                next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Display'
                levels('Viewport command', rows[:, 4])
                area.tag_redraw()
                state['step'] += 1
                return 1.
            bpy.ops.screen.screenshot(filepath=str(OUT / 'levels.png'))
            report()
            bpy.ops.wm.quit_blender()
        except Exception:
            report(traceback.format_exc())
            bpy.ops.wm.quit_blender()
        return None

    bpy.app.timers.register(tick, first_interval=1.)
