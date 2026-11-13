"""Bounded load/calibration/lifecycle checks for recreational navigation."""
import json
import os
from pathlib import Path
import sys
import time
import math
from types import SimpleNamespace
from unittest.mock import patch

sys.dont_write_bytecode = True
import bpy
import numpy as np
from astropy.io import fits
from mathutils import Matrix, Quaternion, Vector
REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / 'FRELLED 6'))
import addon_utils
import viewer
from viewer import recreation as fun, jobs, modes, work_paths, shared_images, vr_view

OUT = work_paths.directory('Recreation checks')
os.environ['FRELLED_IMAGE_REPOSITORY'] = str(OUT / 'Repository')
os.environ['FRELLED_MANAGEMENT_SETTINGS'] = str(OUT / 'management.json')
assert Path(bpy.utils.user_resource('CONFIG')).resolve() == Path(os.environ['BLENDER_USER_CONFIG']).resolve()
bpy.context.preferences.use_preferences_save = False
checks = []


def check(label, condition):
    assert condition, label
    checks.append(label)


def finish():
    deadline = time.monotonic() + 90
    while jobs.active or modes.active_build:
        assert time.monotonic() < deadline, 'Load timed out'
        jobs.poll_job()
        modes.poll()
        time.sleep(.005)


viewer.register()
scene = bpy.context.scene
scene['frelled_viewer'] = True
check('Session enables bundled VR add-on', addon_utils.check(fun.VR_ADDON)[1] and not fun._vr_error)
vr = __import__(fun.VR_ADDON).gui.VIEW3D_PT_vr_session
check('FRELLED hides VR panel', not vr.poll(bpy.context))
viewer.blender_controls.set_tools(True)
check('Standard tools still hide VR panel', not vr.poll(bpy.context))
scene['frelled_viewer'] = False
check('Ordinary scene retains standard VR panel', vr.poll(bpy.context))
scene['frelled_viewer'] = True
viewer.blender_controls.set_tools(False)
check('Empty viewer has unit flight speed at mid throttle', fun.flight_speed(scene) == 1)

jobs.default_workers = lambda: 2
shape = (4, 6, 20)
source = OUT / 'calibration.fits'
fits.writeto(source, np.linspace(0, 10, np.prod(shape), dtype='f4').reshape(shape), overwrite=True)
scene.frelled.filepath = str(source)
scene.frelled.data_min, scene.frelled.data_max = 0, 10
scene.frelled_encoding.encoding = 'LINEAR'
scene.frelled_recreation.throttle = 15
jobs.start_job(scene, 'export')
finish()
check('Successful load resets to mid throttle', scene.frelled_recreation.throttle == 50 and scene.get('frelled_dataset'))
check('Longest spatial dimension takes five seconds', fun.flight_speed(scene) * 5 == 20)

# Prepare the actual RNA settings without starting an OpenXR runtime.
space = SimpleNamespace(region_3d=SimpleNamespace(view_perspective='ORTHO',
                        view_rotation=Quaternion((1, 0, 0, 0))), camera=None)
context = SimpleNamespace(scene=scene, space_data=space, window_manager=bpy.context.window_manager)
landmark = scene.vr_landmarks.add()
landmark.name = 'Existing user landmark'
landmark.type = 'CUSTOM'
landmark.base_pose_location = (7, 8, 9)
landmark.base_scale = 2
old_landmark = (landmark.name, landmark.type, tuple(landmark.base_pose_location), landmark.base_scale)
def prepare_checked(label):
    # Stretch changes below deliberately transform the scene. Compare immediately
    # around VR preparation, with evaluated matrices on both sides.
    bpy.context.view_layer.update()
    def snapshot():
        return ({ob.as_pointer(): tuple(tuple(row) for row in ob.matrix_world) for ob in scene.objects},
                {ob.as_pointer() for ob in bpy.context.selected_objects}, scene.camera,
                bpy.context.view_layer.objects.active)
    before = snapshot()
    result = vr_view.prepare(context)
    bpy.context.view_layer.update()
    check(label+' preserves scene geometry, camera and selection', snapshot() == before)
    return result


camera_data = bpy.data.cameras.new('VR camera test')
camera = bpy.data.objects.new('VR camera test', camera_data)
scene.collection.objects.link(camera)
saved_units = scene.unit_settings.scale_length
plans = []
for unit_scale in (1., .01, 10.):
    scene.unit_settings.scale_length = unit_scale
    for stretch in (0., 1., 30.):
        scene.frelled.spectral_stretch = stretch
        plan = prepare_checked(f'VR units={unit_scale} stretch={stretch}')
        settings = context.window_manager.xr_session_settings
        factor = settings.view_scale*scene.unit_settings.scale_length
        dimension = max(20., 6., 4.*stretch)
        check(f'VR one-metre calibration at units={unit_scale} stretch={stretch}',
              abs(settings.base_scale*factor-dimension) < dimension*1e-5)
        eye = Vector(settings.base_pose_location)*factor
        nearest = Vector(tuple(min(max(eye[i], plan['low'][i]), plan['high'][i]) for i in range(3)))
        check(f'VR eye is one metre outside at units={unit_scale} stretch={stretch}',
              abs((eye-nearest).length/dimension-1.) < 1e-5)
        check(f'VR preparation preserves scene units={unit_scale} stretch={stretch}',
              math.isclose(scene.unit_settings.scale_length, unit_scale, rel_tol=1e-6) and not settings.use_absolute_tracking
              and settings.use_positional_tracking and settings.base_pose_type == 'CUSTOM')
        plans.append(dict(unit_scale=unit_scale, stretch=stretch, units_per_metre=dimension,
                          eye=list(eye), low=list(plan['low']), high=list(plan['high'])))
scene.unit_settings.scale_length = saved_units
scene.frelled.spectral_stretch = 5.
plan = vr_view.fitted_pose(scene, space)
centre, dimension = plan['centre'], plan['units_per_metre']
space.region_3d.view_perspective = 'CAMERA'
space.camera = camera
camera_cases = []
for label, offset in (('ordinary', Vector((.8, -2., .9))), ('inside', Vector((0, 0, 0))),
                      ('remote', Vector((20, -40, 30))), ('above', Vector((0, 0, 2.)))):
    camera.location = centre+offset*dimension
    camera.rotation_mode = 'QUATERNION'
    camera.rotation_quaternion = Quaternion((0, 0, 1), .7)  # Retarget even an off-centre camera.
    bpy.context.view_layer.update()
    matrix = camera.matrix_world.copy()
    plan = prepare_checked('VR '+label+' camera')
    settings = context.window_manager.xr_session_settings
    factor = settings.view_scale*scene.unit_settings.scale_length
    base_rotation = Quaternion((0, 0, 1), settings.base_pose_angle) @ Quaternion((1, 0, 0), math.pi/2)
    head_rotation = Quaternion((0, 1, 0), .3) @ Quaternion((0, 0, 1), .7)
    head_offset = Vector((.02, -.01, .03))
    base = Matrix.LocRotScale(Vector(settings.base_pose_location), base_rotation,
                              Vector((settings.base_scale,)*3))
    pre_navigation = Matrix.Scale(factor, 4)
    tracked = pre_navigation @ base @ Matrix.LocRotScale(head_offset, head_rotation, Vector((1, 1, 1)))
    state = SimpleNamespace(viewer_pose_rotation=tracked.to_quaternion().normalized(),
                            viewer_pose_location=tracked.translation.copy(), viewer_scale=factor)
    vr_view.align(state, plan)
    navigation = Matrix.LocRotScale(state.navigation_location, state.navigation_rotation, Vector((factor,)*3))
    final = navigation @ base @ Matrix.LocRotScale(head_offset, head_rotation, Vector((1, 1, 1)))
    check('Tracked '+label+' camera eye aligns to the fitted pose', (final.translation-plan['eye']).length < dimension*1e-5)
    check('Tracked '+label+' camera orientation compensates pitch and headset rotation',
          abs(final.to_quaternion().normalized().dot(plan['rotation'])) > .99999)
    inverse = final.inverted()
    corners = [inverse @ Vector((x, y, z)) for x in (plan['low'].x, plan['high'].x)
               for y in (plan['low'].y, plan['high'].y) for z in (plan['low'].z, plan['high'].z)]
    check('Tracked '+label+' camera has all data in front at human scale',
          all(corner.z < 0 for corner in corners) and
          abs(max(max(plan['high']-plan['low'])/scale for scale in final.to_scale())-1.) < 1e-5)
    distance = vr_view.box_distance(plan['eye'], plan['low'], plan['high'])/dimension
    check(label+' camera keeps an outside standoff without moving the camera',
          .99999 <= distance <= 3.00001 and camera.matrix_world == matrix)
    if label == 'ordinary':
        check('Useful camera position is preserved', (plan['eye']-camera.location).length < dimension*1e-5)
    camera_cases.append(dict(name=label, eye=list(plan['eye']), distance_metres=distance))

check('Existing user landmark remains unchanged',
      (landmark.name, landmark.type, tuple(landmark.base_pose_location), landmark.base_scale) == old_landmark)
check('Repeated preparation reuses one FRELLED landmark', sum(bool(lm.get('frelled_fit')) for lm in scene.vr_landmarks) == 1)
with patch.object(vr_view, 'toggle_native', return_value={'CANCELLED'}):
    check('Failed native start does not leave an alignment timer', vr_view.toggle(bpy.context) == {'CANCELLED'}
          and vr_view._pending is None and not bpy.app.timers.is_registered(vr_view.finish_start))
with patch.object(vr_view, 'toggle_native', return_value={'FINISHED'}):
    check('Successful native start schedules first-pose alignment', vr_view.toggle(bpy.context) == {'FINISHED'}
          and vr_view._pending is not None and bpy.app.timers.is_registered(vr_view.finish_start))
fun.before_load(None)
check('File loading cancels pending VR alignment', vr_view._pending is None and not bpy.app.timers.is_registered(vr_view.finish_start))
fake_wm = SimpleNamespace(xr_session_state=None)
vr_view.schedule(SimpleNamespace(window_manager=fake_wm), plan)
check('Alignment waits until XR supplies its first pose', vr_view.finish_start() == .02 and vr_view._pending is not None)
fake_wm.xr_session_state = SimpleNamespace(viewer_scale=1., viewer_pose_location=Vector((0, 0, 0)),
                                          viewer_pose_rotation=Quaternion((1, 0, 0, 0)),
                                          navigation_rotation=Quaternion((1, 0, 0, 0)),
                                          navigation_location=Vector((0, 0, 0)))
check('Positive XR scale with an uninitialized pose keeps waiting', vr_view.finish_start() == .02 and vr_view._pending is not None)
check('Waiting for tracking leaves navigation unchanged', fake_wm.xr_session_state.navigation_rotation == Quaternion((1, 0, 0, 0))
      and fake_wm.xr_session_state.navigation_location == Vector((0, 0, 0)))
check('A real rotated pose at the world origin is usable', vr_view.pose_ready(SimpleNamespace(
      viewer_scale=1., viewer_pose_location=Vector((0, 0, 0)), viewer_pose_rotation=Quaternion((1, 0, 0), math.pi/2))))
fake_wm.xr_session_state = SimpleNamespace(viewer_scale=1., viewer_pose_location=tracked.translation.copy(),
                                          viewer_pose_rotation=tracked.to_quaternion().normalized())
check('First tracked pose consumes the alignment exactly once', vr_view.finish_start() is None and vr_view._pending is None
      and abs((fake_wm.xr_session_state.navigation_rotation @ fake_wm.xr_session_state.viewer_pose_rotation).dot(plan['rotation'])) > .99999
      and (fake_wm.xr_session_state.navigation_location + fake_wm.xr_session_state.navigation_rotation @ tracked.translation - plan['eye']).length < dimension*1e-5)
check('Subsequent timer calls do not follow or override head movement', vr_view.finish_start() is None)
vr_view.clear()
fake_wm.xr_session_state = SimpleNamespace(viewer_scale=1., viewer_pose_location=Vector((0, 0, 0)),
                                          viewer_pose_rotation=Quaternion((1, 0, 0, 0)))
vr_view.schedule(SimpleNamespace(window_manager=fake_wm), plan)
with patch.object(vr_view.time, 'monotonic', return_value=vr_view._pending['deadline']+1):
    check('An uninitialized headset times out without applying navigation', vr_view.finish_start() is None
          and vr_view._pending is None and not hasattr(fake_wm.xr_session_state, 'navigation_rotation'))
vr_view.clear()
bpy.data.objects.remove(camera, do_unlink=True)
bpy.data.cameras.remove(camera_data)
(OUT/'vr-fit.json').write_text(json.dumps(dict(plans=plans, camera_cases=camera_cases), indent=2)+'\n')
scene.frelled.spectral_stretch = 10
check('Spectral stretch participates in speed calibration', fun.flight_speed(scene) * 5 == 40)
scene.frelled_recreation.throttle = 25
check('Half of mid throttle halves speed', fun.flight_speed(scene) == 4)
scene.frelled_recreation.throttle = 0
check('Zero throttle stops translation', fun.flight_speed(scene) == 0)
scene.frelled_recreation.throttle = 100
check('Full throttle doubles mid speed', fun.flight_speed(scene) == 16)
scene.frelled_recreation.throttle = 35
jobs.start_job(scene, 'export')
jobs.cancel_job()
check('Cancelled load preserves throttle', scene.frelled_recreation.throttle == 35)
invalid = OUT / 'invalid.fits'
invalid.write_text('Invalid FITS fixture')
scene.frelled.filepath = str(invalid)
try:
    jobs.start_job(scene, 'export')
    finish()
except Exception:
    pass
check('Failed load preserves throttle', scene.frelled_recreation.throttle == 35)
other = bpy.data.scenes.new('Independent throttle')
check('Throttle is independent between scenes', other.frelled_recreation.throttle == 50)
viewer.unregister()
check('Unregister removes flight handlers and properties', fun.before_load not in bpy.app.handlers.load_pre and not hasattr(bpy.types.Scene, 'frelled_recreation'))
check('Unregister restores original VR lifecycle', not addon_utils.check(fun.VR_ADDON)[1])
viewer.register()
check('Re-register enables VR without error', addon_utils.check(fun.VR_ADDON)[1] and not fun._vr_error)
viewer.unregister()
(OUT / 'checks.json').write_text(json.dumps(dict(passed=True, checks=checks), indent=2) + '\n')
print('RECREATION_CHECKS', len(checks), flush=True)
