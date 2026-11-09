"""Native popup, sidebar and flight input checks. Uses an isolated Blender config."""
import json
import os
from pathlib import Path
import sys
import traceback

sys.dont_write_bytecode = True
import bpy
import numpy as np
from astropy.io import fits
from mathutils import Vector
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'FRELLED 6'))
import viewer
from viewer import recreation as fun, runtime, work_paths, jobs

OUT = work_paths.directory('Recreation GUI')
(OUT / 'failure.txt').write_text('')
os.environ['FRELLED_IMAGE_REPOSITORY'] = str(OUT / 'Repository')
os.environ['FRELLED_MANAGEMENT_SETTINGS'] = str(OUT / 'management.json')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save = False
bpy.context.preferences.view.show_splash = False
bpy.context.preferences.view.use_save_prompt = False
bpy.context.preferences.view.smooth_view = 0
bpy.ops.wm.open_mainfile(filepath=str(REPO / 'FRELLED 6/FRELLED_v6.0.0_dev.blend'), use_scripts=True)
viewer.register()
checks, errors = [], []


def check(label, condition):
    assert condition, label
    checks.append(label)


def capture(name):
    bpy.ops.screen.screenshot(filepath=str(OUT / (name + '.png')))


def quit_check():
    with bpy.context.temp_override(window=bpy.context.window_manager.windows[0]):
        bpy.ops.wm.quit_blender()


def audit(original):
    def audited(self, context):
        try:
            original(self, context)
        except Exception:
            errors.append(traceback.format_exc())
            raise
    return audited


for cls in (fun.FRELLED_PT_recreation, fun.FRELLED_OT_vr_controls):
    cls.draw = audit(cls.draw)


def scenario():
    yield 1.
    scene, window = bpy.context.scene, bpy.context.window
    scene['frelled_viewer'] = True
    runtime.setup()
    z, y, x = np.mgrid[-1:1:24j, -1:1:40j, -1:1:64j]
    data = np.exp(-5 * (x*x + y*y + z*z)).astype('f4')
    source = OUT / 'flight-cube.fits'
    if not source.exists():
        fits.writeto(source, data)
    scene.frelled.filepath = str(source)
    scene.frelled.data_min, scene.frelled.data_max = 0, 1
    scene.frelled_encoding.encoding = 'LINEAR'
    scene.frelled.spectral_stretch = 2
    jobs.default_workers = lambda: 2
    jobs.start_job(scene, 'export')
    while jobs.active:
        yield .1
    check('Native FITS load succeeds before flight', bool(scene.get('frelled_dataset')) and scene.frelled_recreation.throttle == 50)
    area = next(a for a in window.screen.areas if a.type == 'VIEW_3D')
    sidebar = next(r for r in area.regions if r.type == 'UI')
    region = next(r for r in area.regions if r.type == 'WINDOW')
    view = area.spaces.active.region_3d
    camera_data = bpy.data.cameras.new('Flight check camera')
    camera = bpy.data.objects.new('Flight check camera', camera_data)
    scene.collection.objects.link(camera)
    camera.location = (100, 100, 100)
    camera.select_set(True)
    scene.camera = camera
    area.spaces.active.show_region_ui = True
    sidebar.active_panel_category = 'FITS Management'
    yield .7
    capture('panels-before-flight')
    with bpy.context.temp_override(window=window, area=area, region=sidebar):
        assert bpy.ops.frelled.flight('INVOKE_DEFAULT') == {'RUNNING_MODAL'}
    yield .7
    capture('panels-in-flight')
    check('Flight runs while sidebar bodies are compacted', fun.active is not None)
    window.event_simulate(type='ESC', value='PRESS', x=region.x+region.width//2, y=region.y+region.height//2)
    yield .4
    window.event_simulate(type='ESC', value='RELEASE')
    yield .4
    capture('panels-restored')
    check('Escape ends temporary panel compaction', fun.active is None)
    # Focus the new panel for layout captures, leaving the real panel draw intact.
    for cls in (viewer.project_management.FRELLED_PT_project_management,
                viewer.safety_limits.FRELLED_PT_safety_limits,
                viewer.blender_controls.FRELLED_PT_blender_controls,
                viewer.component_controls.FRELLED_PT_components,
                viewer.encoding_controls.FRELLED_PT_encoding):
        cls.poll = classmethod(lambda cls, context: False)
    yield .7
    for width, name in ((500, 'panel-normal'), (300, 'panel-narrow')):
        y = area.y + area.height - 120
        edge = sidebar.x + sidebar.width - 1
        target = area.x + width
        for event in (dict(type='MOUSEMOVE', value='NOTHING', x=edge, y=y),
                      dict(type='LEFTMOUSE', value='PRESS', x=edge, y=y),
                      dict(type='MOUSEMOVE', value='NOTHING', x=target, y=y),
                      dict(type='LEFTMOUSE', value='RELEASE', x=target, y=y)):
            window.event_simulate(**event)
            yield .2
        area.tag_redraw()
        yield 1.2
        capture(name)
        print('RECREATION_PANEL_WIDTH', name, sidebar.width, flush=True)
    check('Native recreation panel draws at normal and narrow widths', not errors)
    for section in ('SESSION', 'LANDMARKS', 'ACTIONS', 'FEEDBACK', 'SCOUTING'):
        window.cursor_warp(area.x + area.width // 2, area.y + area.height - 180)
        with bpy.context.temp_override(window=window, area=area, region=sidebar):
            bpy.ops.frelled.vr_controls('INVOKE_DEFAULT', section=section)
        yield .8
        capture('vr-' + section.lower())
        check('Bundled VR controls draw: ' + section, not errors)
        window.event_simulate(type='ESC', value='PRESS')
        yield .3
        window.event_simulate(type='ESC', value='RELEASE')
        yield .2
    yield .7
    capture('panel-narrow')

    def invoke():
        with bpy.context.temp_override(window=window, area=area, region=sidebar):
            result = bpy.ops.frelled.flight('INVOKE_DEFAULT')
        assert result == {'RUNNING_MODAL'}, result
        assert fun.active is not None

    def key(event, value='PRESS'):
        window.event_simulate(type=event, value=value,
                              x=region.x + region.width // 2, y=region.y + region.height // 2)

    def state():
        return (tuple(view.view_location), tuple(view.view_rotation), view.view_distance, view.view_perspective)

    selection = [ob for ob in scene.objects if ob.select_get()]
    camera = scene.camera
    camera_matrix = camera.matrix_world.copy() if camera else None
    original_state = state()
    expected_eye = view.view_location + view.view_rotation @ Vector((0, 0, view.view_distance))
    invoke()
    check('Entering from orthographic view retains viewing distance', (view.view_location - expected_eye).length < 1e-4)
    yield .2
    start = view.view_location.copy()
    key('W')
    yield .5
    key('W', 'RELEASE')
    yield .2
    check('W starts continuous forward cruise', (view.view_location - start).length > .1)
    key('NUMPAD_PLUS')
    yield .1
    check('Plus raises throttle by five percent', scene.frelled_recreation.throttle == 55)
    key('WHEELDOWNMOUSE')
    yield .1
    check('Mouse wheel lowers throttle', scene.frelled_recreation.throttle == 50)
    key('SPACE')
    yield .1
    stopped = view.view_location.copy()
    yield .25
    check('Space stops cruise without leaving flight', (view.view_location - stopped).length < 1e-5 and fun.active is not None)
    capture('flight-hud')
    key('ESC')
    yield .2
    check('Escape removes resources and restores starting view', fun.active is None and state() == original_state)

    invoke()
    yield .2
    start = view.view_location.copy()
    # Check the five-second distance mathematically through the actual flight integrator.
    fun.active._mouse = (0., 0.)
    fun.active._direction = Vector((0, 0, -1))
    fun.active.advance(5)
    check('Five-second integrator crosses the calibrated extent', abs((view.view_location - start).length - fun.longest_dimension(scene)) < 1e-4)
    key('RIGHTMOUSE')
    yield .2
    check('Right click cancels and restores view', fun.active is None and state() == original_state)

    invoke()
    yield .2
    key('A')
    yield .25
    check('A chooses left cruise', fun.active._direction_name == 'left')
    for event, expected in (('S', 'backward'), ('D', 'right'), ('Q', 'down')):
        key(event)
        yield .1
        check(event + ' chooses ' + expected + ' cruise', fun.active._direction_name == expected)
    key('E')
    yield .15
    check('E chooses upward cruise', fun.active._direction_name == 'up')
    # A real off-centre mouse event should steer, then centring should stop rotation.
    rotation = view.view_rotation.copy()
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=region.x + int(.8 * region.width), y=region.y + region.height // 2)
    yield .25
    check('Off-centre mouse steers flight', rotation.rotation_difference(view.view_rotation).angle > .01)
    key('SPACE')
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=region.x + region.width // 2, y=region.y + region.height // 2)
    yield .1
    eye = view.view_matrix.inverted().translation
    key('RET')
    yield .2
    check('Enter keeps final eye position and exits', fun.active is None and (view.view_matrix.inverted().translation - eye).length < 1e-4)
    check('Flight preserves selection and camera objects', [ob for ob in scene.objects if ob.select_get()] == selection
          and (camera is None or camera.matrix_world == camera_matrix))
    if camera:
        view.view_perspective = 'CAMERA'
        yield .3
        invoke()
        yield .2
        check('Camera view starts an independent free view', view.view_perspective == 'PERSP')
        key('W')
        yield .25
        key('RET')
        yield .2
        check('Flying from a camera leaves its transform intact', camera.matrix_world == camera_matrix)
        view.view_perspective = 'CAMERA'
        yield .2
        camera_state = state()
        invoke()
        yield .1
        key('ESC')
        yield .2
        check('Cancelling restores the original camera view', state() == camera_state)
    invoke()
    yield .1
    fun.before_load(None)
    yield .1
    check('Load cleanup removes flight resources', fun.active is None)
    from viewer import saving
    scene.frelled_recreation.throttle = 65
    saved = OUT / 'Flight project' / 'flight.blend'
    saving.save_project(str(saved))
    bpy.ops.wm.open_mainfile(filepath=str(saved), use_scripts=False)
    check('Saved project restores throttle', bpy.context.scene.frelled_recreation.throttle == 65)
    check('No native draw errors', not errors)
    (OUT / 'checks.json').write_text(json.dumps(dict(passed=True, checks=checks), indent=2) + '\n')
    print('RECREATION_GUI_CHECKS', len(checks), flush=True)
    # File loading replaces the timer context. Quit on the next event-loop turn.
    bpy.app.timers.register(quit_check, first_interval=1.)


steps = scenario()


def tick():
    try:
        return next(steps)
    except StopIteration:
        return None
    except Exception:
        (OUT / 'failure.txt').write_text(traceback.format_exc() + '\n'.join(errors))
        with bpy.context.temp_override(window=bpy.context.window_manager.windows[0]):
            capture('failure')
        print(traceback.format_exc(), flush=True)
        with bpy.context.temp_override(window=bpy.context.window_manager.windows[0]):
            bpy.ops.wm.quit_blender()
        return None


bpy.app.timers.register(tick, first_interval=1.)
