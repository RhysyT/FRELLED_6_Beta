"""Stage 25 cancellation, native ranges, selection and panel refinements."""
import json
from pathlib import Path
import sys
import time
import traceback

import bpy
import numpy as np

sys.dont_write_bytecode = True
REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / 'FRELLED 6'), str(REPO / 'tools')]
from regression_paths import input_fits
import viewer
from viewer import operations, particles, particle_jobs as jobs, interactions
from viewer import particle_runtime as rt, work_paths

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
    viewer.figures.FRELLED_PT_figures.bl_options = {'DEFAULT_CLOSED'}
    viewer.region_annotations.FRELLED_PT_annotations.bl_options = {'DEFAULT_CLOSED'}
    viewer.figure_export.FRELLED_PT_figure_image.bl_options = {'DEFAULT_CLOSED'}
viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete()
bpy.ops.frelled.particle_add()
c = particles.active(scene)
check('Placeholder fields retain empty stored paths',
      scene.frelled.filepath == scene.frelled_analysis.filepath == c.filepath == '')
check('Particle panel defaults closed', 'DEFAULT_CLOSED' in particles.FRELLED_PT_particles.bl_options)
check('Custom numeric operators are removed', not hasattr(bpy.types, 'FRELLED_OT_display_value'))
check('Figure help is no longer drawn in either panel header', all('draw_header_preset' not in cls.__dict__
      for cls in (viewer.camera_animation.FRELLED_PT_camera_animation, viewer.display_animation.FRELLED_PT_display_animation)))
rt.busy = True
try:
    c.filepath = str(input_fits('M33.fits'))
finally:
    rt.busy = False
jobs.start(c, reset_columns=True)
check('Particle read disables panel controls', operations.busy())
process = jobs.active['process']
scratch = jobs.active['directory']
cancelled_uid = c.uid
bpy.ops.frelled.particle_cancel()
check('Cancel stops the contained process and clears busy state', process.poll() is not None and not operations.busy())
check('Cancel removes the component from its container', not scene.frelled_particles.components)
check('Cancelled worker leaves no source array or runtime entry',
      not (scratch / 'rows.npy').exists() and (scene.as_pointer(), cancelled_uid) not in rt.entries)
bpy.ops.frelled.particle_add()
c = particles.active(scene)
rt.busy = True
try:
    c.filepath = str(input_fits('M33.fits'))
finally:
    rt.busy = False
jobs.start(c, reset_columns=True)
wait_read()
check('M33 worker publishes every finite voxel', c.loaded and c.particle_count == 5633920)
check('M33 column defaults survive worker handoff', c.opacity_source == c.colour_source == 'COLUMN_4')
c.enable_display_controls = True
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


window = bpy.context.window_manager.windows[0]
area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
region = next(r for r in area.regions if r.type == 'WINDOW')
selectable = []
for name in ('Selection first', 'Selection second', 'Selection locked'):
    ob = bpy.data.objects.new(name, None)
    scene.collection.objects.link(ob)
    selectable.append(ob)
selectable[-1].hide_select = True
selectable[0].select_set(True)
scene.view_layers[0].objects.active = selectable[0]
with bpy.context.temp_override(window=window, area=area, region=region):
    bpy.ops.frelled.select_all()
    check('Deselect-all also clears the active object', not bpy.context.selected_objects and bpy.context.active_object is None)
    bpy.ops.frelled.select_all()
    check('Select-all respects nonselectable objects', set(bpy.context.selected_objects) == set(selectable[:2]))
    bpy.ops.frelled.select_all()
    check('Repeated deselection leaves no active object', not bpy.context.selected_objects and bpy.context.active_object is None)
    scene['frelled_viewer'] = False
    check('Custom select-all is scoped to FRELLED', not interactions.FRELLED_OT_select_all.poll(bpy.context))
    scene['frelled_viewer'] = True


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
    jobs.start(c)
    uid = c.uid
    bpy.ops.frelled.particle_cancel()
    check('Cancelling a reload removes the component and its existing runtime',
          not scene.frelled_particles.components and (scene.as_pointer(), uid) not in rt.entries)
    bpy.ops.frelled.particle_add()
    c = particles.active(scene)
    rt.busy = True
    try:
        c.filepath = str(input_fits('M33.fits'))
    finally:
        rt.busy = False
    # Restore/lifecycle cleanup must stop an in-flight worker as well.
    jobs.start(c)
    process = jobs.active['process']
    rt.clear()
    check('Runtime cleanup stops outstanding reads', jobs.active is None and process.poll() is not None)
    write('background.json')
    viewer.unregister()
else:
    c.size = .35
    c.colour_scheme = 'GREY'
    rows = rt.entries[rt.key(c)]['source'].data
    low, high = map(float, np.percentile(rows[:, 3], [50, 95]))
    for prefix in ('live', 'colour'):
        c[f'display_{prefix}_low'], c[f'display_{prefix}_high'] = low, high
    rt.update(c)
    space = area.spaces.active
    space.show_region_ui = True
    state = dict(step=0)

    def tick():
        try:
            with bpy.context.temp_override(window=window, area=area, region=region):
                step = state['step']
                if step == 0:
                    next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Display'
                    space.region_3d.view_distance = 530
                    space.region_3d.view_location = (150, 40, 135)
                    bpy.ops.view3d.view_axis(type='FRONT')
                    selectable[0].select_set(True)
                    context_view = window.view_layer
                    context_view.objects.active = selectable[0]
                    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=700, y=500)
                    window.event_simulate(type='A', value='PRESS', x=700, y=500)
                    window.event_simulate(type='A', value='RELEASE', x=700, y=500)
                elif step == 1:
                    check('Actual A key deselects and clears the active object',
                          not bpy.context.selected_objects and window.view_layer.objects.active is None)
                    bpy.ops.screen.screenshot(filepath=str(OUT / 'native-fields.png'))
                    window.event_simulate(type='A', value='PRESS', x=700, y=500)
                    window.event_simulate(type='A', value='RELEASE', x=700, y=500)
                elif step == 2:
                    if not state.get('hover'):
                        check('Actual A key selects all selectable objects on its next press',
                              set(bpy.context.selected_objects) == set(selectable[:2]))
                        window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=80, y=window.height - 380)
                        state['hover'] = True
                        return 2.
                    bpy.ops.screen.screenshot(filepath=str(OUT / 'native-tooltip.png'))
                    # Real native field interaction, rather than invoking a
                    # custom operator directly. Coordinates match this isolated
                    # 1600x1000 production-panel layout (shown in native-fields.png).
                    y = window.height - 380
                    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=80, y=y)
                    window.event_simulate(type='LEFTMOUSE', value='PRESS', x=80, y=y, ctrl=True)
                    window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=80, y=y, ctrl=True)
                elif step == 3:
                    bpy.ops.screen.screenshot(filepath=str(OUT / 'native-typing.png'))
                    window.event_simulate(type='A', value='PRESS', ctrl=True)
                    window.event_simulate(type='A', value='RELEASE', ctrl=True)
                    for character, key in zip('0.001234', ('ZERO', 'PERIOD', 'ZERO', 'ZERO', 'ONE', 'TWO', 'THREE', 'FOUR')):
                        window.event_simulate(type=key, value='PRESS', unicode=character)
                        window.event_simulate(type=key, value='RELEASE')
                    window.event_simulate(type='RET', value='PRESS')
                    window.event_simulate(type='RET', value='RELEASE')
                elif step == 4:
                    check('Native particle range accepts typed input through the actual field',
                          abs(c['display_live_low'] - .001234) < 1e-8)
                    next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Figures'
                elif step == 5:
                    bpy.ops.screen.screenshot(filepath=str(OUT / 'figure-help-collapsed.png'))
                    # Open the lower panel first so both header locations stay fixed.
                    for y in (window.height - 291, window.height - 259):
                        window.event_simulate(type='LEFTMOUSE', value='PRESS', x=70, y=y)
                        window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=70, y=y)
                elif step == 6:
                    bpy.ops.screen.screenshot(filepath=str(OUT / 'figure-help-expanded.png'))
                    next(r for r in area.regions if r.type == 'UI').active_panel_category = 'FITS Display'
                    jobs.start(c, reset_columns=True)
                elif step == 7:
                    bpy.ops.frelled.particle_cancel()
                    check('Cancel operator releases UI busy state', not operations.busy())
                    check('Cancel removes the component list entry', not scene.frelled_particles.components)
                    window.event_simulate(type='LEFTMOUSE', value='PRESS', x=75, y=window.height - 83)
                    window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=75, y=window.height - 83)
                elif step == 8:
                    bpy.ops.screen.screenshot(filepath=str(OUT / 'cancelled-list.png'))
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
