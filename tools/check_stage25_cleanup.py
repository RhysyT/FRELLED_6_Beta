"""Stage 25 numeric limits, cancellable M33 loading and real Fly navigation."""
import json
from pathlib import Path
import sys
import time
import traceback
from types import SimpleNamespace

import bpy
import numpy as np

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / 'FRELLED 6'), str(REPO / 'tools')]
from regression_paths import input_fits
import viewer
from viewer import display_values as values, operations, particles, particle_jobs as jobs
from viewer import particle_runtime as rt, particle_clipping as clipping, work_paths

OUT = work_paths.directory('Stage25 cleanup')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == work_paths.root() / 'config'
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
checks = []


def check(label, passed):
    assert passed, label
    checks.append(label)


def wait_read():
    deadline = time.monotonic() + 90
    while jobs.active:
        if time.monotonic() > deadline:
            raise TimeoutError('Particle worker did not finish')
        jobs.poll()
        time.sleep(.05)


if not bpy.app.background:
    viewer.ui.FRELLED_PT_main.bl_options = {'DEFAULT_CLOSED'}
viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
bpy.ops.frelled.particle_add()
c = particles.active(scene)
check('Placeholder fields retain empty stored paths',
      scene.frelled.filepath == scene.frelled_analysis.filepath == c.filepath == '')
for value, text in [(0, '0'), (123.45, '123.45'), (1e-5, '0.00001'), (1e5, '100000'),
                    (1e-6, '1E-6'), (1e6, '1E6'), (-2.5e-9, '-2.5E-9'), (-123.45, '-123.45')]:
    check('Number format ' + repr(value), values.format_value(value) == text)
scene.frelled['live_low'] = 0.
scene.frelled.id_properties_ui('live_low').update(min=-10., max=10., description='Minimum opacity data value.')
check('Regular FITS range editor retains its hard limits',
      bpy.ops.frelled.display_value(key='live_low', value='123.45') == {'FINISHED'} and scene.frelled['live_low'] == 10.)
rt.busy = True
try:
    c.filepath = str(input_fits('M33.fits'))
finally:
    rt.busy = False
jobs.start(c, reset_columns=True)
check('Particle read disables panel controls', operations.busy())
process = jobs.active['process']
scratch = jobs.active['directory']
jobs.cancel()
check('Cancel stops the contained process and clears busy state', process.poll() is not None and not operations.busy())
check('Cancelled worker leaves no source array', not (scratch / 'rows.npy').exists() and not c.loaded)
jobs.start(c, reset_columns=True)
wait_read()
check('M33 worker publishes every finite voxel', c.loaded and c.particle_count == 5633920)
check('M33 column defaults survive worker handoff', c.opacity_source == c.colour_source == 'COLUMN_4')
c.enable_display_controls = True
saved = float(c['display_live_low'])
check('Range editor executes against saved particle values',
      bpy.ops.frelled.display_value(key='display_live_low', uid=c.uid, value='1.25E-6') == {'FINISHED'}
      and c['display_live_low'] == 1.25e-6)
check('Range editor preserves independent colour cuts', c['display_colour_low'] == saved)
try:
    values.apply(scene, c, 'display_live_low', float('nan'))
except ValueError:
    check('Non-finite numeric input rejected without altering the cut', c['display_live_low'] == 1.25e-6)
else:
    raise AssertionError('Non-finite range accepted')
values.apply(scene, c, 'display_live_low', saved)
check('Formatted tooltips use the scientific description', 'display_live_low' not in
      values.FRELLED_OT_display_value.description(bpy.context, SimpleNamespace(uid=c.uid, key='display_live_low')))
# Deliberately invalid text is not a second FITS input.
bad = OUT / 'invalid.txt'
bad.write_text('not a particle table\n', encoding='utf-8')
bpy.ops.frelled.particle_add()
bad_component = particles.active(scene)
rt.busy = True
try:
    bad_component.filepath = str(bad)
finally:
    rt.busy = False
jobs.start(bad_component)
wait_read()
check('Reader failure reports an error and releases the busy state',
      bool(bad_component.status) and not bad_component.loaded and not operations.busy())
bpy.ops.frelled.particle_remove()


def write(name, error=None):
    (OUT / name).write_text(json.dumps(dict(checks=checks, passed=error is None, error=error), indent=2), encoding='utf-8')
    print(f'Stage25: {len(checks)} checks' + (': ' + error if error else ' passed'), flush=True)


if bpy.app.background:
    bpy.ops.frelled.particle_add()
    extra = particles.active(scene)
    np.savetxt(OUT / 'sequence_001.txt', [[1, 2, 3]])
    np.savetxt(OUT / 'sequence_003.txt', [[7, 8, 9], [10, 11, 12]])
    rt.busy = True
    try:
        extra.filepath = str(OUT / 'sequence_001.txt')
        extra.animation_source = 'SEQUENCE'
    finally:
        rt.busy = False
    scene.frame_set(2)
    jobs.start(extra, reset_columns=True)
    wait_read()
    source = rt.entries[rt.key(extra)]['source']
    check('Sequence worker restores integer frame keys and held-frame cache',
          sorted(source.files) == [1, 3] and source.cached_frame == 1 and extra.particle_count == 1)
    scene.frame_set(3)
    check('Worker-loaded sequence advances to a changing particle count', extra.particle_count == 2 and
          np.array_equal(rt.entries[rt.key(extra)]['data'][0, :3], (7, 9, 8)))
    np.savetxt(OUT / 'movie.txt', [[1, 2, 3], [4, 5, 6], [7, 8, 9], [10, 11, 12]], header='NPARTICLES=2')
    rt.busy = True
    try:
        extra.filepath = str(OUT / 'movie.txt')
        extra.animation_source = 'SINGLE'
        extra.particles_per_frame = 0
        extra.start_frame, extra.end_frame = 4, 5
    finally:
        rt.busy = False
    scene.frame_set(5)
    jobs.start(extra, reset_columns=True)
    wait_read()
    check('Single-file worker retains animation metadata and selected frame', extra.particle_count == 2 and
          np.array_equal(rt.entries[rt.key(extra)]['data'][0, :3], (7, 9, 8)))
    bpy.ops.frelled.particle_remove()
    # Restore/lifecycle cleanup must stop an in-flight worker as well.
    jobs.start(c)
    process = jobs.active['process']
    rt.clear()
    check('Runtime cleanup stops outstanding reads', jobs.active is None and process.poll() is not None)
    write('background.json')
    viewer.unregister()
else:
    # Use the same M33 particles at simulation scale to exercise clipping without
    # opening any larger FITS/GADGET input. No scientific source values are edited.
    entry = rt.entries[rt.key(c)]
    c.size = .35
    c.colour_scheme = 'GREY'
    entry['bounds'] = (np.zeros(3), np.full(3, 64000.))
    window = bpy.context.window
    area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
    region = next(r for r in area.regions if r.type == 'WINDOW')
    space = area.spaces.active
    space.show_region_ui = True
    state = dict(step=0)

    def tick():
        try:
            with bpy.context.temp_override(window=window, area=area, region=region):
                step = state['step']
                if step == 0:
                    next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Display'
                    c['display_live_low'], c['display_colour_high'] = 1.25e-6, 2.5e6
                    space.region_3d.view_perspective = 'PERSP'
                    space.region_3d.view_distance = 110000
                    clipping.update_view(scene, space)
                    state['clip'] = (space.clip_start, space.clip_end)
                    check('Real Fly operator starts', bpy.ops.view3d.fly('INVOKE_DEFAULT') == {'RUNNING_MODAL'})
                elif step == 1:
                    check('Fly operator is visible to the clipping guard',
                          any(op.bl_idname == 'VIEW3D_OT_fly' for op in window.modal_operators))
                    for distance in (1., 100., 1000000.):
                        space.region_3d.view_distance = distance
                        check('Fly keeps clipping frozen at distance ' + str(distance),
                              not clipping.update_view(scene, space) and state['clip'] == (space.clip_start, space.clip_end))
                    window.event_simulate(type='ESC', value='PRESS')
                    window.event_simulate(type='ESC', value='RELEASE')
                elif step == 2:
                    check('Escape leaves Fly mode', not any(op.bl_idname == 'VIEW3D_OT_fly' for op in window.modal_operators))
                    space.region_3d.view_distance = 10
                    check('Adaptive clipping resumes after Fly exits', clipping.update_view(scene, space))
                    space.region_3d.view_distance = 530
                    space.region_3d.view_location = (150, 40, 135)
                    bpy.ops.view3d.view_axis(type='FRONT')
                    clipping.update_view(scene, space)
                elif step == 3:
                    bpy.ops.screen.screenshot(filepath=str(OUT / 'display-controls.png'))
                    state['cut'] = c['display_live_low']
                    check('Formatted range drag starts', bpy.ops.frelled.display_value('INVOKE_DEFAULT',
                        key='display_live_low', uid=c.uid) == {'RUNNING_MODAL'})
                    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=400, y=400)
                elif step == 4:
                    check('Mouse motion updates the particle cut', c['display_live_low'] != state['cut'])
                    window.event_simulate(type='ESC', value='PRESS')
                    window.event_simulate(type='ESC', value='RELEASE')
                elif step == 5:
                    check('Escape restores the original particle cut', c['display_live_low'] == state['cut'])
                    bpy.ops.frelled.display_value('INVOKE_DEFAULT', key='display_live_low', uid=c.uid)
                    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=450, y=400)
                    window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=450, y=400)
                elif step == 6:
                    check('Releasing the drag commits the particle cut', c['display_live_low'] != state['cut'])
                    values.apply(scene, c, 'display_live_low', state['cut'])
                    bpy.ops.frelled.display_value('INVOKE_DEFAULT', key='display_live_low', uid=c.uid)
                    window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=450, y=400)
                elif step == 7:
                    bpy.ops.screen.screenshot(filepath=str(OUT / 'typed-entry.png'))
                    check('Click-to-type ends the drag handler',
                          not any(op.bl_idname == 'FRELLED_OT_display_value' for op in window.modal_operators))
                    window.event_simulate(type='ESC', value='PRESS')
                    window.event_simulate(type='ESC', value='RELEASE')
                elif step == 8:
                    check('Dismissing typed entry preserves the cut', c['display_live_low'] == state['cut'])
                    jobs.start(c, reset_columns=True)
                elif step == 9:
                    bpy.ops.screen.screenshot(filepath=str(OUT / 'loading.png'))
                    bpy.ops.frelled.particle_cancel()
                    check('Cancel operator releases UI busy state', not operations.busy())
                    check('Cancelled replacement source does not retain old geometry', not c.loaded and rt.key(c) not in rt.entries)
                    write('viewport.json')
                    bpy.ops.wm.quit_blender()
                    return None
                state['step'] += 1
            return .4
        except Exception:
            write('viewport.json', traceback.format_exc())
            jobs.cancel()
            bpy.ops.wm.quit_blender()
            return None

    bpy.app.timers.register(tick, first_interval=1.)
